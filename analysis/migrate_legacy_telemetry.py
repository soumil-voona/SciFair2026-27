"""
Explicit Telemetry Migration Utility
====================================
Transforms legacy raw calibration telemetry into a clean, leakage-free derived dataset.

Constraints:
1. Must be explicitly invoked.
2. Never overwrites the raw source dataset.
3. Drops legacy columns ('bell_fidelity', 'Macro_State') with explicit justification.
4. Generates a cryptographic manifest documenting:
   - input path & output path
   - input SHA-256 and output SHA-256
   - dropped columns list
   - row counts before and after migration
   - duplicate key reconciliation details
   - UTC timestamp
5. Explicitly notes: This migration utility DOES NOT validate Bell fidelity or
   discrete macrostate claims. It extracts raw calibration parameters for continuous
   drift analysis.
"""

import os
import sys
import json
import hashlib
import datetime
import argparse
import pandas as pd

try:
    from analysis.forecasting_schema import validate_and_deduplicate_dataset, PROHIBITED_COLUMNS
except ImportError:
    import sys
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from forecasting_schema import validate_and_deduplicate_dataset, PROHIBITED_COLUMNS

def compute_sha256(filepath: str) -> str:
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(8192):
            h.update(chunk)
    return h.hexdigest()

def migrate_telemetry(input_path: str, output_path: str, manifest_path: str):
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Input file not found: {input_path}")
    if os.path.abspath(input_path) == os.path.abspath(output_path):
        raise ValueError("Output path cannot be identical to input path (overwriting raw source is forbidden).")

    print(f"Reading input telemetry from: {input_path}")
    input_hash = compute_sha256(input_path)
    df_raw = pd.read_csv(input_path)
    initial_rows = len(df_raw)

    dropped = [c for c in PROHIBITED_COLUMNS if c in df_raw.columns]
    df_dropped = df_raw.drop(columns=dropped)

    # Validate and deduplicate
    df_clean = validate_and_deduplicate_dataset(df_dropped)
    final_rows = len(df_clean)

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    df_clean.to_csv(output_path, index=False)
    output_hash = compute_sha256(output_path)

    manifest_data = {
        "migration_timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "input_path": os.path.abspath(input_path),
        "input_sha256": input_hash,
        "output_path": os.path.abspath(output_path),
        "output_sha256": output_hash,
        "rows_initial": initial_rows,
        "rows_final_clean": final_rows,
        "dropped_columns": dropped,
        "duplicate_rows_removed": initial_rows - final_rows,
        "status": "COMPLETED",
        "scientific_disclaimer": (
            "This derived dataset excludes legacy broadcast Bell fidelity scalars and synthetic "
            "Macro_State labels. It does NOT validate Bell fidelity or macrostate analysis. "
            "It is intended only for continuous calibration drift benchmarking."
        )
    }

    os.makedirs(os.path.dirname(os.path.abspath(manifest_path)), exist_ok=True)
    with open(manifest_path, "w") as f:
        json.dump(manifest_data, f, indent=2)

    print(f"Successfully migrated dataset: {final_rows} rows saved to {output_path}")
    print(f"Migration manifest recorded: {manifest_path}")
    return manifest_data

def main():
    parser = argparse.ArgumentParser(description="Explicit Telemetry Migration Utility")
    parser.add_argument("--input", type=str, default="data/quantum_research_dataset.csv", help="Input raw CSV path")
    parser.add_argument("--output", type=str, default="data/derived_calibrations_migrated.csv", help="Output derived CSV path")
    parser.add_argument("--manifest", type=str, default="data/derived_calibrations_manifest.json", help="Manifest JSON output path")
    args = parser.parse_args()

    migrate_telemetry(args.input, args.output, args.manifest)

if __name__ == "__main__":
    main()
