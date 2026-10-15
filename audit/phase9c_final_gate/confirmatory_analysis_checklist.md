# Phase 9C: Confirmatory Statistical Analysis Checklist and Specification

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Calibration Forecasting and Adaptive Compilation  
**Deliverable:** `audit/phase9c_final_gate/confirmatory_analysis_checklist.md`  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Date:** October 12, 2026  
**Status:** **CONFIRMATORY ANALYSIS SPECIFICATION AUDITED AND CERTIFIED**

---

## 1. Executive Summary

This document establishes the binding confirmatory statistical analysis checklist for evaluating prospective calibration forecasting models against the mandatory Last Observation Carried Forward (LOCF) baseline.

All criteria, endpoint definitions, clustering mechanisms, edge-case policies, and decision thresholds specified herein are **formally locked** prior to the commencement of prospective data collection.

---

## 2. Confirmatory Protocol Checklist

| Item | Requirement / Specification | Locked Value / Protocol | Verification Status |
| :--- | :--- | :--- | :---: |
| **1. Primary Processor** | Selected physical quantum processor | `ibm_marrakesh` (156-qubit Heron r2) | **LOCKED** |
| **2. Primary Horizon** | Evaluated forecast horizon | $H_1 = 4.0\text{ hours}$ (Window: $[3.0\text{h}, 5.5\text{h}]$) | **LOCKED** |
| **3. Five Primary Endpoints** | Pre-specified physical targets | $T_1$, $T_2$, $\epsilon_{\text{RO}}$, $\epsilon_{\text{SX}}$, $\epsilon_{\text{CZ}}$ | **LOCKED** |
| **4. Analysis Unit** | Primary unit of temporal independence | **Calibration Snapshot Cluster** | **LOCKED** |
| **5. Coupler Independence** | Evaluated entangling couplers | **176 Undirected Physical Couplers** | **LOCKED** |
| **6. Mandatory Baseline** | Point-by-point reference forecaster | Persistence / LOCF: $\hat{y}(T_0 + H) = y(T_0)$ | **LOCKED** |
| **7. Multiplicity Control** | Multiple comparison correction | Benjamini–Hochberg FDR ($q = 0.05$, $m = 5$) | **LOCKED** |
| **8. Significance Test** | Paired statistical test on cluster errors | One-sided paired Wilcoxon signed-rank test | **LOCKED** |
| **9. Practical Decision Gate** | Minimum required error reduction | $\text{Skill Score} = 1 - \frac{\text{MAE}_{\mathcal{M}}}{\text{MAE}_{\text{LOCF}}} \ge \mathbf{0.10}$ (10%) | **LOCKED** |
| **10. Tail Risk Safeguard** | Large-error outlier constraint | $\text{RMSE}_{\mathcal{M}} \le \mathbf{1.05} \times \text{RMSE}_{\text{LOCF}}$ | **LOCKED** |
| **11. Sample Sizing Gate** | Minimum eligible snapshot threshold | $N_{\text{evaluated}} \ge \mathbf{30}$ paired snapshots | **LOCKED** |
| **12. Test Partition Status** | Final evaluation partition | Sealed and frozen until model lock | **LOCKED** |

---

## 3. Mathematical Definitions of Confirmatory Endpoints

For each eligible forecast pair $(S_0, S_{\text{target}})$ on `ibm_marrakesh`:

### 3.1 Endpoint 1: Qubit Relaxation Time ($T_1$)
$$\overline{\text{MAE}}_{T_1}(S_0) = \frac{1}{|\mathcal{Q}_{\text{valid}}|} \sum_{q \in \mathcal{Q}_{\text{valid}}} \left| T_{1, \text{target}}(q) - \hat{T}_{1, \mathcal{M}}(q) \right| \quad (\text{Units: }\mu\text{s})$$

### 3.2 Endpoint 2: Qubit Dephasing Time ($T_2$)
$$\overline{\text{MAE}}_{T_2}(S_0) = \frac{1}{|\mathcal{Q}_{\text{valid}}|} \sum_{q \in \mathcal{Q}_{\text{valid}}} \left| T_{2, \text{target}}(q) - \hat{T}_{2, \mathcal{M}}(q) \right| \quad (\text{Units: }\mu\text{s})$$

### 3.3 Endpoint 3: Readout Assignment Error Rate ($\epsilon_{\text{RO}}$)
$$\overline{\text{MAE}}_{\text{RO}}(S_0) = \frac{1}{|\mathcal{Q}_{\text{valid}}|} \sum_{q \in \mathcal{Q}_{\text{valid}}} \left| \epsilon_{\text{RO, target}}(q) - \hat{\epsilon}_{\text{RO, } \mathcal{M}}(q) \right| \quad (\text{Dimensionless})$$

### 3.4 Endpoint 4: Native $\sqrt{X}$ Gate Infidelity ($\epsilon_{\text{SX}}$)
$$\overline{\text{MAE}}_{\text{SX}}(S_0) = \frac{1}{|\mathcal{Q}_{\text{valid}}|} \sum_{q \in \mathcal{Q}_{\text{valid}}} \left| \epsilon_{\text{SX, target}}(q) - \hat{\epsilon}_{\text{SX, } \mathcal{M}}(q) \right| \quad (\text{Dimensionless})$$

