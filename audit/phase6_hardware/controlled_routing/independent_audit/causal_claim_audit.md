# Phase 6B: Causal Claims & Subgroup Reconciliation Audit

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.
## Disentangling Direct Evidence, Residual Inference, and Equivalence

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Document:** Deliverable 4 — Causal Claim & Subgroup Reconciliation Audit  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Audit Date:** October 12, 2026  
**Target Hardware:** IBM `ibm_marrakesh` (156-qubit Heron r2 Target)  
**Status:** **AUDIT COMPLETE — CAUSAL CLAIMS BOUNDED & RECONCILED**  

---

## 1. Subgroup Reconciliation: Divergent vs Negative-Control Units

### 1.1 The Routing Divergence Nuance:
During the pass audit, an important nuance was identified between **raw router swap history** and **compiled physical circuit hashes**:

1. **Unoptimized Router History ($K = 7$ Divergent Units):**
   In the raw beam search routing output, 7 units generated differing swap histories between Arm B and Arm C:
   - `ghz_3q_sector2_beta`: B swapped `[(16, 23)]`, C swapped `[(22, 23)]`.
   - `ghz_5q_sector1_alpha`: B swapped `[(6, 7), (7, 17), (6, 7)]`, C swapped `[(7, 8), (7, 17), (6, 7)]`.
   - `ghz_5q_sector2_beta`: B swapped `[(16, 23), (23, 24), (16, 23)]`, C swapped `[(22, 23), (3, 16), (23, 24)]`.
   - `qft_3q_sector2_beta`: B swapped `[(16, 23)]`, C swapped `[(22, 23)]`.
   - `qft_4q_sector1_alpha`: B swapped `[(6, 7), (7, 8)]`, C swapped `[(6, 7), (7, 17)]`.
   - `qft_5q_sector1_alpha`: B swapped `[(8, 9), (6, 7), (8, 9), (5, 6), (7, 8), (6, 7)]`, C swapped `[(6, 7), (5, 6), (7, 8), (6, 7)]`.
   - `qft_5q_sector2_beta`: B swapped `[(16, 23), (3, 16), (22, 23), (16, 23)]`, C swapped `[(16, 23), (3, 16), (22, 23), (23, 24)]`.
2. **Peephole Optimization Cancellation in `qft_5q_sector1_alpha`:**
   In `qft_5q_sector1_alpha`, Arm B routed out to auxiliary physical qubit 9 and immediately back: `(8, 9)` followed by `(8, 9)`. Downstream peephole cancellation (`_optimize_peephole`) recognized that two consecutive identical SWAPs cancel to the identity. After cancellation, Arm B reduced to the exact same 4 SWAPs as Arm C, resulting in **identical compiled OpenQASM circuits** (`compiled_sha256 = 952c63db...`).
3. **Physical Compiled Circuit Reality:**
   - **Compiled Divergent Units:** Exactly **$K = 6$ units**.
   - **Compiled Identical Units:** Exactly **$K = 6$ units**.

### 1.2 Subgroup Contrast Evaluation:

| Subgroup Classification | Unit Count | Mean $\Delta_{B-C} \pm \text{SEM}$ | Paired $t$-test ($p_{\text{1-sided}}$) | Wilcoxon Signed-Rank ($p_{\text{1-sided}}$) | Interpretation |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Compiled Divergent Subset** | $K = 6$ | $-0.0062 \pm 0.0071$ | $t = -0.871 \, (p = 0.788)$ | $W = 6.0 \, (p = 0.8438)$ | No positive routing effect |
| **History Divergent Subset** (incl. QFT-5 Alpha) | $K = 7$ | $-0.0047 \pm 0.0061$ | $t = -0.773 \, (p = 0.767)$ | $W = 10.0 \, (p = 0.7734)$ | No positive routing effect |
| **Compiled Identical Subset** | $K = 6$ | $-0.0011 \pm 0.0056$ | $t = -0.195 \, (p = 0.573)$ | $W = 9.0 \, (p = 0.6562)$ | Empirically zero baseline |

#### Crucial Subgroup Precaution:
A non-significant test in the divergent subgroup ($p = 0.84$) must **never be cited as proof of zero effect**. The divergent sample size ($K = 6$) has limited power to detect subtle differences ($< 1\%$). However, the fact that the point estimate is negative ($-0.62\%$) empirically refutes the hypothesis of a large positive routing benefit.

---

## 2. Audit of Causal Claims: The Three Fundamental Distinctions

A rigorous audit requires separating three distinct propositions that are easily conflated:

```
[Claim 1: No Demonstrated Positive Routing Effect]   ---> CONFIRMED (Directly tested & failed to reject H0)
[Claim 2: Evidence of Equivalence]                   ---> NOT ESTABLISHED (Absence of evidence ≠ evidence of absence)
[Claim 3: Placement Causes the End-to-End Gain]     ---> INFERRED BY ELIMINATION (Not directly manipulated in Phase 6B)
```

