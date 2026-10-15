# Phase 5A: Adversarial Code Audit of the Showcase Benchmark

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Phase:** Phase 5A — Pre-Pilot Adversarial Verification  
**Date:** October 11, 2026  
**Auditor:** Independent Adversarial Quantum Auditor & ISEF Gatekeeper  
**Target Codebase:** [`audit/showcase/`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/), [`routing/`](file:///Users/soumil/Desktop/SciFair2026-27/routing/)  

---

## 1. Executive Decision: NO-GO FOR A PILOT

Following a comprehensive, adversarial line-by-line inspection of the showcase benchmark source code and deterministic execution checks, the audit decision is an **UNAMBIGUOUS NO-GO**.

A pilot benchmark execution cannot be authorized. The showcase benchmark suffers from **five fatal stop conditions** that completely invalidate its central scientific conclusions:

1. **Measurement-Mapping Bug in Baseline Transpilation:** [`routing/validation/demo_validation.py:143`](file:///Users/soumil/Desktop/SciFair2026-27/routing/validation/demo_validation.py#L143) extracts `qc._layout.initial_layout` rather than the final layout. When IBM Level 3 transpilation inserts SWAPs, logical observables are projected onto the wrong physical wires. All 12 "catastrophic crashes" attributed to IBM (and the 10.0% crash rate headline claim) are **100% false software artifacts**. When evaluated on correct final wires, IBM Level 3 experiences **zero crashes** and **statistically significantly outperforms the custom L1 router** ($p = 0.0013$).
2. **Defect Invariance Under Mild Noise Injections:** Mild failure injection modifies only `readout_error`, `x_gate_error`, and `Macro_State`. Under default `noise_model='thermal_relaxation'`, [`audit/showcase/strict_simulator.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/strict_simulator.py) reads exclusively $T_1$ and $T_2$. Because $T_1$ and $T_2$ are unaltered in mild injections, **the physical noise channels added to the circuit are 100% identical to baseline**.
3. **ZNE Protocol Violation & Asymmetric Selection Bias:** [`audit/showcase/showcase_zne.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_zne.py) discards the prespecified Phase 4B Constrained Monotonic Exponential protocol. It implements an unconstrained log-linear fit, re-introduces the biased hybrid selection rule, silently clips out-of-range estimates with `np.clip()`, and never evaluates fit residuals despite claiming to do so in docstrings.
4. **Frozen Router Lookahead Cache:** [`routing/router_v2.py:15`](file:///Users/soumil/Desktop/SciFair2026-27/routing/router_v2.py#L15) computes Dijkstra distance matrix `self.dist_matrix` once at initialization. It is never recomputed during failure injection, leaving the router's communication and SWAP lookahead costs blind to injected regional defects.
5. **Physical Hardware Misrepresentation:** The hardware is an idealized 12x13 2D Cartesian grid (156 qubits, degree up to 4), yet [`audit/showcase/showcase_report.md:29`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_report.md#L29) claims evaluation on a "127-qubit heavy-hex lattice". Edge CX errors are synthetic heuristics and never loaded from telemetry.

---

## 2. Separation of Code Correctness from Scientific Validity

A rigorous audit distinguishes between software implementation defects and broader methodological validity:

- **Code Correctness Failures:**
  - `get_qiskit_layout()` extracts initial placement instead of final placement.
  - `strict_simulator.py` discards readout error and omits gate infidelities under thermal relaxation.
  - `showcase_zne.py` docstring claims residual-based model selection, but code contains zero residual comparison logic.
  - `fold_native_circuit()` suffers discrete round-to-even collapse for small CX counts ($s=2.0 \to s=1.0$).
  - `showcase_l1_router.py` caches `self.dist_matrix` and never updates it during benchmark trials.
- **Scientific Validity Failures:**
  - Claiming "fault tolerance" and "crash immunity" when baseline crashes are manufactured by reading the wrong qubits.
  - Claiming ZNE physical mitigation when models are unconstrained and clipped.
  - Claiming hardware validation on an IBM heavy-hex processor when executing on an idealized 2D Cartesian grid.
  - Comparing methods where defect targeting peeks only a single initial placement qubit (`initial_layout.values()[0]`) rather than stressing routed paths.

---

## 3. Comprehensive Audit Findings

### Finding 1: Measurement Layout Inversion / SWAP Blindness in Baseline Evaluation
- **Category:** Physical Wire Mapping & Measurement Correctness
- **Severity:** **CRITICAL / FATAL STOP CONDITION**
- **File & Line Evidence:** [`routing/validation/demo_validation.py:141-153`](file:///Users/soumil/Desktop/SciFair2026-27/routing/validation/demo_validation.py#L141-L153)
  ```python
  def get_qiskit_layout(qc, num_logical):
      try:
          virtual_bits_dict = qc._layout.initial_layout.get_virtual_bits()
          layout = {}
          for k, v in virtual_bits_dict.items():
              if getattr(k, 'register', None) and k.register.name == 'q' and k.index < num_logical:
                  layout[k.index] = v
  ```
- **Deterministic Test Verification:**
  - Evaluated 4-qubit QFT (Trial 2, `optimization_level=3`) under noiseless simulation (`noise_model='none'`).
  - Using `layout_initial` (`get_qiskit_layout`): $\langle P_{\text{ideal}} \rangle = \mathbf{0.500000}$ ($\Delta = -0.50$).
  - Using `layout_final` (`_layout.final_index_layout()`): $\langle P_{\text{ideal}} \rangle = \mathbf{1.000000000000000}$ ($\Delta < 10^{-15}$).
  - Evaluated 3-qubit asymmetric routing benchmark requiring SWAPs:
    - Initial layout: $\langle P_{\text{ideal}} \rangle = \mathbf{0.250000}$.
    - Final layout: $\langle P_{\text{ideal}} \rangle = \mathbf{1.000000000000000}$.
- **Implication:** In [`audit/showcase/run_showcase_benchmark.py:101-103`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/run_showcase_benchmark.py#L101-L103), IBM Level 3 circuits are evaluated using `layout_ibm = get_qiskit_layout(qc_ibm, 4)`. For custom L1 circuits (lines 122-125), `layout_l1_final = comp_l1["final_layout"]` is used. This created a blatant double standard: L1 was evaluated at its final positions, while IBM was evaluated at its initial positions. In Trials 2 and 3 of QFT, Qiskit routed with SWAPs, causing IBM's observable to artificially collapse to $0.4855$ across all 12 rows. The headline claim that IBM suffers 10% catastrophic crashes is completely false.
- **Recommended Action:** Replace `get_qiskit_layout` with `qc._layout.final_index_layout()` or extract the true permutation from transpiled measurement/final barrier gates.

---

### Finding 2: Physical Noise Invariance Under Mild Regional Failure Injection
- **Category:** Noise Modeling & Fault Injection
- **Severity:** **CRITICAL / FATAL STOP CONDITION**
- **File & Line Evidence:**
  - Injection definition in [`routing/validation/demo_validation.py:119-121,133-136`](file:///Users/soumil/Desktop/SciFair2026-27/routing/validation/demo_validation.py#L119-L136):
    ```python
    if severity == 'mild':
        mult = 1.5
        state = 1
    ...
    hw.qubit_properties[q]["readout_error"] = min(0.99, hw.qubit_properties[q]["readout_error"] * mult)
    hw.qubit_properties[q]["x_gate_error"] = min(0.99, hw.qubit_properties[q]["x_gate_error"] * mult)
    if state == 3:
        hw.qubit_properties[q]["T1"] = 1e-6
        hw.qubit_properties[q]["T2"] = 1e-6
    hw.qubit_properties[q]["Macro_State"] = state
    ```
  - Simulator consumption in [`audit/showcase/strict_simulator.py:90-101,110-124`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/strict_simulator.py#L90-L124):
    ```python
    if noise_model == 'thermal_relaxation':
        noisy_physical_qc.append(get_thermal_relaxation_1q(t1, t2, gate_time), [wire])
    else:
        noisy_physical_qc.append(get_1q_depolarizing_channel(err), [wire])
    ```
- **Implication:** Default benchmark runs set `noise_model='thermal_relaxation'`. Under mild failure injection, $T_1$ and $T_2$ are never touched. Therefore, the Kraus operators appended to the physical circuit under mild failure are **100% mathematically identical to nominal baseline**. The benchmark code claims to test "mild 2x noise bursts", but the physical simulator experiences zero noise change.
- **Recommended Action:** Unify noise channels into a consistent composite channel where both thermal relaxation and gate infidelities are modeled simultaneously, and ensure mild failure injections scale relaxation rates or gate errors that are actively simulated.

---

### Finding 3: Readout Errors Completely Discarded and Coupler Infidelities Omitted
- **Category:** Physical Noise Realism
- **Severity:** **HIGH**
- **File & Line Evidence:**
  - [`audit/showcase/strict_simulator.py:81-82`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/strict_simulator.py#L81-L82):
    ```python
    if name in ['measure', 'barrier']:
        continue
    ```
  - [`audit/showcase/strict_simulator.py:117-124`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/strict_simulator.py#L117-L124): Under default `thermal_relaxation`, edge error `hw_graph.graph.edges[p0, p1]["error"]` is never passed to any Kraus channel.
- **Implication:** Transmon readout error (typically 1–3%, scaling to 5–20% under state decay) is completely skipped. Furthermore, physical two-qubit gate errors (which are the dominant error mechanism on superconducting processors) are never modeled under default settings.
- **Recommended Action:** Model readout error via Kraus POVM or classical assignment matrices, and apply composite 2Q depolarizing noise alongside thermal relaxation.

---

### Finding 4: ZNE Engine Violates Prespecified Protocol, Reintroduces Asymmetric Bias, and Uses Silent Clipping
- **Category:** Zero-Noise Extrapolation Rigor
- **Severity:** **CRITICAL / FATAL STOP CONDITION**
- **File & Line Evidence:**
  - [`audit/showcase/showcase_zne.py:130-136`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_zne.py#L130-L136):
    ```python
    # Model 3: Monotonic Exponential Fit: y(s) = A * exp(-alpha * s)
    if np.all(y > 0):
        p_exp = np.polyfit(s, np.log(y), deg=1)
        y_exp_raw = float(np.exp(p_exp[1]))
    ```
  - Selection rule in [`audit/showcase/showcase_zne.py:148-156`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_zne.py#L148-L156):
    ```python
    if not overshoot_rich:
        selected_model = "richardson"
        selected_raw = y_rich_raw
    elif not overshoot_exp:
        selected_model = "exponential"
        selected_raw = y_exp_raw
    else:
        selected_model = "linear"
        selected_raw = y_lin_raw
    ```
  - Clipping in [`audit/showcase/showcase_zne.py:170`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_zne.py#L170):
    ```python
    "selected_bounded": float(np.clip(selected_raw, 0.0, 1.0))
    ```
- **Implication:**
  1. The code does **not** use `scipy.optimize.curve_fit` with $0 \le A \le 1.0$ and $\alpha \ge 0.0$. It runs unconstrained `polyfit` on logarithms, allowing $A > 1$ or exponential growth ($\alpha < 0$).
  2. The selection rule is the exact hybrid rule identified in Phase 4B as causing asymmetric truncation bias.
  3. The docstring claims: *"If all models in [0, 1], select model with lowest mean squared residual on observed points."* In the code, **residual checks are never executed**.
  4. For Richardson degree 2 on 3 scale points, the residual is mathematically zero ($0.0$), making residual comparisons meaningless.
  5. `np.clip()` masks unphysical extrapolations, violating transparency requirements.
- **Recommended Action:** Implement true non-linear bounded optimization via `curve_fit`, select Constrained Monotonic Exponential as the primary prespecified estimator without hybrid switching, and log raw unclipped values.

---

### Finding 5: Scale Factor Misrepresentation in Gate Folding for Low-CX Circuits
- **Category:** Unitary Pulse Folding & Scale Accuracy
- **Severity:** **HIGH**
- **File & Line Evidence:** [`audit/showcase/showcase_zne.py:36`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_zne.py#L36):
  ```python
  target_folds = int(np.round((scale_factor - 1.0) / 2.0 * num_cx))
  ```
- **Deterministic Test Verification:**
  - For a 1-CX circuit at requested scale $s = 2.0$:
    $(2.0 - 1.0)/2.0 \times 1 = 0.5$. In NumPy, IEEE round-to-even evaluates `np.round(0.5) == 0.0`.
    `target_folds = int(0.0) = 0`.
    **Realized CX count is 1; realized scale is 1.000, NOT 2.000**.
  - For a 3-CX circuit (e.g. 4-qubit GHZ) at $s = 2.0$:
    `target_folds = int(round(1.5)) = 2`.
    Realized CX count is $3 + 2 \times 2 = 7$.
    **Realized scale is $7 / 3 = 2.333$, NOT 2.000**.
  - In [`audit/showcase/run_showcase_benchmark.py:115,138`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/run_showcase_benchmark.py#L115-L138), extrapolation models are fitted against `scales = [1.0, 2.0, 3.0]`, ignoring the actual realized noise proxies.
- **Implication:** The extrapolation models are fitted against inaccurate noise coordinates, leading to systematic curvature distortion.
- **Recommended Action:** Pass dynamically computed realized scale factors $s_{\text{realized}} = N_{\text{CX,folded}} / N_{\text{CX,base}}$ to extrapolation routines.

---

### Finding 6: Router Distance Cache is Permanently Frozen at Initialization
- **Category:** Routing Algorithm Implementation
- **Severity:** **HIGH**
- **File & Line Evidence:**
  - [`routing/router_v2.py:15`](file:///Users/soumil/Desktop/SciFair2026-27/routing/router_v2.py#L15):
    `self.dist_matrix = self._compute_exact_swap_costs()` is called once in `__init__`.
  - [`audit/showcase/run_showcase_benchmark.py:52-53`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/run_showcase_benchmark.py#L52-L53):
    `router_calib` and `router_unweighted` are instantiated once before the trial loop.
  - In `router_v2.py:65,175`, `path_lengths` and `dist_matrix` directly reference `self.dist_matrix`.
- **Implication:** When `inject_regional_failure()` updates qubit properties and weights, `self.dist_matrix` is **never recomputed**. The router's Dijkstra shortest-path lookahead costs remain frozen to nominal unperturbed calibration values. The router does not evade defect zones during SWAP routing lookahead; only initial placement node scores update.
- **Recommended Action:** Add an explicit `update_routing_graph()` method to `ShowcaseL1Router` that re-runs `_compute_exact_swap_costs()` whenever the hardware graph is modified.

---

### Finding 7: Physical Hardware Topology Misrepresented
- **Category:** Hardware Architecture Claims
- **Severity:** **HIGH / SCIENTIFIC INTEGRITY**
- **File & Line Evidence:**
  - [`routing/hardware_graph.py:10,23-49`](file:///Users/soumil/Desktop/SciFair2026-27/routing/hardware_graph.py#L10-L49):
    Constructs an idealized 12x13 2D Cartesian grid with 156 qubits and degrees up to 4.
  - [`audit/showcase/showcase_report.md:29`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_report.md#L29):
    Claims evaluation on a *"127-qubit heavy-hex lattice"*.
  - [`routing/hardware_graph.py:151`](file:///Users/soumil/Desktop/SciFair2026-27/routing/hardware_graph.py#L151):
    Edge CX error is synthesized as `10.0 * gate_v + 2.0 * gate_u`, not real coupler telemetry.
- **Implication:** The benchmark is evaluated on a synthetic grid graph, not an IBM quantum processor. Claiming heavy-hex validation when running on a 2D grid is scientifically invalid.
- **Recommended Action:** Correct all documentation to state that the system is a 2D Cartesian grid emulator, or instantiate true heavy-hex coupling maps directly from `FakeMarrakesh` or IBM backend target dumps.

---

## 4. Remaining Blockers Preventing Pilot Authorization

Before any pilot benchmark can be authorized, the following 6 blockers must be resolved and independently audited:

1. **[BLOCKER 1] Fix Wire Permutation Tracking in Baseline:** Update `get_qiskit_layout()` to query `qc._layout.final_index_layout()`, ensuring IBM Level 3 is evaluated at its true terminal physical locations.
2. **[BLOCKER 2] Implement Active Composite Noise Simulation:** Replace mutually exclusive noise branches with a composite Markovian channel that simultaneously simulates thermal relaxation, depolarizing gate errors, and readout decay.
3. **[BLOCKER 3] Implement Non-Zero Mild Failure Scaling:** Ensure mild failure injections alter parameters that are actively simulated by the physical Kraus channels.
4. **[BLOCKER 4] Enforce Prespecified Constrained Exponential ZNE:** Remove `np.polyfit(s, np.log(y))` and replace it with `scipy.optimize.curve_fit` constrained to $0 \le A \le 1.0, \alpha \ge 0.0$ as the primary registered estimator. Eliminate hybrid model switching and silent clipping.
5. **[BLOCKER 5] Pass Realized Noise Scales to Extrapolation:** Dynamically calculate the realized CX folding ratio for each circuit and pass actual coordinates to the extrapolation solver.
6. **[BLOCKER 6] Refresh Router Distance Matrix on Hardware Perturbation:** Update `ShowcaseL1Router` to recompute `self.dist_matrix` following defect injection.
