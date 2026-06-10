import os
import pandas as pd
from qiskit import QuantumCircuit, transpile
from qiskit_ibm_runtime import QiskitRuntimeService, Sampler

# --------------------------------------------------
# Connect to IBM Quantum
# --------------------------------------------------
service = QiskitRuntimeService()
backend = service.backend("ibm_kingston")

print("Using backend:", backend.name)

props = backend.properties()

# --------------------------------------------------
# Build Bell circuit
# --------------------------------------------------
qc = QuantumCircuit(2)
qc.h(0)
qc.cx(0, 1)
qc.measure_all()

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
# Build calibration + experiment dataset
# --------------------------------------------------
rows = []

num_qubits = min(backend.num_qubits, len(props.qubits))

for qubit in range(num_qubits):

    try:
        t1 = props.t1(qubit)
    except:
        t1 = None

    try:
        t2 = props.t2(qubit)
    except:
        t2 = None

    try:
        readout_error = props.readout_error(qubit)
    except:
        readout_error = None

    try:
        x_gate_error = props.gate_error("x", qubit)
    except:
        x_gate_error = None

    rows.append({
        "backend": backend.name,
        "timestamp": props.last_update_date.isoformat()
        if props.last_update_date else None,
        "qubit": qubit,
        "T1": t1,
        "T2": t2,
        "readout_error": readout_error,
        "x_gate_error": x_gate_error,
        "bell_fidelity": fidelity
    })

df = pd.DataFrame(rows)

# --------------------------------------------------
# Save / append dataset
# --------------------------------------------------
output_file = "quantum_research_dataset.csv"

if os.path.exists(output_file):
    df.to_csv(output_file, mode="a", header=False, index=False)
    print("Appended to dataset.")
else:
    df.to_csv(output_file, index=False)
    print("Created dataset.")

print("Saved:", output_file)
print("Rows added:", len(df))
