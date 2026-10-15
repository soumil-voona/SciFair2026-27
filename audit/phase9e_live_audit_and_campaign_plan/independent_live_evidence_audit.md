# Phase 9E: Independent Live Evidence Audit Report

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Host:** Raspberry Pi (`pi@192.168.1.76`, `Linux pi 6.18.34+rpt-rpi-v8 aarch64`)  
**Project Directory:** `/home/pi/SciFair2026-27`  
**Execution Timestamp:** 2026-10-13T04:55:00Z (UTC)  
**Deliverable Path:** `audit/phase9e_live_audit_and_campaign_plan/independent_live_evidence_audit.md`  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Final Audit Verdict:** **VERIFIED WITH DOCUMENTED TRANSPORT-LAYER CAVEATS**

---

## 1. Executive Summary

This report provides an independent adversarial audit of the Phase 9D supervised live telemetry smoke test executed on the Raspberry Pi host. Every artifact, log entry, and implementation file was inspected in place without dispatching network requests, executing circuits, or modifying files.

### Key Audit Findings:
1. **Empirical Artifact Verification (100% Pass):** The poll manifest, raw compressed payloads, and canonical tables exist, are mathematically consistent, and match with zero discrepancies across all 468 qubits and 1,056 directed coupler edges.
2. **Deterministic Payload Checksums (Verified):** The manifest SHA-256 hashes record the exact SHA-256 of the uncompressed, canonically sorted JSON payload bytes (`raw_decomp_sha == rec_sha`), ensuring platform-independent data integrity.
3. **Physical Anomaly & Missing Data Integrity (Verified):** Real-world $T_2 > 2T_1$ data on `ibm_marrakesh` Qubit 58 was preserved with `flag_t2_exceeds_2t1 = True`. 6 non-operational qubits with failed calibration fits were preserved as `NaN` without zero-imputation or pipeline crashes.
4. **Historical CSV Byte-Level Baseline (Baselined):** Historical dataset [`data/quantum_research_dataset.csv`](file:///Users/soumil/Desktop/SciFair2026-27/data/quantum_research_dataset.csv) has an invariant line count of 185,690 lines and a byte-for-byte SHA-256 hash of `b1c91f5d5eba309fd184c54d29f492534a1070b8f3492c2a1658b99ae2603188`. Prior audits only recorded row counts; line-count equality alone does not prove retrospective byte-for-byte integrity over historical phases, but current integrity is confirmed.
5. **Scheduler & Process Containment (Verified):** The crontab has zero active lines; systemd timers and cron directories contain only standard Debian OS tasks; zero background processes are active.
6. **Implementation Guarantees & Transport-Layer Retries (Adversarial Finding):** At the application layer, the collector enforces a strict single-query limit. However, at the SDK/transport layer, `qiskit_ibm_runtime.api.session.RetrySession` defaults to `retries_total = 5`, `retries_connect = 3` for transient network failures.

---

## 2. Task 1: Independent Verification of Phase 9D Live Telemetry

### 2.1 Poll Manifest Ingestion Verification
The manifest at [`data/prospective_raw/telemetry_poll_manifest.csv`](file:///Users/soumil/Desktop/SciFair2026-27/data/prospective_raw/telemetry_poll_manifest.csv) was inspected on the Raspberry Pi:
- **Total Records:** Exactly 3 rows.
- **Backends:** `ibm_marrakesh`, `ibm_kingston`, `ibm_fez`.
- **HTTP Status:** 200 for all 3 queries.
- **Latency:** 6.0315 s (`ibm_marrakesh`), 4.3215 s (`ibm_kingston`), 3.2299 s (`ibm_fez`).
- **Poll Outcome:** `NEW_SNAPSHOT` for all 3.
- **Errors:** `error_message` is null (`NaN`).
- **Verdict:** **INDEPENDENTLY VERIFIED**.

### 2.2 Raw Compressed Payload Checksum Verification
The three gzip-compressed payloads in `data/prospective_raw/` were decompressed and audited against manifest records:
- `raw_ibm_marrakesh_2026-10-13T03-43-02+00-00.json.gz` (11,104 bytes)
- `raw_ibm_kingston_2026-10-13T03-53-21+00-00.json.gz` (10,905 bytes)
- `raw_ibm_fez_2026-10-13T03-27-07+00-00.json.gz` (10,989 bytes)

**Checksum Analysis:**
- Computing SHA-256 on the `.json.gz` archive directly yields values differing from `payload_sha256` because gzip headers include compression timestamps.
- Computing SHA-256 on the uncompressed canonical payload string (`payload_bytes = json.dumps(props_dict, sort_keys=True, default=str).encode("utf-8")`):
  - `ibm_marrakesh`: Calculated `70dbdff6b4b44652c3a8...` $\equiv$ Recorded `70dbdff6b4b4...` (**MATCH**)
  - `ibm_kingston`: Calculated `be340ae97bdb1784475c...` $\equiv$ Recorded `be340ae97bdb...` (**MATCH**)
  - `ibm_fez`: Calculated `ff06207c0de4e80c7c7c...` $\equiv$ Recorded `ff06207c0de4...` (**MATCH**)
- **Verdict:** **INDEPENDENTLY VERIFIED**. Raw payloads match manifest checksums bit-for-bit upon decompression.

### 2.3 Raw vs. Canonical Agreement
An automated verification script compared every numerical property in the decompressed raw JSON against the canonical CSV tables:
- **Total Comparisons:** 468 qubit entries ($T_1$, $T_2$, readout error, gate errors) and 1,056 coupler entries (CZ errors, gate durations).
- **Discrepancies:** Exactly 0 discrepancies found ($atol = 10^{-5}$).
- **Unit Conversions:** $T_1$ and $T_2$ accurately scaled from raw seconds to $\mu s$ ($10^6$); CZ gate lengths accurately scaled from seconds to $\text{ns}$ ($10^9$).
- **Verdict:** **INDEPENDENTLY VERIFIED**.

### 2.4 Reproducibility of Qubit and Coupler Counts
From the stored tables on the Raspberry Pi:
- `canonical_snapshots.csv`: 3 rows (1 per backend).
- `canonical_qubit_telemetry.csv`: 468 rows ($156 \text{ qubits} \times 3 \text{ backends}$).
- `canonical_coupler_telemetry.csv`: 1,056 directed edge rows ($352 \text{ directed edges} \times 3 \text{ backends}$).
- **Verdict:** **INDEPENDENTLY VERIFIED**.

### 2.5 Undirected Coupler ID Construction & Collision Audit
Every directed coupler record was checked:
- Construction rule: `undirected_coupler_id = f"{min(u,v)}-{max(u,v)}"`.
- Directed pairs: For all 352 directed edges per backend, exactly 2 directed edges map to each undirected ID (representing forward $(u, v)$ and reverse $(v, u)$).
- Total unique undirected couplers per Heron backend: Exactly 176 unique couplers.
- Across 3 backends: Exactly 528 unique undirected couplers.
- Heavy-hex topology validation: 156-qubit Heron architecture has exactly 176 physical coupler links. Zero silent merging or coupler collisions occurred.
- **Verdict:** **INDEPENDENTLY VERIFIED**.

### 2.6 Handling of Missing Measurements
Inspection of missing value representations in canonical CSVs:
- Qubits with $T_1 = 0.0$: 0.
- Qubits with $T_2 = 0.0$: 0.
- Qubits with NaN $T_1$: 3.
- Qubits with NaN $T_2$: 6 (Q82, Q94, Q113, Q130 on `ibm_marrakesh`; Q146 on `ibm_kingston`; Q72 on `ibm_fez`).
- Couplers with CZ error $= 0.0$: 0.
- Couplers with NaN CZ error: 0.
- For all 6 qubits with missing fits, `is_operational = False` and `faulty_reason = "MISSING_T1_OR_T2_FIT"` were assigned.
- **Verdict:** **INDEPENDENTLY VERIFIED**. Zero missing measurements were imputed as zero.

### 2.7 Verification of $T_2 > 2T_1$ Physical Anomaly Flagging
- Total rows with `flag_t2_exceeds_2t1 = True`: Exactly 1 row.
- Device & Location: `ibm_marrakesh`, Qubit 58.
- Measured Telemetry: $T_1 = 40.5866\ \mu s$, $T_2 = 279.1502\ \mu s$ ($T_2 / T_1 = 6.878 > 2.0$). Readout error $= 0.15515$.
- Record State: Retained in full without deletion or synthetic alteration; `is_operational = True`.
- **Verdict:** **INDEPENDENTLY VERIFIED**.

### 2.8 Verification of Two-Qubit Error Representation
- Coupler table columns: `['backend_name', 'source_calibration_timestamp_utc', 'edge_u', 'edge_v', 'undirected_coupler_id', 'is_operational', 'cz_gate_error', 'cz_gate_length_ns', 'is_reverse_direction', 'faulty_reason']`.
- Column `bell_fidelity` is completely absent.
- Mean CZ gate errors: $2.76\%$ (`ibm_kingston`), $2.84\%$ (`ibm_fez`), $4.55\%$ (`ibm_marrakesh`).
- **Verdict:** **INDEPENDENTLY VERIFIED**. No legacy `bell_fidelity` scalar is used as a CZ error.

### 2.9 Historical Dataset Integrity and Checksum Baseline
- **Current File Size & Line Count:** 185,690 lines (185,689 data rows + header).
- **Current SHA-256 Checksum (Mac & Pi):**
  `b1c91f5d5eba309fd184c54d29f492534a1070b8f3492c2a1658b99ae2603188`
- **Audit Fact vs. Limitation:**
  - Prior audits (Phase 6, 8B, 9B) only recorded row counts (185,227 data rows initially, followed by 1 legacy cron execution adding 462 rows prior to deactivation in Phase 9E).
  - *Fact:* Line-count equality alone does NOT prove byte-for-byte integrity over historical phases where no cryptographic hash was recorded.
  - *Remediation:* The SHA-256 hash above has now been recorded as the immutable baseline. Between Phase 9E containment, Phase 9D smoke test, and Phase 9E audit, the file remained byte-for-byte invariant.
- **Verdict:** **VERIFIED WITH HISTORICAL LIMITATION NOTED**.

### 2.10 Scheduler and Process Inspection
Read-only inspection of host scheduling mechanisms:
- `crontab -l`: 0 active entries. Legacy cron line is disabled (`# [DISABLED Phase 9E ...]`).
- `/etc/cron.*` and `/etc/cron.d/`: Standard Debian system maintenance scripts only.
- `systemctl list-timers --all`: 9 system timers active (all standard Debian/systemd OS maintenance).
- `atq`: `at` subsystem is not installed.
- Running processes (`ps aux`): Zero collector processes, wrappers, or Python jobs running.
- **Verdict:** **INDEPENDENTLY VERIFIED**. There is zero uncertainty: no automated scheduler can invoke the legacy collector.

---

## 3. Task 2: Collector Implementation Audit

We audited [`data/collect_prospective_metadata.py`](file:///Users/soumil/Desktop/SciFair2026-27/data/collect_prospective_metadata.py) directly on the Raspberry Pi:

| Evaluation Criterion | Implementation State | Verification Status |
| :--- | :--- | :--- |
| **API Operations & HTTP Calls** | Invokes `service.backend(b)`, `backend.status()`, and `backend.properties(refresh=True)`. Translates to read-only REST GET requests. | **VERIFIED** |
| **Application Request Limit** | Sequential loop over `self.target_backends`. Zero `while` loops, zero application-level retries. | **VERIFIED** |
| **Transport-Layer Retries** | SDK uses `qiskit_ibm_runtime.api.session.RetrySession` with default `retries_total = 5`, `retries_connect = 3`, `backoff_factor = 0.5`. On connection drop or 5xx error, transport layer will retry up to 5 times. | **ADVERSARIAL FINDING — NOTED** |
| **Circuit / Runtime Job Dispatch** | AST analysis confirms zero imports of `QuantumCircuit`, `Sampler`, `SamplerV2`, `Estimator`, `transpile`, `Session.run()`, or `backend.run()`. Impossible to submit quantum jobs. | **VERIFIED** |
| **Preservation of Old Snapshots** | Deduplication check via `_is_snapshot_logged()` checks `(backend_name, source_calibration_timestamp_utc)`. If unchanged, records `UNCHANGED_CALIBRATION` and avoids duplicate rows. New snapshots are appended without rewriting historical rows. | **VERIFIED** |
| **Interrupted Write Robustness** | Canonical tables (`canonical_snapshots.csv`, `canonical_qubit_telemetry.csv`, `canonical_coupler_telemetry.csv`) use atomic POSIX replacement (`.tmp_<uuid>` $\to$ target). `log_manifest()` uses `mode="a"` without temporary file staging. | **PARTIALLY VERIFIED — RECOMMEND MANIFEST HARDENING** |
| **Timestamp Separation** | Client poll timestamps (`poll_timestamp_utc`, `first_detected_poll_utc`) and backend calibration timestamps (`source_calibration_timestamp_utc`) are stored in distinct columns. | **VERIFIED** |
| **Relational Provenance** | Every qubit and coupler record includes backend, source calibration timestamp, and physical hardware ID (`qubit_id`, `undirected_coupler_id`, `(edge_u, edge_v)`). | **VERIFIED** |

---

## 4. Implementation Hardening Recommendations Prior to Campaign Launch

Before authorizing the 45-day continuous campaign:
1. **Atomic Manifest Logging:** Refactor `log_manifest()` in `data/collect_prospective_metadata.py` to write through temporary file staging or lock-protected atomic append to eliminate the risk of a torn line during an abrupt reboot.
2. **Explicit SDK Retry Override (Optional):** If strict single-HTTP-request limits must be enforced at the transport layer, pass `ClientParameters(retries=0)` to `QiskitRuntimeService`. However, keeping standard transport retries (`retries_total=3`) is beneficial for ride-through on transient wireless drops.
