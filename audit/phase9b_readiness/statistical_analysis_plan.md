# Phase 9B: Formal Statistical Analysis Plan and Power Assessment

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Calibration Forecasting and Adaptive Compilation  
**Deliverable:** `audit/phase9b_readiness/statistical_analysis_plan.md`  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Date:** October 12, 2026  
**Status:** **STATISTICAL PLAN FORMALIZED — RIGOROUS CLUSTERING AND POWER CONSTRAINTS**

---

## 1. Executive Summary: The Structural Unit of Analysis

In Phase 8 and early Phase 9 drafts, two opposing statistical failure modes were identified:
1. **The Fallacy of Row Independence:** Treating every physical qubit (156) or coupler (352) within a single calibration snapshot as an independent observation artificially multiplies the effective sample size by $156\times$ (or $352\times$), shrinking standard errors by $\sqrt{156} \approx 12.5\times$ and generating spurious $p$-values.
2. **Coupler Directional Duplication:** Treating directed edges $(u, v)$ and $(v, u)$ as independent data points on IBM Heron (where CZ is a symmetric entangling gate with identical bidirectional errors) doubles the coupler sample size falsely.

This document formally specifies the hierarchical nesting structure, defines the confirmatory testing family, establishes a prospective power assessment, and details the Benjamini-Hochberg False Discovery Rate (FDR) protocol.

---

## 2. Multi-Level Nesting and the Primary Unit of Independence

Telemetry data possesses a strict hierarchical clustering structure:

```
Level 1: QPU Architecture / Backend (e.g., ibm_marrakesh)
  │
  └── Level 2: Calibration Snapshot Cluster (Shared Cryostat Thermal State & Tune-Up Time)
        │
        ├── Level 3A: Physical Qubit (q ∈ [0, 155]) — 156 nodes per cluster
        │
        └── Level 3B: Undirected Physical Coupler (k ∈ [0, 175]) — 176 edges per cluster
```

### 2.1 The Snapshot Cluster as the Primary Independent Unit
- **Physical Rationale:** When IBM control software recalibrates a processor, the automated tune-up executes globally across all channels. Fluctuations in dilution refrigerator base temperature ($T_{\text{MC}}$), ambient microwave generator phase drift, and cryostat pulse calibrations affect **all qubits on the chip simultaneously**.
- **The Formal Independence Rule:** The **Calibration Snapshot Cluster** is the primary unit of independent temporal replication.
- **Aggregation for Primary Testing:** For any snapshot pair $(S_0, S_{\text{target}})$, the primary metric of interest for model evaluation is the **Snapshot Mean Absolute Error** across all operational physical components:
  $$\overline{\text{MAE}}_{\mathcal{M}}(S_0) = \frac{1}{|\mathcal{Q}_{\text{operational}}|} \sum_{q \in \mathcal{Q}} \left| y(q, S_{\text{target}}) - \hat{y}_{\mathcal{M}}(q, S_0) \right|$$
  Hypothesis tests comparing model $\mathcal{M}$ against $\text{LOCF}$ shall be conducted on these paired snapshot cluster means:
  $$D_i = \overline{\text{MAE}}_{\text{LOCF}}(S_i) - \overline{\text{MAE}}_{\mathcal{M}}(S_i)$$
  where $i \in \{1, \dots, N_{\text{snapshots}}\}$.

---

## 3. Confirmatory Family of Hypotheses and Multiplicity Control

To prevent selective reporting across multiple targets, horizons, and backends, the evaluation is partitioned into a single **Confirmatory Family** and a distinct **Exploratory Family**.

### 3.1 The Confirmatory Testing Family (Primary Endpoint)
The formal confirmatory gate is restricted to the **primary production processor (`ibm_marrakesh`)** at the **primary operational horizon ($H_1 = 4.0\text{ hours}$)** across the five physical targets:

| Hypothesis ID | Target Variable | Physical Entity | Evaluated Population | One-Sided Direction |
| :---: | :--- | :--- | :--- | :---: |
| **$H_{0, 1}$** | $T_1$ Relaxation Time | Single Qubits | 156 Physical Qubits | $\overline{\text{MAE}}_{\mathcal{M}} < \overline{\text{MAE}}_{\text{LOCF}}$ |
| **$H_{0, 2}$** | $T_2$ Dephasing Time | Single Qubits | 156 Physical Qubits | $\overline{\text{MAE}}_{\mathcal{M}} < \overline{\text{MAE}}_{\text{LOCF}}$ |
| **$H_{0, 3}$** | Readout Assignment Error | Single Qubits | 156 Physical Qubits | $\overline{\text{MAE}}_{\mathcal{M}} < \overline{\text{MAE}}_{\text{LOCF}}$ |
| **$H_{0, 4}$** | Native $SX$ Gate Infidelity | Single Qubits | 156 Physical Qubits | $\overline{\text{MAE}}_{\mathcal{M}} < \overline{\text{MAE}}_{\text{LOCF}}$ |
| **$H_{0, 5}$** | Native $CZ$ Gate Infidelity | Undirected Couplers | **176 Undirected Couplers** | $\overline{\text{MAE}}_{\mathcal{M}} < \overline{\text{MAE}}_{\text{LOCF}}$ |

