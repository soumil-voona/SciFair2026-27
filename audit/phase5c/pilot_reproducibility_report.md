# Phase 5C: Pilot Benchmark Reproducibility & Data Integrity Report

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Phase:** Phase 5C Post-Pilot Execution Deliverable  
**Date:** October 12, 2026  
**Auditor:** Independent Adversarial Quantum Auditor & ISEF Gatekeeper  
**Dataset Analyzed:** [`audit/phase5c/pilot_benchmark_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/pilot_benchmark_results.csv)  
**Associated Plot:** [`audit/phase5c/pilot_benchmark_results.png`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/pilot_benchmark_results.png)  

---

## 1. Execution Reconciliation & Protocol Compliance

The Phase 5C pilot benchmark was executed strictly in accordance with the frozen protocol specified in [`audit/phase5c/pilot_execution_protocol.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/pilot_execution_protocol.md).

### 1.1 Factorial Structure & Row Reconciliation
The experimental design was fully crossed:
$$\text{Total Rows} = 10 \text{ Trials} \times 2 \text{ Circuits} \times 2 \text{ Severities} \times 3 \text{ Failure Modes} = 120 \text{ Rows}$$

| Parameter | Protocol Specification | Observed Dataset Count | Audit Status |
| :--- | :---: | :---: | :---: |
| **Total Rows** | 120 | 120 | **PASS (100% Reconciled)** |
| **Trials ($N$)** | 10 (Seeds 1–10) | 10 unique seeds ($1 \dots 10$) | **PASS** |
| **Circuits** | `ghz` (60), `qft` (60) | `ghz`: 60, `qft`: 60 | **PASS** |
| **Severities** | `mild` (60), `severe` (60) | `mild`: 60, `severe`: 60 | **PASS** |
| **Failure Modes** | `random` (40), `targeted_ibm` (40), `targeted_custom` (40) | 40, 40, 40 | **PASS** |
| **Evaluated Compilers** | Conditions A, B, C, D, E | All 5 conditions present on all 120 rows | **PASS** |

### 1.2 Data Completeness & Missing Value Audit
A scan of all 23 columns in [`pilot_benchmark_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/pilot_benchmark_results.csv) confirmed:
- **Total Missing / NaN Values:** 0
- **Excluded Trials:** 0
- **Pipeline Crashes / Unhandled Exceptions:** 0
- **Silently Retried Runs:** 0

---

## 2. Row Provenance & Deterministic Traceability

Every row is uniquely identified by the 4-tuple `(Trial, Circuit, Severity, Failure_Mode)`. There are **zero duplicate tuples** in the dataset:
$$\text{Unique Parameter Tuples} = 120 / 120$$

All random operations are reproducible:
- Transpiler seeds and circuit randomization use `seed = trial`.
- Spatial failure metadata uses uniform seed `2026` via NumPy `default_rng`.
- Hardware snapshot restoration was verified after every row, preventing inter-trial state contamination.

---

## 3. ZNE Estimator Compliance & Convergence Audit

### 3.1 Primary Registered Estimator Compliance
- **Registered Model:** Constrained Monotonic Exponential $E(s) = A e^{-\alpha s}$, with $0.0 \le A \le 1.0$ and $\alpha \ge 0.0$.
- **Model Selected:** 100% of rows ($120/120$) selected `constrained_exponential`.
- **Fit Convergence Rate:** 100% ($120/120$ converged via `scipy.optimize.curve_fit`).
- **Fit Failures / Fallbacks:** 0 rows required fallback; 0 rows suffered silent linear substitution.

### 3.2 Richardson Polynomial Overshoot
- **IBM Richardson Overshoot Rate ($> 1.0$):** $36.7\%$ (44 of 120 rows).
- **L1 Richardson Overshoot Rate ($> 1.0$):** $35.8\%$ (43 of 120 rows).
- **Audit Significance:** Demonstrates empirically why unconstrained polynomial extrapolation violates physical density matrix bounds and justifies the prespecified enforcement of the bounded exponential estimator.

---

## 4. Programmatic Reproduction Verification

All reported summary statistics, paired tests, and confidence intervals can be reproduced programmatically from the raw CSV using the following minimal script:

```python
import pandas as pd
from scipy import stats

df = pd.read_csv("audit/phase5c/pilot_benchmark_results.csv")

# 1. Overall Paired Difference (L1 vs IBM)
diff = df["L1_Obs"] - df["IBM_Obs"]
mean_d, std_d = diff.mean(), diff.std()
dz = mean_d / std_d
t_stat, p_val = stats.ttest_rel(df["L1_Obs"], df["IBM_Obs"])
w_stat, p_w = stats.wilcoxon(df["L1_Obs"], df["IBM_Obs"])
ci95 = stats.t.interval(0.95, len(diff)-1, loc=mean_d, scale=stats.sem(diff))

# 2. Telemetry Value (L1 vs Ablation)
diff_ab = df["L1_Obs"] - df["Ablation_Unweighted_Obs"]
t_ab, p_ab = stats.ttest_rel(df["L1_Obs"], df["Ablation_Unweighted_Obs"])

print(f"Overall Paired Diff (L1 - IBM): {mean_d:+.4f} ± {std_d:.4f} (dz = {dz:.4f})")
print(f"95% CI: [{ci95[0]:.4f}, {ci95[1]:.4f}] | t = {t_stat:.4f} (p = {p_val:.4e})")
print(f"Ablation Gain: +{diff_ab.mean()*100:.2f}% | t = {t_ab:.4f} (p = {p_ab:.4e})")
```

Execution of this script confirms exact numerical identity between the raw data and the post-run audit report. Zero transcription errors exist.
