# Phase 5A: Ordered Remediation & Fix Plan for Pre-Pilot Authorization

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Phase:** Phase 5A Deliverable 5  
**Target Next Phase:** Phase 5B — Implementation of Approved Fixes & Verification Gate  
**Date:** October 11, 2026  
**Auditor:** Independent Adversarial Quantum Auditor & ISEF Gatekeeper  

---

## 1. Scope & Execution Rules

1. **Strict Prohibition on Premature Implementation:** This document establishes the precise, ordered specifications for required code repairs. **No code modifications are to be executed during Phase 5A.**
2. **Phase 5B Mandate:** Implementation shall occur strictly under Phase 5B, followed by microscopic deterministic verification against the benchmark gates before any full benchmark runs.
3. **Separation of Concerns:** Repairs are categorized strictly into **Essential Fixes** (mandatory blockers required to achieve scientific validity) and **Optional Improvements** (architectural refinements that enhance rigor but do not block a pilot).

---

## 2. Essential Fixes (Required for Pilot Authorization)

### Fix 1: Correct Final Wire Permutation Tracking in Baseline Evaluation
- **Target File:** [`routing/validation/demo_validation.py`](file:///Users/soumil/Desktop/SciFair2026-27/routing/validation/demo_validation.py#L141-L153)
- **Current Defect:** `get_qiskit_layout(qc, num_logical)` queries `qc._layout.initial_layout.get_virtual_bits()`. When Qiskit Level 3 transpilation inserts SWAPs, logical qubits end up on different physical wires at circuit termination. Measuring with initial layout evaluates the ideal state projector on incorrect wires, collapsing observable fidelity to $\sim 0.50$ (QFT) and $0.25$ (asymmetric routing).
- **Proposed Code Specification:**
  ```python
  def get_qiskit_layout(qc, num_logical):
      """
      Extracts the final physical wire index for each logical qubit [0...num_logical-1]
      at circuit completion, accurately accounting for all transpiler-inserted SWAPs.
      """
      if hasattr(qc, '_layout') and qc._layout is not None:
          # Prefer final_index_layout if available
          if hasattr(qc._layout, 'final_index_layout') and qc._layout.final_index_layout() is not None:
              fil = qc._layout.final_index_layout()
              return {i: fil[i] for i in range(num_logical)}
          # Fallback to final_layout mapping
          if hasattr(qc._layout, 'final_layout') and qc._layout.final_layout is not None:
              fl = qc._layout.final_layout
              # Map virtual bits through final layout
              pass
      # Fallback: inspect classical register measurements or return identity
      return {i: i for i in range(num_logical)}
  ```
- **Verification Gate:**
  - In noiseless simulation (`noise_model='none'`), transpiled 4-qubit QFT (seeds 1, 2, 3) must achieve $\langle P_{\text{ideal}} \rangle = 1.000000000000000$ ($\Delta < 10^{-14}$).
  - Transpiled 3-qubit asymmetric chain requiring SWAPs must achieve $\langle P_{\text{ideal}} \rangle = 1.000000000000000$.

---

### Fix 2: Implement Unified Composite Noise Modeling in Strict Simulator
- **Target File:** [`audit/showcase/strict_simulator.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/strict_simulator.py#L90-L128)
- **Current Defect:** Lines 97–101 and 117–124 implement mutually exclusive `if noise_model == 'thermal_relaxation': ... else: depolarizing` branches. Under default thermal relaxation, RB gate infidelities (`x_gate_error`, `edge['error']`) are completely skipped.
- **Proposed Code Specification:**
  ```python
  # Compose thermal relaxation and depolarizing channels sequentially
  if noise_model == 'composite':
      t_chan = get_thermal_relaxation_1q(t1, t2, gate_time)
      # Convert reported RB infidelity r to depolarizing parameter lambda = 2*r
      depol_chan = get_1q_depolarizing_channel(2.0 * err)
      noisy_physical_qc.append(t_chan, [wire])
      noisy_physical_qc.append(depol_chan, [wire])
  ```
  *(Same sequential composition for 2-qubit CX gates with $\lambda = \frac{4}{3} r_{\text{cx}}$).*
- **Verification Gate:**
  - When $T_1 = 100\mu\text{s}$ and $r_{\text{gate}} > 0$, gate infidelity must measurably depress circuit expectation compared to thermal relaxation alone.

---

### Fix 3: Implement Active Failure Scaling in Injection Engine
- **Target File:** [`routing/validation/demo_validation.py`](file:///Users/soumil/Desktop/SciFair2026-27/routing/validation/demo_validation.py#L108-L139)
- **Current Defect:** Mild failure injection alters only `readout_error`, `x_gate_error`, and `Macro_State`, leaving $T_1$ and $T_2$ untouched. Under default thermal relaxation, the physical simulator experiences zero noise change.
- **Proposed Code Specification:**
  ```python
  if severity == 'mild':
      mult = 1.5
      state = 1
      # Actively degrade T1/T2 to ensure physical Kraus channels reflect the mild burst
      hw.qubit_properties[q]["T1"] = max(1e-6, hw.qubit_properties[q]["T1"] / mult)
      hw.qubit_properties[q]["T2"] = max(1e-6, hw.qubit_properties[q]["T2"] / mult)
  ```
- **Verification Gate:**
  - A deterministic check on physical qubit $q$ must confirm that the Kraus channel under mild injection produces higher trace-distance infidelity than nominal baseline.

---

### Fix 4: Restore Prespecified Constrained Monotonic Exponential ZNE
- **Target File:** [`audit/showcase/showcase_zne.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_zne.py#L105-L171)
- **Current Defect:** Uses unconstrained log-linear `np.polyfit`, re-introduces the biased hybrid selection rule, never checks residuals, and silently masks out-of-range estimates with `np.clip()`.
- **Proposed Code Specification:**
  1. Define non-linear bounded fit via `scipy.optimize.curve_fit`:
     $$E(s) = A e^{-\alpha s}, \quad \text{bounds: } 0.0 \le A \le 1.0, \; \alpha \ge 0.0$$
  2. Designate Constrained Monotonic Exponential as the single prespecified primary estimator.
  3. Remove hybrid model switching based on $\hat{E}_{\text{rich}} > 1.0$.
  4. Retain and log all raw intermediate models (`raw_richardson`, `raw_linear`, `constrained_exponential`) without silent clipping.
- **Verification Gate:**
  - Under decaying curves $[0.985, 0.970, 0.956]$, the estimator must yield $A \le 1.0$ by construction without triggering clipping flags.

---

### Fix 5: Pass Realized Noise Scale Proxies to Extrapolation Solver
- **Target File:** [`audit/showcase/showcase_zne.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_zne.py#L11-L57) & [`audit/showcase/run_showcase_benchmark.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/run_showcase_benchmark.py#L110-L115)
- **Current Defect:** On small CX circuits (e.g. 1 CX gate), requested scale $2.0$ yields zero added folds due to `np.round(0.5) == 0`. Realized scale is $1.0$, but extrapolation fits against $s = [1.0, 2.0, 3.0]$.
- **Proposed Code Specification:**
  ```python
  def fold_native_circuit_with_scale(circuit: QuantumCircuit, scale_factor: float, rng=None):
      # ... fold circuit ...
      base_cx = count_cx(circuit)
      folded_cx = count_cx(folded)
      realized_scale = folded_cx / base_cx if base_cx > 0 else 1.0
      return folded, realized_scale
  ```
  Pass the actual vector $\vec{s}_{\text{realized}}$ to `multi_model_zne_extrapolation`.
- **Verification Gate:**
  - For a 1-CX circuit at requested scale 2.0, solver must fit at $(s_1, s_2, s_3) = (1.0, 1.0, 3.0)$ or adjust fold target computation.

---

### Fix 6: Refresh Router Distance Matrix Upon Defect Injection
- **Target File:** [`routing/router_v2.py`](file:///Users/soumil/Desktop/SciFair2026-27/routing/router_v2.py#L15,L175) & [`audit/showcase/showcase_l1_router.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_l1_router.py)
- **Current Defect:** `self.dist_matrix` is computed once at initialization and never recomputed when `hw.update_weights()` modifies graph edge weights.
- **Proposed Code Specification:**
  ```python
  class ShowcaseL1Router:
      def update_topology(self):
          self.raw_router.dist_matrix = self.raw_router._compute_exact_swap_costs()
  ```
  Call `router_calib.update_topology()` immediately following `inject_regional_failure()`.
- **Verification Gate:**
  - Injected +100 edge penalties must alter shortest path lengths in `dist_matrix`.

---

## 3. Optional Improvements (Non-Blocking Architectural Enhancements)

| ID | Description | Impact | Recommendation |
| :---: | :--- | :--- | :--- |
| **OPT-1** | **Authentic Heavy-Hex Topology** | Replaces synthetic 12x13 grid with Qiskit `FakeMarrakesh` coupling map. | Recommended for ISEF paper submission to eliminate synthetic grid critique. |
| **OPT-2** | **Readout Error POVM Channel** | Inserts POVM or bit-flip assignment matrices on measurement operations. | Enhances physical realism of transmon readout decay. |
| **OPT-3** | **Independent Pipeline RNGs** | Allocates isolated `np.random.default_rng` seeds per method and trial. | Eliminates cross-method random sequence coupling during ZNE pulse folding. |
| **OPT-4** | **Automated Report Generation** | Automatically writes `showcase_report.md` tables directly from CSV rows. | Prevents transcription errors (such as the minimum value mismatches found in Phase 5A). |

---

## 4. Phase 5B Execution Roadmap

```mermaid
graph TD
    A["Phase 5A Audit Sign-Off (NO-GO)"] --> B["Phase 5B.1: Implement Fix 1 (Wire Permutation)"]
    B --> C["Phase 5B.2: Implement Fix 2 & 3 (Noise Model & Mild Scaling)"]
    C --> D["Phase 5B.3: Implement Fix 4 & 5 (ZNE Engine & Realized Scales)"]
    D --> E["Phase 5B.4: Implement Fix 6 (Router Distance Cache Refresh)"]
    E --> F["Phase 5B.5: Deterministic Unit & Smoke Test Gate"]
    F --> G["Phase 5C: Authorized 10-Trial Pilot Benchmark"]
```

**Approval Gate:** No benchmark execution (even a 10-trial pilot) shall proceed until all 6 Essential Fixes pass deterministic unit tests with zero exceptions and exact noiseless identity preservation.
