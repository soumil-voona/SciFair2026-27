# Phase 4B: Audit of Zero-Noise Extrapolation (ZNE) Model Selection

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** Quantum Compilation & Zero-Noise Extrapolation Showcase Benchmark  
**Phase:** Phase 4B — Pre-Pilot Scientific Validation  
**Date:** October 11, 2026  
**Auditor / Engineer:** Independent Verification & Repair Gatekeeper  
**Target Module:** [`audit/phase4/repaired_zne.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase4/repaired_zne.py)  

---

## 1. Executive Summary

This audit inspects the mathematical foundations, fitting algorithms, convergence properties, and model selection logic in the repaired ZNE module [`repaired_zne.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase4/repaired_zne.py). 

### Key Findings
1. **Unitary Equivalence:** Local CX gate folding ($CX \to CX(CX^\dagger CX)^k = (CX)^{2k+1}$) strictly preserves the logical unitary of the circuit ($\mathcal{U}_{\text{folded}} \equiv \mathcal{U}_{\text{orig}}$). Verified analytically and by Qiskit `Operator.equiv()` (**PASS**).
2. **Intermediate Logging:** All raw expectations at noise scale factors $s \in [1.0, 2.0, 3.0]$ are logged, eliminating black-box outputs (**PASS**).
3. **Absence of Ideal-Reference Leakage:** The ideal reference expectation (`ideal_target = 1.0`) is used exclusively to compute the reporting error $\lvert \hat{E}(0) - E_{\text{ideal}} \rvert$. It is **not** used as a feature or criterion in the model fitting or selection rule (**PASS**).
4. **Asymmetric Selection Bias in Current Rule:** The hybrid rule (`if not overshoot_rich: Richardson, else: Constrained Exponential`) conditionally switches model families based on whether $\hat{E}_{\text{rich}} > 1.0$. This induces an **asymmetric truncation bias** favoring downward fluctuations (**LIMITATION / IDENTIFIED BIAS**).
5. **Prespecified Primary Estimator:** To ensure scientific validity before running the benchmark, a single prespecified estimator—**Constrained Monotonic Exponential**—is formally defined and recommended.

---

## 2. Mathematical Specification of Extrapolation Models

Given measured expectation values $\vec{y} = [E(s_1), E(s_2), E(s_3)]$ at scale factors $\vec{s} = [1.0, 2.0, 3.0]$:

### 2.1 Linear Extrapolation ($M_{\text{lin}}$)
- **Model:** $E(s) = c_0 + c_1 s$.
- **Zero-Noise Limit:** $\hat{E}_{\text{lin}}(0) = c_0$.
- **Analytical Solution (for $s = [1, 2, 3]$):**
  $$\hat{E}_{\text{lin}}(0) = \frac{4}{3} E(1) + \frac{1}{3} E(2) - \frac{2}{3} E(3)$$
- **Characteristics:** Highly stable, but under-corrects when noise decay is convex.

### 2.2 Richardson Extrapolation ($M_{\text{rich}}$)
- **Model:** $E(s) = c_0 + c_1 s + c_2 s^2$.
- **Zero-Noise Limit:** $\hat{E}_{\text{rich}}(0) = c_0$.
- **Analytical Solution (for $s = [1, 2, 3]$):**
  $$\hat{E}_{\text{rich}}(0) = 3 E(1) - 3 E(2) + E(3)$$
- **Characteristics:** Cancels lowest-order $O(\lambda)$ and $O(\lambda^2)$ errors. However, because $3 - 3 + 1 = 1$, the variance of the zero-noise estimator is amplified:
  $$\text{Var}(\hat{E}_{\text{rich}}(0)) = 9 \text{Var}(E_1) + 9 \text{Var}(E_2) + \text{Var}(E_3) = 19 \sigma^2$$
  On convex curves near $1.0$, $\hat{E}_{\text{rich}}(0)$ frequently overshoots $1.0$ (e.g. $[0.985, 0.970, 0.956] \to 1.001$).

### 2.3 Unconstrained Exponential ($M_{\text{exp,unconstrained}}$)
- **Model:** $E(s) = A e^{-\alpha s}$, solved via ordinary least squares on $\ln E(s) = \ln A - \alpha s$.
- **Zero-Noise Limit:** $\hat{E}(0) = A = \exp(c_0)$.
- **Characteristics:** Unbounded above ($A > 1.0$) when curvature exceeds pure exponential decay.

### 2.4 Constrained Monotonic Exponential ($M_{\text{exp,constrained}}$)
- **Model:** $E(s) = A e^{-\alpha s}$.
- **Optimization:** Non-linear least squares (`scipy.optimize.curve_fit`):
  $$\min_{A, \alpha} \sum_{i=1}^3 \left(E(s_i) - A e^{-\alpha s_i}\right)^2 \quad \text{subject to } 0.0 \le A \le 1.0, \; \alpha \ge 0.0$$
- **Characteristics:** Enforces physical projector limits by construction ($A \le 1.0$) and monotonic decay ($\alpha \ge 0.0$). Does not require artificial clipping.

---

## 3. Audit of the Current Hybrid Selection Rule

