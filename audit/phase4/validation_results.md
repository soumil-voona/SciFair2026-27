# Phase 4A: Independent Validation Results

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** Quantum Compilation & Zero-Noise Extrapolation Showcase Benchmark  
**Phase:** Phase 4A — Pipeline Repair and Verification  
**Date:** October 10, 2026  
**Auditor / Engineer:** Independent Verification & Repair Gatekeeper  
**Test Suite:** [`audit/phase4/validation_tests.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase4/validation_tests.py)  
**Execution Environment:** Python 3.14 / Qiskit 1.x / Qiskit Aer / SciPy 1.15 / NetworkX / NumPy  
**Status:** **ALL 8 TESTS PASSED (100% PASS RATE)**  

---

## 1. Executive Summary

In accordance with the Phase 4A mandate, all four confirmed defects from Phase 3 and Phase 3B have been repaired and verified through inexpensive, deterministic unit tests before authorizing any benchmark runs:
1. **Measurement Permutation Mapping:** Verified on symmetric (GHZ), Fourier (QFT), and permutation-asymmetric states requiring routing SWAPs. Noiseless projector expectation matches the exact ideal reference within numerical precision ($\Delta < 10^{-15}$).
2. **Simulator Noise Channels:** Verified that 1Q thermal/depolarizing, 2Q coupler, and measurement readout errors are actively simulated. Proven by direct Kraus inspection and sensitivity tests where artificially spiking coupler error ($\Delta \langle P \rangle = -0.235$) and readout error ($\Delta \langle P \rangle = -0.179$) actively degrades observable output.
3. **Monotonic Degradation Ordering:** Verified that mild degradation ($1.5\times$ coherence degradation + coupler scaling) and severe degradation ($20\times$ degradation) produce distinct, quantitatively separated physical channels ($\Delta_{\text{Frobenius}} > 10^{-4}$ and $> 5 \times 10^{-3}$) and strictly monotonic observable decay: $\langle P \rangle_{\text{baseline}} (0.958) > \langle P \rangle_{\text{mild}} (0.943) > \langle P \rangle_{\text{severe}} (0.523)$.
4. **ZNE Extrapolation & Error Disclosure:** Verified that gate folding strictly preserves the logical unitary ($\mathcal{U}_{\text{fold}} \equiv \mathcal{U}_{\text{orig}}$). Enforced non-linear bounded exponential fitting ($0 \le A \le 1.0, \alpha \ge 0$), logged all intermediate noise scale expectations ($s=1.0, 2.0, 3.0$), removed silent clipping, and disclosed estimation errors against the ideal reference.

**Stop Condition Compliance:** The proposed 40-run pilot and large benchmarks have **not** been launched.

---

## 2. Test Execution Summary

```text
Loaded calibration data for ibm_marrakesh at 2026-09-06T11:02:56-05:00 (624 qubits).
........
----------------------------------------------------------------------
Ran 8 tests in 0.559s

OK
```

| Test Identifier | Description | Status | Tolerance | Actual Metric / Output |
| :--- | :--- | :---: | :---: | :---: |
| `test_01` | Noiseless correctness under diverse layouts (GHZ & QFT) | **PASS** | $\lvert \langle P \rangle - 1.0 \rvert \le 10^{-6}$ | $\langle P \rangle = 1.000000000000000$ ($\Delta < 4 \times 10^{-16}$) across 8 layouts |
| `test_02` | Permutation-asymmetric circuit with routing SWAPs | **PASS** | $\lvert \langle P_{\text{repaired}} \rangle - 1.0 \rvert \le 10^{-6}$ and $\langle P_{\text{inverted}} \rangle < 0.60$ | $\langle P_{\text{repaired}} \rangle = 1.000000$; Inverted mapping drops to $0.250000$ |
| `test_03` | Baseline, mild, severe channel discrimination | **PASS** | $\Delta_{\text{base,mild}} > 10^{-4}$, $\Delta_{\text{mild,sev}} > 5 \times 10^{-3}$ | $\Delta_{\text{base,mild}} = 1.793 \times 10^{-4}$; $\Delta_{\text{mild,sev}} = 6.622 \times 10^{-3}$ |
| `test_04` | Instruction-specific noise channel application | **PASS** | Structural sequence inspection | Virtual $RZ$ noiseless; $SX$ receives 1Q Kraus; $CX$ receives 2Q Kraus; Measure receives bit-flip |
| `test_05` | Active coupler and readout error sensitivity | **PASS** | $\Delta \langle P_{cx} \rangle > 0.10$, $\Delta \langle P_{ro} \rangle > 0.05$ | Baseline $0.7211 \to$ Spiked CX $0.4865$ ($\Delta = -0.2346$); Spiked RO $0.5419$ ($\Delta = -0.1792$) |
| `test_06` | Monotonic physical degradation ordering | **PASS** | $\langle P \rangle_{\text{base}} > \langle P \rangle_{\text{mild}} > \langle P \rangle_{\text{sev}}$ | Base: $0.958156 >$ Mild: $0.942851 >$ Severe: $0.523226$ |
| `test_07` | Repaired ZNE constrained fit & error disclosure | **PASS** | $A \le 1.0$, Convergence == True, Error reported | Case 1: Richardson overshot ($1.001$), Constrained Exp converged to $0.999669 \le 1.0$. Case 2: Inaccuracy disclosed ($0.43$, error $0.57$) |
| `test_08` | Unitary folding preserves logical circuit unitary | **PASS** | Operator equivalence | Scale 2.0 ($s=2.0$): `equiv == True`; Scale 3.0 ($s=3.0$): `equiv == True` |

---

## 3. Detailed Test Breakdown and Numerical Outputs

### Test 1: Noiseless Logical Correctness Under Different Layouts
- **File & Function:** `TestPhase4Validation.test_01_noiseless_correctness_under_different_layouts`
- **Methodology:** 4-qubit GHZ and 4-qubit QFT circuits were transpiled onto `ibm_marrakesh` calibration graph using optimization level 3 across 4 different transpiler random seeds (`seed = 1, 2, 4, 7`).
- **Ideal Reference:** Statevector computed directly from logical reference circuit without measurement or routing operations: $\hat{P}_{\text{ideal}} = \lvert \psi_{\text{ideal}} \rangle \langle \psi_{\text{ideal}} \rvert$.
- **Results:**
  - **GHZ Circuit:**
    - Seed 1: $\langle P \rangle = 0.9999999999999998$, Mapping: `{0: 149, 1: 148, 2: 147, 3: 146}`
    - Seed 2: $\langle P \rangle = 0.9999999999999998$, Mapping: `{0: 149, 1: 148, 2: 147, 3: 146}`
    - Seed 4: $\langle P \rangle = 0.9999999999999998$, Mapping: `{0: 149, 1: 148, 2: 147, 3: 146}`
    - Seed 7: $\langle P \rangle = 0.9999999999999998$, Mapping: `{0: 149, 1: 148, 2: 147, 3: 146}`
  - **QFT Circuit:**
    - Seed 1: $\langle P \rangle = 0.9999999999999997$, Mapping: `{0: 21, 1: 20, 2: 9, 3: 8}`
    - Seed 2: $\langle P \rangle = 0.9999999999999996$, Mapping: `{0: 12, 1: 13, 2: 14, 3: 2}`
    - Seed 4: $\langle P \rangle = 0.9999999999999996$, Mapping: `{0: 8, 1: 20, 2: 9, 3: 21}`
    - Seed 7: $\langle P \rangle = 0.9999999999999996$, Mapping: `{0: 8, 1: 20, 2: 9, 3: 21}`
- **Conclusion:** **PASS**. Under all layout configurations, the repaired mapping completely recovers the noiseless state with zero truncation error ($\Delta < 4 \times 10^{-16}$).

---

### Test 2: Permutation-Asymmetric Circuit with Routing SWAPs
- **File & Function:** `TestPhase4Validation.test_02_permutation_asymmetric_circuit_with_swaps`
- **Methodology:**
  - Logical circuit: $q_0 \leftarrow X, q_1 \leftarrow H, q_2 \leftarrow \lvert 0 \rangle$, followed by $CX(q_0, q_2)$. The state is:
    $$\lvert \psi \rangle = \frac{1}{\sqrt{2}} (\lvert 101 \rangle + \lvert 111 \rangle)$$
  - This state is strictly non-invariant under exchanging qubits 0 and 1:
    $$\text{SWAP}_{0,1} \lvert \psi \rangle = \frac{1}{\sqrt{2}} (\lvert 011 \rangle + \lvert 111 \rangle) \implies \lvert \langle \psi \mid \text{SWAP}_{0,1} \mid \psi \rangle \rvert^2 = \frac{1}{4} = 0.25$$
  - Target coupling map is a strict linear chain $0 - 1 - 2$. Executing $CX(0, 2)$ forces the compiler to insert a SWAP between wires 0 and 1.
- **Results:**
  - Transpiled mapping detected: Logical 0 on wire 0, Logical 1 on wire 2, Logical 2 on wire 1 (`{0: 0, 1: 2, 2: 1}`).
  - Repaired observable evaluation: $\langle P \rangle = 0.9999999999999998$ (**PASS**).
  - Inverted layout test (swapping logical 0 and 1): $\langle P \rangle = 0.2500000000000000$ (**PASS**).
- **Conclusion:** **PASS**. Proves that the repaired measurement extraction accurately tracks the permutation induced by routing SWAPs on non-symmetric quantum states.

---

### Test 3: Channel Discrimination Across Degradation Regimes
- **File & Function:** `TestPhase4Validation.test_03_baseline_mild_severe_channel_discrimination`
- **Methodology:** Evaluated physical single-qubit Kraus superoperators for physical qubit 10 across Baseline, Mild Failure, and Severe Failure.
- **Parameters:**
  - Baseline: $T_1 = 271.77\mu\text{s}, T_2 = 145.20\mu\text{s}$
  - Mild ($1.5\times$ scaling): $T_1 = 181.18\mu\text{s}, T_2 = 96.80\mu\text{s}$
  - Severe ($20\times$ scaling): $T_1 = 13.59\mu\text{s}, T_2 = 7.26\mu\text{s}$
- **Results:**
  - $\lVert \mathcal{E}_{\text{baseline}} - \mathcal{E}_{\text{mild}} \rVert_{\text{Frobenius}} = 1.793 \times 10^{-4} > 1.0 \times 10^{-4}$ (**PASS**).
  - $\lVert \mathcal{E}_{\text{mild}} - \mathcal{E}_{\text{severe}} \rVert_{\text{Frobenius}} = 6.622 \times 10^{-3} > 5.0 \times 10^{-3}$ (**PASS**).
- **Conclusion:** **PASS**. Fixes the Phase 3 defect where mild failure was invariant. All three regimes generate physically distinct, non-overlapping Kraus channels.

---

### Test 4: Instruction-Specific Noise Channel Application
- **File & Function:** `TestPhase4Validation.test_04_instruction_specific_noise_channel_application`
- **Methodology:** Traced circuit instruction stream for $RZ(0.5, 0) \to SX(0) \to CX(0, 1) \to \text{Measure}$.
- **Results:**
  - Virtual $RZ$: Preceded and followed by zero error channels (duration $\tau = 0$, completely noiseless).
  - Single-qubit $SX$: Followed by single-qubit thermal relaxation channel ($\tau = 35\text{ns}$) composed with single-qubit depolarizing channel ($p = \text{props}["x\_gate\_error"]$).
  - Two-qubit $CX$: Followed by two-qubit thermal relaxation channel ($\tau = 300\text{ns}$) composed with edge depolarizing channel ($p = \text{edges}[p_0, p_1][\text{"error"}]$).
  - Measurement: Followed by classical assignment bit-flip channel ($p_{ro}$).
- **Conclusion:** **PASS**. Confirms proper channel synthesis and ensures no accidental double-counting or skipped instructions.

---

### Test 5: Coupler and Readout Error Sensitivity
- **File & Function:** `TestPhase4Validation.test_05_coupler_and_readout_errors_actively_simulated`
- **Methodology:** 2-qubit Bell state circuit simulated with baseline composite noise, then evaluated with intentionally perturbed error parameters.
- **Results:**
  - Baseline Expectation: $\langle P \rangle = 0.721071$
  - Perturbed Coupler Error ($p_{cx} \leftarrow 0.50$): $\langle P \rangle = 0.486504$ ($\Delta = -0.234567$) (**PASS**)
  - Perturbed Readout Error ($p_{ro} \leftarrow 0.40$): $\langle P \rangle = 0.541885$ ($\Delta = -0.179186$) (**PASS**)
- **Conclusion:** **PASS**. Coupler and readout errors are actively driving simulator outputs and are not bypassed.

---

### Test 6: Monotonic Physical Degradation Ordering
- **File & Function:** `TestPhase4Validation.test_06_monotonic_physical_degradation_ordering`
- **Methodology:** 4-qubit linear entangling circuit transpiled to physical hardware. Evaluated across Baseline, Regional Mild Failure, and Regional Severe Failure on the active circuit center.
- **Results:**
  - Baseline: $\langle P \rangle = 0.958156$
  - Mild Degradation: $\langle P \rangle = 0.942851$
  - Severe Degradation: $\langle P \rangle = 0.523226$
  - Ordering: $\langle P \rangle_{\text{baseline}} > \langle P \rangle_{\text{mild}} > \langle P \rangle_{\text{severe}}$ strictly satisfied (**PASS**).
- **Conclusion:** **PASS**. Monotonicity holds without inversions or invariances.

---

### Test 7: Repaired ZNE Constrained Fitting & Error Disclosure
- **File & Function:** `TestPhase4Validation.test_07_repaired_zne_constrained_fitting_and_inaccuracy_logging`
- **Methodology:** Tested multi-model extrapolation on two synthetic noise curves:
  1. *Perturbative decay:* $\vec{E} = [0.985, 0.970, 0.956]$ at scales $s = [1.0, 2.0, 3.0]$.
  2. *Extreme noise collapse:* $\vec{E} = [0.35, 0.30, 0.28]$ at scales $s = [1.0, 2.0, 3.0]$.
- **Results:**
  - **Perturbative Case:**
    - Raw Richardson estimate: $\hat{E}(0) = 1.001000$ (`overshoot_richardson = True`).
    - Constrained Non-linear Fit: $A = 0.999669 \le 1.0, \alpha = 0.014932$ (`converged = True`).
    - Model Selection: Chose `bounded_monotonic_exponential` ($0.999669$).
    - Absolute Error vs Ideal $1.0$: $3.309 \times 10^{-4}$ (disclosed, no clipping) (**PASS**).
  - **Extreme Noise Case:**
    - Raw Richardson estimate: $\hat{E}(0) = 0.430000$ (`overshoot = False`).
    - Constrained Exponential estimate: $A = 0.388250$.
    - Selected Estimate: $0.430000$.
    - Absolute Error vs Ideal $1.0$: $0.570000$ (**PASS**). Disclosed transparently; proves the pipeline logs large errors rather than artificially forcing or clipping them to 1.0.
- **Conclusion:** **PASS**.

---

### Test 8: Unitary Equivalence of Native Circuit Folding
- **File & Function:** `TestPhase4Validation.test_08_native_unitary_folding_preserves_equivalence`
- **Methodology:** Evaluated circuit unitary matrix equivalence $\mathcal{U}_{\text{folded}} \equiv \mathcal{U}_{\text{orig}}$ for native folded circuits at scales $s=2.0$ and $s=3.0$ via Qiskit `Operator.equiv()`.
- **Results:**
  - Scale $s = 2.0$: `Operator(qc).equiv(Operator(qc_s2)) == True` (**PASS**)
  - Scale $s = 3.0$: `Operator(qc).equiv(Operator(qc_s3)) == True` (**PASS**)
- **Conclusion:** **PASS**. Folding introduces zero unitary distortion in the noiseless limit.

---

## 4. Known Limitations & Scope Boundaries

1. **Statevector Projector vs. Hardware Sampling:** The simulator uses density matrix / statevector operations to project onto $\lvert \psi_{\text{ideal}} \rangle \langle \psi_{\text{ideal}} \rvert$. On real quantum hardware, evaluating an arbitrary $n$-qubit projector requires either full state tomography or a Loschmidt echo circuit ($U^\dagger U$). For the simulation pipeline, density matrix projection is physically exact and numerically efficient.
2. **Coupling Topologies:** The validation test suite validated linear chain topologies ($0-1-2$) and heavy-hex subgraphs of `ibm_marrakesh` (624 qubits). Arbitrary irregular topologies should be re-validated if tested in future phases.
3. **ZNE Inaccuracy in Strong Noise Regimes:** When circuit depth is large and noise drives the state close to the completely mixed state ($\rho \approx I / 2^n$), ZNE cannot reconstruct the ideal expectation. The repaired pipeline accurately flags and logs these failures rather than clipping or producing artificial confidence.

---

## 5. Verification Sign-off & Stop Condition

All defects identified in Phase 3 and Phase 3B audits have been systematically repaired and independently verified. The simulation pipeline is now mathematically sound and physically defensible.

**Current Status:** All Phase 4A requirements are satisfied. The 40-run pilot remains unlaunched pending formal authorization.
