# Phase 8: Calibration Forecasting Pipeline Audit

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Operational Regimes & Dynamic Routing  
**Deliverable:** `audit/phase8_forecasting_evaluation/forecasting_pipeline_audit.md`  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Date:** October 12, 2026  
**Target Architecture:** IBM Quantum Backends (`ibm_marrakesh`, `ibm_kingston`, `ibm_fez`)  
**Historical Dataset:** `data/quantum_research_dataset.csv` (185,227 raw rows)  
**Status:** **AUDIT COMPLETE — RIGOROUS CHRONOLOGICAL RE-EVALUATION ESTABLISHED**

---

## 1. Executive Summary

Phase 8 performs an adversarial audit of the machine learning and statistical forecasting pipeline across the repository. The historical dataset at `data/quantum_research_dataset.csv` contains 185,227 rows spanning June 10, 2026 through October 12, 2026. While Phase 7 determined that this dataset lacks two-qubit coupler error rates and gate execution durations required to build a standalone Qiskit Aer hardware noise model, this audit evaluates its validity for **calibration parameter forecasting** and **operational regime prediction**.

Our comprehensive inspection revealed severe structural flaws in the legacy forecasting pipeline:
1. **Pervasive Data Duplication (56,239 duplicate rows):** Repeated collection polls during identical IBM calibration windows appended redundant records with identical physical telemetry and shot-noise variations in Bell fidelity.
2. **Artificial "Next-Interval" Target Construction:** In `ml-model/statistical_validation.py`, the target was defined as row $i+1$ from row $i$. Because the dataset lists all 156 qubits consecutively within each snapshot, "next-interval forecasting" was actually predicting the operational state of qubit $q+1$ from qubit $q$ at the exact same physical time.
3. **Severe Baseline Deficit:** The legacy model's headline claim of **86.19%** next-interval accuracy is strictly inferior to a trivial **Majority Class baseline (90.17%)** and barely distinct from a zero-compute **Last-Observation-Carried-Forward (LOCF) persistence baseline (84.65%)**.
4. **Failure of Complex Regression on Drifted Hardware:** For continuous Bell fidelity forecasting, the static L2 Ridge regression model completely broke down on `ibm_kingston` (MAE = 0.1617), performing over **6x worse** than simple persistence (LOCF MAE = 0.0261).
5. **Persistence Dominates at Operational Horizons:** For physical qubit parameters ($T_1$, $T_2$, $X$-gate error), simple LOCF persistence outperforms historical means, rolling averages, and autoregressive models at $h=1$ (~4h) and $h=2$ (~8h) horizons.

---

## 2. Audit of Existing Training Scripts & Model Artifacts

| Script / Component | Target Variable | Input Features | Prediction Horizon | Preprocessing / Split Method | Critical Audit Finding |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `ml-model/l2_weighted_mitigation.py` | `bell_fidelity` | `T1`, `T2`, `readout_error`, `x_gate_error` | $t \to t$ (Contemporaneous) | `TimeSeriesSplit(n_splits=5)`, then arbitrary 75% row split | Bisects calibration snapshots across train/test; contemporaneous regression, not a forward forecast. |
| `ml-model/statistical_validation.py` | `Macro_State[i+1]` | Continuous telemetry, differences (`_vel`, `_acc`), and `Macro_State[i]` | Index $i \to i+1$ | Global standard scaling, global PCA, global GMM, row-count 60% split | Index $i+1$ is qubit $q+1$ in the same calibration snapshot. Spatial leakage mislabeled as temporal forecasting. |
| `ml-model/hsmm.py` | `Macro_State` | Categorical sequence | Step $t \to t+1$ | 60% split on legacy 40k-row `df_with_states.csv` | Treats multi-qubit multi-backend table as a single 1D Markov chain. |
| `ml-model/standardize.py` | Microstate ID | `T1`, `T2`, `readout_error`, `x_gate_error`, `bell_fidelity` | Static clustering | `StandardScaler`, PCA(2), GMM swept on all 185k rows | Global scaling and clustering leakage prior to any chronological partition. |
| `ml-model/macro-regimes.py` | Macrostate ID | Microstate centroids | Static clustering | Agglomerative Clustering (Ward) | Trained on globally leaked centroids. |
| `ml-model/test_models.py` | `bell_fidelity` | `T1`, `T2`, `readout_error`, `x_gate_error` | $t \to t$ | `train_test_split(..., test_size=0.2, random_state=42)` | Random row splitting across time; leaks future observations and twin qubits. |
| `routing/update_l2.py` | `bell_fidelity` | `T1`, `T2`, `readout_error`, `x_gate_error` | $t \to t$ | Fit on entire unpartitioned dataset | Pure unpartitioned training for inline routing formula. |

