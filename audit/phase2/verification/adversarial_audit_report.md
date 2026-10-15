# SciFair Phase 2.1 — Adversarial Audit Report of Corrected Pilot

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Document Location:** `audit/phase2/verification/adversarial_audit_report.md`  
**Auditor:** Independent Quantum Researcher & Skeptical ISEF Judge  
**Audit Target:** All Phase 2 files and outputs in `audit/phase2/`  

---

## 1. Executive Summary & Validation Gate Verdicts

| Validation Gate | Status | Key Finding |
| :--- | :---: | :--- |
| **Gate 1: Common Hardware Target & Basis** | **PASS** | `validate_circuit_native_basis()` strictly enforces $\mathcal{B} = \{\text{cx}, \text{rz}, \text{sx}, \text{x}, \text{measure}, \text{barrier}\}$. Non-native gates raise immediate `ValueError`. |
| **Gate 2: Noise Coverage & Leakage** | **PASS** | Kraus channels cover every native instruction. Unit tests prove un-decomposed gates cannot pass silently. |
| **Gate 3: Noise Severity Discrimination** | **FAIL** | IBM observable values were **100% identical** between mild and severe conditions in the pilot due to randomized failure zones missing the active layout. |
| **Gate 4: Observable Formulation & State Overlap** | **CONDITIONAL PASS** | Projector expectation $\langle \hat{P}_{\text{ideal}} \rangle$ is mathematically well-defined, but requires inverse unitary measurement transformations on physical hardware. |
| **Gate 5: Zero-Noise Extrapolation (ZNE)** | **FAIL** | Raw Richardson ZNE overshoots physical probability bounds ($\langle \hat{P} \rangle = 1.000488 > 1.0$), and clipping to $1.000$ conceals extrapolation instability. |
| **Gate 6: Compiler Equivalence & Permutations** | **CONDITIONAL PASS** | Unitary equivalence confirmed after native gate decomposition. Wire permutation tracking in simulation requires strict alignment with final physical layout. |

**OVERALL RECOMMENDATION:** **BLOCK FULL BENCHMARK.**  
The full benchmark must remain blocked until:
1. Targeted failure zones are placed directly on active compiled qubit paths to properly stress-test mild vs. severe degradation.
2. Raw unclipped ZNE estimates, extrapolation confidence bounds, and exponential decay fits are logged to prevent unphysical probability overshoots ($>1.0$).

---

## 2. In-Depth Adversarial Findings

### Finding 1: Why IBM Observables Were Identical Between Mild and Severe Conditions
In [`audit/phase2/pilot_validation_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase2/pilot_validation_results.csv), the IBM observables were completely identical across severities:
- GHZ IBM Obs: `0.986067` (Mild) and `0.986067` (Severe)
- QFT IBM Obs: `0.970411` (Mild) and `0.970411` (Severe)

**Exact Root Cause Traced in Source Code:**
1. In [`audit/phase2/run_pilot_validation.py: line 50`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase2/run_pilot_validation.py#L50), `center, _ = generate_scenario_metadata(hw, 'random', rng)` picks a random center qubit on the 156-qubit graph.
2. In the 4 pilot runs, the randomized failure zones were centered at:
   - Run 0 (GHZ Mild): Center `132`, Failure Zone: `[132, 120, 133, 144, 108, 121, 134, 145]`
   - Run 1 (GHZ Severe): Center `27`, Failure Zone: `[27, 15, 26, 28, 39, 3, 14, 16, 25, 38, 29, 40, 51]`
   - Run 2 (QFT Mild): Center `4`, Failure Zone: `[4, 3, 5, 16, 2, 15, 6, 17, 28]`
   - Run 3 (QFT Severe): Center `99`, Failure Zone: `[99, 87, 98, 100, 111, 75, 86, 88, 97, 110, 101, 112, 123]`
3. Meanwhile, the Qiskit Level 3 transpiler deterministically mapped the 4-qubit GHZ circuit to physical qubits `[149, 148, 147, 146]` and QFT to `[20, 21, 9, 10]`.
4. In **all four pilot conditions**, the active IBM qubits had an **empty intersection ($\emptyset$) with the failure zone**.
5. Consequently, the noise parameters on the active IBM qubits were completely untouched baseline values in both runs, producing identical floating-point numbers.
6. *Unit Test Verification:* [`audit/phase2/verification/test_adversarial_audit.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase2/verification/test_adversarial_audit.py) (`test_noise_sensitivity`) proves that when a failure zone *does* intersect active qubits, the observable drops from $0.993$ to $<0.89$ ($p < 0.001$).

