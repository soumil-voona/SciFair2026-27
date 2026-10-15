import os
import sys
import hashlib
import json
import pandas as pd
import numpy as np
from dotenv import load_dotenv

from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator
from qiskit_ibm_runtime import QiskitRuntimeService
import networkx as nx

# Local imports
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..')))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'routing')))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
sys.path.append(os.path.dirname(__file__))

from real_hardware_l1_router import RealHardwareGraph
from controlled_l1_router import ControlledHardwareL1Router

def build_logical_circuit(ctype, num_qubits):
    if ctype == 'ghz':
        qc = QuantumCircuit(num_qubits, num_qubits, name=f"logical_{ctype}_{num_qubits}q")
        qc.h(0)
        for i in range(num_qubits - 1):
            qc.cx(i, i + 1)
        qc.barrier()
        qc.measure(range(num_qubits), range(num_qubits))
        return qc
    elif ctype == 'qft':
        qc = QuantumCircuit(num_qubits, num_qubits, name=f"logical_{ctype}_{num_qubits}q")
        for i in range(num_qubits):
            qc.h(i)
            for j in range(i + 1, num_qubits):
                qc.cp(np.pi / (2 ** (j - i)), i, j)
        qc.barrier()
        qc.measure(range(num_qubits), range(num_qubits))
        return qc
    else:
        raise ValueError(f"Unknown circuit type: {ctype}")

def compute_circuit_hash(circuit):
    from qiskit.qasm2 import dumps
    try:
        qasm_str = dumps(circuit)
    except Exception:
        qasm_str = str(circuit.data)
    return hashlib.sha256(qasm_str.encode('utf-8')).hexdigest()

