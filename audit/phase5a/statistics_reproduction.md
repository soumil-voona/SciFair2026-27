# Phase 5A: Statistical Reproduction and Headline Metric Verification

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Target Dataset:** [`audit/showcase/showcase_benchmark_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_benchmark_results.csv)  
**Report Under Audit:** [`audit/showcase/showcase_report.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_report.md)  
**Date:** October 11, 2026  
**Auditor:** Independent ISEF Quantum Gatekeeper  

---

## 1. Executive Summary

This audit independently recalculated all headline statistics directly from the 120 raw rows of [`showcase_benchmark_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_benchmark_results.csv) without manual editing.

### Key Reproduction Findings
1. **Means and Standard Deviations Reproduced:** The reported mean observables, standard deviations, and crash counts in the headline table match the raw CSV to 4 decimal places.
2. **Minimum Observables Discrepant Across All Pipelines:** The reported minimum values in [`showcase_report.md:43-46`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_report.md#L43-L46) do not match the raw CSV. Most severely, the unweighted ablation minimum was reported as $0.5367$, but the raw CSV reveals a catastrophic collapse to $\mathbf{0.1479}$.
3. **Ghost Columns in Headline Table:** The headline table presents Mean Native Depth ($23.63$) and Mean CX Count ($12.28$) for the Ablation pipeline. However, **neither `Ablation_Depth` nor `Ablation_CX` exists in the raw CSV**.
4. **Circuit Specification Discrepancy:** The report claims evaluation of a **"5-qubit GHZ"** state, but the underlying execution code ([`run_showcase_benchmark.py:72`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/run_showcase_benchmark.py#L72)) hardcodes `num_qubits = 4` for both GHZ and QFT.
5. **Statistical Reversal Upon Bug Removal:** When the 12 trials affected by the `initial_layout` SWAP tracking bug are removed, the claimed superiority of the L1 router collapses: **IBM Level 3 statistically significantly outperforms L1 Dynamic Routing** ($0.9759$ vs $0.9575$, $p = 0.0013$).

---

## 2. Headline Metric Verification Table

| Metric / Pipeline | Reported in Report | Computed from Raw CSV | Status | Discrepancy / Evidence |
| :--- | :---: | :---: | :---: | :--- |
| **Total Trials ($N$)** | 120 | 120 | **PASS** | 10 seeds $\times$ 2 circuits $\times$ 2 severities $\times$ 3 modes |
| **Circuit Size (GHZ)** | 5 qubits | 4 qubits | **FAIL** | `run_showcase_benchmark.py:72` passes `4` to `build_logical_circuit` |
| **Circuit Size (QFT)** | 4 qubits | 4 qubits | **PASS** | Confirmed 4 qubits |
| **IBM Level 3 Mean $\pm$ SD** | $0.9269 \pm 0.1483$ | $0.9269 \pm 0.1483$ | **PASS** | Exact match |
| **IBM Level 3 Min** | **0.4497** | **0.4855** | **FAIL** | Report under-reports minimum by $-0.0358$ |
| **IBM Level 3 Crashes ($<0.70$)** | 12 / 120 (10.0%) | 12 / 120 (10.0%) | **VERIFIED ARTIFACT** | All 12 crashes caused by `initial_layout` wire bug |
| **IBM Mean Depth / CX** | 20.05 / 10.40 | 20.05 / 10.40 | **PASS** | Exact match |
| **Ablation Mean $\pm$ SD** | $0.9399 \pm 0.1226$ | $0.9399 \pm 0.1226$ | **PASS** | Exact match |
| **Ablation Min** | **0.5367** | **0.1479** | **FAIL (CRITICAL)** | Actual worst-case is $0.1479$ (Trial 2/3 QFT Severe) |
| **Ablation Crashes ($<0.70$)** | 3 / 120 (2.5%) | 3 / 120 (2.5%) | **PASS** | Exact match |
| **Ablation Depth / CX** | 23.63 / 12.28 | **NOT IN CSV** | **UNVERIFIED** | CSV lacks `Ablation_Depth` and `Ablation_CX` |
| **L1 Dynamic Mean $\pm$ SD** | $0.9583 \pm 0.0525$ | $0.9583 \pm 0.0525$ | **PASS** | Exact match |
| **L1 Dynamic Min** | **0.8066** | **0.7968** | **FAIL** | Actual minimum is $0.7968$ (Trial 1 GHZ Severe) |
| **L1 Dynamic Crashes ($<0.70$)** | 0 / 120 (0.0%) | 0 / 120 (0.0%) | **PASS** | Exact match |
| **L1 Mean Depth / CX** | 23.71 / 12.28 | 23.71 / 12.28 | **PASS** | Exact match |
| **Phase L3 Mean $\pm$ SD** | $0.9799 \pm 0.0707$ | $0.9799 \pm 0.0707$ | **PASS** | Exact match |
| **Phase L3 Min** | **0.5843** | **0.5616** | **FAIL** | Actual minimum is $0.5616$ (Trial 8 GHZ Severe) |
| **Phase L3 Crashes ($<0.70$)** | 3 / 120 (2.5%) | 3 / 120 (2.5%) | **PASS** | Richardson degradation below unmitigated |

---

## 3. Discrepancy Breakdown by Failure Mode

### 3.1 Random Drift ($N = 40$)
- **IBM Level 3:** Reported $0.9279 \pm 0.1498$, 4 crashes. **Computed: $0.9279 \pm 0.1498$, 4 crashes (PASS)**.
- **L1 Dynamic:** Reported $0.9721 \pm 0.0302$, 0 crashes. **Computed: $0.9721 \pm 0.0302$, 0 crashes (PASS)**.
- **Phase L3:** Reported $0.9953 \pm 0.0142$, 0 crashes. **Computed: $0.9953 \pm 0.0142$, 0 crashes (PASS)**.

### 3.2 Targeted on IBM ($N = 40$)
- **IBM Level 3:** Reported $0.9276 \pm 0.1498$, 4 crashes. **Computed: $0.9276 \pm 0.1498$, 4 crashes (PASS)**.
- **L1 Dynamic:** Reported $0.9741 \pm 0.0152$, 0 crashes. **Computed: $0.9741 \pm 0.0152$, 0 crashes (PASS)**.
- **Phase L3:** Reported $0.9965 \pm 0.0043$, 0 crashes. **Computed: $0.9965 \pm 0.0043$, 0 crashes (PASS)**.

### 3.3 Targeted on Custom ($N = 40$)
- **IBM Level 3:** Reported $0.9250 \pm 0.1490$, 4 crashes. **Computed: $0.9250 \pm 0.1490$, 4 crashes (PASS)**.
- **L1 Dynamic:** Reported $0.9287 \pm 0.0770$, 0 crashes. **Computed: $0.9287 \pm 0.0770$, 0 crashes (PASS)**.
- **Phase L3:** Reported $0.9481 \pm 0.1160$, 3 crashes. **Computed: $0.9481 \pm 0.1160$, 3 crashes (PASS)**.

---

## 4. Origin of the 12 IBM "Catastrophic Crashes"

In [`showcase_report.md:69`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_report.md#L69), the report claims:
> *"When qubits decay or suffer two-qubit gate breakdown, IBM Level 3 blindly executes gates on damaged edges, suffering catastrophic collapse down to $\langle M \rangle = 0.4497$. In return for that depth overhead, L1 Dynamic SABRE achieves 100% crash immunity (0.0% crash rate vs IBM's 10.0% crash rate)."*

### Raw Data Inspection
Filtering the raw CSV for `IBM_Obs < 0.70` produces exactly 12 rows:
- **All 12 rows are QFT circuits.**
- **All 12 rows belong exclusively to Trial 2 (6 rows) and Trial 3 (6 rows).**
- Across Mild Random, Mild Targeted IBM, Mild Targeted Custom, Severe Random, and Severe Targeted Custom, the observable value is identical: $\mathbf{0.485489}$.
- Under Mild Targeted IBM and Severe Targeted IBM, the observable is $\mathbf{0.486375}$.

### Root Cause Verification
When Qiskit transpiled 4-qubit QFT with seeds 2 and 3, routing required SWAPs between physical qubits $12$ and $13$.
- `get_qiskit_layout(qc, 4)` ([`routing/validation/demo_validation.py:143`](file:///Users/soumil/Desktop/SciFair2026-27/routing/validation/demo_validation.py#L143)) extracts:
  `qc._layout.initial_layout.get_virtual_bits()`
- This returns the initial physical placement `{0: 13, 1: 12, 2: 14, 3: 1}`, completely ignoring the routed SWAPs.
- The actual final layout where logical qubits reside at circuit termination is `{0: 12, 1: 13, 2: 14, 3: 2}`.
- In a pure noiseless simulation (`noise_model='none'`):
  - Evaluating with `initial_layout` yields $\langle P_{\text{ideal}} \rangle = \mathbf{0.500000}$.
  - Evaluating with `final_layout` yields $\langle P_{\text{ideal}} \rangle = \mathbf{1.000000000000000}$ ($\Delta < 10^{-15}$).
- **Conclusion:** IBM Level 3 experienced **zero physical noise crashes**. All 12 crashes were 100% artificial software artifacts generated by projecting ideal quantum states onto the wrong physical qubits.

---

## 5. Statistical Re-Analysis: True Comparison Without Artifacts

When the 12 corrupted trials are excluded to compare valid executions ($N = 108$ paired trials):

| Pipeline | Mean Observable | Std Dev | Paired Difference vs IBM ($\Delta$) | Paired $t$-statistic | $p$-value |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **IBM Level 3 (Corrected)** | **0.9759** | $\pm 0.0242$ | — | — | — |
| **L1 Dynamic Router** | **0.9575** | $\pm 0.0549$ | **$-0.0184$** | **$t = -3.3031$** | **$p = 0.0013$** |

### Per-Circuit Analysis Across All 120 Trials
- **GHZ ($N = 60$, zero SWAPs needed, initial layout was coincidentally correct):**
  - IBM Level 3 Mean: $0.9859 \pm 0.0102$
  - L1 Dynamic Router Mean: $0.9504 \pm 0.0673$
  - Paired Difference: L1 is $-0.0355$ lower than IBM ($t = -3.7729, p = 0.000376$).
  - **IBM Level 3 significantly outperforms L1 on GHZ.**
- **QFT ($N = 60$, contains the 12 corrupted IBM trials):**
  - Because 12 trials of IBM collapsed to $0.4855$ due to the mapping bug, L1 appeared to beat IBM ($t = +3.9598, p = 0.000204$).

The headline claim of overall L1 superiority ($p = 0.0331$) is entirely driven by the 12 corrupted QFT trials. In reality, **IBM Level 3 provides higher fidelity than the L1 router across both algorithms when evaluated correctly**.

---

## 6. ZNE Overshoot and Selection Reproduction

From [`showcase_benchmark_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_benchmark_results.csv):
- **IBM Richardson Overshoot Rate:** $84 / 120 = \mathbf{70.0\%}$ (Matches report).
- **L3 Richardson Overshoot Rate:** $52 / 120 = \mathbf{43.33\%}$ (Matches report).
- **L3 Model Choices:**
  - `richardson`: 68 trials ($56.67\%$)
  - `exponential`: 47 trials ($39.17\%$)
  - `linear`: 5 trials ($4.17\%$)
  - Total: $68 + 47 + 5 = 120$ trials. (Matches report).
- **IBM Model Choices:**
  - `exponential`: 84 trials ($70.0\%$)
  - `richardson`: 36 trials ($30.0\%$)
  - `linear`: 0 trials ($0.0\%$)

### ZNE Catastrophic Degradation on Rows 5, 77, 89
On Trials 1, 7, and 8 under GHZ Severe Targeted Custom:
- Unmitigated `L1_Obs` was $0.7981$.
- `L3_ZNE_Raw_Rich` produced $0.5637$ (Trial 1, 7) and $0.5616$ (Trial 8).
- Because $0.5637 \in [0, 1]$, `overshoot_rich` was `False`, and Richardson was selected.
- ZNE reduced observable from $0.7981$ to $0.5616$, crossing the crash threshold ($<0.70$).
- The report claims this occurred under "pulse folding (s=3, 5)", but the code strictly used $s \in [1, 2, 3]$.

---

## 7. Reproduction Sign-Off

- **Headline Table Verification:** **FAILED**. Minimum values do not match; ablation depth/CX columns do not exist; circuit size is 4Q, not 5Q.
- **Scientific Validity:** **INVALIDATED**. The reported 10% IBM crash rate and L1 superiority are entirely refuted by raw source code evidence and mathematical re-analysis.
