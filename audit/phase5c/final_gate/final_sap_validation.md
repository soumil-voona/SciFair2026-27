# Phase 5C.2: Final Statistical Analysis Plan (SAP) Validation

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Phase:** Phase 5C.2 Final Gate Deliverable 1  
**Date:** October 12, 2026  
**Auditor / Statistical Gatekeeper:** Independent Adversarial Quantum Auditor  
**Preceding Deliverables:** [`audit/phase5c/reconciliation/confirmatory_analysis_plan.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/reconciliation/confirmatory_analysis_plan.md)  

---

## 1. Executive Summary & Purpose

This document formally validates the pre-registered Statistical Analysis Plan (SAP) for the confirmatory quantum compilation study. All statistical ambiguities identified during earlier audit phases—specifically surrounding inferential test selection, the unit of analysis, cluster-level aggregation, and equivalence testing—are definitively resolved and frozen prior to examining confirmatory benchmark outcomes.

---

## 2. Primary Endpoint Definition & Aggregation Rule

### 2.1 Primary Hypothesis
The primary scientific hypothesis of this research is that **dynamic calibration-aware routing protects physical quantum state fidelity against localized transmon hardware failure bursts**, compared to an otherwise identical calibration-blind (unweighted) router.

### 2.2 Mathematical Estimand
The primary endpoint is defined at the **independent trial seed cluster level**:
$$\bar{\Delta}_{\text{telemetry}, t} = \frac{1}{12} \sum_{k=1}^{12} \left( M_{\text{L1}, t, k} - M_{\text{Ablation}, t, k} \right), \quad t \in \{1, 2, \dots, 40\}$$
where:
- $t \in \{1, 2, \dots, 40\}$ denotes the independent random seed cluster.
- $k \in \{1, 2, \dots, 12\}$ indexes the 12 crossed experimental conditions nested within seed $t$:
  $$\text{Condition } k = (\text{Circuit } c \in \{\text{ghz}, \text{qft}\}, \; \text{Severity } \sigma \in \{\text{mild}, \text{severe}\}, \; \text{Mode } \mu \in \{\text{random}, \text{targeted\_ibm}, \text{targeted\_custom}\})$$
- $M_{\text{L1}, t, k}$ is the state projector expectation value $\text{Tr}(\rho P_{\text{ideal}})$ of the calibration-aware L1 router.
- $M_{\text{Ablation}, t, k}$ is the state projector expectation value of the unweighted ablation router on the exact same perturbed hardware graph.

### 2.3 Single Primary Inferential Procedure
To eliminate inferential ambiguity, exactly **one primary statistical test** is prespecified:
- **Test:** One-sample Student's $t$-test on the $N = 40$ independent cluster mean differences:
  $$t_{\text{prim}} = \frac{\bar{\Delta}_{\text{telemetry}}}{s_{\bar{\Delta}} / \sqrt{40}}, \quad \bar{\Delta}_{\text{telemetry}} = \frac{1}{40}\sum_{t=1}^{40}\bar{\Delta}_{\text{telemetry}, t}, \quad s_{\bar{\Delta}} = \sqrt{\frac{1}{39}\sum_{t=1}^{40}(\bar{\Delta}_{\text{telemetry}, t} - \bar{\Delta}_{\text{telemetry}})^2}$$
- **Direction:** Upper one-tailed test:
  $$H_0: \mathbb{E}[\Delta_{\text{telemetry}}] \le 0 \quad \text{vs.} \quad H_1: \mathbb{E}[\Delta_{\text{telemetry}}] > 0$$
- **Significance Threshold:** Pre-registered $\alpha = 0.05$ with $39$ degrees of freedom.
- **Decision Rule:** Reject $H_0$ if $t_{\text{prim}} > t_{0.95, 39} \approx 1.6849$ and $p_{\text{one-tailed}} < 0.05$.
- **Pre-Registered Sensitivity Analysis:** One-sided Wilcoxon signed-rank test on the 40 cluster differences (`alternative='greater'`), reported alongside the primary $t$-test to safeguard against skewness.
- **Effect Size Metric:** Standardized cluster-level Cohen's $d_z = \bar{\Delta}_{\text{telemetry}} / s_{\bar{\Delta}}$.
- **Confidence Interval:** Two-sided 90% confidence interval (corresponding to the one-sided 95% lower bound) and standard two-sided 95% Student's $t$ confidence interval.

---

## 3. Data Integrity & Missing Cluster Handling

1. **Completeness Rule:** Exactly 40 complete clusters (480 total rows) are required.
2. **Missing Condition Handling:** If any individual cell within a seed cluster fails to execute due to memory or system exception, the row cannot be dropped silently. The error must be logged with a visible stack trace, and the cluster is flagged as incomplete.
3. **Zero Outlier Trimming:** Trimming or winsorizing extreme low-fidelity runs (such as the $0.1109$ decoherence collapse) is **strictly prohibited**. The full empirical distribution must be evaluated.
