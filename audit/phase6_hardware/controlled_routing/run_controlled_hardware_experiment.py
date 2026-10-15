import os
import sys
import json
import time
import datetime
import numpy as np
import pandas as pd
from scipy import stats
from dotenv import load_dotenv

from qiskit import QuantumCircuit
from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2
import qiskit.qasm2

def load_compiled_circuits(manifest_path, circuits_dir):
    df_manifest = pd.read_csv(manifest_path)
    circuits_dict = {}
    for _, row in df_manifest.iterrows():
        circ_id = row['circuit_id']
        qasm_file = os.path.join(os.path.dirname(manifest_path), row['qasm_file'])
        with open(qasm_file, 'r') as f:
            qasm_str = f.read()
        circ = qiskit.qasm2.loads(qasm_str, custom_instructions=qiskit.qasm2.LEGACY_CUSTOM_INSTRUCTIONS)
        circ.name = circ_id
        circuits_dict[circ_id] = (circ, row)
    return df_manifest, circuits_dict

def main():
    print("=" * 80)
    print("PHASE 6B: REAL IBM QUANTUM HARDWARE CONTROLLED ROUTING EXPERIMENT")
    print("=" * 80)

    load_dotenv(override=True)
    manifest_path = os.path.join(os.path.dirname(__file__), 'paired_compilation_manifest.csv')
    circuits_dir = os.path.join(os.path.dirname(__file__), 'circuits')
    df_manifest, circuits_dict = load_compiled_circuits(manifest_path, circuits_dir)

    service = QiskitRuntimeService()
    backend_name = "ibm_marrakesh"
    backend = service.backend(backend_name)
    print(f"Connected to Physical Backend: {backend.name}")
    print(f"Processor Qubits: {backend.num_qubits} | Simulator: {backend.simulator}")
    print(f"Current Queue Status: {backend.status().pending_jobs} pending jobs")

    # Interleaved execution schedule to minimize temporal drift bias
    # Order: Triples (A, B, C) interleaved across sectors and workloads
    unit_ids = df_manifest['paired_unit_id'].unique()
    circuit_order = []
    for uid in unit_ids:
        circuit_order.append(f"{uid}_a_ibm_l3_fixed")
        circuit_order.append(f"{uid}_b_l1_calib_fixed")
        circuit_order.append(f"{uid}_c_l1_ablation_fixed")

    submitted_circuits = [circuits_dict[cid][0] for cid in circuit_order]
    shots = 1024
    total_shots = shots * len(submitted_circuits)

    print(f"\nSubmitting batched job with {len(submitted_circuits)} circuits, {shots} shots each (Total shots: {total_shots})...")
    submit_time = datetime.datetime.now(datetime.timezone.utc).isoformat()

    sampler = SamplerV2(mode=backend)
    job = sampler.run(submitted_circuits, shots=shots)
    job_id = job.job_id()
    print(f"SUCCESS: Job submitted! Job ID: {job_id}")
    print(f"Submission Timestamp (UTC): {submit_time}")

    print("Waiting for physical hardware execution...")
    start_wait = time.time()
    result = job.result()
    finish_time = datetime.datetime.now(datetime.timezone.utc).isoformat()
    elapsed = time.time() - start_wait
    print(f"Execution completed in {elapsed:.2f} seconds!")

    # Record hardware job manifest
    job_manifest = [{
        "job_id": job_id,
        "backend": backend_name,
        "simulator": False,
        "circuits_count": len(submitted_circuits),
        "shots_per_circuit": shots,
        "total_shots": total_shots,
        "submission_utc": submit_time,
        "completion_utc": finish_time,
        "elapsed_seconds": round(elapsed, 2),
        "status": "COMPLETED"
    }]
    pd.DataFrame(job_manifest).to_csv(os.path.join(os.path.dirname(__file__), 'hardware_job_manifest_controlled.csv'), index=False)

    # Extract raw counts and format
    raw_counts_dict = {}
    results_rows = []

    print("\n--- Processing Raw Hardware Results ---")
    for idx, cid in enumerate(circuit_order):
        circ, meta = circuits_dict[cid]
        pub_result = result[idx]
        creg_name = list(pub_result.data.keys())[0]
        counts = pub_result.data[creg_name].get_counts()
        raw_counts_dict[cid] = counts

        ctype = meta['circuit_family'].lower()
        n_q = int(meta['num_qubits'])

        if ctype == 'ghz':
            s0 = '0' * n_q
            s1 = '1' * n_q
            n0 = counts.get(s0, 0)
            n1 = counts.get(s1, 0)
            p_ghz = (n0 + n1) / float(shots)
            se_ghz = np.sqrt(max(0.0, p_ghz * (1.0 - p_ghz) / shots))

            primary_metric_name = "P_GHZ"
            primary_val = p_ghz
            primary_se = se_ghz
            print(f"{cid:38s} | GHZ Parity P_GHZ = {p_ghz:.4f} +/- {se_ghz:.4f} (N0={n0}, N1={n1})")
        else:
            num_states = 2 ** n_q
            p_ideal = 1.0 / num_states
            probs = [counts.get(format(x, f'0{n_q}b'), 0) / float(shots) for x in range(num_states)]
            fidelity_qft = (sum(np.sqrt(p_ideal * p) for p in probs)) ** 2
            tvd_qft = 0.5 * sum(abs(p - p_ideal) for p in probs)

            primary_metric_name = "F_QFT"
            primary_val = fidelity_qft
            primary_se = np.sqrt(max(0.0, fidelity_qft * (1.0 - fidelity_qft) / shots))
            print(f"{cid:38s} | QFT Fidelity F_QFT = {fidelity_qft:.4f} | TVD = {tvd_qft:.4f}")

        row = {
            "circuit_id": cid,
            "paired_unit_id": meta['paired_unit_id'],
            "workload": meta['workload'],
            "circuit_family": meta['circuit_family'],
            "num_qubits": n_q,
            "sector": meta['sector'],
            "arm": meta['arm'],
            "total_depth": meta['total_depth'],
            "two_qubit_depth": meta['two_qubit_depth'],
            "cz_count": meta['cz_count'],
            "swaps_inserted": meta['swaps_inserted'],
            "shots": shots,
            "primary_metric_name": primary_metric_name,
            "primary_metric_value": round(primary_val, 6),
            "metric_uncertainty_se": round(primary_se, 6),
            "raw_total_counts": sum(counts.values()),
            "job_id": job_id
        }
        results_rows.append(row)

    # Save raw hardware counts
    with open(os.path.join(os.path.dirname(__file__), 'raw_hardware_counts_controlled.json'), 'w') as f:
        json.dump(raw_counts_dict, f, indent=2)

    df_results = pd.DataFrame(results_rows)
    df_results.to_csv(os.path.join(os.path.dirname(__file__), 'hardware_results_controlled.csv'), index=False)
    print(f"\nSaved results to hardware_results_controlled.csv and raw_hardware_counts_controlled.json")

if __name__ == '__main__':
    main()
