# Phase 5C.3: Statistical Power Claim Audit & Sample-Size Verification

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Phase:** Phase 5C.3 Final Audit Deliverable 3  
**Date:** October 12, 2026  
**Auditor:** Independent Adversarial Statistical Auditor  
**Preceding Audit Reference:** [`audit/phase5c/final_gate/power_and_sample_size_audit.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/final_gate/power_and_sample_size_audit.md)  
**Pilot Dataset:** [`audit/phase5c/pilot_benchmark_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/pilot_benchmark_results.csv)  

---

## 1. Executive Summary

This audit independently verifies the mathematical power and sample-size calculations performed prior to launching the confirmatory benchmark ($N = 40$ independent trial seeds, $480$ total rows).

### Core Findings:
1. **Mathematical Accuracy Verified:** All reported power percentages for $d_z = 1.304$ ($100.0\%$), $d_z = 0.50$ ($92.81\%$), and $d_z = 0.40$ ($79.97\%$), as well as the $80\%$ minimum detectable effect ($d_{z, \text{crit}} = 0.4002$), are independently verified to within $0.01\%$.
2. **Proper Statistical Unit Confirmed:** Power derivations strictly utilized the **$N = 10$ independent seed-cluster means** from the pilot. Within-cluster repeated rows ($120$ rows) were **not** treated as independent observations, completely preventing pseudo-replication bias.
3. **Pilot Estimation Uncertainty Characterized:** Because the pilot sample size was $N = 10$, substantial sampling uncertainty exists around the pilot effect size estimate ($d_z = 1.3036$). The exact $95\%$ confidence interval for the pilot effect size is $[0.4277, 2.1430]$. 
4. **Design Adequacy:** The decision to power the study at $N = 40$ was robust because it achieved $> 92.8\%$ power under a conservative effect size scenario ($d_z = 0.50$), which is near the lower boundary of the pilot's confidence interval.

---

## 2. Independent Verification of Pilot Seed-Level Estimates ($N = 10$)

In [`audit/phase5c/pilot_benchmark_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/pilot_benchmark_results.csv), aggregating the 12 crossed conditions within each pilot seed yields:

```
Trial 1:  +0.024780        Trial 6:  +0.016596
Trial 2:  +0.091957        Trial 7:  +0.015836
Trial 3:  +0.090393        Trial 8:  +0.061928
Trial 4:  +0.016596        Trial 9:  +0.061728
Trial 5:  +0.016968        Trial 10: +0.017822
```

- **Pilot Mean Gain ($\bar{\Delta}_{\text{pilot}}$):** $+0.041460$ ($+4.15\%$)
- **Pilot Sample Std Dev ($s_{\text{pilot}}$):** $0.031805$
- **Standard Error of the Mean (SEM):** $0.010058$
- **Observed Pilot Standardized Effect Size:**
  $$d_{z, \text{pilot}} = \frac{0.041460}{0.031805} = \mathbf{1.303588}$$
- **Pilot One-Sample $t$-statistic ($\text{df} = 9$):** $t = 4.1223, p = 0.0013$ (one-tailed)

---

## 3. Power Derivation for $N = 40$ Independent Clusters

The statistical power for a one-sample upper-tailed Student's $t$-test with $N = 40$ degrees of freedom ($\text{df} = 39$) at $\alpha = 0.05$ is calculated via the non-central $t$-distribution:
$$\text{Power} = 1 - F_{t, 39, \text{ncp}}\left(t_{0.95, 39}\right), \quad t_{0.95, 39} = 1.684875, \quad \text{ncp} = d_z \sqrt{40}$$

### 3.1 Independent Recomputation Matrix

```
+---------------------------------------------------------------------------------------------------------------+
|                       INDEPENDENT POWER RECOMPUTATION MATRIX (N = 40 SEED CLUSTERS)                           |
+--------------------------+-----------------------+-----------------------+------------------------------------+
| Assumed Effect Size (dz) | Non-Centrality (ncp)  | Independently Computed| Phase 5C.2 Reported Status         |
+--------------------------+-----------------------+-----------------------+------------------------------------+
| dz = 1.304 (Pilot Mean)  | ncp = 8.2472          | 100.00% (1.000000)    | 100.00% (Exact Match)              |
| dz = 1.000 (Large)       | ncp = 6.3246          | 100.00% (0.999998)    | 100.00% (Exact Match)              |
| dz = 0.750 (Mod-Large)   | ncp = 4.7434          | 99.87%  (0.998712)    | 99.87%  (Exact Match)              |
| dz = 0.500 (Conservative)| ncp = 3.1623          | 92.81%  (0.928106)    | 92.81%  (Exact Match)              |
| dz = 0.400 (Moderate)    | ncp = 2.5298          | 79.97%  (0.799738)    | 79.97%  (Exact Match)              |
| dz = 0.300 (Small)       | ncp = 1.8974          | 58.68%  (0.586848)    | 58.68%  (Exact Match)              |
| dz = 0.200 (Negligible)  | ncp = 1.2649          | 34.39%  (0.343882)    | 34.39%  (Exact Match)              |
+--------------------------+-----------------------+-----------------------+------------------------------------+
```

### 3.2 Minimum Detectable Effect at 80% Power
Solving for $d_z$ such that $1 - F_{t, 39, \text{ncp}}(1.684875) = 0.80$:
$$d_{z, \text{crit}} = \mathbf{0.4002}$$
At the pilot standard deviation ($s = 0.031805$), this standardized effect corresponds to a physical fidelity gain of:
$$\Delta_{\text{crit}} = 0.4002 \times 0.031805 = \mathbf{+0.012727 \quad (+1.27\%)}$$
This matches the $+1.27\%$ reported in Phase 5C.2.

---

## 4. Distinction Between Assumed-Effect Power and Guaranteed Detection

An adversarial audit requires distinguishing between two fundamentally different statistical concepts:
1. **Conditional Power (Assumed-Effect Power):** The probability of rejecting $H_0$ *conditional on* the true population effect size having a specific value (e.g., $92.81\%$ if the true effect is $d_z = 0.50$).
2. **Guaranteed Detection Floor:** The minimum effect size below which the design is underpowered. At $N = 40$, any true population effect smaller than $d_z = 0.40$ ($+1.27\%$) has less than $80\%$ probability of detection.

### 4.1 Pilot Effect Size Uncertainty ($N = 10$)
In small pilot studies ($N = 10$), sample effect sizes are prone to high sampling variability and potential "winner's curse" overestimation.
Inverting the non-central $t$-distribution for $t = 4.1223$ on $\text{df} = 9$ yields the **exact 95% confidence interval for the pilot standardized effect size**:
$$\text{CI}_{95\%}(d_z) = \mathbf{[0.4277, \; 2.1430]}$$

**Auditor Assessment:**  
The pilot observed effect ($d_z = 1.304$) should never have been interpreted as guaranteed. However, the pre-registered sample size of $N = 40$ was **scientifically prudent**: even if the true population effect was near the lower $95\%$ confidence limit of the pilot ($d_z \approx 0.43$), the study maintained $\approx 84\%$ power. The confirmatory benchmark ultimately observed $d_z = 1.1874$, well within the pilot's confidence interval.