### 3.5 Endpoint 5: Coupler Native CZ Gate Infidelity ($\epsilon_{\text{CZ}}$)
Evaluated strictly across the $K = 176$ unique undirected physical couplers ($k = (u, v)$ with $u < v$):
$$\overline{\text{MAE}}_{\text{CZ}}(S_0) = \frac{1}{|\mathcal{C}_{\text{valid}}|} \sum_{k \in \mathcal{C}_{\text{valid}}} \left| \epsilon_{\text{CZ, target}}(k) - \hat{\epsilon}_{\text{CZ, } \mathcal{M}}(k) \right| \quad (\text{Dimensionless})$$

---

## 4. Rigorous Edge-Case and Boundary Condition Policies

### 4.1 Zero-Error Baseline Exception Handling
In continuous transmon spectroscopy ($T_1 \sim 150\text{--}300\,\mu\text{s}$, continuous Gaussian/exponential fit parameters), the physical probability that $\overline{\text{MAE}}_{\text{LOCF}} \equiv 0.0$ across 156 qubits is measure zero ($P = 0$). 

However, to ensure software robustness against edge cases:
- The primary Skill Score is defined over the **entire test partition aggregate**:
  $$\text{Skill Score}_{\text{global}} = 1 - \frac{\sum_{i=1}^N \overline{\text{MAE}}_{\mathcal{M}}(S_i)}{\sum_{i=1}^N \overline{\text{MAE}}_{\text{LOCF}}(S_i)}$$
- If the denominator $\sum \overline{\text{MAE}}_{\text{LOCF}} = 0$:
  - If $\sum \overline{\text{MAE}}_{\mathcal{M}} = 0$, $\text{Skill Score} \equiv 0.0$.
  - If $\sum \overline{\text{MAE}}_{\mathcal{M}} > 0$, $\text{Skill Score} \equiv -\infty$.
- Division by zero shall **never** raise an uncaught exception; it must be trapped and logged with code `ZERO_ERROR_BASELINE`.

### 4.2 Handling Missing, Non-Operational, and Anomaly-Flagged Values
1. **The Pairwise Operational Rule:**
   For snapshot pair $(S_0, S_{\text{target}})$, a physical component (qubit $q$ or coupler $k$) is included in $\mathcal{Q}_{\text{valid}}$ or $\mathcal{C}_{\text{valid}}$ **if and only if**:
   $$\text{Component is flagged } \texttt{is\_operational = TRUE} \text{ in BOTH } S_0 \text{ AND } S_{\text{target}}$$
2. **Imputation Ban:** Missing ground truth at $S_{\text{target}}$ shall **never** be imputed in the evaluation ground truth.
3. **Handling $T_2 > 2T_1$ Flags:** Qubits flagged with `flag_t2_exceeds_2t1 = TRUE` are **retained** in the primary confirmatory analysis (reflecting the real reported hardware calibration state). A sensitivity analysis excluding flagged qubits will be reported in an exploratory appendix.

### 4.3 Insufficient Target Coverage Gate Rule
- If the prospective campaign suffers extended provider downtime such that the number of valid origin-target pairs for horizon $H_1$ satisfies:
  $$N_{\text{evaluated}} < \mathbf{30\text{ Snapshot Clusters}}$$
- **Verdict Rule:** The statistical power is deemed insufficient to draw confirmatory conclusions. The evaluation shall be declared:  
  **"STATISTICALLY INCONCLUSIVE DUE TO INSUFFICIENT TARGET COVERAGE."**  
  Under this condition, no model shall be certified as superior to LOCF.

---

## 5. False Discovery Rate (FDR) Execution Protocol

1. For each of the $m = 5$ confirmatory endpoints, compute the paired differences:
   $$D_i = \overline{\text{MAE}}_{\text{LOCF}}(S_i) - \overline{\text{MAE}}_{\mathcal{M}}(S_i), \quad i \in \{1, \dots, N\}$$
2. Execute a one-sided paired Wilcoxon signed-rank test testing $H_0: \text{Median}(D) \le 0$ against $H_1: \text{Median}(D) > 0$.
3. Obtain unadjusted $p$-values: $p_1, p_2, p_3, p_4, p_5$.
4. Sort in ascending order: $p_{(1)} \le p_{(2)} \le p_{(3)} \le p_{(4)} \le p_{(5)}$.
5. Identify the largest rank $k \in \{1, \dots, 5\}$ such that:
   $$p_{(k)} \le \frac{k}{5} \times 0.05$$
6. Declare endpoints $(1), \dots, (k)$ statistically significant.
7. For each statistically significant endpoint, verify that:
   - $\text{Skill Score} \ge 0.10$
   - $\text{RMSE}_{\mathcal{M}} \le 1.05 \times \text{RMSE}_{\text{LOCF}}$
8. **Final Confirmatory Verdict:** Model $\mathcal{M}$ is certified as demonstrating genuine predictive forecasting skill if and only if **at least one** confirmatory endpoint passes all three gates.
