# Phase 9: Telemetry Data Schema and Automated Quality Assurance Checks

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Calibration Forecasting and Adaptive Compilation  
**Deliverable:** `audit/phase9_collection_design/data_schema_and_quality_checks.md`  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Date:** October 12, 2026  
**Status:** **SPECIFICATION COMPLETE — SCHEMAS LOCKED AND VALIDATION TESTS CODIFIED**

---

## 1. Relational Schema Architecture

The prospective telemetry database is structured into four normalized relational entities, permanently eliminating the data redundancy, spatial conflation, and missing coupler telemetry that afflicted the legacy pipeline.

```
┌──────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                   ENTITY-RELATIONSHIP ARCHITECTURE                               │
├──────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                  │
│   [telemetry_poll_manifest.csv]                                                                  │
│   Records every execution event (successful, unchanged, or failed)                              │
│   Primary Key: poll_id                                                                           │
│                                                                                                  │
│             │ (Tracks poll events)                                                               │
│             ▼                                                                                    │
│   [canonical_snapshots.csv]                                                                      │
│   Records distinct physical processor calibration states                                         │
│   Primary Key: (backend_name, source_calibration_timestamp_utc)                                  │
│                                                                                                  │
│             ├── (1 : N) Qubit Observations                                                       │
│             │                                                                                    │
│             ▼                                                                                    │
│   [canonical_qubit_telemetry.csv]                                                                │
│   One record per physical qubit per unique calibration state (156 rows / snapshot)                │
│   Primary Key: (backend_name, source_calibration_timestamp_utc, qubit_id)                        │
│                                                                                                  │
│             └── (1 : M) Coupler Observations                                                     │
│                                                                                                  │
│             ▼                                                                                    │
│   [canonical_coupler_telemetry.csv]                                                              │
│   One record per directed coupling edge per unique calibration state (352 rows / snapshot)       │
│   Primary Key: (backend_name, source_calibration_timestamp_utc, edge_u, edge_v)                  │
│                                                                                                  │
└──────────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Table Specifications and Data Dictionaries

### 2.1 Table 1: `telemetry_poll_manifest.csv`
Stored at `data/prospective_raw/telemetry_poll_manifest.csv`. Records every polling invocation.

| Column Name | SQL Type | Constraints | Units | Description |
| :--- | :--- | :--- | :--- | :--- |
| `poll_id` | `VARCHAR(36)` | PRIMARY KEY, NOT NULL | UUIDv4 | Unique identifier for the polling transaction. |
| `poll_timestamp_utc` | `TIMESTAMP` | NOT NULL | ISO 8601 UTC | Wall-clock time client initiated request. |
| `backend_name` | `VARCHAR(32)` | NOT NULL | String | Target backend (e.g. `'ibm_marrakesh'`). |
| `http_status` | `INTEGER` | NULLABLE | HTTP Code | Status code returned by API (e.g., 200, 429, 503). |
| `latency_seconds` | `FLOAT` | NOT NULL | Seconds ($s$) | Wall-clock roundtrip query latency. |
| `source_calibration_timestamp_utc` | `TIMESTAMP` | NULLABLE | ISO 8601 UTC | `props.last_update_date` from backend properties. |
| `poll_outcome` | `VARCHAR(32)` | NOT NULL | Enum | Ingestion verdict (see allowed enums below). |
| `payload_sha256` | `VARCHAR(64)` | NULLABLE | Hex Digest | SHA-256 hash of the received raw JSON payload. |
| `error_message` | `TEXT` | NULLABLE | String | Error or traceback summary if outcome != SUCCESS. |

**Allowed `poll_outcome` Values:**
`NEW_SNAPSHOT`, `UNCHANGED_CALIBRATION`, `BACKEND_MAINTENANCE`, `API_HTTP_ERROR`, `AUTH_FAILURE`, `SCHEMA_VALIDATION_FAILURE`.

---

### 2.2 Table 2: `canonical_snapshots.csv`
Stored at `data/prospective_canonical/canonical_snapshots.csv`. Represents unique physical calibration epochs.

| Column Name | SQL Type | Constraints | Units | Description |
| :--- | :--- | :--- | :--- | :--- |
| `backend_name` | `VARCHAR(32)` | PK Component, NOT NULL | String | Processor name. |
| `source_calibration_timestamp_utc` | `TIMESTAMP` | PK Component, NOT NULL | ISO 8601 UTC | Exact timestamp published by IBM tune-up system. |
| `first_detected_poll_utc` | `TIMESTAMP` | NOT NULL | ISO 8601 UTC | First poll timestamp that observed this state. |
| `num_qubits` | `INTEGER` | NOT NULL | Count | Number of qubits reported (156 for Heron r2). |
| `num_couplers` | `INTEGER` | NOT NULL | Count | Number of directed edges (352 for Heron r2). |
| `num_operational_qubits` | `INTEGER` | NOT NULL | Count | Operational qubits ($156 - \text{faulty}$). |
| `num_operational_couplers` | `INTEGER` | NOT NULL | Count | Operational couplers ($352 - \text{faulty}$). |
| `backend_version` | `VARCHAR(16)` | NOT NULL | String | Backend firmware/version string. |
| `raw_payload_path` | `VARCHAR(256)` | NOT NULL | Filepath | Relative path to immutable raw compressed JSON. |
| `stale_flag` | `BOOLEAN` | NOT NULL | Boolean | True if calibration was $>48$h old upon ingestion. |

---

### 2.3 Table 3: `canonical_qubit_telemetry.csv`
Stored at `data/prospective_canonical/canonical_qubit_telemetry.csv`. Physical 1-qubit parameters.

| Column Name | SQL Type | Constraints | Physical Units | Physical Meaning / Method |
| :--- | :--- | :--- | :--- | :--- |
| `backend_name` | `VARCHAR(32)` | PK Component, NOT NULL | String | Processor name. |
| `source_calibration_timestamp_utc`| `TIMESTAMP` | PK Component, NOT NULL | ISO 8601 UTC | Calibration state timestamp. |
| `qubit_id` | `INTEGER` | PK Component, NOT NULL | Index $[0, 155]$ | Physical qubit index on QPU chip. |
| `is_operational` | `BOOLEAN` | NOT NULL | Boolean | True if operational; False if deactivated. |
| `t1_seconds` | `FLOAT` | NULLABLE | Seconds ($s$) | Longitudinal relaxation time ($T_1$). |
| `t2_seconds` | `FLOAT` | NULLABLE | Seconds ($s$) | Transverse dephasing time ($T_2$). |
| `frequency_hz` | `FLOAT` | NULLABLE | Hertz (Hz) | Qubit operating transition frequency. |
| `readout_error` | `FLOAT` | NULLABLE | Dimensionless $[0, 1]$ | State assignment error rate. |
| `readout_length_seconds` | `FLOAT` | NULLABLE | Seconds ($s$) | Readout pulse duration. |
| `x_gate_error` | `FLOAT` | NULLABLE | Dimensionless $[0, 1]$ | Native single-qubit $X$ gate infidelity. |
| `x_gate_length_seconds` | `FLOAT` | NULLABLE | Seconds ($s$) | Native single-qubit $X$ gate duration. |
| `sx_gate_error` | `FLOAT` | NULLABLE | Dimensionless $[0, 1]$ | Native single-qubit $SX$ gate infidelity. |
| `sx_gate_length_seconds` | `FLOAT` | NULLABLE | Seconds ($s$) | Native single-qubit $SX$ gate duration. |
| `faulty_reason` | `VARCHAR(64)` | NULLABLE | String | Diagnostic string if parameter is missing/faulty. |

---

### 2.4 Table 4: `canonical_coupler_telemetry.csv`
Stored at `data/prospective_canonical/canonical_coupler_telemetry.csv`. Physical 2-qubit coupler parameters.

| Column Name | SQL Type | Constraints | Physical Units | Physical Meaning / Method |
| :--- | :--- | :--- | :--- | :--- |
| `backend_name` | `VARCHAR(32)` | PK Component, NOT NULL | String | Processor name. |
| `source_calibration_timestamp_utc`| `TIMESTAMP` | PK Component, NOT NULL | ISO 8601 UTC | Calibration state timestamp. |
| `edge_u` | `INTEGER` | PK Component, NOT NULL | Index $[0, 155]$ | Control / source physical qubit index. |
| `edge_v` | `INTEGER` | PK Component, NOT NULL | Index $[0, 155]$ | Target physical qubit index. |
| `is_operational` | `BOOLEAN` | NOT NULL | Boolean | True if directed coupler is operational. |
| `cz_gate_error` | `FLOAT` | NULLABLE | Dimensionless $[0, 1]$ | Coupler-specific native CZ gate infidelity. |
| `cz_gate_length_seconds` | `FLOAT` | NULLABLE | Seconds ($s$) | Coupler-specific native CZ gate duration. |
| `faulty_reason` | `VARCHAR(64)` | NULLABLE | String | Diagnostic string if coupler is missing/faulty. |

---

## 3. Automated Quality Assurance Rules and Gate Tests

Before any ingested payload is accepted into canonical storage, it must pass a battery of automated sanity and invariant checks:

```python
"""
Automated Quality Assurance Rules for Prospective Calibration Telemetry
"""

