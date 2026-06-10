# ============================================================
# REAL IBM QUANTUM CALIBRATION DATASET EXPORTER
# Loops through ALL available real backends dynamically.
# Builds CSV for ML (L2) + Hidden State Modeling (L3)
# Values are loaded from .env — edit that file, not this one.
# ============================================================

import os
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv
from qiskit_ibm_runtime import QiskitRuntimeService

# ------------------------------------------------------------
# Load credentials from .env
# ------------------------------------------------------------
load_dotenv()

TOKEN    = os.getenv("IBM_TOKEN")
CHANNEL  = os.getenv("IBM_CHANNEL", "ibm_quantum_platform")
INSTANCE = os.getenv("IBM_INSTANCE") or None   # None if blank

# ------------------------------------------------------------
# Connect to IBM Quantum
# ------------------------------------------------------------
print("Connecting to IBM Quantum...")
try:
    kwargs = {"channel": CHANNEL}
    if TOKEN:
        kwargs["token"] = TOKEN
    if INSTANCE:
        kwargs["instance"] = INSTANCE
    service = QiskitRuntimeService(**kwargs)
    print("Connected successfully.")
except Exception as e:
    print(f"ERROR: Could not connect to IBM Quantum: {e}")
    print()
    print("Possible fixes:")
    print("  1. Run authenticate.py first, then remove IBM_TOKEN from .env to use saved credentials.")
    print("  2. Set IBM_INSTANCE in .env to your CRN from https://quantum.ibm.com/account -> 'Your instances'")
    print("     CRN format: crn:v1:bluemix:public:quantum-computing:us-east:a/<id>:<id>::")
    raise SystemExit(1)

# ------------------------------------------------------------
# Retrieve ALL available backends (dynamically — no fixed name)
# ------------------------------------------------------------
print("\nRetrieving available backends...")
try:
    backends = service.backends()
    print(f"Found {len(backends)} backend(s) total.")
except Exception as e:
    print(f"ERROR fetching backends: {e}")
    backends = []

rows = []

# ------------------------------------------------------------
# Loop through EVERY backend and extract calibration data
# ------------------------------------------------------------
for backend in backends:
    name = getattr(backend, "name", str(backend))

    # Skip simulator backends — they have no real physical properties
    if getattr(backend, "simulator", False):
        print(f"  [SKIP] {name} (simulator)")
        continue

    print(f"\n  [PROCESSING] {name} ({getattr(backend, 'num_qubits', '?')} qubits)...")

    # ---- Strategy 1: legacy BackendProperties (T1, T2, gate errors) --------
    props = None
    try:
        props = backend.properties(refresh=True)
    except Exception as e:
        print(f"    properties() unavailable: {e}")

    if props is None:
        print(f"    No BackendProperties for {name} — will use qubit_properties fallback.")

    num_qubits = getattr(backend, "num_qubits", 0)
    if num_qubits == 0:
        print(f"    Could not determine qubit count — skipping {name}.")
        continue

    # Resolve timestamp
    timestamp = None
    if props and getattr(props, "last_update_date", None):
        try:
            timestamp = props.last_update_date.isoformat()
        except Exception:
            timestamp = str(props.last_update_date)
    if timestamp is None:
        timestamp = datetime.utcnow().isoformat() + "Z"

    for qubit in range(num_qubits):

        # ---- T1, T2 from BackendProperties (most accurate) -----------------
        t1, t2 = None, None
        readout_err = None
        x_err = None

        if props:
            try:
                t1 = props.t1(qubit)
            except Exception:
                pass
            try:
                t2 = props.t2(qubit)
            except Exception:
                pass
            try:
                readout_err = props.readout_error(qubit)
            except Exception:
                pass
            try:
                x_err = props.gate_error("x", qubit)
            except Exception:
                pass

        # ---- Strategy 2: qubit_properties (T1, T2, frequency) fallback -----
        if t1 is None or t2 is None:
            try:
                qp = backend.qubit_properties(qubit)
                if qp:
                    if t1 is None:
                        t1 = getattr(qp, "t1", None)
                    if t2 is None:
                        t2 = getattr(qp, "t2", None)
            except Exception:
                pass

        rows.append({
            "backend":       name,
            "timestamp":     timestamp,
            "qubit":         qubit,
            "T1":            t1,
            "T2":            t2,
            "readout_error": readout_err,
            "x_gate_error":  x_err,
        })

    fetched = sum(1 for r in rows if r["backend"] == name)
    print(f"    Collected {fetched} qubit rows from {name}.")

# ------------------------------------------------------------
# Build dataset and save
# ------------------------------------------------------------
print()
if rows:
    df = pd.DataFrame(rows)
    output_file = "real_ibm_quantum_calibration_dataset.csv"
    df.to_csv(output_file, index=False)
    print("Dataset created successfully!")
    print(f"  Saved to : {output_file}")
    print(f"  Rows     : {len(df)}")
    print(f"  Backends : {df['backend'].nunique()}")
    print(f"  Qubits   : {df['qubit'].nunique()} unique qubit indices")
    print()
    print(df.head(10).to_string(index=False))
else:
    print("No calibration data was retrieved.")
    print("Check your .env values and network connection.")
    print("Visit https://quantum.ibm.com/account to get your CRN instance.")