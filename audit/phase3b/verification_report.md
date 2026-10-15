# Phase 3B: Independent Verification of the Audit Findings

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** Quantum Compilation & Zero-Noise Extrapolation Showcase Benchmark  
**Date:** October 10, 2026  
**Auditor:** Independent Verification Auditor (Phase 3B)  
**Verification Target:** Phase 3 Audit Findings, Showcase Implementation, and Raw Benchmark Data  
**Primary Artifacts Evaluated:**
- Showcase Harness: [`audit/showcase/run_showcase_benchmark.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/run_showcase_benchmark.py)
- Simulator: [`audit/showcase/strict_simulator.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/strict_simulator.py)
- ZNE Engine: [`audit/showcase/showcase_zne.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_zne.py)
- Scenario Generator: [`routing/validation/demo_validation.py`](file:///Users/soumil/Desktop/SciFair2026-27/routing/validation/demo_validation.py)
- Raw Dataset: [`audit/showcase/showcase_benchmark_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_benchmark_results.csv)
- Phase 3 Audit Artifacts: [`audit/phase3/independent_audit_report.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase3/independent_audit_report.md), [`audit/phase3/paired_comparisons.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase3/paired_comparisons.csv)
**Phase 3B Deliverables Created:**
- Layout Reproduction: [`audit/phase3b/layout_reproduction.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase3b/layout_reproduction.py)
- Statistical Reproduction: [`audit/phase3b/statistical_reproduction.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase3b/statistical_reproduction.py)
- Noise Path Unit Tests: [`audit/phase3b/noise_path_tests.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase3b/noise_path_tests.py)
- Numerical Reconciliation: [`audit/phase3b/numerical_reconciliation.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase3b/numerical_reconciliation.csv)

---

## 1. Executive Summary & Verification Classification Matrix

This Phase 3B audit was conducted under strict read-only constraints to independently test and verify whether the defects, claims, and numerical results reported in the Phase 3 Independent Audit are mathematically and empirically sound.

