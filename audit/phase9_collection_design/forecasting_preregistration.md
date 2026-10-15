# Phase 9: Preregistered Calibration Forecasting Evaluation Protocol

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Calibration Forecasting and Adaptive Compilation  
**Deliverable:** `audit/phase9_collection_design/forecasting_preregistration.md`  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Date:** October 12, 2026  
**Status:** **PREREGISTERED SPECIFICATION — LOCKED PRIOR TO PROSPECTIVE DATA COLLECTION**

---

## 1. Preregistration Mandate

In accordance with confirmatory scientific standards, all evaluation rules, forecast targets, elapsed-time horizons, baseline comparisons, loss metrics, and statistical success criteria are **pre-registered and permanently locked** prior to collecting prospective data. 

> **PREREGISTRATION RULE:** Under no circumstances shall success thresholds, model architectures, hyper-parameters, loss functions, or partition boundaries be altered after prospective collection begins. Any analysis conducted outside these rules shall be labeled exploratory.

---

## 2. Forecast Targets and Physical Units

Forecasting models shall be evaluated on five primary physical telemetry targets:

| Target Identifier | Physical Description | Units | Value Range / Constraints | Mathematical Symbol |
| :--- | :--- | :--- | :--- | :---: |
| **`T1`** | Qubit longitudinal relaxation time | Microseconds ($\mu\text{s}$) | $1.0\text{--}1000.0\,\mu\text{s}$ | $T_1(q, t)$ |
| **`T2`** | Qubit transverse dephasing time | Microseconds ($\mu\text{s}$) | $0.5\text{--}800.0\,\mu\text{s}$ | $T_2(q, t)$ |
| **`readout_error`** | State assignment error rate | Dimensionless | $[0.0, 0.5]$ | $\epsilon_{\text{RO}}(q, t)$ |
| **`sx_gate_error`** | Single-qubit $\sqrt{X}$ gate infidelity | Dimensionless | $[0.0, 0.2]$ | $\epsilon_{\text{SX}}(q, t)$ |
| **`cz_gate_error`** | Coupler two-qubit CZ gate infidelity | Dimensionless | $[0.0, 0.3]$ | $\epsilon_{\text{CZ}}(u, v, t)$ |

*Note on Units:* In raw IBM properties, relaxation times are stored in seconds ($s$). For model training and numerical stability, they are converted to microseconds ($\mu\text{s} = s \times 10^6$).

---

## 3. Physical Elapsed-Time Forecast Horizons

In Phase 8, forecast horizons were indexed by discrete snapshot steps ($h \in \{1, 2, 3\}$). Because time deltas between snapshots varied from 4 hours to 104 hours during maintenance, snapshot indexing confounded elapsed time with provider scheduling.

Under this prospective protocol, forecast horizons are defined **strictly in elapsed wall-clock time**:

| Horizon Symbol | Target Elapsed Time ($\Delta t$) | Acceptable Verification Window | Operational Significance |
| :---: | :---: | :---: | :--- |
| **$H_1$** | **4 hours** | $4 \pm 1$ hours | Next-shift compilation window; within-day scheduling. |
| **$H_2$** | **12 hours** | $12 \pm 2$ hours | Half-day IBM automated recalibration cycle. |
| **$H_3$** | **24 hours** | $24 \pm 4$ hours | Full-day batch job queuing and reservation horizon. |
| **$H_4$** | **48 hours** | $48 \pm 6$ hours | Multi-day stability window; low-frequency TLS drift. |

### Evaluation Pairing Rule:
For an inference time $t_0$, the ground-truth target observation $y(t_{\text{target}})$ is the first unique calibration snapshot satisfying:
$$t_0 + \Delta t - \text{Tolerance} \le t_{\text{target}} \le t_0 + \Delta t + \text{Tolerance}$$
If no snapshot exists within the verification window (e.g., due to extended QPU maintenance), that evaluation step is marked `UNAVAILABLE_MAINTENANCE` and omitted from that horizon's score.

---

## 4. Input Information Constraints (Zero Lookahead)

At prediction time $t_0$:
1. **Permitted Data:** The model may access **only** snapshots whose `source_calibration_timestamp` $\le t_0$.
2. **Lookback Window ($W$):** Maximum lookback is fixed at 72 hours (or the previous $K \le 6$ unique calibration snapshots).
3. **Zero Cross-Qubit Leakage:** Predictions for physical qubit $q$ or coupler $(u, v)$ may utilize past historical features of the entire processor topology up to $t_0$, but **zero contemporaneous or future telemetry** from any other qubit.
4. **Zero Feature Scaling Leakage:** All scalers, normalizers, and PCA transformations must be fit strictly on the Training partition and applied out-of-sample.

---

## 5. Chronological Partitioning Procedure