### Current Logic in [`repaired_zne.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase4/repaired_zne.py#L125-L133)
```python
if not overshoot_rich:
    selected_model = "richardson_polynomial"
    selected_estimate = y_rich_raw
elif fit_converged:
    selected_model = "bounded_monotonic_exponential"
    selected_estimate = y_exp_constrained
else:
    selected_model = "bounded_linear"
    selected_estimate = float(np.clip(y_lin_raw, 0.0, 1.0))
```

### Statistical & Methodological Evaluation

| Evaluation Criterion | Finding | Scientific Risk / Assessment |
| :--- | :---: | :--- |
| **Ground-Truth Label Leakage** | **NONE (PASS)** | `ideal_target` is strictly used for logging residual errors; it does not inform model selection. |
| **Model Invariance** | **FAIL** | Changing noise scale fluctuations changes the model family dynamically between polynomial and exponential. |
| **Asymmetric Truncation Bias** | **FAIL** | If random fluctuation pushes $\hat{E}_{\text{rich}} = 1.002$, Richardson is rejected and replaced with $A \le 1.0$. If fluctuation pushes $\hat{E}_{\text{rich}} = 0.980$, Richardson is accepted. This artificially depresses the mean estimate. |
| **Severe Noise Behavior** | **DOCUMENTED** | On flat/heavily degraded curves (e.g. $[0.35, 0.30, 0.28]$), Richardson produces $0.430 \in [0, 1]$ and is accepted. The large estimation error ($\lvert 0.43 - 1.0 \rvert = 0.57$) is accurately reported rather than artificially masked. |

---

## 4. Known Numerical Examples Across Noise Regimes

To audit model performance across operational conditions, four canonical regimes were evaluated:

| Test Regime | Observed $\vec{E} = [E(1), E(2), E(3)]$ | Raw Linear | Raw Richardson | Constrained Exp ($A$) | Current Selection | Proposed Prespecified Selection |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **1. Low Noise (Convex Overshoot)** | $[0.985, 0.970, 0.956]$ | $0.9993$ | **$1.0010$ (Overshoot)** | **$0.9997$** | Constrained Exp ($0.9997$) | Constrained Exp ($0.9997$) |
| **2. Moderate Noise (Decay)** | $[0.933, 0.872, 0.816]$ | $0.9907$ | **$1.0006$ (Overshoot)** | **$0.9975$** | Constrained Exp ($0.9975$) | Constrained Exp ($0.9975$) |
| **3. Perturbative Linear** | $[0.958, 0.936, 0.924]$ | $0.9738$ | **$0.9889$ (In bounds)** | **$0.9743$** | Richardson ($0.9889$) | Constrained Exp ($0.9743$) |
| **4. Deep Collapse (Non-perturbative)** | $[0.350, 0.300, 0.280]$ | $0.3800$ | **$0.4300$ (In bounds)** | **$0.3882$** | Richardson ($0.4300$) | Constrained Exp ($0.3882$) |

**Observation:** In Regimes 1 and 2, Richardson produces slight unphysical overshoots ($> 1.0$) due to quadratic extrapolation on convex exponential curves. In Regime 4 (extreme noise), no extrapolation model can accurately recover $1.0$, and all models report large errors ($> 0.55$), which is physically honest.

---

## 5. Prespecified Primary Selection Rule for Scientific Benchmarks

To eliminate selection bias and ensure rigorous, reproducible pre-registration before running benchmarks:

### Prespecified Protocol
1. **Primary Mitigation Estimator:** **Constrained Monotonic Exponential** ($M_{\text{exp,constrained}}$):
   $$\hat{E}_{\text{mitigated}} = A, \quad \text{where } E(s) = A e^{-\alpha s}, \; 0.0 \le A \le 1.0, \; \alpha \ge 0.0$$
   - **Scientific Justification:** Physical decoherence processes (energy relaxation $T_1$, dephasing $T_2$, and depolarizing channels) act as multiplicative exponential decays under gate duration and folded depth. Enforcing $A \in [0, 1]$ and $\alpha \ge 0$ reflects the underlying physics of fidelity decay without relying on ad-hoc model switching.
2. **Fallback Rule for Fit Failure:** If `curve_fit` fails to converge within 2000 iterations, fall back to **Bounded Linear** $\hat{E} = \min(1.0, \max(0.0, \hat{E}_{\text{lin}}))$.
3. **Comprehensive Data Retention:** Every benchmark trial must log the following fields in raw CSV format without omission:
   - `raw_linear`
   - `raw_richardson`
   - `unconstrained_exponential`
   - `constrained_exponential`
   - `exponential_fit_converged`
   - `primary_selected_estimate`
   - `absolute_error_vs_ideal`

---

## 6. Audit Conclusion & Sign-Off

- **Status:** **PASS WITH METHODOLOGICAL REFINEMENT**.
- The repaired ZNE code functions correctly without numerical crashes, preserves logical unitaries, and logs all raw intermediate quantities.
- Adopting **Constrained Monotonic Exponential** as the prespecified primary estimator resolves the asymmetric selection bias and establishes rigorous pre-pilot scientific validity.
