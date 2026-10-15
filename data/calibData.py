import os
import sys

"""
================================================================================
LEGACY_NOT_FOR_SCIENTIFIC_COLLECTION
================================================================================
DEPRECATED / RETRACTED COMPONENT:
This legacy collection script executed an active 2-qubit Bell circuit on each poll
and globally broadcast the resulting scalar `bell_fidelity` across all 156 qubits
in that backend's snapshot.
This created the false impression of a "per-qubit Bell fidelity" telemetry metric
and conflated poll time with backend calibration time.
Scientific calibration collection must be passive, directly query backend target
and edge-specific 2Q coupler properties, separate poll vs calibration timestamps,
and deduplicate unchanged records without submitting active quantum circuits.
See `data/collect_prospective_metadata.py` for the prospective design.
================================================================================
"""

def main():
    if os.environ.get("ALLOW_LEGACY_REPRODUCTION") != "1":
        print("ERROR: calibData.py is quarantined legacy code.", file=sys.stderr)
        print("Direct execution refused without explicit environment override: ALLOW_LEGACY_REPRODUCTION=1", file=sys.stderr)
        sys.exit(1)

    import pandas as pd
    from qiskit import QuantumCircuit, transpile
    from qiskit_ibm_runtime import QiskitRuntimeService, Sampler

    # --------------------------------------------------
    # Connect to IBM Quantum
    # --------------------------------------------------
    service = QiskitRuntimeService()

    backend_names = ["ibm_marrakesh", "ibm_kingston", "ibm_fez"]

    output_file = "data/quantum_research_dataset.csv"
    all_rows = []

    # --------------------------------------------------
    # Build Bell circuit (same for all backends)
    # --------------------------------------------------
    qc = QuantumCircuit(2)
    qc.h(0)
    qc.cx(0, 1)
    qc.measure_all()

    for name in backend_names:
        try:
            backend = service.backend(name)
            print("\nUsing backend:", backend.name)

            props = backend.properties()

            # Transpile per backend
            qc_t = transpile(qc, backend=backend, optimization_level=1)

            sampler = Sampler(mode=backend)
            job = sampler.run([qc_t], shots=4000)

            print("Job ID:", job.job_id())

            result = job.result()

            bit_array = result[0].data.meas
            counts = bit_array.get_counts()

            total = sum(counts.values())
            fidelity = (counts.get("00", 0) + counts.get("11", 0)) / total

            print("Bell fidelity:", fidelity)

            # --------------------------------------------------
            # Build dataset rows for this backend
            # --------------------------------------------------
            num_qubits = min(backend.num_qubits, len(props.qubits))

            for qubit in range(num_qubits):
                try:
                    rows = {
                        "backend": backend.name,
                        "timestamp": props.last_update_date.isoformat()
                        if props.last_update_date else None,
                        "qubit": qubit,
                        "T1": props.t1(qubit) if hasattr(props, "t1") else None,
                        "T2": props.t2(qubit) if hasattr(props, "t2") else None,
                        "readout_error": props.readout_error(qubit) if hasattr(props, "readout_error") else None,
                        "x_gate_error": props.gate_error("x", qubit) if hasattr(props, "gate_error") else None,
                        "bell_fidelity": fidelity
                    }
                    all_rows.append(rows)
                except Exception as e:
                    print(f"  Warning: Skipping qubit {qubit} data due to error: {e}")

        except Exception as e:
            print(f"Skipping backend {name} due to error:", e)

    # --------------------------------------------------
    # Save / append dataset
    # --------------------------------------------------
    df = pd.DataFrame(all_rows)

    if os.path.exists(output_file):
        df.to_csv(output_file, mode="a", header=False, index=False)
        print("\nAppended to dataset.")
    else:
        df.to_csv(output_file, index=False)
        print("\nCreated dataset.")

    print("Saved:", output_file)
    print("Rows added:", len(df))

if __name__ == "__main__":
    main()