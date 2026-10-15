# Phase 5C.1: Experimental Unit, Clustering, & Dependence Audit

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Phase:** Phase 5C.1 Deliverable 3  
**Date:** October 12, 2026  
**Auditor:** Independent Adversarial Quantum Auditor & ISEF Research Gatekeeper  
**Dataset Analyzed:** [`audit/phase5c/pilot_benchmark_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/pilot_benchmark_results.csv) ($120$ Rows)  

---

## 1. Executive Problem Statement: What is the Experimental Unit?

A fundamental requirement of statistical rigor is ensuring that hypothesis tests, effect sizes, and confidence intervals reflect the true **independent experimental unit** rather than treating repeated measurements from nested experimental conditions as independent statistical draws.

In earlier reporting ([`audit/phase5c/pilot_post_run_audit.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/pilot_post_run_audit.md)), standard paired $t$-tests and Wilcoxon signed-rank tests were computed across all **$120$ rows**, implicitly assuming $119$ degrees of freedom. This audit evaluates whether the 120 rows represent 120 independent trials or **12 repeated measures clustered within 10 random seeds**.

---

## 2. Parameter Flow & Randomization Architecture

Tracing the generation of experimental conditions in [`run_showcase_benchmark.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/run_showcase_benchmark.py#L66-L101):

```
+---------------------------------------------------------------------------------------------------+
| TRIAL SEED t in {1, 2, ..., 10}                                                                   |
|   ├── Circuit: ghz (deterministic structure)                                                      |
|   │     ├── Severity: mild                                                                        |
|   │     │     ├── Mode: random          --> Center chosen via global RNG (seed 2026)              |
|   │     │     ├── Mode: targeted_ibm    --> Center chosen via IBM baseline layout (seed_transp=t) |
|   │     │     └── Mode: targeted_custom --> Center chosen via L1 baseline layout                  |
|   │     └── Severity: severe                                                                      |
|   │           └── [Modes: random, targeted_ibm, targeted_custom]                                  |
|   └── Circuit: qft (deterministic structure)                                                      |
|         ├── Severity: mild   --> [Modes: random, targeted_ibm, targeted_custom]                   |
|         └── Severity: severe --> [Modes: random, targeted_ibm, targeted_custom]                   |
+---------------------------------------------------------------------------------------------------+
```

### Deterministic Seed Invariants:
1. **IBM Transpiler Seed:** In line 101, `qc_ibm = transpile(..., seed_transpiler=trial)`. For all 12 conditions within Trial $t$, the IBM stochastic heuristic begins from the identical transpiler seed.
2. **Circuit Logic:** For GHZ and QFT circuits, logical circuit generation is deterministic.
3. **Hardware Instance:** All conditions within Trial $t$ operate on the same base `hw` graph prior to regional perturbation, with exact snapshot restoration between runs.

### Conclusion on Independence:
The 120 rows are **not 120 independent experimental units**. The true independent experimental unit is the **Trial Seed ($N = 10$)**, within which 12 experimental conditions (2 circuits $\times$ 2 severities $\times$ 3 failure modes) are nested in a repeated-measures factorial block.

---

## 3. Clustered & Hierarchical Re-Analysis

To determine whether within-seed correlation artificially inflated the significance of earlier findings, we compute the **seed-aggregated cluster analysis**, collapsing the 12 crossed conditions within each seed into a single mean difference:
$$\bar{\Delta}_t = \frac{1}{12} \sum_{k=1}^{12} \left( M_{\text{L1}, t, k} - M_{\text{IBM}, t, k} \right), \quad t \in \{1, 2, \dots, 10\}$$

### 3.1 Cluster-Level Empirical Distribution ($N = 10$ Independent Seeds)
| Seed ID | IBM Mean Fidelity | L1 Mean Fidelity | Paired Seed Difference $\bar{\Delta}_t$ | Seed Win Status |
| :---: | :---: | :---: | :---: | :---: |
| **Seed 1** | $0.9472$ | $0.9470$ | $-0.0002$ | IBM > L1 |
| **Seed 2** | $0.9526$ | $0.9473$ | $-0.0053$ | IBM > L1 |
| **Seed 3** | $0.9542$ | $0.9473$ | $-0.0069$ | IBM > L1 |
| **Seed 4** | $0.9539$ | $0.9473$ | $-0.0066$ | IBM > L1 |
| **Seed 5** | $0.9570$ | $0.9473$ | $-0.0097$ | IBM > L1 |
| **Seed 6** | $0.9573$ | $0.9473$ | $-0.0100$ | IBM > L1 |
| **Seed 7** | $0.9522$ | $0.9473$ | $-0.0049$ | IBM > L1 |
| **Seed 8** | $0.9621$ | $0.9473$ | $-0.0148$ | IBM > L1 |
| **Seed 9** | $0.9581$ | $0.9473$ | $-0.0108$ | IBM > L1 |
| **Seed 10** | $0.9537$ | $0.9473$ | $-0.0064$ | IBM > L1 |

### 3.2 Comparison: Unpooled Row-Level vs. Cluster-Aggregated Analysis
| Analysis Level | Nominal $N$ | Degrees of Freedom | Mean Difference $\bar{\Delta}$ | 95% Confidence Interval | Test Statistic | $p$-value |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Row-Level (Unpooled)** | 120 | 119 | $-0.0076 \pm 0.0142$ | $[-0.0101, -0.0050]$ | $t = -5.8308$ | $p = 4.83 \times 10^{-8}$ |
| **Seed-Level (Cluster)** | **10** | **9** | $\mathbf{-0.0076 \pm 0.0040}$ | $\mathbf{[-0.0104, -0.0047]}$ | $\mathbf{t = -6.0144}$ | $\mathbf{p = 1.99 \times 10^{-4}}$ |

### 3.3 Key Audit Insights:
1. **Consistency Across Seeds:** In **10 out of 10 independent seeds**, the mean paired difference favored IBM Level 3. The non-parametric Wilcoxon test at the cluster level yields:
   $$W = 0.0, \quad p = 1.95 \times 10^{-3} \quad (10/10 \text{ negative differences})$$
2. **Robustness of the Primary Finding:** The finding that IBM Level 3 achieves higher unmitigated fidelity across the full benchmark is **not an artifact of pseudoreplication or a single anomalous seed**. It remains statistically significant at $p = 1.99 \times 10^{-4}$ under true cluster-level degrees of freedom ($\text{df} = 9$).
3. **Effect Size Adjustment:** At the row level, Cohen's $d_z = -0.5323$ (moderate). At the seed cluster level, because within-seed condition variance is averaged out, Cohen's $d_z = -1.9019$ (very large cluster-level consistency).

---

## 4. Clustered Analysis of Telemetry Value (L1 vs. Ablation)

We apply the same cluster aggregation to the telemetry ablation comparison ($M_{\text{L1}} - M_{\text{Ablation}}$):
- **Seed-Level Mean Gain:** $+0.0415 \pm 0.0317$ ($+4.15\%$).
- **Seed Cluster 95% CI:** $[+0.0188, +0.0642]$.
- **Cluster Paired $t$-test ($N = 10$):** $t = 4.1402, \quad \mathbf{p = 2.59 \times 10^{-3}}$.
- **Seed Win Rate:** **100.0%** (L1 beat Unweighted Ablation across all 10 seed clusters).

The claim that dynamic calibration telemetry protects against failure bursts is **fully confirmed under cluster-level inference ($p < 0.003$)**.

---

## 5. Statistical Requirements for Confirmatory Study ($N = 40$)

The pilot proves that $N = 10$ seed clusters are sufficient to establish coarse effects, but sub-regime interactions (e.g., QFT in specific failure modes) require greater statistical power.

For the upcoming confirmatory benchmark:
1. **Sample Size:** Increase from $N = 10$ to **$N = 40$ independent trial seeds** (yielding $480$ total rows).
2. **Inferential Framework:** The primary confirmatory analysis must report **Cluster-Robust Standard Errors (CRSE)** or a **Linear Mixed-Effects Model (LMM)** with random intercepts for `Trial`:
   $$\Delta_{i, t} = \beta_0 + u_t + \epsilon_{i, t}, \quad u_t \sim \mathcal{N}(0, \sigma_u^2)$$
   This explicitly accounts for the nested structure without inflating degrees of freedom.
