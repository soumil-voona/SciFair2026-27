# Phase 9B: Operational Specification of Forecast Horizons and Targets

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Calibration Forecasting and Adaptive Compilation  
**Deliverable:** `audit/phase9b_readiness/horizon_and_target_specification.md`  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Date:** October 12, 2026  
**Status:** **HORIZON ARCHITECTURE LOCKED — OPERATIONALLY PRECISE AND LEAKAGE-FREE**

---

## 1. Operational Rationale: De-Coupling Discrete Steps from Physical Time

A primary flaw of the legacy evaluation (and early Phase 8 prototypes) was indexing predictions by discrete row indices ($i+1$) or snapshot step counts ($h \in \{1, 2, 3\}$). Because automated QPU recalibrations occur on irregular schedules—and are interrupted by multi-day maintenance outages—a step of $h=1$ could represent 4 hours on Monday, 14 hours on Wednesday, and 104 hours during a cryostat thermal cycle.

> **MANDATORY POLICY:** Under no circumstances shall an arbitrary "next-snapshot" prediction ($h=1$) be relabeled as a fixed-duration forecast. Every forecast horizon must be indexed, bounded, and evaluated against a pre-specified elapsed wall-clock duration.

---

## 2. Granular Horizon Windows and Eligibility Boundaries

For a given forecast origin at wall-clock time $T_0$, the four pre-registered operational horizons are defined by physical elapsed time $H \in \{4\text{h}, 12\text{h}, 24\text{h}, 48\text{h}\}$.

To accommodate provider scheduling jitter without compromising the physical meaning of the horizon, each target must fall within a strict, prespecified verification window:

| Horizon Symbol | Nominal Elapsed Time ($H$) | Permitted Verification Window ($[T_0 + \Delta t_{\min}, T_0 + \Delta t_{\max}]$) | Half-Width ($\delta_H$) | Target Physical Context |
| :---: | :---: | :---: | :---: | :--- |
| **$H_1$** | **4.0 Hours** | **$[3.0\text{ hours}, 5.5\text{ hours}]$** | $\pm 1.25\text{ h}$ | Within-day compilation; immediate job queue placement. |
| **$H_2$** | **12.0 Hours** | **$[10.0\text{ hours}, 15.0\text{ hours}]$** | $\pm 2.5\text{ h}$ | Half-day automated recalibration cycle. |
| **$H_3$** | **24.0 Hours** | **$[20.0\text{ hours}, 28.0\text{ hours}]$** | $\pm 4.0\text{ h}$ | Full-day reservation and scheduling window. |
| **$H_4$** | **48.0 Hours** | **$[40.0\text{ hours}, 56.0\text{ hours}]$** | $\pm 8.0\text{ h}$ | Multi-day stability; low-frequency TLS drift regime. |

### 2.1 Target Pairing Algorithm
For any candidate forecast origin at client wall-clock time $T_0$:
1. **Identify the Origin State:** Let $S_0$ be the latest unique calibration snapshot whose:
   $$\text{Source Calibration Timestamp } T_{\text{calib}}(S_0) \le T_0 \quad \text{AND} \quad \text{First Poll Timestamp } T_{\text{poll}}(S_0) \le T_0$$
2. **Scan Candidate Future Snapshots:** Search for candidate physical snapshots $S_{\text{target}}$ such that:
   $$T_0 + \Delta t_{\min}(H) \le T_{\text{calib}}(S_{\text{target}}) \le T_0 + \Delta t_{\max}(H)$$
3. **Target Selection:** If exactly one snapshot falls in the window, it is the paired ground truth $Y(T_0, H)$. If multiple snapshots fall in the window, select the snapshot closest in time to $T_0 + H$. If zero snapshots fall in the window, the origin $T_0$ is flagged as **unpaired** for horizon $H$.

---

## 3. Strict Temporal Separation: Source Time vs. Poll Time