---

### Finding 2: Gate-Folding and Raw ZNE Extrapolation Overshoot
In [`audit/phase2/corrected_zne.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase2/corrected_zne.py), native CX unitary folding correctly scales 2Q gate counts without changing the logical unitary ($U_{\text{folded}} \equiv U$).

However, the extrapolation model exposes a classic numerical vulnerability:
- **Measured Expectation Values:**
  - Scale $s=1.0$: $\langle P \rangle = 0.986929$
  - Scale $s=2.0$: $\langle P \rangle = 0.975258$
  - Scale $s=3.0$: $\langle P \rangle = 0.965474$
- **Richardson Extrapolation (deg=2):**
  $$\lim_{s \to 0} P(s) = \mathbf{1.000488} > 1.0$$
- **Clipping Artifact:** The pilot silently clipped this to `1.000000`.
- *Scientific Risk:* Clipping hides unphysical estimator variance. An ISEF judge or peer reviewer will challenge any reported $1.000$ fidelity as a ceiling artifact.
- *Remediation:*
  1. Always report the **raw unclipped estimate** alongside any bounded estimator.
  2. Implement monotonic exponential decay fitting ($E(s) = A e^{-\alpha s}$), which is bounded below $A \le 1.0$ under standard Lindbladian dissipation.

---

### Finding 3: Observable Formulation & State Overlap Realism
- The observable measured is the State Projector $\hat{P}_{\text{ideal}} = |\psi_{\text{ideal}}\rangle\langle\psi_{\text{ideal}}|$.
- **Simulation Procedure:** The simulator computes $\text{Tr}(\rho \hat{P}_{\text{ideal}})$.
- **Real-Hardware Implementation Requirement:** To measure $\langle \hat{P}_{\text{ideal}} \rangle$ on physical hardware without full state tomography, one must append the adjoint logical circuit $U^\dagger$ before measurement and count the frequency of the all-zero bitstring $|0\dots0\rangle$:
  $$\langle \hat{P}_{\text{ideal}} \rangle = P(|0\dots0\rangle \text{ in } U^\dagger \rho U)$$
  This is the standard **Loschmidt Echo / Randomized Benchmarking inversion protocol**.
- *Methodology Clarification:* This distinction must be explicitly stated in the paper so judges understand the physical measurement basis.

---

## 3. Prioritized Blockers Before Full Benchmark Execution

1. **[BLOCKER 1] Target-Intersecting Failure Injection:**
   Update scenario generation so that at least 50% of trials inject failures directly on candidate compiler layouts to measure true catastrophic crash prevention vs. benign avoidance.
2. **[BLOCKER 2] Unclipped ZNE Logging & Exponential Extrapolation:**
   Log both raw polynomial and exponential ZNE estimates. Forbid silent clipping to $1.000$.
3. **[BLOCKER 3] Multi-Backend Baseline Validation:**
   Ensure calibration snapshots from multiple dates and backends (`ibm_marrakesh`, `ibm_fez`) are tested to prevent single-timestamp bias.

---

## 4. Final Audit Verdict

The Phase 2 repairs successfully eliminated the critical "Phantom Gate" basis loophole. However, **the pilot does NOT pass Gate 3 (Severity Discrimination) and Gate 5 (ZNE Overshoot).**

**The full benchmark is officially BLOCKED** until Blockers 1 and 2 are resolved and verified.
