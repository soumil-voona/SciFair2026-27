# Phase 3: Independent Scientific Audit Report

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** Quantum Routing & Zero-Noise Extrapolation Benchmark (SciFair 2026–27)  
**Audit Phase:** Phase 3 — Read-Only Independent Scientific Audit  
**Date:** October 10, 2026  
**Auditor:** Independent Scientific Audit Gatekeeper  
**Audit Target Artifacts:**
- Simulator: [`audit/showcase/strict_simulator.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/strict_simulator.py)
- ZNE Engine: [`audit/showcase/showcase_zne.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_zne.py)
- Router: [`audit/showcase/showcase_l1_router.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_l1_router.py)
- Benchmark Harness: [`audit/showcase/run_showcase_benchmark.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/run_showcase_benchmark.py)
- Raw Dataset: [`audit/showcase/showcase_benchmark_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_benchmark_results.csv)
- Claims & Prior Reports: [`audit/showcase/showcase_report.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_report.md), [`audit/phase2/verification/adversarial_audit_report.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase2/verification/adversarial_audit_report.md)
- Generated Audit Datasets: [`audit/phase3/trial_integrity.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase3/trial_integrity.csv), [`audit/phase3/paired_comparisons.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase3/paired_comparisons.csv), [`audit/phase3/zne_raw_audit.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase3/zne_raw_audit.csv)
- Test Suite: [`audit/phase3/validation_tests.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase3/validation_tests.py)

---

## 1. Executive Summary & Verdict Matrix

This independent scientific audit was conducted under strict read-only constraints to evaluate whether the claims and performance metrics published in [`audit/showcase/showcase_report.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_report.md) are supported by executable code and raw trial data.

