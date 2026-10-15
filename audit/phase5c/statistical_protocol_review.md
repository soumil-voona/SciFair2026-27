# Phase 5C: Statistical Protocol & Data Integrity Review

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Phase:** Phase 5C Deliverable 4  
**Date:** October 12, 2026  
**Auditor / Reviewer:** Independent Adversarial Quantum Auditor & ISEF Gatekeeper  
**Preceding Deliverables:** [`audit/phase5a/statistics_reproduction.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5a/statistics_reproduction.md), [`audit/phase5b/reproducibility_review.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5b/reproducibility_review.md)  

---

## 1. Executive Summary & Purpose

Earlier audits (Phase 4A through Phase 5A) revealed severe methodological flaws in benchmark reporting, including:
1. **Unpaired cross-condition averaging**, obscuring instance-level variances.
2. **Post-hoc model switching**, where Richardson was quietly substituted with exponential decay only when polynomial fits exceeded unity.
3. **Manual transcription discrepancies** between raw CSV rows and reported executive summaries.
4. **Pseudoreplication**, treating repeated evaluations from identical seeds or burst zones as independent statistical replicates.

This document prespecifies the **formal statistical analysis protocol** for the upcoming controlled pilot benchmark ($N = 10$ trials). All primary endpoints, paired test statistics, effect size estimators, confidence interval formulations, exclusion criteria, and reproducibility checks are frozen prior to pilot benchmark execution.

---

## 2. Experimental Design & Paired Structure

The benchmark evaluates competing quantum compilation strategies under identical, deterministically generated failure environments.

### 2.1 Independent Replicate Definition
An experimental replicate $i$ is defined by the unique tuple:
$$\text{Replicate } i = (\text{Trial } t, \text{Circuit } c, \text{Severity } \sigma, \text{Failure Mode } \mu)$$
where:
- $t \in \{1, 2, \dots, N\}$ governs the random seed for circuit generation, transpilation initial layout, and folding perturbation.
- $c \in \{\text{ghz}, \text{qft}\}$ represents the target logical quantum algorithm (4 qubits).
- $\sigma \in \{\text{mild}, \text{severe}\}$ represents the failure injection intensity.
- $\mu \in \{\text{random}, \text{targeted\_ibm}, \text{targeted\_custom}\}$ governs the spatial center of the 2-hop regional burst.

### 2.2 Paired Evaluation Invariant
Within each replicate $i$, the exact same underlying `hw` graph state is shared across all evaluated compilers:
1. **Condition A (IBM Baseline):** Qiskit Level 3 transpiler with layout extraction via `get_qiskit_layout()`.
2. **Condition B (IBM + ZNE):** IBM Level 3 with unitary CX folding and primary constrained exponential ZNE.
3. **Condition C (L1 Custom Router):** Calibration-aware Beam Search SABRE router.
4. **Condition D (Phase L3):** L1 Router with unitary CX folding and primary constrained exponential ZNE.
5. **Condition E (Ablation Baseline):** Unweighted, calibration-blind SABRE router.

Because all five conditions are evaluated on the identical perturbed hardware instance, all cross-compiler comparisons must be conducted using **within-subject paired difference statistics**:
$$\Delta_i = M_{\text{L1}, i} - M_{\text{IBM}, i}$$

Independent two-sample $t$-tests or unpaired Mann-Whitney $U$ tests are **strictly prohibited**, as they inflate the standard error of the difference and violate experimental exchangeability.

---

## 3. Prespecified Endpoints & Metrics

### 3.1 Primary Endpoint: Unmitigated State Projector Expectation Value
The primary physical endpoint is the state projector fidelity:
$$\mathcal{M}_{\text{phys}} = \text{Tr}\left(\rho_{\text{sim}} \, P_{\text{ideal}}\right), \quad P_{\text{ideal}} = |\psi_{\text{ideal}}\rangle\langle\psi_{\text{ideal}}|$$
- **Support:** $\mathcal{M}_{\text{phys}} \in [0.0, 1.0]$.
- **Physical Meaning:** The probability that the noisy subsystem output state collapses onto the ideal noiseless target quantum state.
- **Evaluation Mechanism:** Exact analytical density matrix simulation via `AerSimulator(method='density_matrix')` and partial tracing of idle/ancilla wires. Readout POVM sampling error is excluded.