### Saved Artifacts Inspection in `rsrcs/`
- `rsrcs/standard_scaler.pkl`: Serialized `StandardScaler` fitted on the entire dataset without temporal isolation.
- `rsrcs/gmm_model.pkl`: Gaussian Mixture Model fitted on globally scaled PCA coordinates.
- `rsrcs/df_with_states.csv`: Legacy file containing only 40,136 rows (June 10 to June 26, 2026), never updated when the raw dataset grew to 185,227 rows.
- `rsrcs/l2_feature_importance_weights.csv`: Normalized coefficients from Ridge regression (`T1`: 0.277, `T2`: 0.261, `x_gate_error`: 0.254, `readout_error`: 0.209), showing essentially uniform weights across features.

---

## 3. Dataset Profile & Deduplication Analysis

### Raw Dataset Composition
- **Total Records:** 185,227 rows
- **Columns:** `backend`, `timestamp`, `qubit`, `T1`, `T2`, `readout_error`, `x_gate_error`, `bell_fidelity`
- **Missing Values:** 0 across all columns
- **Backends:**
  - `ibm_marrakesh`: 63,812 rows
  - `ibm_kingston`: 62,790 rows
  - `ibm_fez`: 58,625 rows

### Nature of Duplicate Records
Automated collection via cron (`data/run_collection.sh` calling `data/calibData.py`) ran multiple times per day. Because IBM publishes backend calibration updates only once every 4 to 8 hours (`props.last_update_date`), multiple collection runs queried the exact same calibration snapshot.
- **Total Duplicated Rows on `(backend, timestamp, qubit)`:** 56,239 rows.
- **Unique `(backend, timestamp, qubit)` Combinations:** 151,145.
- **Exact Identical Rows across all 8 columns:** 15,715.
- **Physical Calibration Invariance:** For identical `(backend, timestamp, qubit)`, the variance of $T_1$, $T_2$, readout error, and $X$-gate error is exactly **0.000000**. The hardware telemetry was static.
- **Bell Fidelity Variance:** In 8,449 tuples, the collection script submitted a new 4,000-shot Bell circuit job during the same calibration window, introducing minor shot-noise variations (mean standard deviation = 0.0095).

### Documented Deduplication Rule
To eliminate redundant observations without destroying authentic circuit measurement trials:
1. For every `(backend, timestamp, qubit)` tuple, physical calibration parameters (`T1`, `T2`, `readout_error`, `x_gate_error`) are preserved exactly (any single instance is identical).
2. The representative `bell_fidelity` is the arithmetic mean across all repeated job executions within that calibration snapshot window.
3. This yields exactly **151,145 clean, unique physical qubit observations** organized into **991 distinct backend calibration snapshots**.

---

## 4. Chronological Snapshot Sorting & Split Design

The 991 calibration snapshots span June 10, 2026 to October 12, 2026 (~124 days). Raw appended batches in `quantum_research_dataset.csv` exhibited minor chronological inversions (up to 6 negative steps per backend). We sorted unique snapshots strictly chronologically for each backend.

### Snapshot Distribution per Backend
- **`ibm_fez`:** 319 unique snapshots, median interval: 4h 01m (range: 18m to 18.9d).
- **`ibm_kingston`:** 343 unique snapshots, median interval: 4h 04m (range: 14m to 13.6d).
- **`ibm_marrakesh`:** 329 unique snapshots, median interval: 4h 03m (range: 8m to 13.7d).

### 60% Train / 20% Validation / 20% Held-Out Test Partition
To prevent snapshot-bisecting leakage, partitioning is performed strictly at the **snapshot level**: all physical qubits for a given snapshot belong to the same split.

