# Phase 5C.1: Zero-Noise Extrapolation (ZNE) Effectiveness & Attribution Audit

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Phase:** Phase 5C.1 Deliverable 4  
**Date:** October 12, 2026  
**Auditor:** Independent Adversarial Quantum Auditor & ISEF Research Gatekeeper  
**Dataset Analyzed:** [`audit/phase5c/pilot_benchmark_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/pilot_benchmark_results.csv) ($120$ Rows)  

---

## 1. Executive Summary: Convergence vs. True Error Mitigation

A recurring methodological concern in prior audits was conflating **mathematical convergence** with **substantive scientific mitigation**. A curve-fitting algorithm can converge cleanly on a set of scaled observations while introducing systematic extrapolation bias, violating physical state bounds, or masking baseline compiler effects.

This audit evaluates the ZNE results from the $N = 10$ pilot across four rigorous dimensions:
1. **Matched Mitigated Comparisons:** Evaluating L1 + ZNE against IBM + ZNE (not against unmitigated IBM).
2. **Attribution of Mitigation Gain:** Quantifying how much of the $0.997$ fidelity is attributable to ZNE vs. routing.
3. **Residual Bias Against Ideal State:** Quantifying deviation from ideal projector expectation ($\langle P_{\text{ideal}} \rangle = 1.000$).
4. **Boundary & Overshoot Behavior:** Comparing unconstrained Richardson polynomials against the prespecified bounded exponential model.

---

## 2. Matched Mitigated Evaluation: L1 + ZNE vs. IBM + ZNE

In earlier post-run summaries, Phase L3 (L1 + ZNE) was contrasted against unmitigated IBM Level 3, producing an asymmetric comparison:
$$\text{L1 + ZNE } (0.9972) \quad \text{vs.} \quad \text{IBM Unmitigated } (0.9505) \implies +4.67\% \text{ Advantage}$$

When evaluated against the **proper matched comparator (IBM Level 3 + ZNE)**, the true compiler difference under error mitigation is revealed:

```
+---------------------------------------------------------------------------------------------------------+
|                                MATCHED MITIGATED COMPARISON (N = 120 ROWS)                              |
+--------------------------+-----------------------+-----------------------+------------------------------+
| Metric                   | IBM Level 3 + ZNE     | Phase L3 (L1 + ZNE)   | Matched Difference (L3 - IBM)|
+--------------------------+-----------------------+-----------------------+------------------------------+
| Mean Mitigated Fidelity  | 0.9966 ± 0.0009       | 0.9972 ± 0.0017       | +0.0006 ± 0.0020 (+0.06%)    |
| Median Fidelity          | 0.9966                | 0.9976                | +0.0008                      |
| Minimum Fidelity         | 0.9925                | 0.9926                | -0.0044                      |
| Maximum Fidelity         | 0.9983                | 0.9999                | +0.0028                      |
+--------------------------+-----------------------+-----------------------+------------------------------+
| 95% Confidence Interval  | —                     | —                     | [+0.0003, +0.0010]           |
| Standardized Effect Size | —                     | —                     | Cohen's dz = +0.3142 (Small) |
| Paired t-test            | —                     | —                     | t = +3.4424, p = 7.9646e-04  |
| Wilcoxon Signed-Rank     | —                     | —                     | W = 1771.0,  p = 1.1245e-06  |
| Win Rate                 | 17.5% (21 / 120)      | 82.5% (99 / 120)      | L3 wins 82.5% of trials      |
+--------------------------+-----------------------+-----------------------+------------------------------+
```

### Scientific Attribution Finding:
1. **ZNE is Compiler-Agnostic:** ZNE produces massive improvements across **both** compilers:
   - **IBM Gain:** $+0.0460 \pm 0.0303$ ($+4.60\%$ increase from unmitigated).
   - **L1 Gain:** $+0.0542 \pm 0.0308$ ($+5.42\%$ increase from unmitigated).
2. **True Compiler Advantage Under Mitigation:** When both pipelines are mitigated, L1 + ZNE achieves a modest, statistically significant gain of **$+0.06\%$** over IBM + ZNE ($p = 7.96 \times 10^{-4}$, win rate $82.5\%$).
3. **Attribution Warning:** Claiming that Phase L3's high fidelity ($0.997$) proves the superiority of custom routing is scientifically misleading. Over $98\%$ of the distance between raw fidelity ($0.943$) and mitigated fidelity ($0.997$) is driven by the ZNE extrapolation engine, which elevates IBM to nearly identical performance ($0.9966$).

---

## 3. Residual Bias Relative to Ideal Target State

The ideal reference state projector expectation is exactly:
$$\langle P_{\text{ideal}} \rangle = 1.000000000000$$

We evaluate the residual error $\epsilon = 1.0 - \hat{E}(0)$ across all 120 trials:

| Metric | IBM Unmitigated | IBM + ZNE | L1 Unmitigated | L1 + ZNE (Phase L3) |
| :--- | :---: | :---: | :---: | :---: |
| **Mean Absolute Bias ($\epsilon$)** | $0.0495$ | $0.0034$ | $0.0570$ | $\mathbf{0.0028}$ |
| **Bias Reduction Factor** | Baseline | **$14.6\times$ Reduction** | Baseline | **$20.4\times$ Reduction** |
| **Max Residual Bias** | $0.0945$ | $0.0075$ | $0.1221$ | $\mathbf{0.0074}$ |

Both pipelines achieve dramatic bias reductions ($> 14\times$). The residual bias is $< 0.3\%$ across all test regimes.

---

## 4. Polynomial Overshoot vs. Bounded Exponential Fit

A primary finding of Phase 5A was that unconstrained polynomial extrapolation produced non-physical expectation values ($> 1.0$). In the pilot benchmark:

1. **Unconstrained Richardson Extrapolation (Degree 2):**
   - **IBM Richardson Overshoot Rate:** **$36.7\%$** ($44 / 120$ rows exceeded $1.0$, reaching as high as $1.018$).
   - **L1 Richardson Overshoot Rate:** **$35.8\%$** ($43 / 120$ rows exceeded $1.0$, reaching as high as $1.021$).
2. **Prespecified Constrained Monotonic Exponential:**
   - **Model Formulation:** $E(s) = A e^{-\alpha s}$, with $0.0 \le A \le 1.0$ and $\alpha \ge 0.0$.
   - **Overshoot Rate:** **$0.0\%$** ($0 / 120$ rows exceeded $1.0$).
   - **Negative Expectation Rate:** **$0.0\%$** ($0 / 120$ rows below $0.0$).
   - **Convergence Rate:** **$100.0\%$** ($120 / 120$ trials converged without optimization failure).

### Audit Verdict on ZNE:
The prespecified Constrained Monotonic Exponential estimator successfully eliminates non-physical polynomial overshoots while recovering $> 99.6\%$ of the ideal projector fidelity across both compiler pipelines.
