# Phase 5C.3: Independent Confirmatory Results Reproduction & Dataset Audit

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Phase:** Phase 5C.3 Final Audit Deliverable 1  
**Date:** October 12, 2026  
**Auditor:** Independent Adversarial Statistical Auditor  
**Primary Dataset Under Review:** [`audit/confirmatory/confirmatory_benchmark_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/confirmatory/confirmatory_benchmark_results.csv)  
**Cluster Summary Dataset:** [`audit/phase5c/final_audit/reproduced_cluster_statistics.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/final_audit/reproduced_cluster_statistics.csv)  

---

## 1. Provenance, Checksums, and File Verification

All files and execution artifacts referenced in Phase 5C.2 were verified directly against filesystem state. No historical artifacts from Phase 4, Phase 5A, Phase 5B, or Phase 5C pilot benchmarks were modified or overwritten.

### 1.1 Cryptographic Checksums & Environment State

| Artifact / Environment Target | Path | Observed SHA-256 Checksum | Verification Status |
| :--- | :--- | :--- | :---: |
| **Confirmatory Dataset** | `audit/confirmatory/confirmatory_benchmark_results.csv` | `e8f19c19a88e473170e51130a35f0487881ac606d13bf021816183fc22e030ca` | **VERIFIED (Exact)** |
| **Telemetry Calibration Data** | `data/quantum_research_dataset.csv` | `5e1f50a07471a8b55290316b7a9fcafe7da2ae1945182afb7f1685c4efeadfac` | **VERIFIED (Frozen)** |
| **Benchmark Script** | `audit/showcase/run_showcase_benchmark.py` | `456f1fe1d15a442916124e5ef3a8e9dd05463f509bb445ebd932c81d7c960cd1` | **VERIFIED** |
| **Git Commit Revision** | Working Tree HEAD | `2a31ee938e5dd45c3806aa56c40e66b1f14ba2ad` | **CERTIFIED** |
| **Pilot Dataset** | `audit/phase5c/pilot_benchmark_results.csv` | `a9092473489feee7f6782ff779ce614a92beba9aaaeae3671239c0fc33827be9` | **UNTOUCHED** |

---

## 2. Dataset Integrity, Factorial Structure, and Statistical Unit

The confirmatory raw dataset was audited directly for factorial completeness, structure, and missing values:

### 2.1 Factorial Orthogonality Audit
- **Total Rows:** Exactly $480$ observations.
- **Independent Seed Clusters ($N$):** Exactly $40$ distinct clusters (`Trial` $\in \{1, 2, \dots, 40\}$).
- **Cluster Completeness:** Every single trial cluster contains exactly $12$ rows, matching the crossed design:
  $$\text{Condition } k = (\text{Circuit } c \in \{\text{ghz}, \text{qft}\}) \times (\text{Severity } \sigma \in \{\text{mild}, \text{severe}\}) \times (\text{Mode } \mu \in \{\text{random}, \text{targeted\_ibm}, \text{targeted\_custom}\})$$
- **Factor Balances Across Dataset:**
  - Circuit: $240$ `ghz`, $240$ `qft` (Ratio 1:1)
  - Defect Severity: $240$ `mild`, $240$ `severe` (Ratio 1:1)
  - Defect Mode: $160$ `random`, $160$ `targeted_ibm`, $160$ `targeted_custom` (Ratio 1:1:1)
- **Data Integrity & Null Values:** Exactly $0$ null or missing values across all $23$ columns. Zero duplicate rows. Zero silently excluded or substituted observations.

---

## 3. Independent Reproduction of the Primary Endpoint

### 3.1 Frozen Estimand Definition
The primary endpoint is the **seed-cluster-level telemetry protection gain**:
$$\bar{\Delta}_{\text{telemetry}, t} = \frac{1}{12}\sum_{k=1}^{12} \left( M_{\text{L1}, t, k} - M_{\text{Ablation}, t, k} \right), \quad t \in \{1, 2, \dots, 40\}$$
where $M_{\text{L1}, t, k} = \text{L1\_Obs}$ and $M_{\text{Ablation}, t, k} = \text{Ablation\_Unweighted\_Obs}$.

### 3.2 Independently Calculated Cluster Statistics ($N = 40$ Seeds)

