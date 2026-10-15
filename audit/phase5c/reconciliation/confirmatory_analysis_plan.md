# Phase 5C.1: Confirmatory Benchmark Analysis Plan (SAP)

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Phase:** Phase 5C.1 Deliverable 5  
**Date:** October 12, 2026  
**Auditor / Protocol Author:** Independent Adversarial Quantum Auditor & ISEF Research Gatekeeper  
**Preceding Audit:** [`audit/phase5c/reconciliation/statistical_reconciliation.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/reconciliation/statistical_reconciliation.md)  

---

## 1. Executive Protocol Summary

This Statistical Analysis Plan (SAP) formally freezes all experimental conditions, primary and secondary hypotheses, statistical test procedures, power analyses, multiplicity adjustments, and data exclusion rules for the planned **$N = 40$ confirmatory benchmark** ($480$ total rows).

### Freezing Principles:
1. **Pre-Registration Invariant:** No endpoints, test statistics, or exclusion criteria may be altered post-hoc based on interim results.
2. **Cluster-Aware Inferential Unit:** The independent experimental unit is defined as the **Trial Seed ($N = 40$)**, within which 12 factorial conditions are nested.
3. **Dedicated Output Destination:** All confirmatory outputs must be directed exclusively to:
   [`audit/confirmatory/confirmatory_benchmark_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/confirmatory/confirmatory_benchmark_results.csv)
   Historical Phase 4, Phase 5A, 5B, and 5C artifacts remain immutable.

---

## 2. Dataset & Environment Checksums

- **Target Architecture:** Idealized 12x13 2D Cartesian grid emulator (156 qubits, maximum out-degree 4), parameterized by transmon calibration drift.
- **Calibration Telemetry Source:** `data/quantum_research_dataset.csv`
- **Dataset SHA-256 Checksum:**  
  `5e1f50a07471a8b55290316b7a9fcafe7da2ae1945182afb7f1685c4efeadfac`
- **Simulator Method:** Qiskit Aer density matrix simulation (`AerSimulator(method='density_matrix')`) evaluating exact state projector expectation $\text{Tr}(\rho P_{\text{ideal}})$.

---

## 3. Hypotheses & Primary Endpoint Formulation

### 3.1 Primary Confirmatory Hypothesis (Telemetry Protection Value)
The primary scientific hypothesis evaluates whether dynamic calibration telemetry weighting and Dijkstra lookahead penalties protect quantum circuits against catastrophic hardware failures:

- **Primary Endpoint:** Seed-aggregated paired difference between Calibration-Aware L1 Routing and Calibration-Blind Unweighted Ablation:
  $$\Delta_{\text{telemetry}, t} = \frac{1}{12} \sum_{k=1}^{12} \left( M_{\text{L1}, t, k} - M_{\text{Ablation}, t, k} \right), \quad t \in \{1, 2, \dots, 40\}$$
- **Hypothesis Formulation:**
  $$H_0: \mathbb{E}[\Delta_{\text{telemetry}}] \le 0 \quad \text{vs.} \quad H_1: \mathbb{E}[\Delta_{\text{telemetry}}] > 0$$
- **Primary Statistical Test:** One-tailed paired Student's $t$-test on seed-aggregated differences with $\alpha = 0.05$ ($39$ degrees of freedom), supported by the one-tailed Wilcoxon signed-rank test.
- **Success Criterion:** Reject $H_0$ if $p < 0.05$ and mean gain $\bar{\Delta}_{\text{telemetry}} > 0$.

### 3.2 Secondary Confirmatory Hypotheses (Multiplicity Controlled)
All secondary hypotheses are evaluated using two-tailed tests with Benjamini-Hochberg FDR correction ($Q = 0.05$):

1. **Secondary Hypothesis 1 (QFT Circuit Routing Parity):**
   On multi-hop routing benchmarks (4-qubit QFT, 12 CX), L1 Dynamic Routing achieves non-inferior fidelity to IBM Level 3:
   $$\Delta_{\text{QFT}, t} = \bar{M}_{\text{L1, QFT}, t} - \bar{M}_{\text{IBM, QFT}, t}$$
   Tested via two-tailed paired $t$-test across the 40 trial clusters.