### 3.2 Secondary Mitigated Endpoint: Zero-Noise Extrapolated Value
The primary mitigated endpoint is the zero-noise extrapolated estimate $\hat{E}(0)$ produced by the **Prespecified Constrained Monotonic Exponential Estimator**:
$$E(s) = A \exp(-\alpha s), \quad \text{subject to } 0.0 \le A \le 1.0, \; \alpha \ge 0.0$$
- **Primary Estimate:** $\hat{E}_{\text{exp}}(0) = \hat{A}$.
- **Scale Proxies:** Evaluated at realized scale proxies $s \in \{1.0, s_2, s_3\}$, where $s = N_{\text{CX,folded}} / N_{\text{CX,base}}$.
- **Secondary Comparators:** Raw unconstrained Richardson polynomial (degree 2) and Linear polynomial (degree 1) are retained in raw CSV columns for comparative transparency but cannot supersede the primary estimator.

---

## 4. Hypothesis Testing & Effect Size Formulation

### 4.1 Null and Alternative Hypotheses
For each evaluated failure mode $\mu$ and severity $\sigma$:
$$H_0: \mathbb{E}[\Delta_i] = 0 \quad \text{vs.} \quad H_1: \mathbb{E}[\Delta_i] \neq 0$$
where $\Delta_i = M_{\text{L1}, i} - M_{\text{IBM}, i}$.

### 4.2 Test Statistics
Both parametric and non-parametric paired tests must be reported:
1. **Paired Student's $t$-test:**
   $$t = \frac{\bar{\Delta}}{s_\Delta / \sqrt{N}}, \quad \bar{\Delta} = \frac{1}{N}\sum_{i=1}^N \Delta_i, \quad s_\Delta = \sqrt{\frac{1}{N-1}\sum_{i=1}^N (\Delta_i - \bar{\Delta})^2}$$
   Evaluated with $N - 1$ degrees of freedom (`scipy.stats.ttest_rel`).
2. **Wilcoxon Signed-Rank Test:**
   $$W = \min(W^+, W^-)$$
   Reported alongside the $t$-test to safeguard against skewness and non-normality in burst failure regimes (`scipy.stats.wilcoxon`).

### 4.3 Standardized Effect Size: Cohen's $d_z$
For paired samples, the standardized effect size is Cohen's $d_z$:
$$d_z = \frac{\bar{\Delta}}{s_\Delta}$$
- **Interpretation:**
  - $|d_z| < 0.2$: Negligible effect.
  - $0.2 \le |d_z| < 0.5$: Small effect.
  - $0.5 \le |d_z| < 0.8$: Moderate effect.
  - $|d_z| \ge 0.8$: Large effect.

### 4.4 Confidence Intervals
A 95% confidence interval for the mean paired difference $\bar{\Delta}$ must be computed using Student's $t$-distribution:
$$\text{CI}_{95\%} = \left[ \bar{\Delta} - t_{0.975, N-1} \frac{s_\Delta}{\sqrt{N}}, \; \bar{\Delta} + t_{0.975, N-1} \frac{s_\Delta}{\sqrt{N}} \right]$$

---

## 5. Multiple Testing Correction

When hypothesis tests are performed across multiple subgroups (e.g., across 3 failure modes and 2 severities = 6 sub-regimes), raw $p$-values must be adjusted to control the False Discovery Rate (FDR) using the **Benjamini-Hochberg (BH) procedure**:
$$p_{(k)} \le \frac{k}{m} \cdot Q$$
where $m = 6$ is the total number of tested hypotheses and $Q = 0.05$ is the designated false discovery rate threshold.

---

## 6. Data Exclusion & Missing Data Protocol

To prevent post-hoc bias:
1. **Prespecified Exclusions Only:** A run may be excluded if and only if a hardware graph validation error, memory allocation crash, or Qiskit compilation failure occurs and is logged with a visible stack trace.
2. **Zero Outlier Trimming:** Trimming or winsorizing low-fidelity trials (e.g., dropping low expectation values as "outliers") is **strictly prohibited**.
3. **Fit Failure Handling:** If `curve_fit` fails to converge or returns NaN, the row must record `fit_converged = False`, `fit_status = "FAILED"`, and `primary_estimate = None`. The unmitigated measurement is preserved, and the fit failure is tabulated in the summary statistics. Under no circumstances may an unconstrained linear or Richardson fit be substituted in place of a failed exponential fit.

---

## 7. Scripted Programmatic Reproduction

To eliminate transcription errors and spreadsheet drift:
1. All summary tables, mean differences, standard deviations, confidence intervals, and $p$-values must be computed directly from the raw trial-level CSV using an automated Python script.
2. The verification script must assert:
   - Zero missing or duplicate `(Trial, Circuit, Severity, Failure_Mode)` tuples.
   - Exact numerical identity between printed report metrics and computed CSV column aggregates.
3. No manual modification of intermediate data frames or report markdown tables is permitted.