Every major claim and methodological gate was subjected to rigorous code tracing, raw-data recomputation, and unit-test validation in [`audit/phase3/validation_tests.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase3/validation_tests.py).

### Summary Audit Verdicts

| Audit Gate | Scope | Status | Primary Finding |
| :--- | :--- | :---: | :--- |
| **Gate 1: Native Basis Enforcement** | Basis Gates | **PASS** | [`strict_simulator.py:10-22`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/strict_simulator.py#L10-L22) strictly rejects non-native instructions. All pipelines decompose to $\{\text{cx}, \text{rz}, \text{sx}, \text{x}\}$. |
| **Gate 2: Simulator Noise Channel Mapping** | Noise Model | **FAIL** | Under `thermal_relaxation`, coupler errors (`err_cx`) and single-qubit gate errors (`x_gate_error`) are completely ignored. Readout errors are bypassed. |
| **Gate 3: Failure Injection Integrity** | Noise Perturbation | **FAIL** | Under `mild` severity, $T_1$ and $T_2$ are never updated in [`demo_validation.py:118-136`](file:///Users/soumil/Desktop/SciFair2026-27/routing/validation/demo_validation.py#L118-L136). The simulated Kraus channels are **100% identical to baseline**, creating zero observable degradation. |
| **Gate 4: Hardware Topology Realism** | Architecture | **FAIL** | Hardware graph is a synthetic 12×13 2D grid (degree up to 4) rather than the physical 127-qubit heavy-hex lattice of IBM Marrakesh. |
| **Gate 5: Permutation & Layout Tracking** | Routing Integrity | **FAIL** | [`demo_validation.py:141-150`](file:///Users/soumil/Desktop/SciFair2026-27/routing/validation/demo_validation.py#L141-L150) extracts `initial_layout` instead of final measured wire positions for IBM Level 3. In QFT Trials 2 & 3, Qiskit SWAP operations were untracked, causing the simulator to trace out the active qubit and measure an empty ancilla wire ($\langle P \rangle \approx 0.4855$). **All 12 reported IBM catastrophic crashes are artifacts of this bug.** |
| **Gate 6: Zero-Noise Extrapolation (ZNE)** | Mitigation | **FAIL** | Richardson extrapolation overshoots physical bounds in 70.0% (IBM) and 43.3% (L3) of runs. Fallback exponential model is unconstrained (25 runs overshoot > 1.0). Fallback selection uses knowledge of output bounds. Intermediate folded values ($s=2, 3$) are missing from the raw CSV. |
| **Gate 7: Statistical Superiority Claims** | Statistics | **FAIL** | When the 12 layout-corrupted runs are excluded, **IBM Level 3 significantly outperforms L1 Dynamic Routing** (mean difference $-0.0147$, $p = 0.0079$). Telemetry awareness (L1 vs Ablation) is not statistically significant overall ($p = 0.140$). |

---

## 2. Audit A: Failure Injection Verification

### A.1 Full Execution Path: Scenario Generation to Applied Kraus Operators

The execution path was traced step-by-step from scenario configuration to simulation execution:
1. **Scenario Generation:** [`run_showcase_benchmark.py:78-90`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/run_showcase_benchmark.py#L78-L90) determines a center qubit on [`QuantumHardwareGraph`](file:///Users/soumil/Desktop/SciFair2026-27/routing/hardware_graph.py).
2. **Failure Zone Construction:** [`demo_validation.py:108-110`](file:///Users/soumil/Desktop/SciFair2026-27/routing/validation/demo_validation.py#L108-L110) extracts nodes within a graph hop distance $\le 2$ via `nx.single_source_shortest_path_length`.
3. **Property Modification:** [`demo_validation.py:118-137`](file:///Users/soumil/Desktop/SciFair2026-27/routing/validation/demo_validation.py#L118-L137) modifies attributes in `hw.qubit_properties`:
   - If `severity == 'mild'`: `mult = 1.5`, `state = 1`. Updates `readout_error` and `x_gate_error`. **Does not touch $T_1$ or $T_2$**.
   - If `severity == 'severe'`: `mult = 20.0`, `state = 3`. Sets `T1 = 1e-6`, `T2 = 1e-6`, and updates `readout_error` and `x_gate_error`.
4. **Graph Weight Update:** `hw.update_weights()` recalculates Dijkstra node and edge costs for the router.
5. **Noisy Subsystem Construction:** [`strict_simulator.py:57-128`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/strict_simulator.py#L57-L128) parses the compiled circuit and inserts Kraus error channels.

### A.2 The Mild Failure Channel Invariance Flaw

A critical flaw exists in the interaction between [`demo_validation.py`](file:///Users/soumil/Desktop/SciFair2026-27/routing/validation/demo_validation.py) and [`strict_simulator.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/strict_simulator.py):
- In `strict_simulator.py`, the default and executed noise model is `noise_model='thermal_relaxation'`.
- For single-qubit gates (lines 90–98):
  ```python
  if noise_model == 'thermal_relaxation':
      noisy_physical_qc.append(get_thermal_relaxation_1q(t1, t2, gate_time), [wire])
  else:
      noisy_physical_qc.append(get_1q_depolarizing_channel(err), [wire])
  ```
  `x_gate_error` is used **only** when `noise_model != 'thermal_relaxation'`.
- For two-qubit gates (lines 117–124):
  ```python
  if noise_model == 'thermal_relaxation':
      err_op = get_thermal_relaxation_2q(props0.get("T1", ...), ..., gate_time)
      noisy_physical_qc.append(err_op, [w0, w1])
  else:
      noisy_physical_qc.append(get_2q_depolarizing_channel(err_cx), [w0, w1])
  ```
  The coupler error `err_cx` is **only** used when `noise_model != 'thermal_relaxation'`.
- Measurement instructions are explicitly skipped (line 82: `if name in ['measure', 'barrier']: continue`). `readout_error` is never simulated.