def main():
    load_dotenv(override=True)
    service = QiskitRuntimeService()
    backend = service.backend("ibm_marrakesh")
    print(f"Connected to backend: {backend.name} (qubits: {backend.num_qubits})")

    # Load frozen calibration snapshot hash
    snapshot_path = os.path.join(os.path.dirname(__file__), '..', 'backend_and_calibration_snapshot.json')
    with open(snapshot_path, 'rb') as f:
        snapshot_bytes = f.read()
    snapshot_hash = hashlib.sha256(snapshot_bytes).hexdigest()
    snapshot_data = json.loads(snapshot_bytes.decode('utf-8'))
    print(f"Calibration Snapshot SHA-256: {snapshot_hash}")

    hw = RealHardwareGraph(backend)
    router = ControlledHardwareL1Router(hw, beta=2.0, beam_width=4)
    sim = AerSimulator()

    # Preselected connected subgraphs (outcome-independent topological selection)
    sectors = {
        'sector1_alpha': {
            'description': 'Heavy-hex Hub 7 star/branch sector in physical core',
            'nodes': [7, 6, 8, 17, 5],
            'selection_rule': 'Preselected degree-3 hub qubit 7 and 1-hop / 2-hop connected branching neighbors'
        },
        'sector2_beta': {
            'description': 'Heavy-hex Hub 23 star/branch sector in physical core',
            'nodes': [23, 16, 22, 24, 3],
            'selection_rule': 'Preselected degree-3 hub qubit 23 and 1-hop / 2-hop connected branching neighbors'
        }
    }

    workloads = [
        ('ghz', 3), ('ghz', 4), ('ghz', 5),
        ('qft', 3), ('qft', 4), ('qft', 5)
    ]

    circuits_dir = os.path.join(os.path.dirname(__file__), 'circuits')
    os.makedirs(circuits_dir, exist_ok=True)

    layout_manifest_rows = []
    compilation_manifest_rows = []

    print("\n--- Generating Fixed Layouts and Compiling Paired Circuits ---")

    for sec_name, sec_meta in sectors.items():
        for ctype, n_q in workloads:
            unit_id = f"{ctype}_{n_q}q_{sec_name}"
            sub_nodes = sec_meta['nodes'][:n_q]
            initial_layout = {i: sub_nodes[i] for i in range(n_q)}
            
            # Extract induced subgraph edges
            G_sub = hw.graph.subgraph(sub_nodes).to_undirected()
            edges_list = list(G_sub.edges())

            # Extract calibration summary for selected subgraph
            q_props = [snapshot_data['qubits'].get(str(q), {}) for q in sub_nodes]
            mean_t1 = np.mean([p.get('T1_sec', 1e-4) * 1e6 for p in q_props])
            mean_t2 = np.mean([p.get('T2_sec', 1e-4) * 1e6 for p in q_props])
            mean_ro = np.mean([p.get('readout_error', 0.01) * 100 for p in q_props])
            mean_sx = np.mean([p.get('sx_gate_error', 0.0003) * 100 for p in q_props])

            layout_manifest_rows.append({
                "paired_unit_id": unit_id,
                "circuit_family": ctype.upper(),
                "num_qubits": n_q,
                "sector": sec_name,
                "sector_description": sec_meta['description'],
                "selection_rule": sec_meta['selection_rule'],
                "physical_qubits": str(sub_nodes),
                "subgraph_edges": str(edges_list),
                "is_connected": nx.is_connected(G_sub),
                "initial_layout": json.dumps(initial_layout),
                "backend_target": backend.name,
                "calibration_snapshot_hash": snapshot_hash,
                "mean_T1_us": round(float(mean_t1), 2),
                "mean_T2_us": round(float(mean_t2), 2),
                "mean_readout_err_pct": round(float(mean_ro), 3),
                "mean_sx_err_pct": round(float(mean_sx), 4),
                "missing_fields_handling": "Defaulted defective fallback (T1=100us, ro=1%, sx=0.03%) with Macro_State penalty"
            })

            # Logical Circuit
            logical_qc = build_logical_circuit(ctype, n_q)
            logical_hash = compute_circuit_hash(logical_qc)

            # Arm B: L1 Calibration-Aware Routing with Fixed Layout
            res_b = router.compile(logical_qc, initial_layout, use_calibration=True)
            qc_b = res_b["physical_circuit"]
            qc_b.name = f"{unit_id}_arm_b_l1_calib_fixed"

            # Arm C: L1 Calibration-Blind Routing with Fixed Layout
            res_c = router.compile(logical_qc, initial_layout, use_calibration=False)
            qc_c = res_c["physical_circuit"]
            qc_c.name = f"{unit_id}_arm_c_l1_ablation_fixed"

            # Arm A: IBM Level 3 Reference with Fixed Layout
            layout_dict_a = {logical_qc.qubits[i]: sub_nodes[i] for i in range(n_q)}
            qc_a = transpile(logical_qc, target=backend.target, initial_layout=layout_dict_a, optimization_level=3, seed_transpiler=42)
            qc_a.name = f"{unit_id}_arm_a_ibm_l3_fixed"

            active_physical_a = set()
            for inst in qc_a.data:
                for q in inst.qubits:
                    active_physical_a.add(qc_a.find_bit(q).index)

            arms = [
                ("A_ibm_l3_fixed", qc_a, initial_layout, {}, 0, [], sorted(list(active_physical_a))),
                ("B_l1_calib_fixed", qc_b, initial_layout, res_b["final_layout"], res_b["swaps_inserted"], res_b["swap_history"], res_b["active_physical_qubits"]),
                ("C_l1_ablation_fixed", qc_c, initial_layout, res_c["final_layout"], res_c["swaps_inserted"], res_c["swap_history"], res_c["active_physical_qubits"])
            ]

            for arm_id, circ, init_layout, final_layout, swaps, swap_hist, active_phys in arms:
                circ_id = f"{unit_id}_{arm_id.lower()}"
                ops = circ.count_ops()
                cz_count = ops.get('cz', 0)
                depth = circ.depth()

                # Compute 2Q depth
                two_q_c = QuantumCircuit(*circ.qregs)
                for inst in circ.data:
                    if len(inst.qubits) == 2 and inst.operation.name == 'cz':
                        two_q_c.append(inst.operation, inst.qubits, inst.clbits)
                two_q_depth = two_q_c.depth()

                # Export QASM
                from qiskit.qasm2 import dumps
                qasm_str = dumps(circ)
                qasm_path = os.path.join(circuits_dir, f"{circ_id}.qasm")
                with open(qasm_path, 'w') as f:
                    f.write(qasm_str)

                compiled_hash = hashlib.sha256(qasm_str.encode('utf-8')).hexdigest()

                # Noiseless validation
                counts = sim.run(circ, shots=1024).result().get_counts()
                if ctype == 'ghz':
                    p0 = counts.get('0' * n_q, 0)
                    p1 = counts.get('1' * n_q, 0)
                    p_ghz = (p0 + p1) / 1024.0
                    val_str = f"P_GHZ={p_ghz:.4f}"
                else:
                    num_states = 2 ** n_q
                    p_ideal = 1.0 / num_states
                    probs = [counts.get(format(x, f'0{n_q}b'), 0) / 1024.0 for x in range(num_states)]
                    f_qft = (sum(np.sqrt(p_ideal * p) for p in probs)) ** 2
                    val_str = f"states={len(counts)}/{num_states}, F_QFT={f_qft:.4f}"

                compilation_manifest_rows.append({
                    "circuit_id": circ_id,
                    "paired_unit_id": unit_id,
                    "workload": f"{ctype}_{n_q}q",
                    "circuit_family": ctype.upper(),
                    "num_qubits": n_q,
                    "sector": sec_name,
                    "arm": arm_id,
                    "total_depth": depth,
                    "two_qubit_depth": two_q_depth,
                    "cz_count": cz_count,
                    "swaps_inserted": swaps,
                    "swap_history": str(swap_hist),
                    "total_ops": sum(ops.values()),
                    "active_physical_qubits": str(active_phys),
                    "initial_layout": json.dumps(init_layout),
                    "final_layout": json.dumps(final_layout) if final_layout else "{}",
                    "noiseless_validation": val_str,
                    "logical_sha256": logical_hash,
                    "compiled_sha256": compiled_hash,
                    "qasm_file": os.path.relpath(qasm_path, os.path.dirname(__file__))
                })

    # Save manifests
    df_layout = pd.DataFrame(layout_manifest_rows)
    layout_manifest_file = os.path.join(os.path.dirname(__file__), 'fixed_subgraph_and_layout_manifest.csv')
    df_layout.to_csv(layout_manifest_file, index=False)
    print(f"Saved layout manifest: {layout_manifest_file} ({len(df_layout)} rows)")

    df_comp = pd.DataFrame(compilation_manifest_rows)
    compilation_manifest_file = os.path.join(os.path.dirname(__file__), 'paired_compilation_manifest.csv')
    df_comp.to_csv(compilation_manifest_file, index=False)
    print(f"Saved compilation manifest: {compilation_manifest_file} ({len(df_comp)} rows)")

if __name__ == '__main__':
    main()
