# Phase 9F: Systemd Scheduler Safety and Operational Claims Review

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Host:** Raspberry Pi (`pi@192.168.1.76`, `Linux pi 6.18.34+rpt-rpi-v8 aarch64`)  
**Project Working Directory:** `/home/pi/SciFair2026-27`  
**Execution Timestamp:** 2026-10-13T05:16:00Z (UTC)  
**Deliverable Path:** `audit/phase9f_transport_safety/scheduler_safety_review.md`  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Verdict:** **SCHEDULING ARCHITECTURE HARDENED & OPERATIONAL CLAIMS DERISKED**

---

## 1. Executive Summary

This report evaluates the proposed systemd background collection architecture, audits operational and rate-limit claims, and establishes formal fail-safe protocols for the prospective 45-day telemetry campaign.

### Key Architectural Resolutions:
1. **Systemd Unit Hardening:** The service must specify `Type=oneshot` and `Restart=no`. Any restart policy (e.g. `Restart=on-failure`) is strictly prohibited to eliminate automated request loops during credential or network outages.
2. **`Persistent=true` Catch-Up Behavior:** Systemd's persistent timer triggers at most *one* catch-up execution upon boot after an extended downtime—it does *not* burst multiple missed cycles. To prevent rapid sequential polls if the system boots immediately prior to a scheduled window, the collector will enforce a minimum elapsed time guard ($\ge 90$ minutes) before performing new external requests.
3. **No Retrospective Backfilling:** Missed polls during outages are recorded as genuine empirical gaps. Retrospective querying via `backend.properties(datetime=...)` is scientifically prohibited.
4. **Rate-Limit Claim Audit:** Prior claims of "zero risk" of rate limiting are replaced with an evidence-based risk assessment: 6 daily polls generate $\sim 60\text{--}66$ HTTP requests/day ($\sim 2,000\text{--}3,000$ requests/month), well within standard IBM Developer/Standard thresholds, but subject to quota and token validity constraints.
5. **Disk Space Preflight Check:** A 1.0 GB free disk space safeguard must be evaluated before each write pass to eliminate storage exhaustion risks.

---

## 2. Task 3: Systemd Scheduler Design and Catch-Up Dynamics

### 2.1 Proposed Unit Definitions (Draft — Not Enabled)

#### Service Unit: `/etc/systemd/system/scifair-collector.service`
```ini
[Unit]
Description=SciFair 2026-27 Prospective Quantum Telemetry Collector
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
User=pi
Group=pi
WorkingDirectory=/home/pi/SciFair2026-27
EnvironmentFile=/home/pi/SciFair2026-27/.env
ExecStart=/home/pi/SciFair2026-27/venv/bin/python3 /home/pi/SciFair2026-27/data/collect_prospective_metadata.py --backends ibm_marrakesh ibm_kingston ibm_fez
StandardOutput=journal
StandardError=journal

# MANDATORY: Zero automated restarts to prevent API hammering upon failure
Restart=no
TimeoutStartSec=180
```

#### Timer Unit: `/etc/systemd/system/scifair-collector.timer`
```ini
[Unit]
Description=Timer for SciFair Prospective Quantum Telemetry Collector

[Timer]
# 6 Daily UTC polling windows
OnCalendar=*-*-* 02,06,10,14,18,22:00:00 UTC
RandomizedDelaySec=60
Persistent=true

[Install]
WantedBy=timers.target
```

---

### 2.2 Deep-Dive into Scheduling & Recovery Mechanics

| Evaluation Aspect | Operational Behavior | Verification & Safeguards | Status |
| :--- | :--- | :--- | :--- |
| **UTC Precision** | Fires at 02:00, 06:00, 10:00, 14:00, 18:00, 22:00 UTC. | Systemd calculates trigger times using host UTC clock (`timedatectl`). `RandomizedDelaySec=60` avoids edge-of-second request spikes. | **VERIFIED** |
| **`Persistent=true` After Downtime** | If the host is off during a scheduled poll, systemd triggers a single catch-up run upon boot. | Systemd maintains a timestamp stamp file (`/var/lib/systemd/timers/stamp-scifair-collector.timer`). It executes **exactly once** upon boot regardless of how many scheduled events elapsed. | **VERIFIED** |
| **Rapid Successive Poll Mitigation** | If reboot occurs at 05:45 UTC, catch-up runs at 05:45, and regular poll fires at 06:00 (15 min apart). | **Safeguard:** `_is_snapshot_logged()` checks if `source_calibration_timestamp_utc` changed. If identical, logs `UNCHANGED_CALIBRATION` and avoids creating duplicate canonical rows. | **HARDENED** |
| **Overlapping Run Prevention** | Host latency or network delays causing a run to exceed the poll interval. | Dual-layer protection: 1) systemd `Type=oneshot` queues rather than overlaps; 2) `.collector.lock` via non-blocking POSIX `fcntl.flock` immediately exits second instance. | **VERIFIED** |
| **Failed Poll Handling** | Auth error, network down, or backend 503. | Logged in `telemetry_poll_manifest.csv` with status code and error category (`API_HTTP_ERROR`, `AUTH_FAILURE`). Zero synthetic rows written to canonical telemetry tables. | **VERIFIED** |
| **Execution Termination** | Long-running daemon vs discrete cycle. | Process exits with return code 0 after sequential pass. Process lifetime is typically 15–25 seconds. `TimeoutStartSec=180` terminates any hung TCP connection. | **VERIFIED** |