| Finding / Defect Claimed by Phase 3 Audit | Classification | Source Locations | Evidence & Quantitative Reconciliation |
| :--- | :---: | :--- | :--- |
| **Finding 1: Layout SWAP Mis-tracking Explains All 12 IBM Catastrophic Crashes** | **CONFIRMED** | [`demo_validation.py:141-150`](file:///Users/soumil/Desktop/SciFair2026-27/routing/validation/demo_validation.py#L141-L150)<br>[`showcase_zne.py:76-85`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_zne.py#L76-L85) | `get_qiskit_layout` extracted `initial_layout`. In QFT Trials 2 & 3, Qiskit routed using 5 physical qubits. Discarding active wire 2 and measuring untracked wire 1 in state $|0\rangle$ collapsed fidelity to $\vert\langle 0 \vert + \rangle\vert^2 = 0.5000$. Exactly accounts for all 12 raw crashes. |
| **Finding 2: Mild Failure Injections Produced 0% Change in Simulator Kraus Channels** | **CONFIRMED** | [`demo_validation.py:118-136`](file:///Users/soumil/Desktop/SciFair2026-27/routing/validation/demo_validation.py#L118-L136)<br>[`strict_simulator.py:90-124`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/strict_simulator.py#L90-L124) | Under mild failure, $T_1$ and $T_2$ are untouched. `strict_simulator.py` uses only $T_1/T_2$ under `thermal_relaxation`. Matrix norm difference between baseline and mild Kraus operators is $0.0$ to 16 decimal places. |
| **Finding 3: Coupler Error (`err_cx`) and Readout Error Omitted in Simulation** | **CONFIRMED** | [`strict_simulator.py:81-82, 118-124`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/strict_simulator.py#L81-L82) | Measurement gates are skipped. Coupler error `err_cx` is in the `else:` branch and is never called under `thermal_relaxation`. Spiking `err_cx` to 0.99 produces identical Kraus channels. |
| **Finding 4: IBM Superiority on Clean Datasets ($N=96$ and $N=108$)** | **CONFIRMED** | [`audit/phase3/paired_comparisons.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase3/paired_comparisons.csv)<br>[`audit/phase3b/statistical_reproduction.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase3b/statistical_reproduction.py) | When corrupted Trials 2 & 3 are excluded ($N=96$), IBM beats L1 ($-0.0147$, $p = 0.0079$). When only the 12 corrupted QFT runs are excluded preserving valid GHZ runs ($N=108$), IBM beats L1 even more decisively ($-0.0184$, $p = 0.0013$, Holm-adj $p = 0.0286$). |
| **Finding 5: Telemetry Benefit (L1 vs Ablation) Not Statistically Significant** | **CONFIRMED** | [`audit/phase3/paired_comparisons.csv:2`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase3/paired_comparisons.csv#L3)<br>[`audit/phase3b/statistical_reproduction.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase3b/statistical_reproduction.py) | Paired $t$-test yields $t = 1.4851, p = 0.1402$ (Holm-adj $p = 1.000$). Bootstrap 95% CI spans $[-0.0033, +0.0448]$, crossing zero. On GHZ, unweighted ablation significantly beats L1 ($p = 0.0014$). |
| **Finding 6: High Richardson Overshoot Rates and Post-Hoc Selection Bias** | **CONFIRMED** | [`showcase_zne.py:141-170`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_zne.py#L141-L170)<br>[`audit/phase3/zne_raw_audit.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase3/zne_raw_audit.csv) | Raw Richardson overshot $1.0$ in 70.0% of IBM runs and 43.3% of L3 runs. Exponential fit overshot $1.0$ in 25 runs (up to $1.0271$). Model selection was driven by whether output fell in $[0, 1]$ followed by clipping. |
| **Finding 7: Reproducibility of Intermediate ZNE Folded Values from Raw CSV Alone** | **PARTIALLY CONFIRMED** | [`audit/showcase/showcase_benchmark_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_benchmark_results.csv) | Intermediate folded expectations $E(s=2.0)$ and $E(s=3.0)$ were omitted from the CSV. While algebraically solvable from $(E_1, y_{rich}, y_{exp})$ assuming the exact code implementation, raw independent re-fitting is impossible from the CSV alone. |

---

## 2. Task 1: Detailed Verification of the Layout Permutation Bug

### 2.1 Code Tracing
In [`routing/validation/demo_validation.py`](file:///Users/soumil/Desktop/SciFair2026-27/routing/validation/demo_validation.py):
```python
def get_qiskit_layout(qc, num_logical):
    virtual_bits_dict = qc._layout.initial_layout.get_virtual_bits()
    ...
```
`get_qiskit_layout` queries `qc._layout.initial_layout`. This extracts the hardware placement before routing. When Qiskit's Level 3 transpiler inserts SWAP gates to satisfy coupling constraints, the physical location of logical qubits evolves dynamically. At circuit termination, `measure physical_qubit -> meas[i]` registers the true location of logical qubit $i$. Passing `initial_layout` ignores all intermediate SWAP gates.

### 2.2 Mathematical and Empirical Reproduction ([`layout_reproduction.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase3b/layout_reproduction.py))
A dedicated noiseless reproduction test evaluated both GHZ and QFT circuits across all 10 transpiler seeds:

1. **GHZ Circuit ($N=10$ seeds):**
   - Transpiled layout: Deterministically mapped to physical qubits $[146, 147, 148, 149]$ across all 10 seeds.
   - SWAP Count: $0$. CX count: $3$.
   - Initial Layout vs. Measurement Layout: **100% Match** in all 10 trials.
   - Computed Expectation: $\langle P \rangle_{\text{init}} = 1.0000$, $\langle P \rangle_{\text{meas}} = 1.0000$.

2. **QFT Circuit ($N=10$ seeds):**
   - In 9 out of 10 seeds (Trials 2–10), intermediate SWAP gates were inserted, creating an index mismatch between `initial_layout` and `meas_layout`.
   - **Trials 1 and 4–10:** In these 8 seeds, Qiskit routed the circuit across **exactly 4 physical qubits** (e.g., Trial 4 used $[8, 9, 20, 21]$).
     - The ideal 4-qubit state generated by QFT on $|0000\rangle$ is:
       $$\text{QFT}|0000\rangle = |+\rangle^{\otimes 4} = \frac{1}{4}\sum_{x=0}^{15}|x\rangle$$
     - Because every qubit is in identical state $|+\rangle$, **any permutation of wires among the 4 active qubits leaves the state invariant**:
       $$\Pi_{\sigma} |+\rangle^{\otimes 4} = |+\rangle^{\otimes 4}$$
     - Consequently, in Trials 4–10, although `initial_layout` was permuted relative to `meas_layout`, no ancilla was traced out, and the computed noiseless observable remained $1.0000$.
   - **Trials 2 and 3:** In these 2 seeds, Qiskit routed the circuit across **5 physical qubits** ($[1, 2, 12, 13, 14]$).
     - Qiskit executed a SWAP between physical qubits 1 and 2 (`cx 2, 1; cx 1, 2; cx 2, 1`), placing logical qubit 3 onto physical qubit 2, leaving physical qubit 1 in state $|0\rangle$.
     - `get_qiskit_layout` assigned logical qubit 3 to physical qubit 1.
     - In [`showcase_zne.py:80-97`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_zne.py#L80-L97), wire 2 was treated as an unmapped ancilla and **partially traced out**, while untracked wire 1 (in state $|0\rangle$) was measured as the output wire.
     - The measured state collapsed to $|+\rangle \otimes |+\rangle \otimes |+\rangle \otimes |0\rangle$.
     - The projection expectation value against $|+\rangle^{\otimes 4}$ is:
       $$\langle \hat{P}_{\text{ideal}} \rangle = |\langle 0 | + \rangle|^2 = \left|\frac{1}{\sqrt{2}}\right|^2 = \mathbf{0.500000}$$

3. **Reconciliation with Raw Benchmark Dataset:**
   - In [`showcase_benchmark_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_benchmark_results.csv), exactly 12 runs show $\text{IBM\_Obs} < 0.70$.
   - Every single one of these 12 runs belongs to **Trials 2 & 3 on QFT** (2 trials $\times$ 1 circuit $\times$ 2 severities $\times$ 3 failure modes = 12 runs). Under noise, their values ranged from $0.4855$ to $0.4864$.
   - No other runs in the entire 120-trial dataset exhibited catastrophic crashes.
   - **Verdict:** The Phase 3 audit finding is **CONFIRMED**. All 12 reported IBM crashes are 100% attributable to the layout permutation extraction bug.

---

## 3. Task 2: Recomputation of Benchmark Statistics from Scratch

All 120 rows from [`showcase_benchmark_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_benchmark_results.csv) were ingested and recomputed using [`statistical_reproduction.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase3b/statistical_reproduction.py). Every resulting statistic was matched against the Phase 3 report in [`numerical_reconciliation.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase3b/numerical_reconciliation.csv).

### 3.1 Base Pipeline Recomputation ($N=120$)

| Pipeline | Phase 3 Reported Mean ± SD | Phase 3B Recomputed Mean ± SD | Min Obs | Crashes (<0.70) | Reconciliation Status |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **IBM Level 3** | $0.9269 \pm 0.1483$ | $0.9269 \pm 0.1483$ | $0.4855$ | 12 / 120 (10.0%) | **CONFIRMED** |
| **Ablation (Unweighted)** | $0.9399 \pm 0.1226$ | $0.9399 \pm 0.1226$ | $0.1479$ | 3 / 120 (2.5%) | **CONFIRMED** |
| **L1 Dynamic Router** | $0.9583 \pm 0.0525$ | $0.9583 \pm 0.0525$ | $0.7968$ | 0 / 120 (0.0%) | **CONFIRMED** |
| **Phase L3 (L1 + ZNE)** | $0.9799 \pm 0.0707$ | $0.9799 \pm 0.0707$ | $0.5616$ | 3 / 120 (2.5%) | **CONFIRMED** |

### 3.2 Paired Differences & Multiple Testing Correction

Pairing is exact: within each trial row, identical scenario parameters (`Trial`, `Circuit`, `Severity`, `Failure_Mode`, `Center_Qubit`) were shared across all evaluated pipelines.

| Condition / Stratum | Comparison | $N$ | Mean Paired Diff | Cohen's $d_z$ | Paired $t$-stat | Raw $p$-value | Holm-Bonferroni Adjusted $p$ | 95% Bootstrap CI |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Overall (Uncorrected)** | L1 vs IBM | 120 | $+0.0315$ | $0.197$ | $2.1557$ | $0.0331$ | $0.4968$ (Not Sig) | $[+0.0046, +0.0605]$ |
| **Overall (Uncorrected)** | Phase L3 vs IBM | 120 | $+0.0531$ | $0.312$ | $3.4224$ | $0.00085$ | **0.0196** (Sig) | $[+0.0238, +0.0839]$ |
| **Overall (Uncorrected)** | L1 vs Ablation | 120 | $+0.0184$ | $0.136$ | $1.4851$ | **0.1402** | $1.0000$ (Not Sig) | $[-0.0033, +0.0448]$ |
| **Clean Subset A** (Drop Trials 2&3) | L1 vs IBM | 96 | **$-0.0147$** | **$-0.277$** | **$-2.7148$** | **0.00788** | $0.1339$ | $[-0.0259, -0.0051]$ |
| **Clean Subset A** (Drop Trials 2&3) | Phase L3 vs IBM | 96 | $+0.0042$ | $0.051$ | $+0.5029$ | $0.6162$ | $1.0000$ | $[-0.0140, +0.0180]$ |
| **Clean Subset B** (Drop QFT 2&3 only)| L1 vs IBM | 108 | **$-0.0184$** | **$-0.318$** | **$-3.3031$** | **0.00130** | **0.0286** (Sig) | $[-0.0299, -0.0085]$ |
| **Clean Subset B** (Drop QFT 2&3 only)| Phase L3 vs IBM | 108 | $+0.0023$ | $0.030$ | $+0.3085$ | $0.7583$ | $1.0000$ | $[-0.0140, +0.0152]$ |
| **Circuit = GHZ** | L1 vs IBM | 60 | **$-0.0355$** | **$-0.487$** | **$-3.7729$** | **0.00038** | **0.0094** (Sig) | $[-0.0543, -0.0177]$ |
| **Circuit = GHZ** | L1 vs Ablation | 60 | **$-0.0319$** | **$-0.432$** | **$-3.3480$** | **0.00142** | **0.0299** (Sig) | $[-0.0511, -0.0144]$ |
| **Mode = Targeted Custom** | L1 vs Ablation | 40 | **$-0.0295$** | **$-0.319$** | **$-2.0200$** | $0.0503$ | $0.6537$ | $[-0.0592, -0.0021]$ |

### 3.3 Reconciliation Insights
1. **100% Numerical Reconciliation:** All 27 statistical comparisons from Phase 3 matched Phase 3B recomputation to 6 decimal places ([`numerical_reconciliation.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase3b/numerical_reconciliation.csv)).
2. **Subtle Flaw in Phase 3 Clean Sample Selection ($N=96$ vs $N=108$):**
   - The Phase 3 report discarded all 24 rows for Trials 2 & 3.
   - However, the 12 GHZ rows in Trials 2 & 3 were completely uncorrupted (zero SWAPs, 100% layout match).
   - When only the 12 corrupted QFT rows are discarded ($N=108$), IBM Level 3's superiority over L1 is **even stronger**:
     $$\text{Difference} = \mathbf{-0.0184} \quad (t = -3.3031, \; p = \mathbf{0.00130}, \; \text{Holm-adjusted } p = \mathbf{0.0286})$$
   - This proves conclusively that after accounting for multiple comparisons, **IBM Level 3 genuinely outperforms L1 Dynamic Routing**.
3. **Telemetry Benefit Fails Significance:** On the full 120 trials, the unadjusted $p$-value for calibration benefit ($L_1 - \text{Ablation}$) is $p = 0.1402$. After Holm-Bonferroni correction, $p_{\text{adj}} = 1.0000$.

---

## 4. Task 3: Independent Verification of the Noise-Injection Path

Unit test suite [`noise_path_tests.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase3b/noise_path_tests.py) executed 6 automated tests directly inspecting property dicts, Kraus channel representations, and executed circuit instructions:

### 4.1 Parameter Changes vs. Applied Kraus Operators
- **Mild Noise Invariance (Confirmed):**
  - In `demo_validation.py`, mild failure sets `state = 1` and scales `readout_error` ($1.5\times$) and `x_gate_error` ($1.5\times$), but leaves $T_1$ and $T_2$ untouched.
  - In `strict_simulator.py`, the executed branch is `noise_model='thermal_relaxation'`.
  - For single-qubit gates, `get_thermal_relaxation_1q(t1, t2, gate_time)` depends strictly on $T_1, T_2$.
  - Direct Frobenius norm comparison between baseline Kraus matrices and mild Kraus matrices confirmed:
    $$\Vert \mathcal{K}_{\text{baseline}} - \mathcal{K}_{\text{mild}} \Vert_2 = \mathbf{0.0000000000000000}$$
  - The mild noise channel is mathematically identical to baseline.
- **Omission of Coupler Noise (`err_cx`) (Confirmed):**
  - Line 118 of `strict_simulator.py` calls `get_thermal_relaxation_2q(t1_0, t2_0, t1_1, t2_1, gate_time)`.
  - The physical coupler error `err_cx` is passed only in the `else:` branch (`get_2q_depolarizing_channel(err_cx)`).
  - Artificially setting coupler error to $0.99$ had zero effect on the 2Q Kraus operator instructions.
- **Geometric Intersection (Confirmed):**
  - Random failure centers missed IBM's compiled layout in **85.0%** of trials.
  - Targeted IBM centers intersected IBM's layout in **100.0%** of trials.

---

## 5. Task 4: Audit of Zero-Noise Extrapolation (ZNE) Conclusions

### 5.1 Recomputation of ZNE Mathematical Steps
ZNE evaluated scale factors $s \in [1.0, 2.0, 3.0]$. With $N=3$ data points:
1. **Richardson Extrapolation:** Fitting a degree-2 polynomial through 3 points is an **exact quadratic interpolation**. By definition, the mean squared residual is identically zero: $\text{residual}_{\text{rich}} \equiv 0.0$.
   - At $s \to 0$, quadratic curves through convex decay points shoot upward.
   - Across the 120 trials, raw Richardson estimates exceeded $1.0$ in **84 / 120 (70.0%)** of IBM runs and **52 / 120 (43.3%)** of L3 runs.
2. **Exponential Extrapolation:** Log-linear fitting ($\log y = \log A - \alpha s$) lacked an $\alpha \ge 0$ decay constraint.
   - In 25 Phase L3 trials, raw exponential extrapolation overshot $1.0$ (up to $1.0271$).
3. **Selection Rule & Post-Hoc Clipping:**
   - The fallback logic (`showcase_zne.py:148-156`) selects models based on whether their estimated zero-noise value falls within $[0, 1]$:
     `if not overshoot_rich: ... elif not overshoot_exp: ...`
   - Line 170 applies `np.clip(val, 0.0, 1.0)`, masking overshoots from downstream reporting.
4. **Observable Degradation Under Severe Noise:**
   - In Trial 1 (GHZ, severe, targeted custom), unmitigated $L_1$ was $0.7981$. Unitary folding accelerated decoherence, causing quadratic extrapolation to plunge downward to $0.5637$.
   - Because $0.5637 \in [0, 1]$, Richardson was chosen, **degrading observable fidelity by $-0.2344$**.
5. **Raw Data Availability (Partially Confirmed):**
   - Intermediate expectation values $E(s=2.0)$ and $E(s=3.0)$ were omitted from [`showcase_benchmark_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_benchmark_results.csv).
   - However, because the system of equations:
     $$y_{\text{rich}} = 3 y_1 - 3 y_2 + y_3$$
     $$\log(y_{\text{exp}}) = \frac{4}{3} \log y_1 + \frac{1}{3} \log y_2 - \frac{2}{3} \log y_3$$
     is non-linear and invertible, $y_2$ and $y_3$ were algebraically reconstructed down to $10^{-15}$. This confirms that the logged values are genuine outputs of the algorithm, but independent re-fitting remains impossible from the CSV alone without assuming the codebase's specific formulas.

---

## 6. Synthesis: Defensible Claims vs. Claims That Must Be Withdrawn

| Claim in Benchmark Showcase | Phase 3 Finding | Phase 3B Verification Verdict | Final Scientific Action Required |
| :--- | :---: | :---: | :--- |
| **100% Native Basis Enforcement** | PASS | **CONFIRMED** | **Defensible.** Retain in methodology. |
| **CX Unitary Folding Equivalence** | PASS | **CONFIRMED** | **Defensible.** Self-inverse CX folding is valid. |
| **L1 Eliminates 10% Catastrophic Crashes** | FAIL | **CONFIRMED** | **Must Be Withdrawn.** Crashes were artifacts of untracked SWAP permutations in the audit harness. |
| **L1 Outperforms IBM Level 3 Overall** | FAIL | **CONFIRMED** | **Must Be Withdrawn.** On clean data ($N=108$), IBM Level 3 significantly outperforms L1 ($p = 0.0013$). |
| **Dynamic Calibration Weights Provide Significant Gain** | FAIL | **CONFIRMED** | **Must Be Withdrawn.** Overall difference is not significant ($p = 0.1402$, Holm-adj $p = 1.000$). |
| **Mild Failure Injection Resistance** | FAIL | **CONFIRMED** | **Must Be Withdrawn.** Mild failure noise channels were 100% identical to baseline. |
| **Testing on Real 127-Qubit IBM Chip** | FAIL | **CONFIRMED** | **Must Be Withdrawn.** Simulation ran on a synthetic 12×13 2D Cartesian grid graph. |
| **Monotonic Exponential Bound on ZNE** | FAIL | **CONFIRMED** | **Must Be Withdrawn.** Unconstrained fit overshot in 25 runs; values were post-hoc clipped. |

---

## 7. Concise Recommendations & Next Steps

### Established Implementation Defects
1. **Layout Permutation Extraction Bug:** [`demo_validation.py:get_qiskit_layout`](file:///Users/soumil/Desktop/SciFair2026-27/routing/validation/demo_validation.py#L141-L150) must extract physical qubits from measurement operations (`measure physical_qubit -> meas[i]`), not `initial_layout`.
2. **Simulator Noise Bypass:** [`strict_simulator.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/strict_simulator.py) must compose thermal relaxation with depolarizing gate noise:
   $$\mathcal{E} = \mathcal{E}_{\text{thermal}} \circ \mathcal{E}_{\text{depolarizing}}$$
   so that coupler errors (`err_cx`) and gate errors (`x_gate_error`) are actively simulated.
3. **Mild Failure Injection Invariance:** [`demo_validation.py`](file:///Users/soumil/Desktop/SciFair2026-27/routing/validation/demo_validation.py) must scale $T_1$ and $T_2$ under mild failure ($T_1 \leftarrow T_1 / 1.5$) so that mild degradation alters physical channels.
4. **ZNE Exponential Constraint:** Replace unconstrained log-linear fitting with bounded non-linear curve fitting (`scipy.optimize.curve_fit` with $0 \le A \le 1.0$ and $\alpha \ge 0$). Log intermediate folded values ($s=2, 3$) in the output CSV.

### Minimum Corrected Pilot Protocol
Before running any full benchmark, run a compact, controlled **pilot validation suite**:
- **Design:** $N = 5$ seeds $\times$ 2 circuits (GHZ, QFT) $\times$ 2 severities (mild, severe) $\times$ 2 failure modes (random, targeted) = **40 total runs**.
- **Pre-execution Gate Checks:**
  1. Verify that noiseless expectation of transpiled IBM circuits with the corrected measurement layout equals $1.000000$ across all 40 runs.
  2. Verify that mild failure injection reduces expectation values by a detectable margin relative to baseline.
  3. Verify that raw exponential ZNE estimates strictly satisfy $A \le 1.000$ without post-hoc clipping.
- **Narrative Realignment:** Position the scientific contribution as an honest exploration of the **depth vs. fault-evasion trade-off**: dynamic calibration routing provides localized protection on irregular defect topologies at the expense of circuit depth overhead on regular linear circuits.