For a prospective 45-day campaign yielding $N \approx 70\text{--}90$ unique snapshots per processor:

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                        CHRONOLOGICAL PARTITION ARCHITECTURE                            │
├───────────────────────────────┬───────────────────────────────┬────────────────────────┤
│     TRAIN PARTITION (60%)     │   VALIDATION PARTITION (20%)  │   FINAL TEST (20%)     │
│          Days 1 to 27         │          Days 28 to 36        │      Days 37 to 45     │
├───────────────────────────────┼───────────────────────────────┼────────────────────────┤
│ - Model parameter estimation  │ - Hyperparameter tuning       │ - FROZEN & SEALED      │
│ - Feature selection           │ - Lag order selection ($K$)   │ - Evaluated ONCE       │
│ - Scaler fitting              │ - Model architecture pick     │ - ZERO Retraining      │
│ - Baseline calibration        │ - Verification of baselines   │ - Formal gate verdicts │
└───────────────────────────────┴───────────────────────────────┴────────────────────────┘
```

### Protocol for Sealing the Final Test Partition
1. The test partition shall not be accessed, inspected, or unsealed until:
   - Prospective collection has reached Day 45.
   - All models, feature pipelines, and hyperparameters are committed to git with tag `v_phase9_model_freeze`.
   - The validation-set comparison against LOCF is finalized and written to an audit memo.
2. The final test evaluation script shall run exactly once. The results obtained on the first run constitute the definitive scientific outcome.

---

## 6. Mandatory Baseline Forecasters

All proposed predictive models (e.g., AR, Vector Autoregression, Gaussian Processes, or Neural Networks) must be benchmarked against four pre-specified baselines:

### 1. Last Observation Carried Forward (LOCF / Persistence) — *Primary Benchmark*
$$\hat{y}_{\text{LOCF}}(t_0 + \Delta t) = y(t_0)$$
*Rationale:* In solid-state quantum processors, 1/f noise and microscopic TLS defects exhibit long temporal autocorrelation. Phase 8 proved LOCF is the optimal predictor at short horizons.

### 2. Historical Training Mean
$$\hat{y}_{\text{HistMean}}(t_0 + \Delta t) = \bar{y}_{\text{train}}(q) = \frac{1}{|T_{\text{train}}|} \sum_{\tau \in T_{\text{train}}} y(q, \tau)$$
*Rationale:* Tests whether temporal tracking adds any value over static processor characterization.

### 3. Rolling Moving Average ($K=3$)
$$\hat{y}_{\text{RollMean}}(t_0 + \Delta t) = \frac{1}{K} \sum_{k=0}^{K-1} y(q, t_0 - k)$$
*Rationale:* Standard filtering benchmark for removing white measurement noise.

### 4. Autoregressive AR(1) Trend
$$\hat{y}_{\text{AR1}}(t_0 + \Delta t) = \hat{\alpha} + \hat{\beta} y(q, t_0)$$
*Rationale:* Evaluates linear mean reversion.

---

## 7. Performance Metrics and Uncertainty Quantification

### 7.1 Primary Metrics
For each target variable $y$, let $e_{i} = y_i - \hat{y}_i$ represent the prediction error on evaluation instance $i$:
- **Mean Absolute Error (MAE):**
  $$\text{MAE} = \frac{1}{N} \sum_{i=1}^{N} |y_i - \hat{y}_i|$$
- **Root Mean Squared Error (RMSE):**
  $$\text{RMSE} = \sqrt{\frac{1}{N} \sum_{i=1}^{N} (y_i - \hat{y}_i)^2}$$

### 7.2 Uncertainty Estimation via Snapshot Clustering
Because physical qubits on the same silicon chip share common dilution refrigerator fluctuations and automated calibration runs, individual qubit rows within the same snapshot are **not independent**.
- Standard errors must be computed using **Snapshot-Clustered Sandwich Estimators** or **Block Bootstrap clustered at the calibration snapshot level**.
- Computing standard errors by treating every physical qubit row as an independent sample is **formally prohibited** (as demonstrated in Phase 8B, this artificially narrows confidence intervals by a factor of $\sqrt{156} \approx 12.5$).

---

## 8. Pre-Specified Decision Rules for Claiming Forecasting Skill

To eliminate post-hoc rationalization, a model shall be judged to have **demonstrated genuine predictive skill** if and only if it satisfies all three of the following pre-registered conditions on the held-out Test partition:

### Condition 1: Statistical Superiority over LOCF
$$\Delta_{\text{MAE}} = \text{MAE}_{\text{LOCF}} - \text{MAE}_{\text{Model}} > 0$$
- Tested via a paired, one-sided **Wilcoxon signed-rank test** on snapshot-aggregated absolute error pairs.
- Threshold: $p < 0.05$ after Benjamini-Hochberg False Discovery Rate (FDR) adjustment across all five targets.

### Condition 2: Minimum Practical Effect Size (Skill Score $\ge 10\%$)
$$\text{Skill Score} = 1 - \frac{\text{MAE}_{\text{Model}}}{\text{MAE}_{\text{LOCF}}} \ge \mathbf{0.10}$$
- **Physical Rationale:** Transmon calibration measurements have intrinsic measurement repeatability noise ($\sim 3\text{--}5\%$ coefficient of variation in Ramsey and inversion recovery fits). An error reduction of less than $10\%$ is within spectroscopic measurement noise and cannot justify deploying complex predictive models into compiler toolchains.
- If a model achieves $p < 0.05$ but a Skill Score $< 0.10$, the finding shall be classified as:  
  *"Statistically significant but physically trivial; failed production threshold."*

### Condition 3: Catastrophic Error Safeguard
$$\text{RMSE}_{\text{Model}} \le \mathbf{1.05} \times \text{RMSE}_{\text{LOCF}}$$
- The model must not produce severe outlier errors (e.g., predicting negative $T_1$ or wildly divergent error rates during rare transition events).

---

## 9. Missing Data, Hardware Faults, and Downtime Policies

1. **Hardware Faults at Inference Time:** If a physical qubit is flagged `is_operational = False` at $t_0$, the model must predict that the qubit remains non-operational at $t_0 + \Delta t$.
2. **Missing Ground Truth:** If a target qubit is offline or missing calibration fit at $t_0 + \Delta t$, that specific qubit is excluded from the evaluation pair for that snapshot.
3. **Major Maintenance Outages ($>72$ Hours):** If the processor is offline for more than 72 hours, the temporal continuity is broken. The first post-maintenance snapshot may only be used as an input observation $t_0$; it may not serve as a target for predictions originating before the outage.
