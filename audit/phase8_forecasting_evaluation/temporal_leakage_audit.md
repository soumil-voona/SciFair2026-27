# Phase 8: Comprehensive Temporal Leakage Audit

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Operational Regimes & Dynamic Routing  
**Deliverable:** `audit/phase8_forecasting_evaluation/temporal_leakage_audit.md`  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Date:** October 12, 2026  
**Status:** **AUDIT COMPLETE — SEVEN VULNERABILITY MODES CATALOGED & RESOLVED**

---

## 1. Overview of Temporal Leakage Vulnerabilities

Temporal leakage occurs when information from the future (or contemporaneous unobserved states) contaminates model inputs, preprocessing transformers, or evaluation targets. In time-series forecasting for quantum hardware, leakage produces artificially inflated accuracy metrics that completely collapse when the model is deployed on real physical hardware.

This audit details the seven specific modes of temporal leakage identified in the legacy codebase (`ml-model/` and `routing/`) and documents the structural corrections implemented in Phase 8.

```
┌────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                              TAXONOMY OF IDENTIFIED TEMPORAL LEAKAGE MODES                              │
├────┬───────────────────────────────────────┬──────────────────────────┬────────────────────────────────┤
│ #  │ Leakage Mode                          │ Vulnerable Files         │ Severity & Impact              │
├────┼───────────────────────────────────────┼──────────────────────────┼────────────────────────────────┤
│ 1  │ Global Normalization Leakage          │ standardize.py           │ CRITICAL — Leaked test dist.   │
│ 2  │ Global Clustering & Label Leakage     │ standardize.py, macro.py │ CRITICAL — Future-informed cls │
│ 3  │ Snapshot Bisecting via Row Splits     │ l2_weighted_mitigation   │ HIGH — Twin qubits in train/test│
│ 4  │ Cross-Qubit Row-to-Row Step Leakage   │ statistical_validation   │ FATAL — Spatial leakage as time│
│ 5  │ Cross-Qubit Diff & Acc Leakage        │ statistical_validation   │ HIGH — Spurious kinematics     │
│ 6  │ Chronological Inversion in Appends    │ calibData.py / dataset   │ MODERATE — Future precedes past│
│ 7  │ Contemporaneous Regression as Forecast│ l2_weighted, update_l2   │ CONCEPTUAL — Stale inference   │
└────┴───────────────────────────────────────┴──────────────────────────┴────────────────────────────────┘
```

---

## 2. Deep-Dive Analysis by Leakage Mode

### Mode 1: Global Normalization Leakage
- **Vulnerable Code:** `ml-model/standardize.py` lines 24–41:
  ```python
  scaler = StandardScaler()
  X_scaled = scaler.fit_transform(df[numerical_features])
  df_scaled[numerical_features] = X_scaled
  joblib.dump(scaler, "rsrcs/standard_scaler.pkl")
  ```
- **Mechanism:** `StandardScaler` was fitted across all 185,227 rows of `quantum_research_dataset.csv`. The computed feature means ($\mu$) and standard deviations ($\sigma$) included data from October 2026 before any model was trained or tested.
- **Impact:** Any downstream model using `standard_scaler.pkl` received normalized inputs whose centering and scaling encoded future distributional shifts, violating strict temporal isolation.
- **Phase 8 Resolution:** Transformers are strictly fitted *only* on the training period ($t \le \text{Train End}$). Validation and test partitions are transformed using parameters derived solely from historical data (`pipe = Pipeline([('imputer', ...), ('scaler', StandardScaler()), ...])` fitted on `train_snaps`).

---

### Mode 2: Global Dimensionality Reduction & Unsupervised Label Leakage
- **Vulnerable Code:** `ml-model/standardize.py` lines 53–83 and `ml-model/macro-regimes.py` lines 16–64:
  ```python
  pca = PCA(n_components=2)
  pca_features = pca.fit_transform(X_scaled) # operates on full dataset
  # BIC sweep on all pca_features
  gmm = GaussianMixture(n_components=optimal_k, random_state=42)
  gmm.fit(pca_features)
  # Agglomerative clustering on all centroids
  ```
- **Mechanism:** The PCA projection matrix, the optimal cluster count $K$ (derived via BIC), the GMM covariance matrices, and the Agglomerative macrostate groupings were fitted across the entire four-month dataset.
- **Impact:** The resulting target variable `Macro_State` (written to `rsrcs/df_with_states.csv`) was generated using global knowledge. When `statistical_validation.py` partitioned `Macro_State` into train and test sequences, the definition of the operational regimes had already been informed by the test sequence.
- **Phase 8 Resolution:** Regime discovery must either be restricted to the training timeframe or replaced by direct, verifiable physical telemetry forecasting ($T_1, T_2, \text{readout}, x\_\text{gate}$).

---

### Mode 3: Snapshot Bisecting via Row-Count Splits
- **Vulnerable Code:** `ml-model/l2_weighted_mitigation.py` lines 730–736:
  ```python
  model_df = model_df.sort_values("timestamp").reset_index(drop=True)
  split_point = int(len(model_df) * 0.75)
  train_df = model_df.iloc[:split_point]
  test_df = model_df.iloc[split_point:]
  ```
