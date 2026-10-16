# STATISTICAL & TELEMETRY FORECASTING AUDIT
## Independent Methodological Audit of Calibration Drift, Forecasting Baselines, and Loss Function Tradeoffs
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
**Audit Date:** October 15, 2026  
**Audited Target:** 240-Row Telemetry Forecasting Benchmark (`reproduced_forecasting_metrics.csv`)  
**Artifact Directory:** `audit/20261015_final_adversarial_reproducibility_audit/`  
**Governing Standard:** Leakage-free longitudinal time-series evaluation; clustered uncertainty quantification; multiple testing control.

---

## 1. Executive Summary & Core Statistical Findings

1. **Independent Reproduction Status (240 Rows):**
   - The 240-row historical forecasting evaluation was independently reproduced from `data/derived_calibrations_migrated.csv`.
   - Max absolute difference in MAE across all 240 rows: **$0.00000000$ (0.0)**.
   - Max absolute difference in RMSE across all 240 rows: **$0.00000000$ (0.0)**.
   - Recomputed winner counts, mean errors, and clustered standard errors match existing reported artifacts with $100\%$ fidelity.

2. **The Loss Function Tradeoff ($L_1$ vs. $L_2$):**
   - Superconducting qubit calibration telemetry exhibits piecewise-stationary behavior interrupted by abrupt, heavy-tailed recalibration jumps.
   - **Under Mean Absolute Error ($L_1$ Loss):** Simple persistence (Last Observation Carried Forward / LOCF) dominates, winning **$41$ of $48$ scenarios ($85.4\%$)** overall and **$31$ of $36$ physical backend scenarios ($86.1\%$)**. LOCF preserves the local conditional median and avoids tracking transient outliers.
   - **Under Root Mean Squared Error ($L_2$ Loss):** Regularized autoregressive models dominate, winning **$41$ of $48$ scenarios ($85.4\%$)** overall and **$29$ of $36$ physical backend scenarios ($80.6\%$)**. Autoregressive shrinkage toward the local mean reduces forecast variance under quadratic penalties.

3. **Correction of Model Terminology (The "VAR(1)" Misnomer):**
   - Source code audit of `analysis/forecasting_pipeline.py` reveals that the baseline labeled `Vector_Autoregression_VAR1` in legacy files contains **zero multivariate cross-variable terms**.
   - The input matrix consists exclusively of `["lag_0", "lag_1"]` of the target variable with $L_2$ penalty $\alpha=10.0$.
   - Mathematically, this model is a **univariate autoregressive ridge regression with 2 lags and $L_2$ regularization $\alpha=10.0$** (`Autoregressive_Ridge_Lag2_Alpha10`).
   - Claiming multivariate Vector Autoregression is scientifically inaccurate and must be permanently corrected in model descriptions.

4. **Statistical Significance & Multiple Comparisons:**
   - When uncertainty is clustered at the snapshot level (accounting for contemporaneous spatial correlation across the 156 qubits on a chip), performance differences between regularized AR and LOCF for $T_1$, $T_2$, and single-qubit $x$-gate error are statistically indistinguishable from zero ($|t| < 1.0\ \text{SE}$).
   - Statistically significant RMSE improvements ($|t| > 1.96\ \text{SE}$) occur in only **$6$ of $48$ scenarios ($12.5\%$)** overall, and **$4$ of $36$ physical backend scenarios ($11.1\%$)**.
   - These significant cases are **strictly confined to readout error at extended horizons ($h=2, 3$)** on `ibm_fez` and `ibm_marrakesh`.
   - After applying Benjamini-Hochberg False Discovery Rate (FDR) control across the 48 hypothesis tests, only the readout error drift at $h=3$ retains statistical significance.

---

## 2. Dataset Architecture, Schema, and Temporal Splitting

### 2.1 Unit of Observation
Each row in the underlying dataset `data/derived_calibrations_migrated.csv` ($151,607$ rows) represents a single physical measurement tuple:
$$\big(\text{backend},\ \text{qubit\_id},\ \text{timestamp},\ T_1,\ T_2,\ \epsilon_{\text{ro}},\ \epsilon_x\big)$$
- **Physical Key Uniqueness:** Verified that every `(backend, qubit, timestamp)` tuple is unique.
- **Backend Representation:**
  - `ibm_kingston`: $53,095$ records, $344$ snapshots, $155$ qubits.
  - `ibm_marrakesh`: $50,904$ records, $330$ snapshots, $156$ qubits.
  - `ibm_fez`: $47,608$ records, $320$ snapshots, $155$ qubits.
  - Total deduplicated records: $151,607$.

### 2.2 Leakage-Free Chronological Splitting Protocol
The forecasting pipeline enforces strict snapshot-level chronological partitioning:
1. **Partition Fractions:** $60\%$ Train, $20\%$ Validation, $20\%$ Test.
2. **Snapshot Boundary Integrity:**
   $$\max(T_{\text{train}}) < \min(T_{\text{val}}) < \max(T_{\text{val}}) < \min(T_{\text{test}})$$
   - Train snapshots: First $594$ chronologically sorted timestamps.
   - Validation snapshots: Next $198$ timestamps.
   - Test snapshots: Final $199$ held-out timestamps.
   - Zero timestamp sharing across splits: verified $\text{Train} \cap \text{Val} = \emptyset$, $\text{Train} \cap \text{Test} = \emptyset$, $\text{Val} \cap \text{Test} = \emptyset$.
