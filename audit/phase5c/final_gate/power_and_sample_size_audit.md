# Phase 5C.2: Statistical Power & Sample Size Audit

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Phase:** Phase 5C.2 Final Gate Deliverable 2  
**Date:** October 12, 2026  
**Auditor / Statistical Gatekeeper:** Independent Adversarial Quantum Auditor  
**Dataset Reference:** [`audit/phase5c/pilot_benchmark_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/pilot_benchmark_results.csv)  

---

## 1. Executive Summary

This audit establishes the mathematical sample-size justification for the confirmatory benchmark ($N = 40$ independent trial seeds, $480$ total rows). Power calculations are derived strictly from the **independent seed-cluster level empirical data** observed in the pilot, completely avoiding sample-size inflation from repeated within-seed rows.

---

## 2. Pilot Seed-Level Parameter Estimates ($N = 10$ Independent Clusters)

In the pilot benchmark, aggregating the 12 crossed conditions within each seed yields the following cluster-level parameters:

- **Mean Seed-Level Gain ($\bar{\Delta}_{\text{telemetry}}$):** $+0.0415$ ($+4.15\%$).
- **Seed-to-Seed Standard Deviation ($s_{\bar{\Delta}}$):** $0.0318$.
- **Standard Error of the Mean (SEM):** $0.0101$.
- **Pilot Cohen's $d_z$:** $\mathbf{1.3036}$ (very large cluster-level consistency).
- **Pilot 95% Confidence Interval:** $[+0.0187, +0.0642]$.

---

## 3. Power Analysis at $N = 40$ Independent Clusters

We compute statistical power for a one-sample upper-tailed Student's $t$-test with $N = 40$ degrees of freedom ($\text{df} = 39$) at $\alpha = 0.05$ across a wide spectrum of standardized effect sizes $d_z = \mu / \sigma$:

$$\text{Power} = 1 - F_{t, 39, \text{ncp}}\left(t_{0.95, 39}\right), \quad \text{ncp} = d_z \sqrt{40}$$

```
+---------------------------------------------------------------------------------------------------------+
|                               STATISTICAL POWER MATRIX (N = 40 INDEPENDENT SEEDS)                       |
+--------------------------+-----------------------+-----------------------+------------------------------+
| Assumed Effect Size (dz) | Physical Meaning      | Statistical Power     | Audit Adequacy Assessment    |
+--------------------------+-----------------------+-----------------------+------------------------------+
| dz = 1.309               | Pilot Observed Effect | 100.00%               | Full Saturation              |
| dz = 1.000               | Large Effect          | 100.00%               | Full Saturation              |
| dz = 0.750               | Moderate-Large Effect | 99.87%                | Near Saturation              |
| dz = 0.500               | Conservative Moderate | 92.81%                | Excellent Power (> 90%)      |
| dz = 0.400               | Small-Moderate Effect | 79.97%                | Standard Threshold (80%)     |
| dz = 0.300               | Small Effect          | 58.68%                | Under-Powered for dz < 0.35  |
| dz = 0.200               | Negligible Effect     | 34.39%                | Under-Powered for dz < 0.25  |
+--------------------------+-----------------------+-----------------------+------------------------------+
```

### 3.1 Non-Parametric Sensitivity Simulation ($10,000$ Monte Carlo Trials)
To evaluate sensitivity to potential non-normality or positive skewness in failure recovery:
- **At $d_z = 0.500$:** Parametric $t$-test power is **$92.94\%$**; Wilcoxon signed-rank test power is **$91.84\%$**.
- **At $d_z = 0.300$:** Parametric $t$-test power is **$58.57\%$**; Wilcoxon signed-rank test power is **$56.60\%$**.

The Wilcoxon signed-rank test maintains $> 98\%$ asymptotic relative efficiency compared to the $t$-test.

---

## 4. Distinction Between Estimated and Guaranteed Power

1. **Estimated Power:** If the true underlying population effect size is moderate ($d_z = 0.50$, corresponding to a true gain of $\approx +1.6\%$ at pilot variance), statistical power is **$92.81\%$**.
2. **Guaranteed Detection Floor:** The minimum detectable effect size at $80\%$ power with $N = 40$ and $\alpha = 0.05$ (one-tailed) is:
   $$d_{z, \text{crit}} = \mathbf{0.401}$$
   This corresponds to a minimum detectable telemetry fidelity gain of **$+1.27\%$**.
3. **Audit Verdict on Design Adequacy:** The $N = 40$ cluster design is thoroughly adequate to resolve the primary scientific hypothesis. It does not rely on inflating the pilot's observed effect ($1.304$) and maintains $> 92.8\%$ power under conservative assumptions.