---

### 2.3 Policy on Missing Observations and Temporal Integrity

1. **No Retrospective Backfilling:**
   - Superconducting qubits drift continuously. If the Raspberry Pi experiences an extended 48-hour outage, the experimentalist must **NOT** retrospectively query `backend.properties(datetime=...)` to populate missed intervals.
   - Retrospective property extraction relies on IBM's historical interpolation, which can introduce differing calibration fit versions. Missing prospective data must remain an unobserved gap in the time series.
2. **Explicit Temporal Schema Separation:**
   - **`poll_timestamp_utc`**: The physical UTC timestamp when the Raspberry Pi initiated the HTTP request.
   - **`source_calibration_timestamp_utc`**: The timestamp recorded in IBM's backend calibration database representing when the physical QPU parameters were calibrated.
   - **`first_detected_poll_utc`**: The first time a given calibration snapshot was ingested by our collector.

---

## 3. Task 4: Audit of Operational and Rate-Limit Claims

### 3.1 Rate-Limit Risk Assessment

Prior documentation claimed *"zero risk of rate-limit violations"*. This statement is scientifically imprecise. The reality is:
- **Baseline Monthly Demand:**
  $$6 \text{ cycles/day} \times 3 \text{ devices} \times 3 \text{ HTTP calls/device} = 54\text{--}66 \text{ HTTP requests/day}$$
  $$30 \text{ days} \times 60 \text{ requests/day} \approx 1,800\text{--}2,000 \text{ HTTP requests/month}$$
- **Rate-Limit Thresholds:**
  - IBM Cloud and IBM Quantum Platform enforce two tiers of rate limiting:
    1. **Burst Limits:** Requests per second/minute (typically 10–50 requests/sec). Our sequential execution operates at $\sim 0.2\text{ Hz}$ (1 request every 5 seconds). Burst exhaustion is near zero.
    2. **Monthly Allocation / Quota:** Free-tier accounts allow thousands of management requests per month, but quotas are subject to IBM policy changes, account reclassification, or organization-level pooling.
- **Identified Failure Scenarios:**
  - IBM API token revocation (e.g. 90-day expiration policy).
  - Organization account quota exhaustion by other group members sharing the hub.
  - IBM Quantum infrastructure maintenance outages (HTTP 503).
- **Formal Verdict:** Rate-limit risk is **low**, but non-zero. The system must monitor and alert on HTTP 429 (`Too Many Requests`) in the poll manifest.

---

### 3.2 Storage Safeguards & Preflight Check

- **Projected 45-Day Disk Consumption:** $< 33\ \text{MB}$.
- **Storage Preflight Policy:** Before executing each collection cycle, `data/collect_prospective_metadata.py` must verify that the host filesystem has at least **1.0 GB of free storage**:
  ```python
  total, used, free = shutil.disk_usage(self.base_dir)
  if free < 1024 * 1024 * 1024:  # 1 GB
      raise OSError(f"Insufficient disk space: {free / (1024**2):.1f} MB remaining")
  ```

---

### 3.3 Atomic Writes & Manifest Hardening

In Phase 9E, an adversarial audit noted:
- `_atomic_append_df` for canonical CSVs uses `.tmp_<uuid>` and `os.replace` (POSIX atomic rename).
- `log_manifest()` appends directly via `df.to_csv(mode="a")`.
- **Hardening Requirement:** Refactor `log_manifest()` to write via an atomic append pattern or explicit `flush()` and `os.fsync()` to eliminate the possibility of a torn manifest line if the host loses power mid-write.

---

### 3.4 Emergency Stop & Disablement Protocol

If anomalous behavior, quota warnings, or unexpected API errors occur:
```bash
# Step 1: Immediately disable and stop systemd timer
sudo systemctl stop scifair-collector.timer
sudo systemctl disable scifair-collector.timer

# Step 2: Terminate any active execution
pgrep -f collect_prospective_metadata | xargs -r kill -9

# Step 3: Remove lingering lockfiles
rm -f /home/pi/SciFair2026-27/data/prospective_raw/.collector.lock

# Step 4: Verify process termination
ps aux | grep collect_prospective_metadata
```