```
┌───────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                              CHRONOLOGICAL SNAPSHOT PARTITIONING TABLE                                │
├───────────────┬─────────────────────────────┬─────────────────────────────┬───────────────────────────┤
│ Partition     │ ibm_fez (319 snapshots)     │ ibm_kingston (343 snaps)    │ ibm_marrakesh (329 snaps) │
├───────────────┼─────────────────────────────┼─────────────────────────────┼───────────────────────────┤
│ Train (60%)   │ 191 snapshots               │ 205 snapshots               │ 197 snapshots             │
│               │ 2026-06-10 to 2026-09-10    │ 2026-06-10 to 2026-09-10    │ 2026-06-10 to 2026-09-10  │
├───────────────┼─────────────────────────────┼─────────────────────────────┼───────────────────────────┤
│ Val (20%)     │ 64 snapshots                │ 69 snapshots                │ 66 snapshots              │
│               │ 2026-09-11 to 2026-09-24    │ 2026-09-10 to 2026-09-24    │ 2026-09-10 to 2026-09-24  │
├───────────────┼─────────────────────────────┼─────────────────────────────┼───────────────────────────┤
│ Test (20%)    │ 64 snapshots                │ 69 snapshots                │ 66 snapshots              │
│ (HELD-OUT)    │ 2026-09-25 to 2026-10-12    │ 2026-09-24 to 2026-10-12    │ 2026-09-24 to 2026-10-12  │
└───────────────┴─────────────────────────────┴─────────────────────────────┴───────────────────────────┘
```

The held-out test set spans September 24/25 to October 12, 2026 (~18 calendar days, 199 total snapshots, 30,877 evaluated qubit observations). This period represents genuine future operations collected after model development was completed.

---

## 5. Summary Evaluation: Baseline vs. Model Performance

Evaluation was conducted across all 3 backends, all 5 calibration variables, and forecast horizons $h \in \{1, 2, 3\}$ (approx. 4h, 8h, 12h ahead). Detailed metrics are stored in [`baseline_vs_model_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase8_forecasting_evaluation/baseline_vs_model_results.csv).

### Key Empirical Findings
1. **Coherence Parameters ($T_1, T_2$):**
   - At horizon $h=1$ (~4h), **LOCF Persistence** achieves the lowest MAE across all three backends ($T_1$ MAE: 8 $\mu$s on `fez`, 13 $\mu$s on `kingston`, 10 $\mu$s on `marrakesh`).
   - Autoregressive Ridge models (AR(3)) and Rolling Averages consistently underperform LOCF at $h=1$ and $h=2$ because they introduce lag distortions into high-frequency quantum telemetry.
   - Historical Mean models produce errors 3x to 4x higher, confirming that physical coherence drifts significantly away from historical norms.
2. **Readout and Gate Errors:**
   - At $h=1$, LOCF achieves superior fidelity tracking.
   - At $h=3$ (~12h), calibration drift accumulates to the point where LOCF error approaches the historical mean baseline, establishing the physical validity window of single-shot calibrations.
3. **Bell Fidelity:**
   - The legacy `L2_Regression_Model` fails catastrophically on drifted hardware: on `ibm_kingston`, its test MAE is **0.1617**, compared to **0.0261** for LOCF Persistence and **0.0248** for Ridge AR.
   - The static regression model's predictions collapse to the historical mean, proving that contemporaneous single-qubit error rates do not generalize as dynamic predictors of entangling fidelity.

---

## 6. Audit Conclusion & Recommendations

The historical dataset at `data/quantum_research_dataset.csv` is fully preserved, but its usage must be strictly separated from flawed legacy claims:
- **Discard Legacy Accuracy Claims:** The claim of "86.19% next-interval forecast accuracy" in `lab_notebook.md` and `statistical_validation.py` is invalid due to spatial row leakage and sub-baseline performance.
- **Adopt LOCF as the Primary Benchmark:** Any future ML or DL calibration forecasting architecture must beat LOCF Persistence on the pre-registered held-out split (`chronological_split_manifest.csv`) with cluster-robust statistical significance before claiming forecasting capability.
- **Maintain No-Hardware-Job Constraint:** No quantum hardware jobs were submitted during Phase 8.
