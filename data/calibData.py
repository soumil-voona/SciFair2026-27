import os
import pandas as pd
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from qiskit import QuantumCircuit, transpile
from qiskit_ibm_runtime import QiskitRuntimeService, Sampler

# --------------------------------------------------
# Connect to IBM Quantum
# --------------------------------------------------
service = QiskitRuntimeService()

backend_names = ["ibm_marrakesh", "ibm_kingston", "ibm_fez"]

output_file = "data/quantum_research_dataset.csv"

# --------------------------------------------------
# Build Bell circuit (same for all backends)
# --------------------------------------------------
qc = QuantumCircuit(2)
qc.h(0)
qc.cx(0, 1)
qc.measure_all()


def submit_job(name):
    """Transpile and submit a job for a single backend. Returns (name, job, backend, props)."""
    backend = service.backend(name)
    print(f"[{name}] Connecting to backend...")

    props = backend.properties()
    qc_t = transpile(qc, backend=backend, optimization_level=1)

    sampler = Sampler(mode=backend)
    job = sampler.run([qc_t], shots=4000)

    print(f"[{name}] Job submitted — ID: {job.job_id()}")
    return name, job, backend, props


def collect_result(name, job, backend, props):
    """Wait for a job result and build dataset rows."""
    print(f"[{name}] Waiting for result...")

    while not job.done():
        print(f"[{name}] Status: {job.status()}")
        time.sleep(30)

    result = job.result()

    bit_array = result[0].data.meas
    counts = bit_array.get_counts()

    total = sum(counts.values())
    fidelity = (counts.get("00", 0) + counts.get("11", 0)) / total
    print(f"[{name}] Bell fidelity: {fidelity}")

    rows = []
    num_qubits = min(backend.num_qubits, len(props.qubits))
    for qubit in range(num_qubits):
        try:
            rows.append({
                "backend": backend.name,
                "timestamp": props.last_update_date.isoformat()
                             if props.last_update_date else None,
                "qubit": qubit,
                "T1": props.t1(qubit) if hasattr(props, "t1") else None,
                "T2": props.t2(qubit) if hasattr(props, "t2") else None,
                "readout_error": props.readout_error(qubit) if hasattr(props, "readout_error") else None,
                "x_gate_error": props.gate_error("x", qubit) if hasattr(props, "gate_error") else None,
                "bell_fidelity": fidelity,
            })
        except Exception as e:
            print(f"  [{name}] Warning: Skipping qubit {qubit} data due to error: {e}")

    return rows


# --------------------------------------------------
# Submit all jobs concurrently
# --------------------------------------------------
submitted = {}  # name -> (job, backend, props)

with ThreadPoolExecutor(max_workers=len(backend_names)) as executor:
    futures = {executor.submit(submit_job, name): name for name in backend_names}

    for future in as_completed(futures):
        name = futures[future]
        try:
            name, job, backend, props = future.result()
            submitted[name] = (job, backend, props)
        except Exception as e:
            print(f"Skipping backend {name} due to error: {e}")

print(f"\nAll {len(submitted)} jobs submitted. Now collecting results...\n")

# --------------------------------------------------
# Collect results (all jobs are already running)
# --------------------------------------------------
all_rows = []
for name, (job, backend, props) in submitted.items():
    try:
        rows = collect_result(name, job, backend, props)
        all_rows.extend(rows)
    except Exception as e:
        print(f"Skipping backend {name} result due to error: {e}")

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