---

### Claim 1: No Demonstrated Positive Routing Effect
- **Definition:** Under the tested subgraphs, logical workloads, and calibration state, Arm B did not achieve a statistically significant improvement in fidelity over Arm C.
- **Empirical Evidence:**
  - Observed mean difference: $\bar{\Delta}_{B-C} = -0.0037 \pm 0.0044$ ($-0.37\%$).
  - One-sided Wilcoxon test: $p = 0.8098$ (Directional hypothesis $H_1: \Delta > 0$ fails).
  - 95% BCa Confidence Interval: $[-0.0123, +0.0041]$.
  - The preregistered practical threshold ($\Delta_{\text{thresh}} = +0.020$) was not reached in any pooled or subgroup metric.
- **Auditor Determination:** **CONFIRMED**. The experiment directly identified and tested the routing intervention; the data provides robust evidence that calibration-aware routing did not produce a positive effect.

---

### Claim 2: Evidence of Equivalence
- **Definition:** Arm B and Arm C produce practically identical output fidelity within a tight tolerance band $[-\delta, +\delta]$.
- **Methodological Evaluation:**
  - A failure to reject the null hypothesis ($p = 0.81$) does **not** prove the null.
  - Formally establishing equivalence requires a **Two One-Sided Tests (TOST)** procedure against a preregistered equivalence margin $\delta_{\text{equiv}}$ (e.g. $\pm 0.010$).
  - No equivalence margin or TOST procedure was prespecified in the Phase 6B preregistration.
  - While the 95% BCa confidence interval $[-1.23\%, +0.41\%]$ bounds any potential positive effect to $< 0.41\%$, the negative tail extends to $-1.23\%$.
- **Auditor Determination:** **LIMITATION / NOT ESTABLISHED**. The study establishes *no demonstrated benefit*, but cannot formally claim *statistical equivalence*.

---

### Claim 3: Placement Causes the End-to-End Advantage
- **Definition:** The large advantage observed in the Phase 6 pilot was causally driven by the initial placement pass, rather than routing heuristics.
- **Methodological Evaluation:**
  - In Phase 6 (pilot), Arm B beat Arm C when both placement and routing were varied.
  - In Phase 6B, when placement was held constant, Arm B did not beat Arm C.
  - It is scientifically compelling to infer that "placement must therefore be the true cause of the advantage."
  - **However, Phase 6B did NOT experimentally manipulate placement.** Placement was held fixed at two specific preselected sectors; it was not randomized or factorially varied (e.g., Good Placement vs. Bad Placement under fixed routing).
  - Attribution to placement is an **inference by elimination** (residual attribution), not a direct experimental identification.
  - Other co-occurring factors (e.g. placement-routing interaction, different Qiskit transpilation levels in Arm A) cannot be formally ruled out by Phase 6B alone.
- **Auditor Determination:** **LIMITATION / INFERRED BY ELIMINATION, NOT DIRECTLY IDENTIFIED**. Placement is the primary *hypothesized* driver, but proving placement causation requires a direct placement ablation experiment.

---

## 3. Comparison with Original Phase 6 Pilot

| Experimental Dimension | Phase 6 Hardware Pilot | Phase 6B Controlled Routing Ablation |
| :--- | :--- | :--- |
| **Research Question** | End-to-end composite compiler performance | Causal isolation of routing cost objective |
| **Placement Control** | **Uncontrolled** (Arm B picked best qubits, Arm C picked topology) | **Strictly Fixed** (Identical initial layout across all arms) |
| **Coupling Subgraphs** | Distinct physical qubits across arms ($T_1 \approx 250\,\mu\text{s}$ vs $140\,\mu\text{s}$) | Identical physical qubits across arms ($T_1$ held constant) |
| **Experimental Units** | 6 workloads ($N = 6$) | 12 matched units ($2 \text{ sectors} \times 6 \text{ workloads}$) |
| **Observed Arm B vs Arm C** | Large positive advantage for Arm B | Indistinguishable / slightly negative ($\bar{\Delta} = -0.37\%$) |
| **Valid Conclusion** | L1 end-to-end compiler beats baseline | Routing heuristics alone provide no benefit on fixed subgraphs |

---

## 4. Auditor Final Verdict on Causal Attribution

1. **Directly Supported Claim:** The data directly refutes the hypothesis that calibration-aware routing produces a positive fidelity boost on compact heavy-hex subgraphs ($\Delta_{B-C} \le 0$).
2. **Unsupported Overreach:** The claim that "placement is proven to be the sole cause of compiler advantage" exceeds what Phase 6B experimentally identified. Placement must be reported as the primary residual explanation, requiring future direct placement-ablation trials to establish formal causality.