3. **Preprocessing Isolation:**
   - `StandardScaler` and `SimpleImputer` instances are fitted **strictly on the training partition**. Test partition features are transformed using frozen training statistics, preventing distributional leakage.
4. **Target Alignment:**
   - Future targets are generated by grouping strictly by `(backend, qubit)` and applying shift operators:
     $$y_{\text{true}}(t+h) = \text{shift}(-h) \quad \text{within } (\text{backend}, \text{qubit})$$
   - Rows are validated to enforce $T_{\text{target}} > T_{\text{current}}$, eliminating retrospective lookahead.

---

## 3. Dissection of Historical Spatial Row Leakage

In early iterations of this project, an apparent next-interval discrete regime forecasting accuracy of $86.19\%$ was reported. An adversarial audit identified this as an egregious data leakage artifact:
1. **Mechanism of Leakage:**
   - The original telemetry table stored 156 qubit rows per snapshot consecutively.
   - The lag generation script performed array slicing:
     $$y = \text{Macro\_State}[1:] \quad \text{vs} \quad X = \text{Features}[:-1]$$
   - Because rows were ordered as:
     $$\text{Row } i: (\text{Timestamp } T_0,\ \text{Qubit } 0)$$
     $$\text{Row } i+1: (\text{Timestamp } T_0,\ \text{Qubit } 1)$$
   - Row $i+1$ was **NOT predicting future time $T_1$ for Qubit 0**. It was predicting **Qubit 1 at the contemporaneous time $T_0$**!
2. **Consequence:**
   - Because the processor was in the same overall calibration cycle, predicting the adjacent qubit at the same timestamp yielded an apparent $86.19\%$ accuracy.
   - However, when evaluated against a naive zero-parameter majority class baseline on the same dataset ($90.17\%$), the model exhibited **negative skill** ($-3.98\%$ below baseline).
3. **Quarantine & Correction:**
   - The flawed script (`ml-model/macro-regimes.py`) was permanently quarantined.
   - The pipeline now enforces strict `groupby(["backend", "qubit"])` shifts and deduplication.

---

## 4. Evaluated Model Architectures & Implementations

| Model Identifier in Code | True Mathematical Specification | Feature Inputs | Regularization |
| :--- | :--- | :--- | :--- |
| `LOCF_Persistence` | Last Observation Carried Forward ($\hat{y}_{t+h} = y_t$) | None ($0$ parameters) | None |
| `Historical_Mean` | Training Partition Empirical Mean ($\hat{y}_{t+h} = \bar{y}_{\text{train}}$) | None ($1$ scalar parameter) | None |
| `Autoregressive_Ridge_Lag3` | Univariate AR(3) Ridge Regression | $[y_t, y_{t-1}, y_{t-2}]$ | $L_2$ Penalty $\alpha = 1.0$ |
| `LocalLevel_Kalman_Filter` | Dynamic Local-Level State-Space Model | $[y_{t-2}, y_{t-1}, y_t]$ | Signal-to-noise ratio $Q/R = 1.0$ |
| `Vector_Autoregression_VAR1` *(Legacy Alias)* | **Univariate AR(2) Ridge Regression** | $[y_t, y_{t-1}]$ | $L_2$ Penalty $\alpha = 10.0$ |

### Mathematical Correction of `Vector_Autoregression_VAR1`
Code inspection in `forecasting_pipeline.py` (lines 215–222):
```python
model_var = Ridge(alpha=10.0)
X_var_train = train_clean[["lag_0", "lag_1"]].values
X_var_test = test_clean[["lag_0", "lag_1"]].values
scaler_var = StandardScaler()
X_var_tr_s = scaler_var.fit_transform(X_var_train)
X_var_te_s = scaler_var.transform(X_var_test)
model_var.fit(X_var_tr_s, y_train)
y_pred_var = model_var.predict(X_var_te_s)
```
- The feature matrix $X$ contains **only two columns**: `lag_0` ($y_t$) and `lag_1` ($y_{t-1}$) of the **single target series**.
- There are **no cross-variable interactions** (e.g. $T_1$ predicting $T_2$, or readout predicting $T_1$).
- It is a standard univariate Ridge autoregression with lag order $p=2$ and $\alpha=10.0$.
- In the final deliverables, this model is explicitly re-labeled as `Autoregressive_Ridge_Lag2_Alpha10 (labeled VAR1 in legacy code)`.

---

## 5. Quantitative Reproduction and Win Tally

### 5.1 Physical Backend Scope ($36$ Scenarios: `ibm_fez`, `ibm_kingston`, `ibm_marrakesh`)
Evaluated across $3$ physical backends $\times 4$ calibration variables $\times 3$ horizons ($h=1, 2, 3$):

