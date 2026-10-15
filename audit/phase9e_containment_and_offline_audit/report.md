# Phase 9E: Legacy Collection Containment and Replacement Offline Audit

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation  
**Execution Host:** Raspberry Pi (`pi@192.168.1.76`, `Linux pi 6.18.34+rpt-rpi-v8 aarch64`)  
**Host Working Directory:** `/home/pi/SciFair2026-27`  
**Deliverable:** `audit/phase9e_containment_and_offline_audit/report.md`  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Date:** October 12, 2026  
**Final Audit Verdict:** **PASS — CONTAINMENT VERIFIED & REPLACEMENT OFFLINE AUDIT CERTIFIED (ZERO LIVE REQUESTS DISPATCHED)**

---

## 1. Executive Summary

Phase 9E successfully contained the operational and scientific risks posed by the legacy collection infrastructure on the Raspberry Pi host. 

In prior phases, preflight inspection revealed that the legacy script `data/calibData.py` was being executed every 4 hours via cron, submitting live 4,000-shot quantum circuits (`Sampler.run()`), broadcasting an unconstrained `bell_fidelity` scalar across all 156 qubits, omitting coupler CZ error rates, and appending directly to the historical dataset.

Under strict authorization boundaries:
1. The active crontab schedule on the Raspberry Pi was backed up with restrictive `600` permissions and safely disabled.
2. We verified that zero legacy collection processes were running.
3. A clean, standalone prospective metadata collector (`data/collect_prospective_metadata.py`) was implemented and deployed, maintaining total separation from the legacy collector and historical data.
4. Comprehensive offline safety tests (`tests/test_offline_collector_safety.py`) were executed on the Raspberry Pi host, verifying zero circuit execution, atomic writes, secret masking, and data immutability.
5. **Zero live IBM API requests were dispatched.** Zero quantum jobs were submitted.

---

## 2. Task A: Crontab Containment and Process Verification

### 2.1 Host and User Verification
- **Host:** `pi` (Raspberry Pi 5 / CM4, Linux `6.18.34+rpt-rpi-v8 #1 SMP PREEMPT Debian 1:6.18.34-1+rpt1 aarch64`).
- **User:** `pi` (UID 1000).
- **Working Directory:** `/home/pi/SciFair2026-27`.

### 2.2 Crontab Backup and Permission Lockdown
Prior to any modification, the original crontab was backed up:
- **Backup File Path:** `/home/pi/SciFair2026-27/audit/crontab_backups/crontab_backup_20261012T221913Z.txt`
- **File Permissions:** `-rw-------` (`0600`, owned by `pi:pi`).
- **Backup Verification:** Checksum and contents verified against original crontab output.

### 2.3 Process Inspection for Running Jobs
Before disabling the schedule, active processes were checked via `pgrep` and `ps`:
```bash
pgrep -af run_collection.sh
pgrep -af calibData.py
ps aux | grep -E 'calibData|run_collection' | grep -v grep
```
- **Finding:** Exactly **0 legacy collection processes** were active. No active jobs or wrapper scripts required termination.

### 2.4 Targeted Crontab Deactivation
The specific legacy entry invoking `run_collection.sh` was targeted and disabled while preserving all system comments:

**Before Modification:**
```cron
# m h  dom mon dow   command
0 */4 * * * /home/pi/SciFair2026-27/data/run_collection.sh >> /home/pi/SciFair2026-27/data/cron.out.log
```

**After Modification (`crontab -l`):**
```cron
# m h  dom mon dow   command
# [DISABLED Phase 9E 0 */4 * * * /home/pi/SciFair2026-27/data/run_collection.sh >> /home/pi/SciFair2026-27/data/cron.out.log]
```

### 2.5 Audit for Alternative Scheduling Mechanisms
We inspected systemd timers, `/etc/cron.*`, and `at` job queues to ensure no secondary daemon could invoke the legacy path:
- `systemctl list-timers`: 0 timers associated with `scifair`, `calib`, or `quantum`.
- `/etc/cron.*`: Default Debian system maintenance only (`logrotate`, `man-db`, `apt-compat`).
- `atq`: 0 scheduled `at` jobs.
- **Verdict:** Legacy collection cannot trigger automatically.

