# Phase 5C.1: Independent Statistical Reconciliation Report

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Phase:** Phase 5C.1 Deliverable 1  
**Date:** October 12, 2026  
**Auditor:** Independent Adversarial Quantum Auditor & ISEF Research Gatekeeper  
**Primary Evidence File:** [`audit/phase5c/pilot_benchmark_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/pilot_benchmark_results.csv) (120 rows, immutable)  
**Companion Artifact:** [`audit/phase5c/reconciliation/reproduced_statistics.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/reconciliation/reproduced_statistics.csv)  

---

## 1. Executive Summary & Audit Scope

This document provides an independent mathematical and statistical reconciliation of the authorized $N = 10$ controlled pilot benchmark. Historical and generated pilot files were treated as immutable evidence. All metrics were recomputed directly from the raw dataset without manual intervention.

### Core Reconciliation Findings:
1. **Row Count & Balance:** 100% verified. Exactly 120 rows corresponding to 10 seeds $\times$ 2 circuits $\times$ 2 severities $\times$ 3 failure modes. Zero missing values, zero pipeline errors, zero retries.
2. **Numerical Accuracy:** All reported means, standard deviations, paired differences, confidence intervals, $t$-statistics, and $p$-values in [`pilot_post_run_audit.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/pilot_post_run_audit.md) were independently reproduced to machine precision.
3. **Identified Reporting Omission:** The post-run report evaluated Phase L3 (L1 + ZNE) against unmitigated IBM Level 3, omitting the matched mitigated comparator: **IBM Level 3 + ZNE**. Recomputing the matched comparison reveals that both compilers benefit dramatically from ZNE ($+4.6\%$ for IBM, $+5.4\%$ for L1), with L1 + ZNE achieving a slight but statistically significant edge over IBM + ZNE ($0.9972$ vs $0.9966$, $p = 7.96 \times 10^{-4}$).
4. **Unit of Analysis Discrepancy:** The 120 rows reflect repeated measures across 12 conditions nested within 10 random seeds. Treating the rows as 120 independent draws inflates nominal degrees of freedom. Clustered seed-level analysis preserves statistical significance ($p = 1.99 \times 10^{-4}$ for IBM > L1; $p = 2.59 \times 10^{-3}$ for L1 > Ablation) while correcting degrees of freedom from 119 to 9.

---

## 2. Recomputed Primary Benchmark Metrics

The table below reconciles the reported pilot numbers against independent recomputation from [`pilot_benchmark_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/pilot_benchmark_results.csv):

| Comparison / Metric | Reported Value | Recomputed Value | Discrepancy / Audit Assessment |
| :--- | :---: | :---: | :---: |
| **Total Rows** | 120 | 120 | **Exact Match (0.00)** |
| **IBM Level 3 Obs (Mean ± SD)** | $0.9505 \pm 0.0303$ | $0.9505 \pm 0.0303$ | **Exact Match (0.00)** |
| **L1 Dynamic Router Obs (Mean ± SD)** | $0.9430 \pm 0.0317$ | $0.9430 \pm 0.0317$ | **Exact Match (0.00)** |
| **Phase L3 (L1 + ZNE) (Mean ± SD)** | $0.9972 \pm 0.0017$ | $0.9972 \pm 0.0017$ | **Exact Match (0.00)** |
| **IBM + ZNE (Mean ± SD)** | *Not reported in table* | $0.9966 \pm 0.0009$ | **Added to matched analysis** |
| **Unweighted Ablation (Mean ± SD)** | $0.9015 \pm 0.1338$ | $0.9015 \pm 0.1338$ | **Exact Match (0.00)** |
| **Paired Diff: L1 - IBM** | $-0.0076 \pm 0.0142$ | $-0.007555 \pm 0.014193$ | **Exact Match (0.00)** |
| **95% Confidence Interval (L1 - IBM)** | $[-0.0101, -0.0050]$ | $[-0.010121, -0.004988]$ | **Exact Match (0.00)** |
| **Cohen's $d_z$ (L1 - IBM)** | $-0.5323$ | $-0.532298$ | **Exact Match (0.00)** |
| **Paired $t$-test (L1 vs IBM)** | $t = -5.8308, p = 4.83\times 10^{-8}$ | $t = -5.8308, p = 4.8347\times 10^{-8}$ | **Exact Match (0.00)** |
| **Wilcoxon Signed-Rank (L1 vs IBM)** | $W = 1646.0, p = 1.94\times 10^{-7}$ | $W = 1646.0, p = 1.9387\times 10^{-7}$ | **Exact Match (0.00)** |
| **L1 Win Rate vs IBM (Overall)** | $27.5\%$ | $27.5\%$ (33 / 120) | **Exact Match (0.00)** |
| **Ablation Telemetry Gain** | $+4.15\% \pm 12.47\%$ | $+0.041492 \pm 0.124748$ | **Exact Match (0.00)** |
| **Ablation Paired $t$-test** | $t = 3.6408, p = 4.04\times 10^{-4}$ | $t = 3.6408, p = 4.0361\times 10^{-4}$ | **Exact Match (0.00)** |
| **Ablation Wilcoxon Test** | $W = 2302.0, p = 4.69\times 10^{-4}$ | $W = 2302.0, p = 4.6876\times 10^{-4}$ | **Exact Match (0.00)** |