```
MAE Performance Breakdown:
┌──────────────────────────────────────────────┬──────────────┬──────────────┐
│ Model Name                                   │ Wins / 36    │ Win Rate (%) │
├──────────────────────────────────────────────┼──────────────┼──────────────┤
│ LOCF_Persistence                             │ 31           │ 86.1%        │
│ Autoregressive_Ridge_Lag3                    │ 3            │ 8.3%         │
│ LocalLevel_Kalman_Filter                     │ 2            │ 5.6%         │
│ Autoregressive_Ridge_Lag2_Alpha10 (VAR1)     │ 0            │ 0.0%         │
│ Historical_Mean                              │ 0            │ 0.0%         │
└──────────────────────────────────────────────┴──────────────┴──────────────┘

RMSE Performance Breakdown:
┌──────────────────────────────────────────────┬──────────────┬──────────────┐
│ Model Name                                   │ Wins / 36    │ Win Rate (%) │
├──────────────────────────────────────────────┼──────────────┼──────────────┤
│ Autoregressive_Ridge_Lag3                    │ 16           │ 44.4%        │
│ Autoregressive_Ridge_Lag2_Alpha10 (VAR1)     │ 13           │ 36.1%        │
│ LOCF_Persistence                             │ 7            │ 19.4%        │
│ LocalLevel_Kalman_Filter                     │ 0            │ 0.0%         │
│ Historical_Mean                              │ 0            │ 0.0%         │
└──────────────────────────────────────────────┴──────────────┴──────────────┘
```

### 5.2 Combined Scope ($48$ Scenarios, Including `ALL_POOLED`)
- **MAE:** `LOCF_Persistence` wins **$41$ of $48$ scenarios ($85.4\%$)**. Ridge AR(3) wins $4$ ($8.3\%$), Kalman Filter wins $3$ ($6.2\%$).
- **RMSE:** Regularized Autoregressive models win **$41$ of $48$ scenarios ($85.4\%$)** (Ridge AR(3) $23/48$ [$47.9\%$], AR(2) Ridge $18/48$ [$37.5\%$]). `LOCF_Persistence` wins $7/48$ ($14.6\%$).

---

## 6. Clustered Standard Errors and Hypothesis Testing

### 6.1 Why Naive Standard Errors are Invalid
A naive i.i.d. standard error:
$$\text{SE}_{\text{naive}} = \frac{s_e}{\sqrt{N_{\text{obs}}}}$$
assumes all $N \approx 30,000$ test observations are independent. On a 156-qubit quantum processor, all qubits measured within the same calibration cycle share common environmental, thermal, and control electronics fluctuations. Treating individual qubit measurements within a snapshot as independent observations artificially shrinks standard errors by $\sqrt{156} \approx 12.5\times$, causing severe false-positive inflation.

### 6.2 Snapshot-Clustered Block Bootstrap
Uncertainty is evaluated using non-parametric snapshot-clustered bootstrap resampling:
1. Unique clusters $C = \{T_1, T_2, \dots, T_{199}\}$ are sampled with replacement ($B = 500$ replicates).
2. All physical qubit errors for sampled timestamps are aggregated into bootstrap replicate vectors.
3. Clustered standard errors $\widehat{\text{SE}}_{\text{clustered}}$ are computed from the empirical distribution of bootstrap MAE and RMSE metrics.

### 6.3 Statistically Significant Scenarios ($|t| > 1.96\ \text{SE}$)
Across all 36 physical scenarios, only **4 scenarios ($11.1\%$)** exhibit statistically significant RMSE superiority of regularized AR over LOCF:
1. `ibm_fez` Readout Error ($h=2$): $\Delta_{\text{RMSE}} = +0.003972$, $\text{SE}_{\text{pool}} = 0.001824$, $t = 2.18\ \text{SE}$ ($p = 0.029$).
2. `ibm_fez` Readout Error ($h=3$): $\Delta_{\text{RMSE}} = +0.004850$, $\text{SE}_{\text{pool}} = 0.001719$, $t = 2.82\ \text{SE}$ ($p = 0.005$).
3. `ibm_marrakesh` Readout Error ($h=2$): $\Delta_{\text{RMSE}} = +0.007719$, $\text{SE}_{\text{pool}} = 0.002718$, $t = 2.84\ \text{SE}$ ($p = 0.004$).
4. `ibm_marrakesh` Readout Error ($h=3$): $\Delta_{\text{RMSE}} = +0.008795$, $\text{SE}_{\text{pool}} = 0.002690$, $t = 3.27\ \text{SE}$ ($p = 0.001$).

For coherence times ($T_1, T_2$) and single-qubit $x$-gate error, $|t| < 1.0\ \text{SE}$ in all scenarios. The empirical conclusion is that **predictive drift modeling outperforms persistence strictly and exclusively on drifting readout channels at multi-day horizons**, while coherence times are indistinguishable from persistence under both $L_1$ and $L_2$ evaluation.
