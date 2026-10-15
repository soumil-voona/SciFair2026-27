# Phase 9: Prospective Telemetry Collection Protocol (30–45 Day Specification)

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Calibration Forecasting and Adaptive Compilation  
**Deliverable:** `audit/phase9_collection_design/prospective_collection_protocol.md`  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Date:** October 12, 2026  
**Status:** **SPECIFICATION COMPLETE — READY FOR REVIEW (PENDING USER APPROVAL)**

---

## 1. Protocol Objective and Scope

This protocol specifies the automated, reproducible, and verifiable collection of quantum processor calibration telemetry over a prospective **30 to 45 calendar day window**.

### Non-Negotiable Operational Constraints
1. **Zero Hardware Jobs:** Under no circumstances shall this protocol submit quantum circuits, jobs, or sampler executions to IBM Quantum. All data collection is strictly passive and metadata-driven via RESTful backend property inspection.
2. **Zero Overwrites:** The historical dataset [`data/quantum_research_dataset.csv`](file:///Users/soumil/Desktop/SciFair2026-27/data/quantum_research_dataset.csv) and prior audit artifacts shall remain untouched.
3. **No Automatic Launch:** This protocol defines the operational architecture. Ingestion scripts shall not be scheduled or launched until explicitly authorized by the user.

---

## 2. Polling Cadence and Rate-Limit Justification

### 2.1 Polling Schedule
- **Frequency:** Every **4 hours** (6 times per day).
- **Scheduled Times (UTC):** `02:00`, `06:00`, `10:00`, `14:00`, `18:00`, `22:00`.
- **Target Processors:** `ibm_marrakesh` (primary), `ibm_kingston`, `ibm_fez` (secondary benchmarks).

### 2.2 Physical and API Justification
1. **IBM Recalibration Cycle Dynamics:** Transmon superconducting processors undergo automated daily tune-up routines (qubit frequency optimization, Ramsey fringes for $T_2^*$, and randomized benchmarking). On IBM Heron r2 systems, full property updates occur approximately once every 8 to 16 hours. Polling on a 4-hour cycle guarantees that any newly published calibration state is captured within at most 4 hours of publication.
2. **API Rate Limits and Resource Footprint:** Each poll requires exactly one lightweight HTTP GET request per backend (`backend.properties(refresh=True)`), consuming negligible bandwidth (~150 KB compressed payload). Across three backends, 6 polls per day generate only **18 API requests daily**, well below IBM Cloud and Quantum Platform rate limits (which allow thousands of requests per hour).
3. **Prevention of Artificial Duplication:** Polling hourly (as attempted in early prototype scripts) generates massive redundancy (over 56,000 duplicate rows), artificially inflating dataset sizes without yielding new physical information.

---

## 3. Dual-Layer Ingestion Architecture

To resolve the historical confusion between poll attempts and genuine physical calibration states, the collection architecture separates operations into two distinct layers:

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                              PROSPECTIVE COLLECTION ARCHITECTURE                       │
├────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                        │
│   [Cron Daemon: Every 4 Hours UTC]                                                     │
│                 │                                                                      │
│                 ▼                                                                      │
│   ┌───────────────────────────┐                                                        │
│   │   Ingestion Runner        │ ──── Reads .env (IBM_TOKEN isolated, never logged)    │
│   └─────────────┬─────────────┘                                                        │
│                 │                                                                      │
│                 ├──► 1. Query IBM REST API: backend.properties(refresh=True)           │
│                 │                                                                      │
│                 ├──► 2. Record Attempt to Poll Manifest (Append-Only)                  │
│                 │       File: data/prospective_raw/telemetry_poll_manifest.csv         │
│                 │       Fields: poll_id, timestamp_utc, backend, http_status,         │
│                 │               latency_ms, source_timestamp_utc, poll_outcome, hash   │
│                 │                                                                      │
│                 └──► 3. Inspect source_timestamp_utc (props.last_update_date)          │
│                             │                                                          │
│              ┌──────────────┴──────────────┐                                           │
│              ▼                             ▼                                           │
│   [Source Timestamp NEW]         [Source Timestamp UNCHANGED]                          │
│              │                             │                                           │
│              ├── Log Immutable Raw JSON    └── Log to Manifest: UNCHANGED_CALIBRATION   │
│              │   data/prospective_raw/         Skip raw JSON rewrite                   │
│              │   raw_{backend}_{ts}.json.gz    Zero redundant rows appended            │
│              │                                                                         │
│              └── Extract Canonical Relational Tables                                   │
│                  data/prospective_canonical/                                           │
│                  - canonical_snapshots.csv                                             │
│                  - canonical_qubit_telemetry.csv                                       │
│                  - canonical_coupler_telemetry.csv                                     │
│                                                                                        │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

### 3.1 Layer 1: Immutable Poll Manifest (`telemetry_poll_manifest.csv`)
Every attempted poll is logged immediately to an append-only manifest, regardless of whether the call succeeded, failed, or retrieved an unchanged calibration.

**Manifest Schema:**
```csv
poll_id,poll_timestamp_utc,backend_name,http_status,latency_seconds,source_calibration_timestamp_utc,poll_outcome,payload_sha256,error_message
```

**Permitted `poll_outcome` Values:**
- `NEW_SNAPSHOT`: Calibration properties changed since last poll; new physical state recorded.
- `UNCHANGED_CALIBRATION`: Properties retrieved successfully, but `source_calibration_timestamp_utc` matches the prior snapshot.
- `BACKEND_MAINTENANCE`: Backend returned offline or maintenance status.
- `API_HTTP_ERROR`: Network timeout, 5xx server error, or rate-limit encountered.
- `AUTH_FAILURE`: Token invalid or expired.
- `SCHEMA_VALIDATION_FAILURE`: Received payload failed data integrity checks.

### 3.2 Layer 2: Canonical Snapshot Deduplication
- If `props.last_update_date` matches the most recent entry in `canonical_snapshots.csv`, the runner records `UNCHANGED_CALIBRATION` in the manifest and **exits cleanly without appending duplicate rows**.
- If `props.last_update_date` is new:
  1. The full, raw API response is serialized to compressed JSON:  
     `data/prospective_raw/raw_{backend}_{source_timestamp_utc}.json.gz`.
  2. SHA-256 checksum is computed and validated.
  3. Relational tables are parsed and atomically appended to canonical CSV files.

---

## 4. Handling Operational Anomalies and Edge Cases

### 4.1 Maintenance Gaps and Processor Outages
- Superconducting dilution refrigerators undergo scheduled maintenance, thermometry recalibration, and software upgrades.
- **Protocol Action:**
  - If `backend.status().operational == False` or `status_msg != 'active'`:
    - Record `BACKEND_MAINTENANCE` in the manifest.
    - Do not attempt property parsing.
    - Backoff for 4 hours until next scheduled poll.
  - Under no circumstances shall missing maintenance intervals be imputed or synthesized in raw data.

### 4.2 Stale Snapshots
- If `props.last_update_date` is more than 48 hours older than `poll_timestamp_utc` on an operational backend:
  - Flag the snapshot with `stale_flag = TRUE`.
  - Alert the operator in runner logs.
  - Retain the record in the manifest as evidence of delayed automated tune-up by the hardware provider.

### 4.3 Missing Qubit or Coupler Properties
- As documented in `cron.out.log`, IBM calibration software occasionally fails to fit Ramsey fringes ($T_2$) or Rabi oscillations on drifting physical qubits.
- **Protocol Action:**
  - **Do NOT drop the qubit or coupler.**
  - Record the missing parameter as `NaN` / empty string.
  - Explicitly set `is_operational = FALSE` and populate `faulty_reason = "MISSING_T2_FIT"`.
  - Qubit row arrays must maintain a constant shape of exactly 156 rows per snapshot on Heron r2 processors.

### 4.4 Network Retries and Exponential Backoff
- On transient HTTP errors (e.g. 502 Bad Gateway, 504 Gateway Timeout):
  - Attempt up to **3 retries** with exponential backoff:
    - Attempt 1: Wait 15 seconds.
    - Attempt 2: Wait 45 seconds.
    - Attempt 3: Wait 120 seconds.
  - If all 3 retries fail, write `API_HTTP_ERROR` to the manifest and terminate until the next 4-hour cycle.

---

## 5. Security and Credential Management Policy

### 5.1 Token Isolation
- IBM API credentials (`IBM_TOKEN`, `IBM_INSTANCE`) shall be stored strictly in a root-level `.env` file or injected via environment variables.
- `.env` is explicitly verified in `.gitignore` and must never be committed to git.
- The collection runner shall **never** print, log, or echo tokens to standard output, standard error, git commit messages, or log files.

### 5.2 Permission Verification
- The ingestion script requires only read-only access to backend properties.
- During initialization, the runner calls `service.backend(name).properties()` without invoking `service.save_account(overwrite=True)` or altering local credential stores.

---

## 6. Process Recovery and Concurrency Control

### 6.1 File Locking (`fcntl.flock`)
To prevent concurrent execution when network latency delays a cron job:
- The runner creates an exclusive file lock at `data/prospective_raw/.ingestion.lock`.
- If an existing instance is active, subsequent invocations terminate immediately with code 0 and log a warning.

### 6.2 Atomic File Operations
- All file writes to canonical tables and raw gzip archives write first to a temporary file (`.tmp`) within the target directory.
- Upon successful schema validation and flush, the temporary file is renamed atomically (`os.replace`) to the final target path, preventing partial or corrupted records during system restarts.

---

## 7. Sample Size Expectations and Statistical Limitations

For a prospective campaign spanning **45 calendar days**:
- **Total Poll Attempts:** 45 days $\times$ 6 polls/day = **270 poll attempts per backend** (810 total attempts across 3 backends).
- **Expected Unique Calibration Snapshots:** Because IBM recalibrates approximately 1.5 to 2.0 times per day, the expected yield is **65 to 90 unique snapshots per backend** (195 to 270 unique snapshots total).
- **Physical Representation:**
  - Captures 3 to 4 complete bi-weekly cryostat thermal drift cycles.
  - Captures typical seasonal fluctuation in ambient laboratory temperatures.
  - Captures high-frequency TLS defect spectral hopping events.
- **Defensibility Bound:** While 45 days is vastly superior to the 18-day test period evaluated in Phase 8, it remains insufficient to characterize multi-year Josephson junction aging. Claims must be strictly bounded to operational seasonal forecasting.