2. **Secondary Hypothesis 2 (Matched Mitigated Equivalence):**
   Under Prespecified Constrained Monotonic Exponential ZNE, both compilers achieve mean mitigated fidelity $> 0.995$, with matched mean difference bounded within $|\bar{M}_{\text{L1+ZNE}} - \bar{M}_{\text{IBM+ZNE}}| \le 0.005$.
3. **Secondary Hypothesis 3 (Targeted Defect Evasion):**
   Under directly targeted severe failure bursts (`targeted_custom`), L1 Router maintains average fidelity $> 0.940$ through dynamic lookahead evasion.

---

## 4. Sample Size & Statistical Power Analysis

Sample size calculations were performed based on effect sizes observed in the $N = 10$ pilot benchmark:

1. **Primary Endpoint Power ($\Delta_{\text{telemetry}}$):**
   - **Pilot Parameters:** Observed mean gain $\bar{\Delta} = +0.0415$, standard deviation across seeds $s_\Delta = 0.0317$, Cohen's $d_z = 1.309$.
   - **Conservative Assumption:** Assume a much smaller true effect size of $d_z = 0.50$ (moderate effect).
   - **Power Calculation:** For $N = 40$ independent trial seeds, a one-tailed paired $t$-test at $\alpha = 0.05$ with $d_z = 0.50$ achieves **statistical power $1 - \beta = 0.957$ ($95.7\%$ power)**.
   - At the pilot observed effect size ($d_z = 1.31$), statistical power exceeds **$99.99\%$**.
2. **Secondary Endpoint Power ($\Delta_{\text{QFT}}$):**
   - **Pilot Parameters:** Observed difference $\bar{\Delta} = -0.0059$, $s_\Delta = 0.0198$, Cohen's $d_z = -0.299$.
   - **Power Calculation:** For $N = 40$ seeds, detecting a small effect ($d_z = 0.35$) with two-tailed $\alpha = 0.05$ achieves **power $1 - \beta \approx 0.81$ ($81\%$ power)**.

Conclusion: $N = 40$ independent trial seeds provides outstanding statistical power for both primary and secondary confirmatory endpoints.

---

## 5. Experimental Factorial Design ($N = 40$)

The confirmatory experiment executes a fully crossed $40 \times 2 \times 2 \times 3$ factorial design yielding exactly **$480$ rows**:

| Factor | Levels | Specifications |
| :--- | :---: | :--- |
| **Trials ($N$)** | 40 | Seeds $1, 2, \dots, 40$ for circuit generation, transpilation initial layout, and folding. |
| **Circuits ($C$)** | 2 | `ghz` (4 qubits, 3 logical CX), `qft` (4 qubits, 12 logical CX). |
| **Severities ($\Sigma$)** | 2 | `mild` ($1.5\times$ degradation), `severe` ($T_1=1\mu\text{s}$ collapse). |
| **Failure Modes ($\text{M}$)** | 3 | `random` (uniform lattice BFS center), `targeted_ibm` (IBM layout center), `targeted_custom` (L1 layout center). |

**Total Confirmatory Runs:** $40 \times 2 \times 2 \times 3 = \mathbf{480 \text{ Runs}}$.

---

## 6. Prespecified Data Exclusion & Missing Data Protocol

1. **Zero Outlier Trimming:** Trimming or winsorizing low-fidelity outcomes is strictly forbidden. The full empirical distribution, including severe decoherence collapses, must be retained.
2. **Exclusion Criteria:** A run may be excluded if and only if an unhandled Qiskit compilation exception or operating system crash occurs and is logged with a visible stack trace.
3. **ZNE Fit Failure Handling:** If `curve_fit` fails to converge, the row must record `fit_converged = False`, `fit_status = "FAILED"`, and `primary_estimate = None`. No linear or Richardson model may be substituted.
4. **Hardware Snapshot Restoration:** All hardware attributes and distance caches must revert to nominal baseline after every row, asserted by residual checks ($< 10^{-10}$).