import numpy as np

def validate_snapshot_integrity(qubit_df, coupler_df, num_qubits=156, num_couplers=352):
    """
    Executes pre-ingestion validation checks. Raises ValueError on invariant breach.
    """
    errors = []

    # 1. Structural Invariance Checks
    if len(qubit_df) != num_qubits:
        errors.append(f"Qubit row count mismatch: expected {num_qubits}, found {len(qubit_df)}")
    
    if len(coupler_df) != num_couplers:
        errors.append(f"Coupler edge count mismatch: expected {num_couplers}, found {len(coupler_df)}")

    # 2. Primary Key Uniqueness
    if qubit_df["qubit_id"].duplicated().any():
        dups = qubit_df[qubit_df["qubit_id"].duplicated()]["qubit_id"].tolist()
        errors.append(f"Duplicate qubit IDs in single snapshot: {dups}")

    coupler_pairs = list(zip(coupler_df["edge_u"], coupler_df["edge_v"]))
    if len(coupler_pairs) != len(set(coupler_pairs)):
        errors.append("Duplicate directed coupler pairs detected in single snapshot")

    # 3. Physical Bound Checks (for operational elements)
    op_qubits = qubit_df[qubit_df["is_operational"] == True]
    
    # T1 bounds: 1.0 us to 2000.0 us
    invalid_t1 = op_qubits[(op_qubits["t1_seconds"] < 1e-6) | (op_qubits["t1_seconds"] > 2e-3)]
    if len(invalid_t1) > 0:
        errors.append(f"T1 out of physical bounds on {len(invalid_t1)} qubits: {invalid_t1['qubit_id'].tolist()}")

    # T2 bounds: 0.5 us to 1500.0 us
    invalid_t2 = op_qubits[(op_qubits["t2_seconds"] < 5e-7) | (op_qubits["t2_seconds"] > 1.5e-3)]
    if len(invalid_t2) > 0:
        errors.append(f"T2 out of physical bounds on {len(invalid_t2)} qubits: {invalid_t2['qubit_id'].tolist()}")

    # Readout Error bounds: [0.0, 0.5]
    invalid_ro = op_qubits[(op_qubits["readout_error"] < 0.0) | (op_qubits["readout_error"] > 0.5)]
    if len(invalid_ro) > 0:
        errors.append(f"Readout error out of bounds on {len(invalid_ro)} qubits")

    # Native gate errors: [0.0, 0.3]
    invalid_1q = op_qubits[(op_qubits["x_gate_error"] < 0.0) | (op_qubits["x_gate_error"] > 0.3)]
    if len(invalid_1q) > 0:
        errors.append(f"X gate error out of bounds on {len(invalid_1q)} qubits")

    op_couplers = coupler_df[coupler_df["is_operational"] == True]
    invalid_2q = op_couplers[(op_couplers["cz_gate_error"] < 0.0) | (op_couplers["cz_gate_error"] > 0.5)]
    if len(invalid_2q) > 0:
        errors.append(f"CZ gate error out of bounds on {len(invalid_2q)} couplers")

    # 4. Quantum Theoretical Limit: T2 <= 2 * T1
    # Note: Minor violations (e.g. T2 > 2*T1 by <5%) occasionally occur due to fit noise;
    # violations > 2.2 * T1 indicate gross fitting failure or uncalibrated Ramsey state.
    extreme_t2_violation = op_qubits[op_qubits["t2_seconds"] > 2.2 * op_qubits["t1_seconds"]]
    if len(extreme_t2_violation) > 0:
        errors.append(f"Severe T2 > 2*T1 violation (>2.2x) on qubits: {extreme_t2_violation['qubit_id'].tolist()}")

    if errors:
        raise ValueError("QA Validation Failed:\n" + "\n".join(errors))
    
    return True
```

---

## 4. Policy on Missing Values and Anomaly Marking

1. **Never Drop Missing Rows:** In legacy `calibData.py`, an uncalibrated qubit row was dropped entirely, causing variable row counts per timestamp. In the prospective schema, every snapshot **must contain exactly 156 qubit rows and 352 coupler rows**.
2. **Explicit Nullability & Diagnostics:** If IBM's fitting routine fails for a qubit's $T_2$, the field `t2_seconds` is recorded as `NULL` / `NaN`, `is_operational` is set to `FALSE`, and `faulty_reason` is set to `"MISSING_T2_FIT"`.
3. **Strict Ban on Imputation at Ingestion:** Under no circumstances shall the ingestion daemon synthesize or interpolate missing values. Imputation of raw data is an audit violation. If downstream models require complete matrices, imputation must occur strictly within the training feature pipeline.
