# Phase 6B: Statistical Analysis Plan (SAP)

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.
## Inferential Framework for Controlled Routing Ablation

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Document:** Deliverable 7 — Statistical Analysis Plan  
**Date:** October 12, 2026  
**Auditor / Principal Investigator:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Backend:** `ibm_marrakesh` (156-qubit Heron r2 Target)  
**Status:** **FROZEN PRIOR TO HARDWARE JOB SUBMISSION**  

---

## 1. Experimental Unit & Prevention of Pseudoreplication

A central flaw in naive quantum benchmarking is treating individual execution shots ($N = 1,024$) as independent experimental units. Because shots within a circuit execution share the identical physical quantum state, gate schedule, spatial crosstalk, and instantaneous calibration drift, shots are serially correlated and subject to cluster effects.

### Formal Unit of Analysis:
- The **experimental unit** is the **matched workload-subgraph unit** ($i \in \{1, \dots, 12\}$), defined by the cross-product of:
  - Workload instance: $\{\text{ghz\_3q}, \text{ghz\_4q}, \text{ghz\_5q}, \text{qft\_3q}, \text{qft\_4q}, \text{qft\_5q}\}$
  - Connected hardware sector: $\{\text{sector1\_alpha}, \text{sector2\_beta}\}$
- The primary dataset consists of $N = 12$ paired observations:
  $$\mathcal{D} = \left\{ \big(Y_i(B), Y_i(C), Y_i(A)\big) \right\}_{i=1}^{12}$$
  where $Y_i(\text{Arm})$ is the empirical fidelity metric ($P_{\text{GHZ}}$ or $F_{\text{QFT}}$) aggregated over $1,024$ shots for unit $i$ under the specified arm.

---

## 2. Estimands & Hypotheses

### Primary Estimand:
The primary causal estimand is the mean paired difference between Calibration-Aware Routing (Arm B) and Calibration-Blind Routing (Arm C) under fixed physical initial layouts:
$$\theta_{\text{Routing}} = \mathbb{E}\left[ Y_i(B) - Y_i(C) \right] = \mu_B - \mu_C$$

Sample estimator:
$$\hat{\Delta}_{B-C} = \frac{1}{12} \sum_{i=1}^{12} \left( Y_i(B) - Y_i(C) \right)$$

### Primary Hypothesis ($H_{\text{Routing}}$):
- **Null ($H_{0, \text{Routing}}$):** $\theta_{\text{Routing}} \le 0$ (Calibration-aware routing provides no fidelity advantage over calibration-blind routing).
- **Alternative ($H_{1, \text{Routing}}$):** $\theta_{\text{Routing}} > 0$ (Calibration-aware routing provides a positive fidelity advantage).

### Secondary Estimand (Arm B vs Arm A Reference):
$$\theta_{\text{Ref}} = \mathbb{E}\left[ Y_i(B) - Y_i(A) \right] = \mu_B - \mu_A$$
Sample estimator:
$$\hat{\Delta}_{B-A} = \frac{1}{12} \sum_{i=1}^{12} \left( Y_i(B) - Y_i(A) \right)$$
*Interpretation:* Captures composite compiler performance relative to IBM Level 3 under identical fixed layout constraints.

---

## 3. Primary Statistical Tests & Decision Criteria

### Test 1: Paired Wilcoxon Signed-Rank Test (Non-Parametric Primary)
Because fidelity differences across heterogeneous workloads and subgraph depths may violate normal distribution assumptions, the confirmatory test is the non-parametric Wilcoxon signed-rank test on paired differences $D_i = Y_i(B) - Y_i(C)$:
1. Discard ties ($D_i = 0$).
2. Rank absolute differences $|D_i|$.
3. Compute test statistic $W = \sum_{D_i > 0} \text{Rank}(|D_i|)$.
4. Evaluate one-sided p-value against significance threshold $\alpha = 0.05$.

