# Phase 5C.3: Secondary Endpoint Audit & Reporting Integrity Review

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Phase:** Phase 5C.3 Final Audit Deliverable 2  
**Date:** October 12, 2026  
**Auditor:** Independent Adversarial Statistical Auditor  
**Primary Dataset:** [`audit/confirmatory/confirmatory_benchmark_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/confirmatory/confirmatory_benchmark_results.csv)  
**Cluster Summary Dataset:** [`audit/phase5c/final_audit/reproduced_cluster_statistics.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/final_audit/reproduced_cluster_statistics.csv)  

---

## 1. Executive Summary of Secondary Findings

This audit evaluates the three secondary endpoints reported in Phase 5C.2:
1. **TOST Equivalence (L1+ZNE vs IBM Level 3+ZNE):** **VERIFIED.** Both one-sided tests reject ($p < 10^{-15}$), and the 90% confidence interval falls strictly within $[-0.005, +0.005]$.
2. **QFT Multi-Hop Routing Parity:** **VERIFIED WITH QUALIFICATION.** The row-level win rate of $44.2\%$ ($106/240$) is confirmed as a descriptive metric, but inferential testing on seed clusters demonstrates that IBM Level 3 maintains a statistically significant average advantage of $0.82\%$ ($t = -5.6119, p = 1.79 \times 10^{-6}$).
3. **Targeted Defect Evasion:** **REPORTING ERROR IDENTIFIED & CORRECTED.** The Phase 5C.2 report claimed "PARITY CONFIRMED ($p = 0.5088$)". This is a textbook statistical fallacy: failing to reject a difference null hypothesis ($p > 0.05$) is **not** proof of equivalence. Because no equivalence margin was prespecified for this endpoint, this test is strictly **inconclusive**.

---

## 2. Audit of Secondary Endpoint 1: TOST Equivalence Under ZNE

### 2.1 Estimand & Pre-Registered Bounds
The matched mitigated difference is evaluated on the $N = 40$ independent seed clusters:
$$\bar{\Delta}_{\text{ZNE}, t} = \frac{1}{12} \sum_{k=1}^{12} \left( M_{\text{L3+ZNE}, t, k} - M_{\text{IBM+ZNE}, t, k} \right), \quad t \in \{1, 2, \dots, 40\}$$
- Prespecified Equivalence Bounds: $[-\delta, +\delta] = [-0.005, +0.005]$ ($\pm 0.5\%$ fidelity).
- Nominal Significance Level: $\alpha = 0.05$.

### 2.2 Independent Reproduction of TOST Statistics

```
+---------------------------------------------------------------------------------------------------------------+
|                       TOST EQUIVALENCE REPRODUCTION TABLE (N = 40 SEED CLUSTERS)                               |
+--------------------------+-----------------------+-----------------------+------------------------------------+
| Parameter / Statistic    | Independently Computed| Phase 5C.2 Reported   | Audit Evaluation & Meaning         |
+--------------------------+-----------------------+-----------------------+------------------------------------+
| Mean Difference          | +0.000429 (+0.0429%)  | +0.000429 (+0.04%)    | Exact Match                        |
| Sample Std Dev (s)       | 0.000542              | ±0.000542             | Identified: Cluster Std Dev (s)    |
| Standard Error (SEM)     | 0.000086              | Not explicit          | Derived: s / sqrt(40)              |
| Lower Bound Test (t1)    | t1 = 63.3985          | t_lower = 63.1        | p1 < 1e-15 (Rejects H01)           |
| Upper Bound Test (t2)    | t2 = 53.3738          | t_upper = 53.1        | p2 < 1e-15 (Rejects H02)           |
| TOST p-value             | max(p1, p2) < 1e-15   | p = 0.0000e+00        | Rejects both composite nulls       |
| Two-Sided 90% CI         | [+0.000285, +0.000574]| [+0.000285, +0.000574]| Strictly within [-0.005, +0.005]   |
| Two-Sided 95% CI         | [+0.000256, +0.000602]| Not reported          | Strictly within [-0.005, +0.005]   |
+--------------------------+-----------------------+-----------------------+------------------------------------+
```

### 2.3 Clarification of the Reported $\pm 0.000542$ Notation
The Phase 5C.2 report presented:
> `Seed-Cluster Difference (L3 - IBM+ZNE): +0.000429 ± 0.000542 (+0.04%)`

**Auditor Clarification:**  
The reported uncertainty term $\pm 0.000542$ is **the sample standard deviation ($s_{\bar{\Delta}}$)** of the 40 independent seed-cluster means, **not the standard error ($\text{SEM} = 0.000086$)**. Reporting must explicitly label this quantity as $(\text{Mean} \pm \text{SD})$ to avoid conflation with standard error or confidence intervals.

### 2.4 Equivalence Conclusion
Because the two-sided $90\%$ Student's $t$ confidence interval $[+0.000285, +0.000574]$ is entirely contained within the prespecified physical equivalence margin of $[-0.005, +0.005]$, and both one-sided tests reject with $p < 10^{-15}$, **equivalence between L1 + ZNE and IBM Level 3 + ZNE is formally confirmed**.

---

## 3. Audit of Secondary Endpoint 2: QFT Multi-Hop Routing

### 3.1 Context & Descriptive Win Rate
On multi-hop quantum circuits (Quantum Fourier Transform, QFT), routing requires non-trivial permutation of qubits across the 156-qubit emulator graph.
- **Row-Level Denominator:** Exactly $240$ rows ($40 \text{ seeds} \times 1 \text{ circuit (QFT)} \times 2 \text{ severities} \times 3 \text{ modes}$).
- **Row-Level Win Count:** L1 achieved higher unmitigated fidelity than IBM in **$106$ out of $240$ rows ($44.17\% \approx 44.2\%$)**.
- In $134$ rows ($55.83\%$), IBM achieved higher fidelity.

