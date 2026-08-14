import os
import sys
import pandas as pd
from qiskit import QuantumCircuit, transpile
from qiskit_ibm_runtime import QiskitRuntimeService, Sampler

# --------------------------------------------------
# Connect to IBM Quantum (handle network/auth failures gracefully)
# --------------------------------------------------
try:
    service = QiskitRuntimeService()
except Exception as e:
    print("Warning: QiskitRuntimeService unavailable:", e)
    print("Skipping data collection due to unavailable quantum service.")
    # Exit without writing files so cron job won't commit empty or partial data
    sys.exit(0)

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