To guarantee zero lookahead leakage, the protocol formally distinguishes two distinct timestamps for every telemetry record:
- **$T_{\text{calib}}$ (Source Calibration Time):** The physical timestamp assigned by IBM control electronics (`props.last_update_date`).
- **$T_{\text{poll}}$ (Client Ingestion Time):** The client wall-clock time at which our automated runner executed the HTTP GET query and received the data.

```
Time Axis (UTC) ───►
───────────────┬─────────────────────────┬──────────────────────────────►
               │                         │
               ▼                         ▼
         T_calib(S_0)                T_poll(S_0)
      [IBM Tunes Up QPU]        [Client Ingests Data]
                                         │
                                         ▼
                               Forecast Origin T_0
                     (Permitted Lookback: All Data <= T_poll)
```

### 3.1 Rules Governing Information Availability at Prediction Time $T_0$:
1. **The Ingestion Pre-Condition:** An observation $S$ cannot be known to the forecaster until it has been polled by the client. Therefore, feature construction at origin $T_0$ may **only** include records satisfying:
   $$T_{\text{poll}}(S) \le T_0 \quad \text{AND} \quad T_{\text{calib}}(S) \le T_0$$
2. **Zero Forward Leakage:** Under no circumstances shall an observation whose $T_{\text{poll}} > T_0$ or $T_{\text{calib}} > T_0$ be used in feature engineering, rolling statistics, imputation, or scaling for predictions originating at $T_0$.
3. **No Target Leakage into Features:** All target values $Y(T_0, H)$ are strictly isolated from the training feature matrix at inference time.

---

## 4. Handling Irregular Intervals, Outages, and Maintenance Gaps

Physical superconducting processors do not operate on uninterrupted lattices of uniform time steps. The prospective evaluation enforces explicit rules for irregular intervals:

### 4.1 Maintenance Gaps ($>72$ Hours)
If a backend enters an extended maintenance outage exceeding 72 hours:
- All prospective origin points $T_0$ whose forecast windows $[T_0 + \Delta t_{\min}, T_0 + \Delta t_{\max}]$ intersect the outage are marked `EXCLUDED_MAINTENANCE_OUTAGE`.
- After the processor returns online, the first newly published snapshot may be used as an input feature origin $T_0$, but it may **not** serve as a target for any origin pre-dating the outage.

### 4.2 Target Coverage Accounting
The prospective evaluation pipeline shall automatically generate an operational coverage ledger:
$$\text{Target Coverage Rate } C(H) = \frac{N_{\text{evaluated}}(H)}{N_{\text{total\_origins}}} \times 100\%$$
Every excluded origin must be explicitly categorized in the evaluation manifest under one of four mutually exclusive exclusion reasons:
1. `EXCLUDED_NO_SNAPSHOT_IN_WINDOW`: Provider did not recalibrate during $[T_0 + \Delta t_{\min}, T_0 + \Delta t_{\max}]$.
2. `EXCLUDED_MAINTENANCE_OUTAGE`: Processor was offline or in maintenance.
3. `EXCLUDED_BOUNDARY_WINDOW`: Origin falls too close to the end of the collection campaign to observe the full horizon.
4. `EXCLUDED_STALE_CALIBRATION`: Snapshot older than 48 hours without recalibration.

---

## 5. Strict Identical-Sample Rule for LOCF Comparison

To prevent statistical bias caused by evaluating different models on different subsets of test data:

> **THE IDENTICAL-SAMPLE PRINCIPLE:**
> 1. Any complex predictive model $\mathcal{M}$ and the mandatory baseline $\text{LOCF}$ must be evaluated on the **exact same, identical set of eligible (origin, target) pairs**.
> 2. If a model fails to generate a prediction for an eligible pair (e.g. due to convergence failure or missing history), that pair is counted as an imputation failure or maximal error penalty for $\mathcal{M}$; it shall **never** be silently removed from the comparison.
> 3. The benchmark comparisons for $\text{LOCF}$, Historical Mean, Rolling Mean, and $\mathcal{M}$ are paired sample-by-sample, enabling exact paired Wilcoxon signed-rank tests.