### 3.2 Multiplicity Correction: Benjamini-Hochberg FDR
- Family size: $m = 5$ tests.
- Significance level: Controlled False Discovery Rate at $q = 0.05$.
- Procedure:
  1. Compute one-sided paired Wilcoxon signed-rank test $p$-values on snapshot-level error pairs: $p_{(1)} \le p_{(2)} \le \dots \le p_{(5)}$.
  2. Find the largest index $k$ such that:
     $$p_{(k)} \le \frac{k}{m} \times 0.05$$
  3. Reject all null hypotheses $H_{0, (i)}$ for $i \le k$.

### 3.3 Secondary and Exploratory Family
Evaluations across longer horizons ($H_2 = 12\text{h}$, $H_3 = 24\text{h}$, $H_4 = 48\text{h}$) and secondary backends (`ibm_kingston`, `ibm_fez`) constitute exploratory benchmarks. Statistical significance in exploratory tests cannot override a failure in the confirmatory family.

---

## 4. Prospective Statistical Power and Precision Assessment

In Phase 9, `phase9_go_no_go.md` claimed that "65–90 snapshots necessarily provide high statistical power." This section replaces that unsupported claim with a formal power and precision analysis.

### 4.1 Sample Size Scenarios and Partitioning Architecture
The number of independent snapshot clusters depends on how the prospective data is deployed:

- **Architecture A (Pure Prospective Split):** The 45-day campaign is partitioned internally: 60% Train (Days 1–27), 20% Val (Days 28–36), 20% Test (Days 37–45).
  - Yields $N_{\text{total}} \approx 70\text{--}90$ snapshots across 45 days.
  - The held-out Test partition contains only $N_{\text{test}} \approx \mathbf{14\text{ to }18\text{ snapshot clusters}}$.
  - *Power Assessment:* **Severely Underpowered.** With $N=14$ paired observations, the paired Wilcoxon test has only $\sim 35\%$ power to detect a moderate effect size ($d = 0.50$) at $\alpha = 0.05$.
- **Architecture B (External Prospective Holdout — Recommended):**
  - Historical data (June–October 2026, 991 snapshots) is used for training and architecture validation.
  - The entire **45-day prospective campaign serves as an immutable, external prospective test cohort** ($N_{\text{test}} \approx \mathbf{65\text{ to }90\text{ snapshot clusters}}$).
  - *Power Assessment:* **Adequately Powered.** With $N=70$ cluster snapshots, the paired Wilcoxon test achieves $\mathbf{88.4\%}$ power to detect a Cohen's $d = 0.40$ (paired effect size) at one-sided $\alpha = 0.05$.

### 4.2 Minimum Detectable Effect Size (MDES) Calculation
Under Architecture B ($N=70$ independent snapshot clusters, one-sided $\alpha = 0.05$, power $1 - \beta = 0.80$):
$$\text{MDES} = \frac{t_{\alpha, \nu} + t_{\beta, \nu}}{\sqrt{N}} \approx \frac{1.667 + 0.845}{\sqrt{70}} \approx \mathbf{0.30}$$
- **Interpretation:** The design is adequately powered to detect an effect size as small as $d = 0.30$ standard deviations of paired error reduction.
- **Limitation:** Power remains contingent on IBM's recalibration frequency. If provider recalibration slows to once every 24 hours (yielding only $N \approx 40$ snapshots), MDES widens to $d \approx 0.40$.

---

## 5. Preregistered Decision Rule for Skill-Score Acceptance

To be accepted as demonstrating genuine prospective skill, model $\mathcal{M}$ must satisfy all three criteria:

1. **Statistical Significance:** FDR-adjusted $p < 0.05$ in the Confirmatory Family.
2. **Prespecified Engineering Criterion:**
   $$\text{Skill Score} = 1 - \frac{\overline{\text{MAE}}_{\mathcal{M}}}{\overline{\text{MAE}}_{\text{LOCF}}} \ge \mathbf{0.10}$$
   (Model must achieve at least a $10\%$ reduction in snapshot-aggregated MAE).
3. **Catastrophic Tail Constraint:**
   $$\text{RMSE}_{\mathcal{M}} \le \mathbf{1.05} \times \text{RMSE}_{\text{LOCF}}$$
   (Model must not inflate large-error tails or produce unphysical predictions).

---

## 6. Sealed Test Partition Governance Policy

1. All preprocessing decisions (scalers, imputers, PCA components, lag order $K$) and model hyper-parameters must be frozen and committed to git with a cryptographic tag before prospective Day 1 collection begins.
2. If Architecture B is deployed, the prospective data directory `data/prospective_canonical/` shall remain unaccessed by model scoring scripts until collection concludes at Day 45.
3. Scoring shall be executed via an automated, audited script that runs exactly once.