- **Mechanism:** Even after sorting by timestamp, taking a split at an arbitrary row fraction (e.g. 75% at row index 138,920) slices directly through an individual calibration snapshot.
- **Empirical Proof:** At row index 138,920, the timestamp is `2026-09-19T06:55:17-05:00`:
  - **48 qubits** from this exact snapshot were assigned to `train_df`.
  - **107 qubits** from this exact same snapshot were assigned to `test_df`.
- **Impact:** In `quantum_research_dataset.csv`, `bell_fidelity` is measured once per backend run and broadcast identically across all 155 qubits. The model in `test_df` was evaluated on predicting the exact `bell_fidelity` value already present in the training set for 48 other qubits at the identical second in time.
- **Phase 8 Resolution:** Partitioning is performed strictly at the **unique snapshot level**. All qubits belonging to a calibration snapshot are assigned as an indivisible unit to either Train, Validation, or Test.

---

### Mode 4: Cross-Qubit Row-to-Row Step Leakage (The Fatal Flaw)
- **Vulnerable Code:** `ml-model/statistical_validation.py` lines 160–168:
  ```python
  X_forecast = X_forecast_all[:-1]
  y_forecast = macro_time_series[1:]
  ```
- **Mechanism:** The code defined the "next-interval" target as row $i+1$ from row $i$. But in `quantum_research_dataset.csv`, rows are sorted by timestamp and then by qubit index ($q=0, 1, 2, \dots, 155$).
- **Impact:** Row $i$ represents (for example) qubit 42 at timestamp $T$. Row $i+1$ represents qubit 43 at the **exact same timestamp $T$**! The model was not forecasting into the future; it was predicting the state of an adjacent physical qubit in the same contemporaneous calibration snapshot.
- **Sub-Baseline Performance:** When this pseudo-forecast was evaluated, the legacy paper claimed **86.19%** accuracy. However:
  - **Majority Class Baseline:** Always predicting State 0 achieves **90.17%** accuracy on the same test sequence.
  - **Persistence Baseline:** Predicting the state of the preceding row achieves **84.65%** accuracy.
  The complex Random Forest + HSMM was actually performing worse than a zero-parameter majority baseline!
- **Phase 8 Resolution:** Temporal step horizons ($h \in \{1, 2, 3\}$) must advance the **snapshot timestamp index** ($t \to t+h$), evaluating the prediction for qubit $q$ at future snapshot $t+h$ using data available up to snapshot $t$.

---

### Mode 5: Cross-Qubit Differencing and Acceleration Leakage
- **Vulnerable Code:** `ml-model/statistical_validation.py` lines 33–37:
  ```python
  telemetry_features = ["T1", "T2", "readout_error", "x_gate_error", "bell_fidelity"]
  for col in telemetry_features:
      df_real[f"{col}_vel"] = df_real[col].diff()
      df_real[f"{col}_acc"] = df_real[f"{col}_vel"].diff()
  ```
- **Mechanism:** `.diff()` was applied across consecutive rows of the flat dataframe without grouping by `qubit` or `backend`.
- **Impact:** The calculated "velocity" for qubit 1 was $T_1(q_1) - T_1(q_0)$, which is a spatial delta between distinct physical qubits on the chip, not a temporal rate of change. At the boundary between backends, it subtracted the $T_1$ of `ibm_fez` qubit 0 from `ibm_marrakesh` qubit 155!
- **Phase 8 Resolution:** Differencing, rolling windows, and autoregressive lags must be computed along the time dimension **within individual qubit series**: $y_t(q) - y_{t-1}(q)$.

---

### Mode 6: Chronological Inversion in Appended CSV Batches
- **Vulnerable Code:** `data/calibData.py` lines 79–83 and `data/run_collection.sh`:
  - Batches were periodically committed and pushed from an edge device. Out-of-order cron batches resulted in non-monotonic timestamps in the raw CSV (up to 6 inverted time steps per backend).
- **Impact:** Any naive windowing or row slicing that assumed raw row index corresponded to monotonic time was corrupted.
- **Phase 8 Resolution:** Unique calibration timestamps are explicitly sorted chronologically (`unique_ts = pd.to_datetime(b_df['timestamp'].unique()).sort_values()`) prior to building the chronological split manifest.

---

### Mode 7: Contemporaneous Regression Mislabeled as Forecasting
- **Vulnerable Code:** `ml-model/l2_weighted_mitigation.py` and `routing/update_l2.py`:
  - Trained regression models predicting $y_t$ from $X_t$.
- **Mechanism:** In real hardware deployment, when a quantum circuit is compiled and routed at time $t_{\text{compile}}$, the calibration data available is from the *last* calibration run ($t_{\text{calib}} \le t_{\text{compile}}$). The physical execution occurs in the future.
- **Impact:** Evaluating $X_t \to y_t$ assumes that calibration parameters at the exact second of circuit execution are known in advance. When hardware drifts, this assumption breaks down.
- **Phase 8 Resolution:** Formally evaluate multi-step forecast horizons $h \in \{1, 2, 3\}$ (approx. 4h, 8h, 12h ahead), matching the real-world operational delay between calibration telemetry updates and quantum job execution.

---

## 3. Summary of Verification Checks

All seven leakage modes have been systematically neutralized in the Phase 8 evaluation framework:
1. `chronological_split_manifest.csv` enforces strict snapshot-level boundaries.
2. `baseline_vs_model_results.csv` evaluates multi-step forecasts ($h=1, 2, 3$) against LOCF, Historical Mean, and Rolling Averages.
3. No future observations or test-set statistics inform any model inputs or scaling transformers.
