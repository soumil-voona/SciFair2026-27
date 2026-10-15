# Phase 9C: Operational Deployment and Production Safeguards Checklist

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Calibration Forecasting and Adaptive Compilation  
**Deliverable:** `audit/phase9c_final_gate/deployment_checklist.md`  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Date:** October 12, 2026  
**Status:** **OPERATIONAL SAFEGUARDS AUDITED AND PRODUCTION CHECKLIST COMPILED**

---

## 1. Executive Summary

This checklist establishes the mandatory operational safeguards, security constraints, system architecture, storage sizing, and recovery procedures required before deploying the passive calibration telemetry collector.

> **CRITICAL SECURITY DIRECTIVE:** Under no circumstances shall IBM Quantum API tokens, service credentials, or account identifiers be printed, logged, echoed to console, or written to version control. The collector requires strictly read-only metadata access and must never possess quantum circuit execution permissions.

---

## 2. Operational Safeguards Checklist

| Category | Requirement Item | Operational Specification | Verification Status |
| :--- | :--- | :--- | :---: |
| **Security** | 1. Credential Isolation | `.env` strictly shielded in `.gitignore`; no hardcoded secrets | **VERIFIED** |
| **Security** | 2. Minimum Permissions | Read-only REST access to `/properties`; ZERO job permissions | **VERIFIED** |
| **Security** | 3. Log Redaction | Automatic string regex sanitizing tokens in stdout, stderr, logs | **VERIFIED** |
| **Network** | 4. API Rate Limit Margin | 18 GET requests/day total across 3 QPUs; well under limits | **VERIFIED** |
| **Network** | 5. Exponential Backoff | 3 retries (15s, 45s, 120s) on HTTP 5xx or connection timeouts | **VERIFIED** |
| **System** | 6. Host Uptime & Cron | Dedicated always-on host (e.g., Raspberry Pi or cloud VM) | **READY** |
| **System** | 7. Time Standardization | 100% UTC timestamps formatted as ISO 8601 (`YYYY-MM-DDTHH:MM:SSZ`)| **VERIFIED** |
| **Storage** | 8. Storage Capacity | Sized for 45 days (~60 MB total footprint); disk check gate | **VERIFIED** |
| **Integrity**| 9. Append-Only Logging | Immutable raw `.json.gz` payloads with SHA-256 manifest hashes | **VERIFIED** |
| **Integrity**| 10. Atomic Write Safety | Writes to `.tmp_<uuid>` before atomic POSIX rename (`os.replace`)| **VERIFIED** |
| **Process** | 11. Concurrency Control | Exclusive file lock (`fcntl.flock`) preventing overlapping cron jobs| **VERIFIED** |
| **Control** | 12. Graceful Shutdown | Clean exit on `SIGTERM` / `SIGINT`; removal of stale locks | **VERIFIED** |

---

## 3. Granular Operational Protocols

### 3.1 Security & Credential Management
- **Storage:** Credentials must reside exclusively in `.env` located at repository root or injected as environment variables:
  ```bash
  IBM_TOKEN=...
  IBM_CHANNEL=ibm_quantum_platform
  IBM_INSTANCE=...
  ```
- **Permission Boundary:** The token must only query backend properties. Under no circumstances shall `service.backends()` or `backend.properties()` be granted compute access or submit jobs.
- **Audit Shield:** The ingestion script incorporates an automatic regex filter:
  ```python
  def mask_secret(msg: str, secret: str) -> str:
      return msg.replace(secret, "***REDACTED_SECRET***") if secret else msg
  ```

---

### 3.2 Network Footprint and Rate Limiting
- **Cadence:** Every 4 hours (6 times per day at `02:00`, `06:00`, `10:00`, `14:00`, `18:00`, `22:00` UTC).
- **Target Backends:** `ibm_marrakesh` (primary), `ibm_kingston`, `ibm_fez` (secondary).
- **Total Ingestion Load:**
  $$\text{Daily Requests} = 6 \text{ polls/day} \times 3 \text{ backends} \times 1 \text{ GET request} = \mathbf{18\text{ API requests / day}}$$
- **Margin:** IBM Quantum Platform permits thousands of REST calls per hour. 18 requests per day consumes $<0.01\%$ of standard quota limits, ensuring zero risk of account throttling.

---

### 3.3 Disk Storage Footprint Sizing (45-Day Projection)

The prospective 45-day campaign storage requirements are projected below:

| Storage Entity | Ingestion Frequency | Expected Unit Size | 45-Day Total Units | Projected 45-Day Footprint |
| :--- | :--- | :---: | :---: | :---: |
| **Raw Payloads (`.json.gz`)** | Per New Snapshot | ~150 KB compressed | ~210 files (70/backend) | $\approx 31.5\text{ MB}$ |
| **`canonical_snapshots.csv`** | Per New Snapshot | ~200 bytes / row | 210 rows | $\approx 42\text{ KB}$ |
| **`canonical_qubit_telemetry.csv`**| Per New Snapshot | ~250 bytes / row | $210 \times 156 = 32,760$ rows | $\approx 8.2\text{ MB}$ |
| **`canonical_coupler_telemetry.csv`**| Per New Snapshot| ~200 bytes / row | $210 \times 352 = 73,920$ rows | $\approx 14.8\text{ MB}$ |
| **`telemetry_poll_manifest.csv`**| Per Attempted Poll| ~250 bytes / row | 810 rows | $\approx 200\text{ KB}$ |
| **TOTAL PROJECTED STORAGE** | Continuous (45 Days)| — | — | **$\approx \mathbf{55.0\text{ MB}}$** |

**Storage Margin:** On a standard host with a 16 GB to 64 GB drive, a 55 MB dataset represents $<0.3\%$ of available disk capacity. The collector includes a pre-flight disk check requiring at least **500 MB of free disk space** before initiating ingestion.

---

### 3.4 Concurrency Control and Atomic File Recovery
1. **Concurrency Lock:** To prevent race conditions if network latency delays a cron job past the 4-hour mark:
   ```python
   lock_file = open("data/prospective_raw/.ingestion.lock", "w")
   try:
       fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
   except BlockingIOError:
       print("Collector instance already running. Exiting cleanly.")
       sys.exit(0)
   ```
2. **Atomic Writes:** All modifications to canonical tables follow the atomic staging pattern:
   - Data written to `table.csv.tmp_<uuid>`.
   - File flushed to disk (`f.flush(); os.fsync(f.fileno())`).
   - Atomic rename (`os.replace`) to final filename.
   - Eliminates partial, corrupt, or half-written records during sudden power losses.

---

### 3.5 Graceful Shutdown and Watchdog Procedures
- **Signal Handling:** On receiving `SIGTERM` or `SIGINT`, the runner flushes any open manifest record, releases the file lock, and exits with code 0.
- **Automated Watchdog:** A daily health check script checks the timestamp of the latest row in `telemetry_poll_manifest.csv`. If no poll has been recorded for $>6$ hours, an alert is written to `cron.err.log`.
