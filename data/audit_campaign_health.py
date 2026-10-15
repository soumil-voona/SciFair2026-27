#!/usr/bin/env python3
"""
Weekly/On-Demand Audit Script for Prospective Telemetry Campaign
Verifies:
- Raw JSON gzip payload SHA-256 integrity
- Manifest consistency against raw files
- Stale calibrations (>48h) and anomaly flags (T2 > 2T1)
- Ingestion rates across configured backends
"""

import sys
import gzip
import hashlib
from pathlib import Path
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = REPO_ROOT / "data" / "prospective_raw"
CANONICAL_DIR = REPO_ROOT / "data" / "prospective_canonical"
MANIFEST_PATH = RAW_DIR / "telemetry_poll_manifest.csv"
SNAPSHOTS_PATH = CANONICAL_DIR / "canonical_snapshots.csv"

def audit():
    print("=== PROSPECTIVE TELEMETRY HEALTH AUDIT ===")
    
    if not MANIFEST_PATH.exists():
        print(f"[ERROR] Manifest file not found at {MANIFEST_PATH}")
        sys.exit(1)
        
    manifest = pd.read_csv(MANIFEST_PATH)
    print(f"Total poll attempts logged: {len(manifest)}")
    if len(manifest) == 0:
        print("[WARN] Manifest is empty.")
        return
        
    print("\nPoll outcomes breakdown:")
    print(manifest["poll_outcome"].value_counts().to_string())
    
    print("\nPolls per backend:")
    print(manifest["backend_name"].value_counts().to_string())
    
    # Verify raw file hashes
    raw_files = list(RAW_DIR.glob("raw_*.json.gz"))
    print(f"\nFound {len(raw_files)} raw compressed payload archives in {RAW_DIR}")
    
    corrupt_count = 0
    for rf in raw_files:
        with gzip.open(rf, "rb") as f:
            decompressed = f.read()
        calc_sha = hashlib.sha256(decompressed).hexdigest()
        
        # Check against manifest
        matching = manifest[manifest["payload_sha256"] == calc_sha]
        if len(matching) == 0:
            print(f"[WARN] Hash for {rf.name} not found in poll manifest!")
            corrupt_count += 1
            
    if corrupt_count == 0:
        print(">> All raw payloads match manifest SHA-256 hashes.")
    else:
        print(f"[FAIL] {corrupt_count} payload hash discrepancies found.")

    if SNAPSHOTS_PATH.exists():
        snapshots = pd.read_csv(SNAPSHOTS_PATH)
        print(f"\nTotal canonical unique snapshots logged: {len(snapshots)}")
        stale_count = snapshots["stale_flag"].sum() if "stale_flag" in snapshots.columns else 0
        t2_anomalies = snapshots["t2_flag_count"].sum() if "t2_flag_count" in snapshots.columns else 0
        print(f"Stale snapshots (>48h without IBM recalibration): {stale_count}")
        print(f"Total T2 > 2*T1 physical anomalies flagged: {t2_anomalies}")
        
    print("\n=== AUDIT COMPLETE ===")

if __name__ == "__main__":
    audit()