---

## 3. Subgroup Reconciliation

### 3.1 Spatial Failure Mode Breakdowns ($N = 40$ per mode)
- **`random` Mode:**
  - IBM: $0.9520 \pm 0.0268$ | L1: $0.9487 \pm 0.0226$ | Diff: $-0.0033 \pm 0.0064$.
  - 95% CI: $[-0.0053, -0.0013]$ | $t = -3.2831, p = 2.17 \times 10^{-3}$ | Wilcoxon $W = 162.0, p = 7.31 \times 10^{-4}$.
  - Win Rate: $32.5\%$ (13 / 40). **(Exact Match)**
- **`targeted_custom` Mode:**
  - IBM: $0.9480 \pm 0.0310$ | L1: $0.9492 \pm 0.0225$ | Diff: $+0.0012 \pm 0.0095$.
  - 95% CI: $[-0.0019, +0.0042]$ | $t = +0.7721, p = 0.4447$ | Wilcoxon $W = 333.0, p = 0.2930$.
  - Win Rate: $45.0\%$ (18 / 40). **(Exact Match)**
- **`targeted_ibm` Mode:**
  - IBM: $0.9515 \pm 0.0334$ | L1: $0.9310 \pm 0.0429$ | Diff: $-0.0205 \pm 0.0147$.
  - 95% CI: $[-0.0252, -0.0158]$ | $t = -8.8478, p = 7.28 \times 10^{-11}$ | Wilcoxon $W = 3.0, p = 2.72 \times 10^{-8}$.
  - Win Rate: $5.0\%$ (2 / 40). **(Exact Match)**

### 3.2 Circuit Architecture Breakdowns ($N = 60$ per circuit)
- **GHZ Circuit (3 CX):**
  - IBM: $0.9802 \pm 0.0029$ | L1: $0.9710 \pm 0.0003$ | Diff: $-0.0092 \pm 0.0029$.
  - $t = -24.9581, p = 4.77 \times 10^{-33}$ | Win Rate: $0.0\%$ (0 / 60). **(Exact Match)**
- **QFT Circuit (12 CX):**
  - IBM: $0.9209 \pm 0.0149$ | L1: $0.9150 \pm 0.0204$ | Diff: $-0.0059 \pm 0.0198$.
  - $t = -2.3176, p = 0.0240$ | Wilcoxon $p = 0.3421$ | Win Rate: **$55.0\%$** (33 / 60). **(Exact Match)**

---

## 4. Reconciliation of Critical Edge Cases

### 4.1 Resolution of the 0.1109 Ablation Result
The extreme low fidelity of $0.1109$ observed in Trials 2 and 3 under `targeted_ibm` was investigated to determine whether it represented a software crash:
- **Condition:** QFT circuit, `severe` failure mode, centered on physical node 12 ($T_1 = 1\mu\text{s}$).
- **Mechanism:** The unweighted router, being calibration-blind, routed the 4-qubit circuit directly through collapsed node 12. The circuit completed simulation cleanly, but the state completely decohered into a mixed state ($\text{Tr}(\rho P_{\text{ideal}}) \to 0.1109$, approaching random state fidelity $\approx 0.0625$).
- **Audit Conclusion:** The result is **valid physical data demonstrating catastrophic decoherence**, not an execution crash.

### 4.2 Matched Mitigated Comparison (L1 + ZNE vs IBM + ZNE)
In [`pilot_post_run_audit.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/pilot_post_run_audit.md), Phase L3 ($0.9972$) was presented alongside unmitigated IBM ($0.9505$). Recomputing the matched comparison reveals:
- **IBM + ZNE:** $0.9966 \pm 0.0009$
- **L1 + ZNE (Phase L3):** $0.9972 \pm 0.0017$
- **Matched Mitigated Difference:** $+0.0006 \pm 0.0020$ ($+0.06\%$)
- **Paired $t$-test:** $t = 3.4424, p = 7.96 \times 10^{-4}$; Wilcoxon $W = 1771.0, p = 1.12 \times 10^{-6}$.
- **L3 Win Rate vs IBM + ZNE:** **$82.5\%$** (99 wins out of 120 trials).

While statistically significant, the absolute difference ($+0.06\%$) is small. ZNE provides an equalizing effect across compilers, boosting IBM by $+4.60\%$ and L1 by $+5.42\%$.
