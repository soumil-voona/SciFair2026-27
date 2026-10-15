# Phase 4C: Final Pilot Authorization Gate Decision

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** Quantum Compilation & Zero-Noise Extrapolation Showcase Benchmark  
**Phase:** Phase 4C — Final Pilot Authorization Gate  
**Date:** October 11, 2026  
**Auditor:** Independent Adversarial Scientific Auditor  
**Status:** **CONDITIONAL AUTHORIZATION GRANTED (PILOT READY UNDER FORMAL PROTOCOL)**  

---

## 1. Gate Determination

Based on the independent adversarial verification conducted in Phase 4C, the simulation pipeline in [`audit/phase4/`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase4/) is **authorized for the 40-run pilot benchmark**, subject to the strict scientific boundaries and pre-registered protocol defined below.

> [!IMPORTANT]
> **Stop Condition Strictly Observed:** In accordance with the Phase 4C mandate, the 40-run pilot has **NOT** been launched. Execution is halted at this gate. The pilot may be launched only when the user explicitly requests benchmark execution.

---

## 2. Risk & Scientific Boundary Ledger

Prior to executing the 40-run pilot, the following seven scientific boundaries are formally registered:

### 1. Measurement & Layout Mapping
- **Verified Fact:** The repaired measurement mapping extracts physical wires from transpiled `measure p -> meas[i]` instructions, tracking routing SWAPs to machine precision ($\Delta < 10^{-15}$).
- **Enforced Boundary:** All benchmark circuits must follow the standard `measure_all()` convention ($q_i \to meas[i]$). Arbitrary classical bit permutation is not supported.

### 2. Retraction of the "Conservative Upper Bound" Claim
- **Audit Discovery:** Due to Qiskit's parameterization of `depolarizing_error(p, n)`, passing raw RB error $r$ produces channel infidelity $r/2$ (for 1Q) and $3r/4$ (for 2Q). Furthermore, coherent over-rotation errors have diamond distances scaling as $\sqrt{r} \gg r$.
- **Enforced Boundary:** The claim that the composite noise model is a "conservative upper bound on total physical gate infidelity" is **retracted**. The model is formally designated as a **phenomenological composite Markovian noise model**.

### 3. Emulated Hardware Topology
- **Verified Fact:** The simulated processor is an **idealized 156-qubit Cartesian 2D grid** (undirected degree $\min 2, \max 4, \text{mean } 3.68$).
- **Enforced Boundary:** Benchmark publications and reports must explicitly state: *"Evaluates calibration-aware routing on a 156-qubit 2D grid emulator parameterized by empirical IBM Marrakesh calibration telemetry."* No claim of physical IBM Marrakesh heavy-hex hardware validation may be made.

### 4. Benchmark Informational Asymmetry
- **Verified Fact:** In `hardware_graph.py:119-126`, degraded physical qubits receive explicit macrostate penalties ($+1.5$ for mild, $+50.0$ node / $+100.0$ edge for severe). The L1 Router uses these penalties to avoid degraded zones. Qiskit's `Target` receives only physical gate error rates without macrostate penalties.
- **Enforced Boundary:** The research must frame the benchmark as evaluating whether **state-aware routing utilizing inferred macrostate penalties** outperforms **state-blind transpilation relying solely on static gate error rates**.

### 5. Prespecified ZNE Estimator
- **Verified Fact:** The primary estimator is prespecified as the **Constrained Monotonic Exponential**:
  $$\hat{E}_{\text{mitigated}} = A, \quad \text{fitted from } E(s) = A e^{-\alpha s} \quad \text{with } 0.0 \le A \le 1.0, \; \alpha \ge 0.0$$
- **Enforced Boundary:** The constrained exponential model is valid exclusively for positive projector/fidelity observables in $[0, 1]$. All raw Linear, Richardson, and intermediate scale measurements ($s \in [1.0, 2.0, 3.0]$) must be logged and reported side-by-side.

### 6. Nature of the Simulation
- **Verified Fact:** The simulator evaluates deterministic statevector/density-matrix expectation values via `AerSimulator(method='density_matrix')` ($N_{\text{shots}} = \infty$).
- **Enforced Boundary:** The study is documented as a deterministic expectation-value simulation; it does not simulate statistical finite-sampling shot noise.

### 7. Non-Tuning Constraint
- **Enforced Boundary:** No parameters of the L1 router, scoring weights, or noise channels may be tuned or adjusted based on preliminary pilot benchmark observations.

---

## 3. Pilot Benchmark Protocol Specifications

When authorized by the user, the 40-run pilot must adhere to the following deterministic parameters:
- **Sample Size:** $N = 40$ trials.
- **Circuits:** 4-qubit GHZ and 4-qubit QFT circuits.
- **Noise Conditions:** Baseline, Mild Regional Failure, Severe Regional Failure.
- **Failure Placement:** Randomized centers and targeted centers overlapping active circuits.
- **Transpiler Seeds:** Deterministic integer seeds ($1 \dots 40$).
- **Data Logging:** All raw trial records, layout mappings, intermediate folded expectations, and estimator errors must be written to an isolated CSV in `audit/phase4/` or `audit/pilot/`.

---

## 4. Final Authorization Sign-Off

The simulation pipeline has been repaired, rigorously validated, and subjected to independent adversarial challenge. With the formal retraction of inaccurate claims and the pre-registration of evaluation boundaries, the pipeline is **scientifically defensible and ready for pilot execution**.
