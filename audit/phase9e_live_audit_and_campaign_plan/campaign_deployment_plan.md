# 45-Day Prospective Telemetry Campaign Deployment Plan

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Calibration Forecasting and Adaptive Compilation  
**Target Host:** Raspberry Pi (`pi@192.168.1.76`)  
**Directory:** `/home/pi/SciFair2026-27`  
**Status:** **PROPOSED — PENDING FORMAL REVIEW & USER AUTHORIZATION (NOT ACTIVATED)**  
**Deliverable Path:** `audit/phase9e_live_audit_and_campaign_plan/campaign_deployment_plan.md`  

---

## 1. Campaign Scope and Objectives

The objective of the 45-day prospective telemetry campaign is to gather an unbiased, prospective time series of quantum calibration metadata across three IBM Heron QPUs (`ibm_marrakesh`, `ibm_kingston`, `ibm_fez`) to rigorously evaluate calibration forecasting skill against LOCF baselines.

### Mandatory Operational Bounds:
- **Zero Quantum Jobs:** Pure metadata ingestion; zero circuits or runtime jobs will be submitted.
- **Strict Read-Only Access:** Ingests only public calibration properties via REST.
- **Dataset Isolation:** Output written exclusively to `data/prospective_raw/` and `data/prospective_canonical/`. Historical dataset `data/quantum_research_dataset.csv` remains strictly untouched.
- **Deactivation Gate:** The plan detailed below is **not active**. It will only be scheduled upon explicit user confirmation.

---

## 2. Schedule and Polling Cadence

### 2.1 Prescribed Polling Times
The campaign will poll telemetry 6 times daily at 4-hour intervals aligned with IBM Quantum's typical calibration cycles:
- **02:00 UTC**
- **06:00 UTC**
- **10:00 UTC**
- **14:00 UTC**
- **18:00 UTC**
- **22:00 UTC**

### 2.2 Systemd Timer vs. Cron Architecture
To provide robust fault tolerance against host power loss, reboots, and network jitter, the campaign will utilize a pair of user-level or system-level systemd units rather than standard cron:
1. `scifair-collector.service`: Executes `collect_prospective_metadata.py` inside `/home/pi/SciFair2026-27/venv`.
2. `scifair-collector.timer`: Triggers at the 6 specified UTC times.
   - **`Persistent=true`**: Ensures that if the Raspberry Pi is powered off during a scheduled poll window, systemd immediately executes one catch-up poll upon boot, avoiding gaps in time series monitoring.
   - **`RandomizedDelaySec=60`**: Introduces up to 60 seconds of jitter to prevent burst requests against the IBM REST API.

---

## 3. Request Budget and Rate-Limit Analysis

### 3.1 Quantitative Request Budget
- **Polls per Day:** 6 cycles/day.
- **Target Backends:** 3 devices (`ibm_marrakesh`, `ibm_kingston`, `ibm_fez`).
- **Application Calls per Cycle:** 3 backend property queries.
- **Daily Request Budget:** $6 \times 3 = 18\ \text{requests/day}$.
- **45-Day Total Budget:** $45 \times 18 = 810\ \text{total high-level API requests}$.

### 3.2 Rate-Limit Headroom
- IBM Quantum Open / Standard plans allocate monthly quotas in the range of thousands to tens of thousands of API operations.
- An average query rate of 18 requests per 24 hours corresponds to **$0.00021\ \text{Hz}$** ($1\ \text{request every } 80\ \text{minutes}$).
- Rate limit exhaustion risk is virtually zero. Even under transient SDK transport retries (up to 5 retries on connection error), daily volume will not exceed 90 requests.

---

## 4. Failure Modes and Fault-Tolerant Recovery