```
+---------------------------------------------------------------------------------------------------------------+
|                       PRIMARY ENDPOINT REPRODUCTION TABLE (N = 40 INDEPENDENT SEED CLUSTERS)                  |
+--------------------------+-----------------------+-----------------------+------------------------------------+
| Statistical Metric       | Independently Computed| Phase 5C.2 Reported   | Audit Discrepancy & Status         |
+--------------------------+-----------------------+-----------------------+------------------------------------+
| Sample Size (df)         | N = 40 (df = 39)      | N = 40 (df = 39)      | Exact Match                        |
| Mean Telemetry Gain      | +0.033254 (+3.325%)   | +0.0333 (+3.33%)      | 0.000046 (Documented Rounding)     |
| Standard Deviation (s)   | 0.028005              | 0.0280                | 0.000005 (Documented Rounding)     |
| Standard Error (SEM)     | 0.004428              | 0.0044                | 0.000028 (Documented Rounding)     |
| Cohen's dz               | 1.187436              | 1.1874                | 0.000036 (Documented Rounding)     |
| Student's t-statistic    | t = 7.510005          | t = 7.5100            | 0.000005 (Exact Match to 4 d.p.)   |
| One-Sided t p-value      | 2.158874e-09          | 2.1589e-09            | Exact Match                        |
| Two-Sided 95% CI         | [0.024298, 0.042211]  | [0.0243, 0.0422]      | Exact Match                        |
| Two-Sided 90% CI         | [0.025794, 0.040715]  | [0.0258, 0.0407]      | Exact Match                        |
| Wilcoxon W Statistic     | W = 820.0             | W = 820.0             | Exact Match                        |
| Wilcoxon One-Sided p     | 1.729298e-08          | 1.7293e-08            | Exact Match                        |
| Cluster Win Rate (L1>Abl)| 100.0% (40 / 40)      | 100.0% (40 / 40)      | Exact Match                        |
| Row Win Rate (L1>Abl)    | 50.8% (244 / 480)     | Not explicitly broken | 244 / 480 rows favored L1          |
+--------------------------+-----------------------+-----------------------+------------------------------------+
```

### 3.3 Audit Assessment of Discrepancies
Every minor difference between the independently computed values and reported figures is strictly attributable to standard 4-decimal-place presentation rounding. The primary test statistic ($t = 7.5100$) and $p$-value ($p = 2.1589 \times 10^{-9}$) are verified with zero material discrepancy.

### 3.4 Cluster Win Rate vs. Row Win Rate
An important physical insight emerges from comparing cluster-level versus row-level win rates:
- **Cluster Win Rate:** In **$40$ out of $40$ independent seeds ($100.0\%$)**, the mean fidelity of L1 exceeded that of the ablation router.
- **Row Win Rate:** At the unaggregated single-circuit trial level, L1 outperformed the ablation router in $244$ out of $480$ trials ($50.8\%$). On benign random modes or circuits where the shortest path did not intersect defect bursts, both routers selected identical or nearly identical paths. However, when failure bursts occurred on active routing paths, the unweighted ablation router suffered severe fidelity collapses, whereas L1 dynamically detoured around degrading edges. Aggregating across the 12 conditions within each seed isolates this systematic protective capability.

---

## 4. Missing-Data Policy Audit & Clarification

### 4.1 Resolution of Ambiguous SAP Terminology
In preceding documentation, the missing data policy was described using the phrase:
> *"Complete-case analysis with zero imputation; fail-closed if any cluster aborts."*

This phrasing created a potential semantic ambiguity:
1. Did "zero imputation" mean imputing a numerical value of zero ($F = 0.0$) for missing observations?
2. Or did it mean performing *no imputation* (zero instances of imputation)?

### 4.2 Independent Verification of Completed Dataset
We audited the confirmatory dataset `audit/confirmatory/confirmatory_benchmark_results.csv` and verified:
- **Actual Missingness:** Exactly $0$ rows were missing.
- **No Zeroes Imputed:** No missing cell was replaced with $0.0$.
- **No Clusters Dropped:** All 40 trial clusters executed all 12 conditions to completion without exception.

### 4.3 Prescribed Missing-Data Policy for Future Studies
To prevent future ambiguity, the scientific protocol must deprecate the phrase "zero imputation" and formally adopt the following **Complete-Cluster Protocol**:

> **Complete-Cluster Protocol (Prescribed Standard):**  
> *"All analyses require complete cluster data across all prespecified factorial conditions. In the event of an unrecoverable hardware, memory, or runtime execution crash during a cluster run, the cluster is flagged as incomplete, execution immediately halts under a fail-closed rule, and the experiment must be inspected before proceeding. No missing values shall be imputed—neither with zero nor with mean/median substitution. If an incomplete run cannot be recovered, incomplete clusters must be reported in a missingness diagram, and primary inferences must be reported on complete clusters with sensitivity analysis assessing pattern-mixture missingness."*