**Scientific Consequence:** Under `severity == 'mild'`, `inject_regional_failure` only alters `readout_error` and `x_gate_error`. Because `strict_simulator.py` uses solely $T_1$ and $T_2$, **not a single Kraus operator inserted into the simulation differs from baseline under mild failure**. This was verified directly in unit test [`test_02_mild_failure_noise_invariance`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase3/validation_tests.py#L60-L78). All 60 "mild" trials across all pipelines are in fact executing on pristine, unperturbed baseline noise models.

### A.3 Coupler Noise Channel Disconnect

The benchmark claimed to evaluate routing resilience against broken couplers. However, line 117 of `strict_simulator.py` proves that `get_thermal_relaxation_2q` depends exclusively on the $T_1$ and $T_2$ times of the two participating qubits. The physical edge error `hw.graph.edges[p0, p1]["error"]` is bypassed completely (verified in [`test_03_cx_error_ignored_in_thermal_relaxation`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase3/validation_tests.py#L80-L102)). Degraded couplers do not manifest as gate errors in the executed density matrix.

---

## 3. Audit B: Comparison Fairness & Compiler Mapping

### B.1 Target Observable Formulation

The observable measured across all pipelines is:
$$\hat{P}_{\text{ideal}} = |\psi_{\text{ideal}}\rangle\langle\psi_{\text{ideal}}|$$
Evaluation computes $\langle \hat{P}_{\text{ideal}} \rangle = \text{Tr}(\rho_{\text{logical}} \hat{P}_{\text{ideal}}) = \langle\psi_{\text{ideal}}|\rho_{\text{logical}}|\psi_{\text{ideal}}\rangle \equiv F(\rho_{\text{logical}}, |\psi_{\text{ideal}}\rangle)$.

- **Mathematical Reality:** This "observable" is mathematically identical to pure-state fidelity.
- **Hardware Realism:** $\hat{P}_{\text{ideal}}$ is a rank-1 non-local density operator. On actual quantum hardware, it cannot be measured via single-basis projective readout without full quantum state tomography or a Loschmidt echo inversion circuit ($U^\dagger$). Claiming that this represents standard physical expectation value measurement on an IBM quantum computer without disclosing state tomography requirements is misleading.

### B.2 The Root Cause of the 12 "Catastrophic IBM Crashes"

[`showcase_report.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_report.md) emphasized that IBM Level 3 suffered a 10.0% catastrophic crash rate ($\langle M \rangle < 0.70$, reaching minimum $0.4497$), which L1 avoided (0.0%).

Raw data investigation in [`audit/phase3/trial_integrity.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase3/trial_integrity.csv) revealed that:
- Exactly 12 runs exhibit this crash.
- All 12 runs occur exclusively on **QFT in Trials 2 and 3** (across all 3 failure modes and both mild/severe conditions).
- In Trial 2 QFT, under `mild` and `random` (where center qubit was 102, completely disconnected from the active circuit), IBM_Obs was `0.485489`.

#### Code Trace & Mathematical Proof

In [`demo_validation.py:141-150`](file:///Users/soumil/Desktop/SciFair2026-27/routing/validation/demo_validation.py#L141-L150):
```python
def get_qiskit_layout(qc, num_logical):
    virtual_bits_dict = qc._layout.initial_layout.get_virtual_bits()
    ...
    return layout
```
1. `get_qiskit_layout` extracts `qc._layout.initial_layout`.
2. For Trial 2 QFT, Qiskit transpilation selects initial layout $\{q_0: 13, q_1: 12, q_2: 14, q_3: 1\}$.
3. During routing, Qiskit inserts a SWAP gate between physical qubits 1 and 2 to satisfy connectivity for subsequent CX gates (`cx 2, 1; cx 1, 2; cx 2, 1`). The final measurement instructions map:
   `measure 12 -> c[0], measure 13 -> c[1], measure 14 -> c[2], measure 2 -> c[3]`.
4. However, [`run_showcase_benchmark.py:101-103`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/run_showcase_benchmark.py#L101-L103) passes `layout_ibm = get_qiskit_layout(qc_ibm, 4)` (the initial layout $\{0: 13, 1: 12, 2: 14, 3: 1\}$) into [`measure_observable_subsystem`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_zne.py#L60-L103).
5. In `measure_observable_subsystem`:
   - Logical qubit 3 is mapped to physical wire 1.
   - Physical wire 2 (the true carrier of logical qubit 3) is treated as an unmapped ancilla wire and **partially traced out**.
   - Wire 1 (an unentangled, abandoned wire after the SWAP) is measured as the output qubit.
6. Tracing out a fully entangled state qubit and replacing it with a maximally mixed / unentangled wire collapses the projection expectation value to exactly:
   $$\langle \hat{P}_{\text{ideal}} \rangle = \frac{1}{2^1} = 0.5000$$

This was confirmed via unit test [`test_04_ibm_qft_permutation_root_cause`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase3/validation_tests.py#L104-L135):
- Noiseless simulation of `qc_ibm` with `initial_layout`: **$\langle P \rangle = 0.500000$**.
- Noiseless simulation of `qc_ibm` with true final measurement layout $\{0: 12, 1: 13, 2: 14, 3: 2\}$: **$\langle P \rangle = 1.000000$**.

**Conclusion:** The reported "10.0% catastrophic crashes" for IBM Level 3 were not caused by hardware degradation or failure injection. They were caused by an untracked SWAP permutation bug in the benchmark audit harness itself.

### B.3 Simulated IBM Backend vs. Actual IBM Quantum Processors

The benchmark report repeatedly refers to testing on `ibm_marrakesh`.
- **Code Reality:** In [`hardware_graph.py:10-49`](file:///Users/soumil/Desktop/SciFair2026-27/routing/hardware_graph.py#L10-L49), `QuantumHardwareGraph` builds a synthetic 12×13 2D Cartesian grid graph (`num_qubits=156`).
- **Physical Reality:** Production IBM quantum processors in the 127-qubit family (`ibm_marrakesh`, Eagle r3) employ a **heavy-hexagonal lattice** where qubits have degree 2 or 3 (never degree 4). A 2D grid allows 4-way nearest-neighbor routing, artificially lowering SWAP overhead compared to a physical heavy-hex chip.
- The distinction between local density-matrix simulation of an idealized 2D grid and execution on physical superconducting hardware was not clearly delineated.

---

## 4. Audit C: Zero-Noise Extrapolation (ZNE)

Detailed trial-by-trial ZNE logs were extracted to [`audit/phase3/zne_raw_audit.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase3/zne_raw_audit.csv).

### C.1 Folding Implementation & Mathematical Stability

- **Unitary Preservation:** CX-folding in [`showcase_zne.py:11-57`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_zne.py#L11-L57) scales noise by appending $(CX \cdot CX)^k = I$. Unitary equivalence is preserved ($U_{\text{folded}} \equiv U$).
- **Richardson Extrapolation:** The benchmark evaluates scales $s \in [1.0, 2.0, 3.0]$. With $N=3$ data points, fitting a degree-2 polynomial via `np.polyfit(s, y, deg=2)` is an **exact quadratic interpolation**. The residual is identically zero:
  $$\text{residual}_{\text{richardson}} \equiv 0.0$$
  Exact quadratic polynomials through three decaying points with positive second derivative concave upward sharply as $s \to 0$, causing frequent unphysical overshoots above $1.0$.

### C.2 Overshoot Rates & Fallback Violations

Across the 120 benchmark trials:
- **IBM Raw Richardson Overshoot Rate ($>1.0$):** **70.0%** (84 / 120 trials).
- **Phase L3 Raw Richardson Overshoot Rate ($>1.0$):** **43.3%** (52 / 120 trials).
- **Exponential Fit Overshoots:** [`showcase_zne.py:133`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_zne.py#L133) implements $y(s) = A e^{-\alpha s}$ via unweighted linear regression in log-space: `np.polyfit(s, np.log(y), 1)`.
  - There is **no positivity constraint on $\alpha$**.
  - In 25 Phase L3 trials, the raw exponential fit exceeded physical bounds:
    $$\text{L3\_ZNE\_Raw\_Exp} > 1.0 \quad (\text{maximum } 1.0271)$$
- **Model Selection Bias:** Lines 148–156 select the model based on whether the resulting zero-noise estimate falls within $[0, 1]$ (`if not overshoot_rich: ... elif not overshoot_exp: ...`). Selecting extrapolation models based on whether their outcome conforms to the expected physical answer rather than goodness of fit or cross-validation biases the reported distribution.
- **Silent Clipping:** Line 170 applies `np.clip(selected_raw, 0.0, 1.0)`. In 52 Phase L3 trials, the reported number is a clipped artifact.

### C.3 Noise Amplification & Estimation Breakdown

In severe noise regimes where unmitigated observable drops below 0.80, unitary folding accelerates state decoherence into the non-perturbative regime:
- In Trial 1 (GHZ, severe, targeted custom):
  - Unmitigated $L_1$ observable: **$0.7981$**
  - Raw Richardson extrapolation: **$0.5637$**
  - Because $0.5637 \in [0, 1]$, the algorithm flagged `overshoot_rich = False` and selected Richardson!
  - **ZNE degraded performance by $-0.2344$**, worsening fidelity relative to raw unmitigated compilation.

### C.4 Missing Raw Intermediate Data

[`showcase_benchmark_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_benchmark_results.csv) omits the intermediate folded observable measurements $E(s=2.0)$ and $E(s=3.0)$. Only the extrapolated outputs (`Raw_Rich`, `Raw_Exp`) are logged. This makes independent re-fitting impossible without re-simulating the circuit.

---

## 5. Audit D: Statistical Rigor & Re-Analysis

All statistical tests were recomputed strictly from existing CSV rows and compiled into [`audit/phase3/paired_comparisons.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase3/paired_comparisons.csv). Both parametric (Student's $t$) and non-parametric (5,000 bootstrap resamples and Wilcoxon signed-rank) methods were executed.

### D.1 Overall Paired Comparisons (Uncorrected $N=120$)

| Comparison | Mean Diff | SD of Diff | Cohen's $d_z$ | Paired $t$-stat | $p$-value ($t$-test) | Wilcoxon $p$ | 95% Bootstrap CI |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **L1 vs IBM Level 3** | $+0.0315$ | $0.1598$ | $0.197$ | $2.1557$ | $0.0331$ | $0.0703$ | $[+0.0043, +0.0623]$ |
| **Phase L3 vs IBM Level 3** | $+0.0531$ | $0.1699$ | $0.312$ | $3.4224$ | $0.00085$ | $6.18 \times 10^{-11}$ | $[+0.0236, +0.0850]$ |
| **L1 vs Ablation (Telemetry)**| $+0.0184$ | $0.1358$ | $0.136$ | $1.4851$ | **0.1402** | $1.36 \times 10^{-9}$ | $[-0.0032, +0.0440]$ |

**Key Statistical Findings:**
1. **Telemetry Awareness Not Statistically Significant Overall:** In [`showcase_report.md:221`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_report.md#L221), it was claimed that dynamic telemetry weighting provides statistically significant protection ($p < 0.0001$). On the actual 120 trials, the paired $t$-test yields **$t = 1.4851, p = 0.1402$**. The 95% bootstrap confidence interval spans $[-0.0032, +0.0440]$, crossing zero. The claim of overall statistical significance is false.
2. **Wilcoxon Discrepancy:** The Wilcoxon test shows a small $p$-value because L1 edges out the unweighted ablation by tiny margins ($+0.002$) in mild cases, but suffers large drops in custom-targeted severe cases.

### D.2 Re-Analysis on Cleaned Dataset (Excluding the 24 Corrupted Runs)

When the 24 trials of Trials 2 & 3 (where IBM's observable was collapsed to 0.4855 due to the layout permutation bug) are removed from the sample ($N=96$ valid paired trials):

| Comparison | Mean Diff | SD of Diff | Cohen's $d_z$ | Paired $t$-stat | $p$-value ($t$-test) | 95% Bootstrap CI |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **L1 vs IBM Level 3** | **$-0.0147$** | $0.0530$ | **$-0.277$** | **$-2.7148$** | **0.00788** | $[-0.0253, -0.0044]$ |
| **Phase L3 vs IBM Level 3** | $+0.0042$ | $0.0800$ | $+0.051$ | $+0.5034$ | **0.6162** | $[-0.0116, +0.0205]$ |

**Scientific Impact:**
- **IBM Level 3 is significantly superior to L1 Dynamic Routing** ($p = 0.0079$).
- L1 achieves lower fidelity because its heuristic insertion of SWAPs adds depth overhead ($23.71$ vs $20.05$) without avoiding active noise, because the simulated noise was either unchanged (mild) or IBM avoided it naturally.
- Phase L3 (L1 + ZNE) yields no statistically significant advantage over standard IBM Level 3 ($p = 0.6162$).

### D.3 Stratified Breakdown

#### 1. By Circuit Family
- **GHZ Circuit ($N=60$):**
  - IBM Level 3 Mean: $0.9881 \pm 0.0025$
  - L1 Dynamic Mean: $0.9525 \pm 0.0738$
  - Paired Difference (L1 $-$ IBM): **$-0.0355$** ($t = -3.76, p = 0.00038$).
  - **IBM Level 3 decisively outperforms L1 on GHZ circuits.**
  - Ablation vs L1: Ablation achieves $0.9844$, outperforming L1 by $+0.0319$ ($p = 0.0014$). L1's calibration weights steered it to longer paths unnecessarily.
- **QFT Circuit ($N=60$):**
  - Uncorrected L1 vs IBM: $+0.0984$ ($p = 0.00020$).
  - Corrected QFT (excluding Trials 2 & 3, $N=48$): Paired difference is only $+0.0031$ ($p = 0.0296$).

#### 2. By Failure Mode
- **Random Failures ($N=40$):** L1 vs IBM diff $+0.0441$ ($p = 0.0708$, not significant at $\alpha = 0.05$).
- **Targeted Custom Failures ($N=40$):**
  - Failures placed on L1's chosen path.
  - L1 vs IBM diff: $+0.0038$ ($p = 0.8962$, not significant).
  - L1 vs Ablation diff: **$-0.0295$** ($t = -2.015, p = 0.0503$).
  - Unweighted routing was superior to calibration-aware routing when the failure targeted the calibration highway.
- **Targeted IBM Failures ($N=40$):** L1 vs IBM diff $+0.0465$ ($p = 0.0524$, not significant).

#### 3. By Severity
- **Mild Severity ($N=60$):** Noise channels were identical to baseline.
- **Severe Severity ($N=60$):**
  - L1 vs IBM diff: $+0.0141$ ($p = 0.5309$, not significant).
  - Phase L3 vs IBM diff: $+0.0366$ ($p = 0.1392$, not significant).

### D.4 Sample Size and Correlation Limitations

The dataset contains 120 rows, but they are generated from only **10 distinct random seeds** across 2 circuit structures.
- For GHZ, the logical circuit is 100% deterministic ($H$ on 0, followed by a CNOT ladder). The input circuit never changes across trials.
- The 120 observations are clustered into 10 seed blocks, with 12 highly correlated conditions per block.
- Treating these 120 runs as independent i.i.d. observations inflates statistical degrees of freedom. Clustered standard error analysis would further widen confidence intervals.

---

## 6. Audit Summary of Claims

| # | Benchmark Claim in Prior Reports | Audit Verdict | Detailed Finding & Required Action |
| :- | :--- | :---: | :--- |
| **1** | *"Basis gate mismatch was eliminated; all pipelines compile to native $\{\text{cx}, \text{rz}, \text{sx}, \text{x}\}$."* | **PASS** | Confirmed in code and tests. Both Qiskit and custom router unroll completely to native basis. |
| **2** | *"Strict simulator enforces rigorous noise channels across all operations."* | **FAIL** | Under `thermal_relaxation`, edge coupler errors (`err_cx`) and single-qubit gate errors (`x_gate_error`) are bypassed. Readout errors are completely omitted. |
| **3** | *"Mild failure injection degrades circuits by $1.5\times$."* | **FAIL** | In `demo_validation.py`, mild failure does not update $T_1$ or $T_2$. Because the simulator only uses $T_1/T_2$, mild noise is identical to baseline. **Must be withdrawn.** |
| **4** | *"L1 Dynamic SABRE achieves 100% crash immunity (0.0% vs IBM's 10.0% catastrophic crash rate)."* | **FAIL** | All 12 IBM crashes were caused by an untracked SWAP permutation bug in `get_qiskit_layout`. IBM suffered zero true noise crashes. **Must be withdrawn.** |
| **5** | *"Dynamic calibration weighting provides statistically significant error protection over unweighted routing ($p < 0.0001$)."* | **FAIL** | Actual paired $t$-test on the 120 trials yields $t = 1.4851, p = 0.1402$ (not statistically significant). On GHZ, unweighted routing outperforms calibration routing ($p = 0.0014$). **Must be withdrawn.** |
| **6** | *"L1 Dynamic Router outperforms IBM Level 3 overall ($0.9583$ vs $0.9269$)."* | **FAIL** | When the 12 layout-corrupted runs are excluded, IBM Level 3 is significantly superior to L1 ($-0.0147$, $p = 0.0079$). **Must be withdrawn.** |
| **7** | *"Monotonic exponential fit strictly bounds ZNE estimates below 1.0."* | **FAIL** | Unconstrained log-linear fit overshot $1.0$ in 25 Phase L3 trials. Output clipping was used to force bounds. **Must be withdrawn.** |
| **8** | *"ZNE pulse folding preserves logical unitary equivalence."* | **PASS** | Native CX self-inverse folding preserves ideal unitary ($U_{\text{folded}} \equiv U$). |
| **9** | *"Evaluations were conducted on the 127-qubit heavy-hex lattice of IBM Marrakesh."* | **FAIL** | The hardware graph is an idealized 12×13 2D grid graph (degree up to 4). **Must be withdrawn or restated as a 2D grid model.** |
| **10** | *"Observable measured is a physical expectation value."* | **CONDITIONAL PASS** | Mathematically represents pure-state fidelity $\langle\psi_{\text{ideal}}|\rho|\psi_{\text{ideal}}\rangle$. Real-hardware measurement protocol (Loschmidt echo) must be disclosed. |

---

## 7. Actionable Recommendations for Remediation

To elevate this project to publishable scientific validity and ISEF defensibility:

1. **Fix Qiskit Output Layout Permutation Tracking:**
   Replace [`demo_validation.py:get_qiskit_layout`](file:///Users/soumil/Desktop/SciFair2026-27/routing/validation/demo_validation.py#L141-L150) with measurement bit tracing:
   ```python
   def get_transpiled_measurement_layout(qc, num_logical):
       layout = {}
       for inst in qc.data:
           if inst.operation.name == 'measure':
               p = qc.find_bit(inst.qubits[0]).index
               c = qc.find_bit(inst.clbits[0]).index
               if c < num_logical:
                   layout[c] = p
       return layout
   ```
2. **Harmonize Noise Model & Failure Injection:**
   In `strict_simulator.py`, combine thermal relaxation with gate depolarizing noise for both 1Q and 2Q gates:
   $$\mathcal{E}_{\text{gate}} = \mathcal{E}_{\text{thermal}} \circ \mathcal{E}_{\text{depol}}(p_{\text{error}})$$
   In `demo_validation.py`, scale $T_1$ and $T_2$ under mild failure ($T_1 \leftarrow T_1 / 1.5$) so mild perturbations produce genuine physical effects in simulation.
3. **Constrain Exponential ZNE Fitting:**
   Use non-linear bounded curve fitting (`scipy.optimize.curve_fit`) with parameter bounds:
   $$E(s) = A e^{-\alpha s}, \quad 0 \le A \le 1.0, \; \alpha \ge 0$$
   Do not select models based on post-hoc clipping. Disclose raw unconstrained fit failures.
4. **Pivot Research Narrative to Trade-Off Analysis:**
   Withdraw the indefensible claims of "10% crash elimination" and "universal superiority over IBM." Pivot the paper to an honest Pareto trade-off study:
   - Dynamic telemetry routing excels in sparse routing topologies when severe local defects occur, but incurs depth overhead (SWAPs) that degrades performance on simple linear circuits (GHZ) compared to IBM's global optimization.
5. **Log All Raw Intermediate Data:**
   Update the benchmark harness to log intermediate folded values $E(s=2.0)$ and $E(s=3.0)$, active physical qubit sets, and failure zone node lists in the results CSV.