| Failure Scenario | Root Cause | Built-in Mitigation Strategy | Data Integrity Impact |
| :--- | :--- | :--- | :--- |
| **Abrupt Power Loss / Reboot** | Power supply drop or reboot | POSIX file locking (`.collector.lock`) prevents multiple instances. Systemd `Persistent=true` fires upon restart. Atomic `.tmp_<uuid>` replacement guarantees zero file corruption. | Zero data loss or corruption. |
| **Transient Network Drop** | Wi-Fi / WAN failure | `RetrySession` in Qiskit SDK retries 3–5 times. If connection remains down, exception is caught, logged to manifest as `API_HTTP_ERROR`, and process exits cleanly with code 0. | Failed poll logged in manifest; resumes at next poll. |
| **Backend Maintenance** | IBM takes backend offline | `backend.status().operational` returns False. Logged to manifest as `BACKEND_OFFLINE` without querying properties. | Accurately tracks downtime. |
| **Unchanged Calibration** | QPU has not re-calibrated | `_is_snapshot_logged()` checks `source_calibration_timestamp_utc`. Logs `UNCHANGED_CALIBRATION` to manifest and skips canonical table append. | Prevents redundant duplicate rows while tracking poll freshness. |
| **Stale Calibration (>48h)** | Automated calibration halted | Logged in `canonical_snapshots.csv` with `stale_flag = True`. Alerts experimentalist during weekly audit. | Flagged transparently for offline evaluation. |

---

## 5. Storage and Data Retention Projections

Based on measured payloads from the Phase 9D live smoke test:

| Data Artifact | Format | Measured Size per Unit | Expected 45-Day Volume | Projected Total Size |
| :--- | :--- | :--- | :--- | :--- |
| **Raw Payloads** | `.json.gz` | $\sim 11.0\ \text{KB}$ / snapshot | $\sim 405$ unique snapshots ($3 \text{ QPUs} \times \sim 3 \text{ calibs/day}$) | $\sim 4.5\ \text{MB}$ |
| **Poll Manifest** | `.csv` | $\sim 100\ \text{bytes}$ / poll | 810 poll records | $\sim 85\ \text{KB}$ |
| **Canonical Snapshots** | `.csv` | $\sim 180\ \text{bytes}$ / snapshot | $\sim 405$ rows | $\sim 75\ \text{KB}$ |
| **Canonical Qubits** | `.csv` | $\sim 125\ \text{bytes}$ / qubit row | $405 \times 156 = 63,180$ rows | $\sim 7.9\ \text{MB}$ |
| **Canonical Couplers** | `.csv` | $\sim 140\ \text{bytes}$ / coupler row | $405 \times 352 = 142,560$ rows | $\sim 20.0\ \text{MB}$ |
| **Total Campaign Storage** | — | — | — | **$\le 33.0\ \text{MB}$** |

**Storage Impact Verdict:** The entire 45-day campaign will consume less than 35 megabytes of storage on the Raspberry Pi host. Storage exhaustion risk is negligible.

---

## 6. Operational Controls, Human Review Gates, and Emergency Kill Switch

### 6.1 Weekly Human Audit Gates
Every 7 days during the 45-day window, the experimentalist will execute a read-only audit:
```bash
python3 data/audit_campaign_health.py --check-hashes --verify-stale
```
The audit script will verify:
- Ingestion counts vs. expected schedule.
- Frequency of `UNCHANGED_CALIBRATION` vs `NEW_SNAPSHOT`.
- SHA-256 integrity of all raw archives.
- Anomaly flag counts ($T_2 > 2T_1$ and non-operational qubits).

### 6.2 Emergency Kill Switch
If unexpected behavior occurs, the campaign can be instantly aborted without affecting data integrity:
```bash
# 1. Stop and disable the timer immediately
sudo systemctl stop scifair-collector.timer
sudo systemctl disable scifair-collector.timer

# 2. Terminate any active process
pgrep -f collect_prospective_metadata | xargs -r kill -9

# 3. Clean stale lockfile if necessary
rm -f /home/pi/SciFair2026-27/data/prospective_raw/.collector.lock
```

---

## 7. Activation Prerequisite Checklist

Before any systemd timer or background process is enabled:
- [ ] Task 1 independent live evidence audit accepted and approved.
- [ ] Task 2 collector implementation audit accepted and approved.
- [ ] Explicit user sign-off authorizing the start of the 45-day campaign.
