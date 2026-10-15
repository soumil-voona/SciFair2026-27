"""
Calibration Telemetry Data Schema & Validation Constraints
==========================================================
Enforces strict physical identity:
  Primary Key: (backend, timestamp, qubit)
  
Rejects:
  - Duplicate keys
  - Global Bell-fidelity broadcast columns
  - Synthetic 'Macro_State' labels
  - Non-chronological ordering
"""

from dataclasses import dataclass
from typing import List, Optional, Set
import pandas as pd
import numpy as np

REQUIRED_METRICS = ["T1", "T2", "readout_error", "x_gate_error"]
PROHIBITED_COLUMNS = ["Macro_State", "bell_fidelity"]

class TelemetrySchemaError(Exception):
    """Raised when telemetry records violate physical integrity constraints."""
    pass

@dataclass(frozen=True)
class QubitObservation:
    backend: str
    timestamp: pd.Timestamp
    qubit: int
    t1: float
    t2: float
    readout_error: float
    x_gate_error: float

def validate_and_deduplicate_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """
    Validates a raw calibration dataset against strict scientific constraints:
    1. Ensures required identification columns exist: ['backend', 'timestamp', 'qubit'].
    2. Rejects any DataFrame containing prohibited columns (Macro_State, bell_fidelity).
    3. Drops duplicate (backend, timestamp, qubit) occurrences cleanly, retaining the
       first record and verifying that duplicate keys do not contain conflicting metric values.
    4. Sorts chronologically by (backend, qubit, timestamp).
    """
    # Check required columns
    required_id = ["backend", "timestamp", "qubit"]
    for col in required_id + REQUIRED_METRICS:
        if col not in df.columns:
            raise TelemetrySchemaError(f"Missing required schema column: '{col}'")

    # Reject prohibited synthetic or broadcast columns if present in production pipeline
    for col in PROHIBITED_COLUMNS:
        if col in df.columns:
            raise TelemetrySchemaError(
                f"Prohibited column '{col}' detected. Production pipeline strictly forbids "
                f"broadcast Bell-fidelity scalars or synthetic Macro_State labels."
            )

    # Convert timestamp
    df_clean = df.copy()
    df_clean["timestamp"] = pd.to_datetime(df_clean["timestamp"])

    # Check for duplicate keys
    key_cols = ["backend", "timestamp", "qubit"]
    duplicates_mask = df_clean.duplicated(subset=key_cols, keep=False)
    if duplicates_mask.any():
        dup_count = duplicates_mask.sum()
        # Verify conflicting values
        df_dups = df_clean[duplicates_mask]
        grouped = df_dups.groupby(key_cols)[REQUIRED_METRICS].nunique()
        has_conflicts = (grouped > 1).any().any()
        if has_conflicts:
            raise TelemetrySchemaError(
                f"Found {dup_count} duplicate keys with conflicting physical metric values! "
                f"Deduplication cannot proceed safely."
            )
        # Deduplicate keeping first occurrence
        df_clean = df_clean.drop_duplicates(subset=key_cols, keep="first")

    # Sort strictly by backend, qubit, timestamp
    df_clean = df_clean.sort_values(by=["backend", "qubit", "timestamp"]).reset_index(drop=True)
    return df_clean
