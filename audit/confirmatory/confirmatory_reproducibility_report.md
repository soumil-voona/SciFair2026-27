# Phase 5C.2: Confirmatory Benchmark Reproducibility & Integrity Report

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Phase:** Phase 5C.2 Confirmatory Deliverable  
**Date:** October 12, 2026  
**Auditor / Gatekeeper:** Independent Adversarial Quantum Auditor  
**Primary Dataset:** [`audit/confirmatory/confirmatory_benchmark_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/confirmatory/confirmatory_benchmark_results.csv) (480 Rows)  
**Primary Figure:** [`audit/confirmatory/confirmatory_benchmark_results.png`](file:///Users/soumil/Desktop/SciFair2026-27/audit/confirmatory/confirmatory_benchmark_results.png)  

---

## 1. Execution Reconciliation & Protocol Conformance

The pre-registered $N = 40$ confirmatory benchmark was executed in full compliance with [`audit/phase5c/reconciliation/confirmatory_analysis_plan.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/reconciliation/confirmatory_analysis_plan.md).

### 1.1 Factorial Balance & Row Count Verification
$$\text{Total Expected Rows} = 40 \text{ Trial Seeds} \times 2 \text{ Circuits} \times 2 \text{ Severities} \times 3 \text{ Modes} = \mathbf{480 \text{ Rows}}$$

| Experimental Factor | Protocol Specification | Observed Dataset Count | Audit Status |
| :--- | :---: | :---: | :---: |
| **Total Rows** | 480 | 480 | **PASS (100% Reconciled)** |
| **Independent Seeds ($N$)** | 40 (Seeds 1–40) | 40 unique seeds ($1 \dots 40$) | **PASS** |
| **Circuit Balance** | 240 GHZ, 240 QFT | 240 GHZ, 240 QFT | **PASS** |
| **Severity Balance** | 240 Mild, 240 Severe | 240 Mild, 240 Severe | **PASS** |
| **Mode Balance** | 160 Random, 160 Targeted IBM, 160 Targeted Custom | 160, 160, 160 | **PASS** |
| **Missing Values** | 0 | 0 across all 23 columns | **PASS** |
| **Excluded / Retried Runs** | 0 | 0 | **PASS** |
| **ZNE Model Convergence** | 100% | 480 / 480 ($100\%$) | **PASS** |

---

## 2. Environment Invariants & Integrity Checksums

- **Git Commit HEAD:** `2a31ee938e5dd45c3806aa56c40e66b1f14ba2ad`
- **Telemetry Dataset SHA-256 Checksum:**  
  `5e1f50a07471a8b55290316b7a9fcafe7da2ae1945182afb7f1685c4efeadfac` (Verified exact match).
- **Physical Emulator Topology:** Idealized 12x13 2D Cartesian grid emulator (156 qubits, maximum out-degree 4).
- **Execution Isolation:** All outputs written exclusively to `audit/confirmatory/`. Zero modifications made to historical Phase 4, Phase 5A, 5B, or 5C artifacts.

---

## 3. ZNE Model Fitting & Overshoot Audit

1. **Prespecified Constrained Monotonic Exponential ($E(s) = A e^{-\alpha s}$, $0 \le A \le 1.0, \alpha \ge 0.0$):**
   - **Fit Convergence Rate:** **$100.0\%$** ($480 / 480$ trials converged without optimization exception).
   - **Physical Bound Compliance:** $0$ rows exceeded $1.0$; $0$ rows below $0.0$.
   - **Silent Estimator Substitution:** $0$ rows substituted with linear or unconstrained models.
2. **Unconstrained Richardson Polynomial (Degree 2 Comparator):**
   - **IBM Richardson Overshoot Rate ($> 1.0$):** **$32.9\%$** ($158 / 480$ rows).
   - **L1 Richardson Overshoot Rate ($> 1.0$):** **$33.1\%$** ($159 / 480$ rows).
   - Fully confirms why unconstrained polynomial extrapolation is physically invalid for density matrix expectations.
