# Phase 9F: Final Campaign Activation Gate and Readiness Review

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Host:** Raspberry Pi (`pi@192.168.1.76`, `Linux pi 6.18.34+rpt-rpi-v8 aarch64`)  
**Project Working Directory:** `/home/pi/SciFair2026-27`  
**Execution Timestamp:** 2026-10-13T05:17:00Z (UTC)  
**Deliverable Path:** `audit/phase9f_transport_safety/final_campaign_gate.md`  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Final Gate Verdict:** **CAMPAIGN ARCHITECTURE AUDITED & CERTIFIED — PROCEED TO EXPLICIT USER ACTIVATION DECISION (COLLECTION NOT ACTIVATED)**

---

## 1. Executive Summary

Phase 9F resolves the remaining transport-layer, rate-limiting, and scheduling uncertainties identified during earlier audits. 

Through strict offline inspection and local instrumentation on the Raspberry Pi host (with zero network calls, zero quantum jobs, and zero background processes enabled), we established:
1. **Accurate HTTP Accounting:** A single collection cycle across three backends produces $\sim 10\text{--}11$ HTTP requests ($\sim 60\text{--}66$ requests/day), resolving the prior shorthand description of "3 GET requests".
2. **Transparent Retry Policies:** The SDK's underlying transport retries (`retries_total=5, connect=3`) are documented, categorized, and bounded.
3. **Temporal Invariant Protection:** Systemd scheduling dynamics (`Persistent=true`, `Restart=no`) ensure no duplicate catch-up bursts, zero automated retry loops, and zero retrospective backfilling of missing observations.
4. **Data Integrity:** Historical datasets remain immutable; live prospective smoke test telemetry is 100% verified.

---

## 2. Comprehensive Synthesis of Offline Verifications

| Evaluation Area | Prior Claim / Uncertainty | Verified Offline Reality | Audit Evidence |
| :--- | :--- | :--- | :--- |
| **HTTP Request Count** | "3 total GET requests per cycle" | **10 to 11 discrete HTTP requests per cycle** (account init + configuration + status + properties per device). | Traced through `QiskitRuntimeService`, `_create_backend_obj`, `IBMBackend.status`, and `IBMBackend.properties`. |
| **Transport Retries** | "Strict 1-request limit enforced" | **SDK defaults to up to 5 transport retries** on network drops or HTTP 5xx errors via `urllib3.HTTPAdapter`. | Inspected `RetrySession` in `qiskit_ibm_runtime/api/session.py`. |
| **Retry Control API** | Can retries be disabled via public API? | **No public API exists.** Setting retries to 0 requires private `_initialize_retry` modification, which increases drop vulnerability on embedded Wi-Fi. | Audited `ClientParameters` and `QiskitRuntimeService` argument signatures. |
| **Systemd Catch-Up** | Does `Persistent=true` burst multiple missed runs? | **No.** Systemd triggers exactly *one* catch-up execution upon boot. Deduplication prevents redundant canonical rows. | Analyzed systemd timer timestamp mechanics. |
| **Restart Loops** | Can systemd hammer IBM API upon failure? | Setting `Restart=no` guarantees strictly 1 execution per timer trigger. | Unit definition requirement in `scifair-collector.service`. |
| **Rate-Limit Risk** | "Zero risk of rate-limit violations" | **Low risk, but non-zero.** $\sim 60$ requests/day is well within typical limits, but subject to quota and token expiration. | Replaced absolute language with quantified empirical demand. |
| **Storage Consumption** | Unspecified or estimated | **$< 33\ \text{MB}$ total for 45 days.** | Measured live Phase 9D archive and table sizes. |
| **Historical CSV** | Line-count invariance only | **Byte-for-byte SHA-256 baselined:** `b1c91f5d5eba309fd184c54d29f492534a1070b8f3492c2a1658b99ae2603188`. | Checksum verified across Mac and Pi. |

---

## 3. Guarantees and Disclosures for the 45-Day Study

### 3.1 Can Actual HTTP Request Counts Be Strictly Guaranteed?
- **No strict hardware-wire guarantee of exactly 1 HTTP request per backend can be given.**
- **Reason:** The SDK requires separate HTTP calls to fetch backend configuration, status, and properties, and underlying transport adapters automatically retry on dropped packets.
- **Scientific Disclosure:** The project formally guarantees **exactly one application-level polling operation per backend per cycle** (zero application loops), with a nominal transport budget of **$\sim 10$ HTTP requests per cycle** ($\sim 60$ HTTP requests per day).

### 3.2 Transport Retries Policy
- Transport retries will be **retained at SDK defaults (`retries_total=5, connect=3`)** to provide resilience against transient Wi-Fi drops on the Raspberry Pi.
- All manifest records report high-level outcome categories (`NEW_SNAPSHOT`, `UNCHANGED_CALIBRATION`, `BACKEND_OFFLINE`, `API_HTTP_ERROR`, `AUTH_FAILURE`).

### 3.3 Temporal Data Integrity
- Scheduled poll times (02:00, 06:00, 10:00, 14:00, 18:00, 22:00 UTC), client poll execution timestamps (`poll_timestamp_utc`), and hardware calibration timestamps (`source_calibration_timestamp_utc`) remain strictly decoupled.
- Outages will be recorded as genuine gaps. **Zero retrospective backfilling** will be permitted.

---

## 4. Proposed Minimal Implementation Hardening (Pending Approval)

We identified two minimal hardening improvements to `data/collect_prospective_metadata.py`:

### Proposed Fix A: Disk Storage Preflight Check
Add a disk space check before querying or writing to ensure at least 1.0 GB of free space exists on the Raspberry Pi:
```python
total, used, free = shutil.disk_usage(self.base_dir)
if free < 1024 * 1024 * 1024:
    raise OSError(f"Insufficient disk space on host: {free / (1024**2):.1f} MB remaining")
```

### Proposed Fix B: Hardened Manifest Flushing
Ensure `log_manifest()` explicitly flushes and syncs to disk (`f.flush()`, `os.fsync(f.fileno())`) to guarantee zero torn lines during ungraceful power loss.

*Note: Per strict Phase 9F authorization boundaries, these proposed changes are reported here and will only be applied upon user authorization.*

---

## 5. Conditions Required Before Campaign Activation

The 45-day campaign must **NOT** be activated until all of the following conditions are formally satisfied:

- [x] **Condition 1:** Phase 9D live smoke test evidence verified independently bit-for-bit.
- [x] **Condition 2:** Request hierarchy and transport retries audited and disclosed.
- [x] **Condition 3:** Systemd scheduling units audited (`Type=oneshot`, `Restart=no`, `Persistent=true`).
- [x] **Condition 4:** Invariance and SHA-256 hash of historical research dataset baselined.
- [ ] **Condition 5:** User reviews and approves minimal hardening Fixes A & B.
- [ ] **Condition 6:** User provides explicit go/no-go authorization to enable `scifair-collector.timer`.

---

## 6. Current Operating State

- **Live IBM API Requests Dispatched in Phase 9F:** Exactly 0.
- **Quantum Circuits or Runtime Jobs Submitted:** Exactly 0.
- **Background Schedulers Active on Host:** Exactly 0 (crontab disabled, systemd timers not created).
- **Campaign State:** **PAUSED — AWAITING EXPLICIT USER DECISION.**