### 3.2 Seed-Cluster Inferential Analysis ($N = 40$ Seeds)
Aggregating the 6 QFT conditions within each seed cluster yields:
- **Seed Difference Estimand:** $\bar{\Delta}_{\text{QFT}, t} = \text{Mean}_{\text{QFT}}(M_{\text{L1}, t} - M_{\text{IBM}, t})$
- **Mean Difference (L1 - IBM):** **$-0.008249$ ($-0.82\%$)**
- **Cluster Standard Deviation ($s$):** $0.009296$
- **Standard Error (SEM):** $0.001470$
- **Standardized Effect Size ($d_z$):** $-0.8873$
- **Two-Sided Paired $t$-Test ($\text{df} = 39$):** $t = -5.6119, \mathbf{p = 1.7914 \times 10^{-6}}$
- **Two-Sided Wilcoxon Test:** $W = 69.0, \mathbf{p = 4.5346 \times 10^{-6}}$
- **Two-Sided 95% Confidence Interval:** $[-0.011223, -0.005274]$

### 3.3 Auditor Distinction: Descriptive vs. Inferential Claims
- **Descriptive Reality:** L1 is competitive on complex routing circuits, winning $44.2\%$ of trials outright.
- **Inferential Reality:** On average, IBM Level 3 maintains a statistically significant fidelity advantage of $0.82\%$ ($p = 1.79 \times 10^{-6}$), driven by IBM's lower average CX gate insertion. Presentations must report both metrics together and not present the $44.2\%$ win rate as proof of statistical parity.

---

## 4. Audit & Correction of Secondary Endpoint 3: Targeted Defect Evasion

### 4.1 Identification of the Reporting Fallacy
In [`audit/confirmatory/confirmatory_statistical_report.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/confirmatory/confirmatory_statistical_report.md), the secondary table presented:
> `| 3. Targeted Defect Evade | t = +0.6622 (+0.05%) | p = 5.0880e-01 | p <= 0.0500 | PARITY CONFIRMED |`

This claim represents a serious reporting violation:
1. **Absence of Evidence is Not Evidence of Absence:** A conventional null-hypothesis difference test evaluates $H_0: \mu = 0$ against $H_1: \mu \ne 0$. A $p$-value of $0.5088$ merely indicates that the observed sample difference ($+0.0005$) did not reach statistical significance. It does **not** prove that the true difference is zero or negligible.
2. **No Pre-Registered Equivalence Margin:** The pre-registered SAP and TOST specifications never prespecified an equivalence margin $[-\delta, +\delta]$ for `targeted_custom` mode. Without an authorized margin, an auditor cannot retrospectively construct one.
3. **Statistical Unit Inconsistency:** The statistic $t = 0.6622$ was computed on $160$ unaggregated rows ($\text{df} = 159$) rather than the $40$ independent seed clusters. Re-evaluating at the seed-cluster level yields $t = 0.8039, p = 0.4263$.

### 4.2 Corrected Status
The status of Secondary Endpoint 3 is formally revised to:
$$\textbf{INCONCLUSIVE / NO STATISTICALLY SIGNIFICANT DIFFERENCE DETECTED}$$
The claim "PARITY CONFIRMED" is **REJECTED AND OVERTURNED**.

---

## 5. Audit of Benjamini-Hochberg FDR Multiplicity Control

The pre-registered secondary hypothesis set comprises $m = 3$ families:
1. $H_{(1)}$: Equivalence under ZNE (TOST test).
2. $H_{(2)}$: QFT circuit routing difference (two-sided paired $t$-test).
3. $H_{(3)}$: Targeted defect difference (two-sided paired $t$-test).

### 5.1 Corrected Multiplicity Table ($Q = 0.05$)

```
+---------------------------------------------------------------------------------------------------------------+
|                               CORRECTED BENJAMINI-HOCHBERG MULTIPLICITY TABLE (m = 3)                         |
+------+-----------------------+-------------------+---------------+------------------+-------------------------+
| Rank | Secondary Endpoint    | Raw p-value       | BH Target (k/3*Q)| Reject Null H0? | Scientific Conclusion   |
+------+-----------------------+-------------------+---------------+------------------+-------------------------+
| 1    | TOST ZNE Equivalence  | p < 1.0e-15       | p <= 0.0167   | REJECT (Yes)     | Equivalence Proven      |
| 2    | QFT Routing Difference| p = 1.7914e-06    | p <= 0.0333   | REJECT (Yes)     | Significant (IBM Leads) |
| 3    | Targeted Defect Diff  | p = 0.4263 (cl)   | p <= 0.0500   | FAIL TO REJECT   | Inconclusive / No Diff  |
+------+-----------------------+-------------------+---------------+------------------+-------------------------+
```

### 5.2 Multiplicity Audit Summary
- Rank 1 ($p < 10^{-15}$) easily passes the adjusted threshold $\alpha_{\text{BH}} = 0.0167$.
- Rank 2 ($p = 1.79 \times 10^{-6}$) easily passes the adjusted threshold $\alpha_{\text{BH}} = 0.0333$.
- Rank 3 ($p = 0.4263$) fails to reach the critical threshold $\alpha_{\text{BH}} = 0.0500$. It is non-significant, retaining the null hypothesis of no detected difference.
