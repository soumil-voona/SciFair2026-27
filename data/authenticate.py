# ============================================================
# IBM QUANTUM AUTHENTICATION SETUP
# Run this once to save your credentials locally.
# Values are loaded from .env — edit that file, not this one.
# ============================================================

import os
from dotenv import load_dotenv
from qiskit_ibm_runtime import QiskitRuntimeService

load_dotenv()

TOKEN    = os.getenv("IBM_TOKEN")
CHANNEL  = os.getenv("IBM_CHANNEL", "ibm_quantum_platform")
INSTANCE = os.getenv("IBM_INSTANCE")

print("Saving IBM Quantum account...")
try:
    QiskitRuntimeService.save_account(
        channel=CHANNEL,
        token=TOKEN,
        instance=INSTANCE,
        overwrite=True,
    )
    print("Account saved. Verifying connection...")
    kwargs = {"channel": CHANNEL, "token": TOKEN}
    if INSTANCE:
        kwargs["instance"] = INSTANCE
    service = QiskitRuntimeService(**kwargs)
    backends = service.backends()
    print(f"Connected! Found {len(backends)} backend(s).")
except Exception as e:
    print(f"\nAuthentication failed: {e}")
    print("\nTroubleshooting tips:")
    print("  1. Make sure IBM_TOKEN in .env is your IBM Quantum API token")
    print("     Get it from: https://quantum.ibm.com/account")
    print("  2. Set IBM_INSTANCE in .env to your CRN from 'Your instances'")
    print("     CRN format: crn:v1:bluemix:public:quantum-computing:us-east:a/<id>:<id>::")
    print("  3. If on IBM Cloud (not Quantum Platform), set IBM_CHANNEL=ibm_cloud")
    print("     and use your IBM Cloud API key as IBM_TOKEN.")
