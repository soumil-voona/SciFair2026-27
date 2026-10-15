import os
import sys
import hashlib
import json
import pandas as pd
from dotenv import load_dotenv

from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator
from qiskit_ibm_runtime import QiskitRuntimeService

# Local imports
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'routing')))
sys.path.append(os.path.dirname(__file__))

from real_hardware_l1_router import RealHardwareGraph, RealHardwareL1Router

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
                qc.cp(3.141592653589793 / (2 ** (j - i)), i, j)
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
        # Fallback if unrolling fails
        qasm_str = str(circuit.data)
    return hashlib.sha256(qasm_str.encode('utf-8')).hexdigest()

def main():
    load_dotenv(override=True)
    service = QiskitRuntimeService()
    backend = service.backend("ibm_marrakesh")
    print(f"Connected to backend: {backend.name} (qubits: {backend.num_qubits})")

    hw = RealHardwareGraph(backend)
    router = RealHardwareL1Router(hw)
    sim = AerSimulator()

    workloads = [
        ('ghz', 3), ('ghz', 4), ('ghz', 5),
        ('qft', 3), ('qft', 4), ('qft', 5)
    ]

    manifest_rows = []
    compiled_circuits = {}

    circuits_dir = os.path.join(os.path.dirname(__file__), 'circuits')
    os.makedirs(circuits_dir, exist_ok=True)

    print("\n--- Compiling and Validating Pilot Workloads ---")
    for ctype, n_q in workloads:
        workload_id = f"{ctype}_{n_q}q"
        logical_qc = build_logical_circuit(ctype, n_q)
        logical_hash = compute_circuit_hash(logical_qc)

        # Arm A: IBM Level 3
        qc_a = transpile(logical_qc, target=backend.target, optimization_level=3, seed_transpiler=42)
        qc_a.name = f"{workload_id}_arm_a_ibm_l3"

        # Arm B: L1 Calibration-Aware
        res_b = router.compile(logical_qc, use_calibration=True)
        qc_b = res_b["physical_circuit"]
        qc_b.name = f"{workload_id}_arm_b_l1_calib"

        # Arm C: L1 Ablation (Calibration-Blind)
        res_c = router.compile(logical_qc, use_calibration=False)
        qc_c = res_c["physical_circuit"]
        qc_c.name = f"{workload_id}_arm_c_l1_ablation"

        arms = [
            ("A_ibm_l3", qc_a, {}, {}, 0),
            ("B_l1_calib", qc_b, res_b["initial_layout"], res_b["final_layout"], res_b["swaps_inserted"]),
            ("C_l1_ablation", qc_c, res_c["initial_layout"], res_c["final_layout"], res_c["swaps_inserted"])
        ]

        for arm_id, circ, init_layout, final_layout, swaps in arms:
            circ_id = f"{workload_id}_{arm_id.lower()}"
            ops = circ.count_ops()
            cz_count = ops.get('cz', 0)
            depth = circ.depth()

            # Active physical qubits
            active_qubits = sorted(list(set(circ.find_bit(q).index for inst in circ.data for q in inst.qubits if inst.operation.name not in ['barrier'])))

            # Check logical correctness with noiseless simulation
            counts = sim.run(circ, shots=10000).result().get_counts()
            if ctype == 'ghz':
                s0 = '0' * n_q
                s1 = '1' * n_q
                p_ghz = (counts.get(s0, 0) + counts.get(s1, 0)) / 10000.0
                assert abs(p_ghz - 1.0) < 1e-6, f"Correctness failed for {circ_id}: P_GHZ={p_ghz}"
                eq_metric = f"P_GHZ={p_ghz:.4f}"
            else:
                num_states = 2 ** n_q
                observed_states = len(counts)
                eq_metric = f"states={observed_states}/{num_states}"

            # Save QASM
            from qiskit.qasm2 import dumps
            qasm_path = os.path.join(circuits_dir, f"{circ_id}.qasm")
            with open(qasm_path, 'w') as f:
                f.write(dumps(circ))

            circ_hash = compute_circuit_hash(circ)
            compiled_circuits[circ_id] = circ

            row = {
                "circuit_id": circ_id,
                "workload": workload_id,
                "circuit_family": ctype.upper(),
                "num_qubits": n_q,
                "arm": arm_id,
                "total_depth": depth,
                "cz_count": cz_count,
                "swaps_inserted": swaps,
                "total_ops": sum(ops.values()),
                "num_active_physical_qubits": len(active_qubits),
                "physical_qubits": str(active_qubits),
                "initial_layout": str(init_layout),
                "final_layout": str(final_layout),
                "noiseless_validation": eq_metric,
                "logical_sha256": logical_hash,
                "compiled_sha256": circ_hash,
                "qasm_file": f"circuits/{circ_id}.qasm"
            }
            manifest_rows.append(row)
            print(f"Compiled {circ_id:25s} | depth={depth:3d} | cz={cz_count:2d} | active={len(active_qubits)}q | {eq_metric}")

    df_manifest = pd.DataFrame(manifest_rows)
    manifest_path = os.path.join(os.path.dirname(__file__), 'compiled_circuit_manifest.csv')
    df_manifest.to_csv(manifest_path, index=False)
    print(f"\nManifest successfully written to: {manifest_path} (total {len(df_manifest)} circuits)")

if __name__ == '__main__':
    main()
