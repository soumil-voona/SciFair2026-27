# Phase 4A: Implementation Change Log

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
**Target Directory:** [`audit/phase4/`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase4/)  

---

## 1. Executive Summary of Changes

The Phase 3 and Phase 3B audits established four critical defects in the Phase 2/Showcase benchmark implementation:
1. **Layout Permutation Extraction Bug:** `get_qiskit_layout()` passed `initial_layout`, causing the simulator to trace out active physical wires and measure an unentangled ancilla wire on circuits with SWAPs, creating 12 artificial "catastrophic crashes" ($\langle P \rangle \approx 0.4855$).
2. **Simulator Noise Channel Bypass:** In `strict_simulator.py`, the executed branch `thermal_relaxation` bypassed `err_cx` (coupler error) and `x_gate_error`, while skipping measurement readout errors.
3. **Mild Failure Injection Invariance:** In `demo_validation.py`, mild failure did not modify $T_1$ or $T_2$, resulting in 100% baseline noise channels in the simulator.
4. **ZNE Model Selection Bias & Unphysical Overshoots:** Richardson extrapolation overshot $1.0$ in 70% of runs, exponential fitting lacked non-negative decay constraints, and outputs were silently clipped.

All four defects have been repaired in a clean, isolated directory (`audit/phase4/`) without modifying existing historical artifacts.

---

## 2. File-by-File Technical Changes & Scientific Rationale

### 2.1 [`repaired_measurement.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase4/repaired_measurement.py)
- **New Function:** `extract_transpiled_measurement_mapping(circuit, num_logical)`
  - **Mechanism:** Inspects each `measure physical_qubit -> meas[i]` instruction in the transpiled circuit. Associates logical qubit $i$ with the physical wire directly measured into classical bit $i$.
  - **Scientific Rationale:** When Qiskit transpilation inserts routing SWAPs, it moves the virtual qubit $q[i]$ to a different physical wire $p$, but always updates the final measurement to `measure p -> meas[i]`. Extracting this wiring eliminates the SWAP mis-tracking bug.
- **New Function:** `get_subsystem_logical_to_physical_mapping(physical_circuit, num_logical, custom_final_layout)`
  - **Mechanism:** Prioritizes explicit custom compiler output (`final_layout`), followed by direct measurement wiring, followed by Qiskit `final_index_layout()`.

### 2.2 [`repaired_simulator.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase4/repaired_simulator.py)
- **Composite Noise Architecture:**
  - Replaces the mutually exclusive `if noise_model == 'thermal_relaxation': ... else: depolarizing` branch with a composite pipeline:
    $$\mathcal{E}_{\text{gate}} = \mathcal{E}_{\text{depolarizing}}(p_{\text{error}}) \circ \mathcal{E}_{\text{thermal}}(T_1, T_2, \tau)$$
  - **Single-Qubit Gates ($\text{sx}, \text{x}$):** Applies thermal relaxation ($\tau = 35\text{ ns}$) composed with single-qubit depolarizing error $p_{1Q} = \text{props["x\_gate\_error"]}$. Virtual $\text{rz}$ gates remain strictly noiseless (duration 0).
  - **Two-Qubit Gates ($\text{cx}$):** Applies two-qubit thermal relaxation ($\tau = 300\text{ ns}$) composed with two-qubit depolarizing error extracted from the active coupler edge:
    $$p_{cx} = \text{hw\_graph.graph.edges}[p_0, p_1][\text{"error"}]$$
  - **Measurement Readout Noise:** Applies assignment bit-flip channels $\mathcal{E}_{ro}(\rho) = (1 - p_{ro})\rho + p_{ro} X \rho X$ to measured wires before state evaluation.
- **Subsystem Wire Alignment:**
  - Automatically identifies active physical wires, aligns wires carrying logical qubits $0 \dots n-1$ to wire indices $0 \dots n-1$, and traces out unmapped ancillas.

### 2.3 [`repaired_scenario.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase4/repaired_scenario.py)
- **Active Coherence Scaling Under Mild Failure:**
  - In `inject_repaired_regional_failure()`, mild failure actively scales $T_1$ and $T_2$ downward ($T_1 \leftarrow T_1 / 1.5, T_2 \leftarrow T_2 / 1.5$), in addition to scaling gate errors and readout errors.
  - Coupler edge errors adjacent to degraded qubits are actively scaled ($p_{cx} \leftarrow \min(0.80, p_{cx} \times 1.5)$).
- **Physical Monotonicity Guarantee:**
  - Severe failure scales coherence times by $20.0\times$ (floored at $1.0\mu\text{s}$) and gate errors by $20.0\times$.
  - Guarantees strict ordering: $\text{Noise}(\text{Baseline}) < \text{Noise}(\text{Mild}) < \text{Noise}(\text{Severe})$.
- **Bidirectional Snapshot & Revert:**
  - Saves and restores both node properties (`hw.qubit_properties`) and edge attributes (`hw.graph.edges`).

### 2.4 [`repaired_zne.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase4/repaired_zne.py)
- **Intermediate Scale Logging:**
  - Retains all raw measured expectation values $E(s)$ at every scale factor ($s = 1.0, 2.0, 3.0$).
- **Constrained Monotonic Exponential Fitting:**
  - Implements non-linear least squares curve fitting via `scipy.optimize.curve_fit`:
    $$E(s) = A e^{-\alpha s}, \quad \text{subject to } 0.0 \le A \le 1.0, \; \alpha \ge 0.0$$
  - Eliminates unconstrained log-linear overshoots ($A > 1.0$).
- **Transparent Selection & No Silent Clipping:**
  - Discloses model selection: Richardson is chosen when physically bounded; constrained exponential is chosen when Richardson overshoots.
  - Removes `np.clip()`. Logs raw estimates and absolute errors against the ideal reference ($|1.0 - \hat{E}(0)|$) side-by-side.

### 2.5 [`validation_tests.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase4/validation_tests.py)
- Self-contained test suite covering all 8 requirements of Phase 4A Task 4.
- Runs 8 tests in 0.55s with 100% PASS rate.