---

## 3. Task B: Implementation of the Standalone Replacement

The new collector was authored at [`data/collect_prospective_metadata.py`](file:///Users/soumil/Desktop/SciFair2026-27/data/collect_prospective_metadata.py).

### 3.1 Strict Safety and Scope Enforcement:
1. **Metadata Only via REST:** Queries `backend.properties(refresh=True)` strictly. Contains **zero imports** of `Sampler`, `SamplerV2`, `QuantumCircuit`, or `transpile`.
2. **Untouched Legacy Scripts:** [`data/calibData.py`](file:///Users/soumil/Desktop/SciFair2026-27/data/calibData.py) and [`data/run_collection.sh`](file:///Users/soumil/Desktop/SciFair2026-27/data/run_collection.sh) remain completely unmodified.
3. **Historical Data Isolation:** The script never opens, reads, or writes to `data/quantum_research_dataset.csv`.
4. **Dedicated Output Targets:** Output is restricted to:
   - `data/prospective_raw/telemetry_poll_manifest.csv`
   - `data/prospective_raw/raw_{backend}_{source_timestamp}.json.gz`
   - `data/prospective_canonical/canonical_snapshots.csv`
   - `data/prospective_canonical/canonical_qubit_telemetry.csv`
   - `data/prospective_canonical/canonical_coupler_telemetry.csv`
5. **Coupler Physics Resolution:** Directed edges $(u, v)$ from `backend.coupling_map` are parsed into canonical `undirected_coupler_id = f"{min(u,v)}-{max(u,v)}"`, with `is_reverse_direction = (u > v)`. Zero artificial values are invented; missing gate properties are preserved as `NaN` with explicit `faulty_reason = "FAULTY_OR_MISSING_GATE"`.
6. **Non-Fatal Scientific Invariants:** Observations with $T_2 > 2.0 T_1$ set `flag_t2_exceeds_2t1 = True` and are retained without data loss.
7. **Concurrency & Atomicity:** Protected by exclusive file locking (`fcntl.flock`) on `data/prospective_raw/.collector.lock` and atomic staging (`.tmp_<uuid>` renamed via `os.replace`).
8. **Single-Cycle Execution:** Executes exactly one query pass across configured backends with zero internal polling loops or automatic retries.

---

## 4. Task C: Offline Safety and Mock Validation Results

The offline test suite [`tests/test_offline_collector_safety.py`](file:///Users/soumil/Desktop/SciFair2026-27/tests/test_offline_collector_safety.py) was executed on the Raspberry Pi host in `/home/pi/SciFair2026-27/venv`:

```
=== STARTING PHASE 9E OFFLINE SAFETY TEST SUITE ===
Test 1 PASS: Static AST code analysis verified zero Sampler/circuit imports and zero historical CSV access.
Test 2 Cycle 1 Outcomes: [{'backend': 'ibm_marrakesh', 'outcome': 'NEW_SNAPSHOT'}, {'backend': 'ibm_kingston', 'outcome': 'NEW_SNAPSHOT'}, {'backend': 'ibm_fez', 'outcome': 'NEW_SNAPSHOT'}]
Test 2 PASS: Exactly one metadata properties query per backend verified.
Test 3 Cycle 2 (Unchanged TS) Outcomes: [{'backend': 'ibm_marrakesh', 'outcome': 'UNCHANGED_CALIBRATION'}, {'backend': 'ibm_kingston', 'outcome': 'UNCHANGED_CALIBRATION'}, {'backend': 'ibm_fez', 'outcome': 'UNCHANGED_CALIBRATION'}]
Test 3 PASS: Deduplication verified. Canonical table retained exactly 468 rows across 3 backends.
Test 4A PASS: T2 > 2*T1 anomaly on Qubit 0 correctly flagged without data discard (T1=200.0, T2=500.0).
Test 4B PASS: Missing T2 on Qubit 10 recorded as NaN with explicit non-operational status.
Test 4C PASS: Missing CZ error on edge (0, 1) recorded as NaN with explicit non-operational status.
Test 4D PASS: Reverse edge (1, 0) correctly tagged with undirected_coupler_id='0-1'.
Test 5 PASS: Secret sanitization verified: 'API Error: Unauthorized request with token ***REDACTED_SECRET*** on ibm_marrakesh'.
Test 6 PASS: Historical research dataset untouched and invariant (185690 lines).

=== ALL 6 OFFLINE SAFETY TESTS PASSED WITH 100% SUCCESS ===
```

### Detailed Offline Test Assertions:
1. **Static AST Analysis:** Confirmed zero references to `Sampler`, `SamplerV2`, `QuantumCircuit`, `transpile`, or `quantum_research_dataset.csv`.
2. **Query Budget:** Confirmed that `collector.execute_single_cycle()` invokes `backend.properties()` **exactly once per backend**.
3. **Deduplication:** Repeated polling of identical source calibration timestamps logged `UNCHANGED_CALIBRATION` in the manifest and appended 0 duplicate rows to canonical tables.
4. **Physical Sanity & Fault Tracking:**
   - Qubit 0 ($T_2 = 500\,\mu\text{s}, T_1 = 200\,\mu\text{s}$) flagged with `flag_t2_exceeds_2t1 = True`.
   - Qubit 10 (missing $T_2$) recorded as `NaN` with `faulty_reason = "MISSING_T1_OR_T2_FIT"`.
   - Coupler $(0, 1)$ (missing CZ error) recorded as `NaN` with `faulty_reason = "FAULTY_OR_MISSING_GATE"`.
   - Coupler $(1, 0)$ mapped to `undirected_coupler_id = "0-1"` with `is_reverse_direction = True`.
5. **Credential Masking:** Verified that simulated API error messages containing `IBM_TOKEN` are masked to `***REDACTED_SECRET***`.
6. **Historical Data Invariance:** Verified that `data/quantum_research_dataset.csv` remained exactly at 185,690 lines.

---

## 5. Artifacts and File Manifest

| File Path | Host Location | Purpose / Contents | Git Status |
| :--- | :--- | :--- | :---: |
| `audit/crontab_backups/crontab_backup_20261012T221913Z.txt` | Raspberry Pi | Backup of original crontab (mode `0600`) | Untracked |
| `data/collect_prospective_metadata.py` | Mac & Raspberry Pi | Standalone read-only prospective collector | Untracked |
| `tests/test_offline_collector_safety.py` | Mac & Raspberry Pi | Offline safety and mock validation test suite | Untracked |
| `audit/phase9e_containment_and_offline_audit/report.md` | Mac & Raspberry Pi | Comprehensive containment & offline audit report | Untracked |
| `data/calibData.py` | Mac & Raspberry Pi | Legacy collector (retained for audit record) | **UNTOUCHED** |
| `data/quantum_research_dataset.csv` | Mac & Raspberry Pi | Historical research dataset (185,690 lines) | **UNTOUCHED** |

---

## 6. Unresolved API and Schema Questions for Supervised Live Smoke Test

While all offline checks passed with 100% fidelity, the following behavioral aspects can only be confirmed upon executing the authorized live smoke test:
1. **Live Directed Edge Completeness:** Does the live `backend.properties()` query on `ibm_marrakesh`, `ibm_kingston`, and `ibm_fez` populate `gate_error('cz', [u, v])` for all 352 directed edges, or do uncalibrated links raise exceptions requiring the `safe_get` handler?
2. **Live Request Overhead:** Does `backend.properties(refresh=True)` execute as a single HTTP GET request without implicit configuration re-queries?
3. **Live Token Permissions:** Does the configured `.env` token authenticate cleanly against the `/backends/{name}/properties` endpoint without requesting execution scopes?

---

## 7. Auditor Final Verdict

**Final Classification:** **PASS — CONTAINMENT & OFFLINE AUDIT COMPLETE**

### Justification:
- Legacy cron risk is completely neutralized.
- Zero legacy processes are running.
- The replacement collector script is implemented, statically audited, and verified via offline mock tests on the Raspberry Pi.
- Zero live IBM API calls were made.
- Zero quantum circuits or jobs were submitted.
- Historical data remain 100% invariant.

**Execution has halted. Awaiting explicit user approval before conducting a later supervised live smoke test.**