### Test 2: Paired Student's t-Test & Standardized Effect Size (Sensitivity Check)
To quantify parametric effect sizes:
$$t = \frac{\bar{D}}{s_D / \sqrt{n}}, \quad \text{where } s_D = \sqrt{\frac{1}{n-1}\sum_{i=1}^n (D_i - \bar{D})^2}$$
Standardized paired effect size (Cohen's $d_z$):
$$d_z = \frac{\bar{D}}{s_D}$$

### Test 3: Bootstrap Confidence Intervals (BCa)
We construct 95% bias-corrected and accelerated (BCa) bootstrap confidence intervals for $\bar{\Delta}_{B-C}$ using $B = 10,000$ resamples of paired units:
$$\text{CI}_{0.95} = \left[ \hat{\theta}_{\text{lower}}, \hat{\theta}_{\text{upper}} \right]$$

### Practical Effect Threshold:
A statistically significant finding ($p < 0.05$) will only be claimed as scientifically decisive if:
$$\bar{\Delta}_{B-C} \ge \Delta_{\text{thresh}} = +0.020 \quad (+2.0\% \text{ absolute fidelity gain})$$

---

## 4. Subgroup & Mechanistic Covariate Analysis

### Subgroup Contrast: Divergent vs Non-Divergent Routing Units
The compilation audit reveals two distinct regimes:
1. **Divergent Routing Units ($K = 7$ units):** Units where Arm B and Arm C traversed differing physical paths (e.g., `ghz_5q_sector1_alpha`, `qft_4q_sector1_alpha`, `ghz_3q_sector2_beta`, `ghz_5q_sector2_beta`, `qft_3q_sector2_beta`, `qft_5q_sector2_beta`).
   - *Hypothesis:* The treatment effect should be concentrated in this subset:
     $$\mathbb{E}\left[ \Delta_{B-C} \mid \text{Divergent} \right] > 0$$
2. **Negative Control Units ($K = 5$ units):** Units where topological shortest paths coincided with calibration-optimal paths (e.g. linear 3q/4q chains).
   - *Hypothesis:* In this subset, the two arms produced identical compiled circuits, serving as an internal zero-effect control:
     $$\mathbb{E}\left[ \Delta_{B-C} \mid \text{Identical} \right] = 0$$

### Mechanistic Calibration Covariate:
For each divergent unit $i$, define the predicted cumulative 2Q error delta between the paths chosen by C and B:
$$\Delta \epsilon_{\text{CZ}, i} = \sum_{e \in \text{Edges}(C_i)} \epsilon_{\text{CZ}}(e) - \sum_{e \in \text{Edges}(B_i)} \epsilon_{\text{CZ}}(e)$$
We will evaluate the Pearson and Spearman correlation between $\Delta_{B-C, i}$ and $\Delta \epsilon_{\text{CZ}, i}$ to verify that physical gains track the hardware noise model.

---

## 5. Multiple Testing Adjustment

To control Family-Wise Error Rate across exploratory endpoints and subgroups, p-values will be adjusted via the **Benjamini-Hochberg (BH) procedure**:
$$p_{(k)} \le \frac{k}{M} \alpha$$
where $M$ is the number of evaluated hypotheses ($M = 4$: Primary All-Unit, Divergent Subgroup, GHZ Family, QFT Family).

---

## 6. Predefined Handling of Execution Anomalies

1. **Incomplete Execution:** If IBM Qiskit Runtime fails to return counts for any of the 36 circuits, no post-hoc imputation is permitted. The entire batched job must be re-executed.
2. **Calibration Shift During Queue Wait:** If `ibm_marrakesh` undergoes automatic daily recalibration while the job is queued, the pre-dispatch calibration snapshot will be compared against the post-execution snapshot. If the average error on the active qubits drifts by $> 50\%$, execution will be flagged for sensitivity analysis.
3. **Reporting Isolation:** Raw counts and raw physical fidelity metrics will be reported standalone in `hardware_results_controlled.csv`. Readout-mitigated or error-extrapolated figures (if computed) must be presented in a separate column and never substituted for raw hardware metrics.
