# Phase 5B: Code Repair Log & Verification Rationale

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Phase:** Phase 5B — Code Repair Implementation & Microscopic Verification  
**Date:** October 12, 2026  
**Auditor / Implementer:** Independent Adversarial Quantum Auditor & ISEF Gatekeeper  

---

## 1. Overview & Repair Scope

In Phase 5A, six critical blockers were identified that completely undermined the scientific validity of the showcase benchmark suite. In accordance with the Phase 5B mandate, minimal, targeted repairs were executed across five core files. No historical CSVs or audit reports were modified.

---

## 2. Itemized Code Modifications

### Repair 1: Wire Permutation & Final Placement Tracking in Baseline Transpilation
- **Target File:** [`routing/validation/demo_validation.py:141-171`](file:///Users/soumil/Desktop/SciFair2026-27/routing/validation/demo_validation.py#L141-L171)
- **Defect Addressed:** [`get_qiskit_layout()`](file:///Users/soumil/Desktop/SciFair2026-27/routing/validation/demo_validation.py#L141) extracted `initial_layout.get_virtual_bits()`, completely ignoring transpiler-inserted routing SWAPs. When Qiskit transpiled QFT or asymmetric routing benchmarks, logical qubits terminated on different physical wires than their initial placement, causing ideal state projectors to be evaluated on wrong physical wires and artificially collapsing expectation values to $0.50$ and $0.25$ under zero noise.
- **Code Changes:**
  1. Implemented terminal measurement inspection (`inst.operation.name == 'measure'`) mapping classical bit index $c$ to physical wire $p$.
  2. Implemented secondary extraction via `qc._layout.final_index_layout()`.
  3. Preserved initial layout fallback only when no SWAPs occurred and measurement instructions are absent.
- **Verification Evidence:**
  - Evaluated in [`measurement_validation.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5b/measurement_validation.csv): 4-qubit GHZ, 4-qubit QFT (seeds 1, 2, 3), and asymmetric 3-qubit circuits across 3 distinct initial placements. All 9 configurations achieved exact agreement with ideal references ($\Delta < 8 \times 10^{-16}$) with 100% measurement cross-check verification.

---

### Repair 2: Composite Markovian Noise Channel Implementation
- **Target File:** [`audit/showcase/strict_simulator.py:57-128`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/strict_simulator.py#L57-L128)
- **Defect Addressed:** `strict_simulator.py` previously contained mutually exclusive `if/else` branches between thermal relaxation and depolarizing channels. Under default `thermal_relaxation`, gate infidelities (`x_gate_error`, `edge['error']`) were completely bypassed.
- **Code Changes:**
  1. Introduced and defaulted to `noise_model='composite'`.
  2. For 1Q gates (non-rz), sequentially appends physical thermal relaxation ($T_1, T_2$ for $\tau=35\text{ns}$) and single-qubit depolarizing error parameterized by reported RB infidelity.
  3. For 2Q CX gates, sequentially appends two-qubit thermal relaxation ($\tau=300\text{ns}$) and two-qubit depolarizing error parameterized by edge coupler error `hw_graph.graph.edges[p0, p1]["error"]`.
  4. Added `layout` parameter to `build_strict_noisy_subsystem()` so idle physical wires present in the logical layout are registered in `p_to_wire` without throwing `KeyError`.
  5. Documented that readout error is excluded for direct state projector tracing $\text{Tr}(\rho P_{\text{ideal}})$.
- **Verification Evidence:**
  - Evaluated in [`noise_injection_validation.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5b/noise_injection_validation.csv): 1Q and 2Q composite channels verified CPTP (`is_cptp() == True`). Coupling edge error actively depresses 2Q expectation by $\Delta = 5.97 \times 10^{-3}$.

---

### Repair 3: Active Parameter Scaling Under Mild Failure Injections
- **Target File:** [`routing/validation/demo_validation.py:108-140`](file:///Users/soumil/Desktop/SciFair2026-27/routing/validation/demo_validation.py#L108-L140)
- **Defect Addressed:** Mild failure injection modified only `readout_error`, `x_gate_error`, and `Macro_State`, leaving $T_1$ and $T_2$ unchanged. Under thermal relaxation, physical Kraus channels were 100% identical to baseline.
- **Code Changes:**
  1. Updated `inject_regional_failure()` so non-severe bursts actively scale $T_1$ and $T_2$:
     `hw.qubit_properties[q]["T1"] = max(1e-6, T1 / mult)`
     `hw.qubit_properties[q]["T2"] = max(1e-6, T2 / mult)`
  2. Ensures that both thermal channels and depolarizing channels experience active degradation under mild bursts ($1.5\times$ multiplier).
- **Verification Evidence:**
  - Evaluated in [`noise_injection_validation.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5b/noise_injection_validation.csv): Mild injection produces a measurable drop of $\Delta = 1.90 \times 10^{-4}$ on 1Q expectation, and severe injection produces $\Delta = 3.61 \times 10^{-2}$. Both revert cleanly to baseline upon snapshot restoration ($\Delta < 10^{-12}$).

---

### Repair 4: Refresh Router Shortest-Path SWAP Lookahead Costs
- **Target Files:** [`routing/router_v2.py:17-40`](file:///Users/soumil/Desktop/SciFair2026-27/routing/router_v2.py#L17-L40), [`audit/showcase/showcase_l1_router.py:28-36`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_l1_router.py#L28-L36)
- **Defect Addressed:** `self.dist_matrix` was computed once in `GraphPlacementRouterV2.__init__()` and never updated when failure scenarios perturbed the hardware graph. Injected penalties were invisible to SWAP lookahead costs.
- **Code Changes:**
  1. Updated `_compute_exact_swap_costs()` in `router_v2.py` to incorporate `Macro_State` penalties (+100 for collapse, +5 for gate noise, +1 for decay).
  2. Added `refresh_costs()` to `GraphPlacementRouterV2` and `ShowcaseL1Router` to re-run all-pairs Dijkstra path length computation on demand.
  3. Integrated `self.refresh_costs()` directly into `ShowcaseL1Router.compile()` when `use_calibration=True`.
- **Verification Evidence:**
  - Evaluated in [`routing_cache_validation.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5b/routing_cache_validation.csv): Injecting severe defect on node 13 increases path distance between adjacent nodes 12 and 14 from $0.0239$ to $203.6002$. The router automatically shifts final placement away from node 13 to `{0: 9, 1: 21}`. Reverting the snapshot cleanly restores path cost to $0.0239$.

---

### Repair 5: Prespecified Constrained Monotonic Exponential ZNE Engine
- **Target File:** [`audit/showcase/showcase_zne.py:11-58,105-175`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_zne.py#L11-L175)
- **Defect Addressed:** Discarded prespecified Phase 4B protocol, implemented unconstrained log-linear `np.polyfit`, re-introduced biased hybrid model switching, clipped estimates silently with `np.clip()`, and ignored small CX folding round-to-even collapse.
- **Code Changes:**
  1. Updated `fold_native_circuit()` with `return_scale_proxy=True` to compute and return actual realized scale proxy $s_{\text{realized}} = N_{\text{CX,folded}} / N_{\text{CX,base}}$.
  2. Ensured that for circuits with 1 CX gate requesting $s \ge 1.5$, at least 1 pair of folding gates is added (`target_folds = max(1, target_folds)`), avoiding 0-fold collapse.
  3. Re-implemented non-linear bounded optimization via `scipy.optimize.curve_fit`:
     $$E(s) = A e^{-\alpha s}, \quad 0.0 \le A \le 1.0, \; \alpha \ge 0.0$$
  4. Eliminated hybrid model switching: Constrained Monotonic Exponential is unconditionally the primary registered estimator.
  5. Eliminated silent clipping with `np.clip()`.
  6. Removed broad `except Exception:` in `measure_observable_subsystem()`; failed simulations raise `RuntimeError` visibly.
- **Verification Evidence:**
  - Evaluated in [`zne_validation.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5b/zne_validation.csv): 0-CX, 1-CX, 3-CX, and 12-CX circuits converge cleanly with $A \le 1.0$ and $\alpha \ge 0$. Realized scale proxies are accurately tracked ($1.0, 2.3333, 3.0$) and passed directly to the solver. Ideal unitary process fidelity is preserved across all foldings ($\Delta < 5 \times 10^{-16}$).

---

### Repair 6: End-to-End Pipeline Modernization
- **Target File:** [`audit/showcase/run_showcase_benchmark.py:86-94,110-153`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/run_showcase_benchmark.py#L86-L153)
- **Defect Addressed:** Pipeline targeted single initial placement qubit, passed nominal integer scales $[1, 2, 3]$ to ZNE regardless of realized folding, and failed to refresh router distance matrices across trial iterations.
- **Code Changes:**
  1. Target selection under `targeted_custom` peeks the central active physical qubit from `final_layout`.
  2. Dynamically accumulates `realized_scales` from `fold_native_circuit()` and passes them to `multi_model_zne_extrapolation()`.
  3. Invokes `router_calib.refresh_costs()` and `router_unweighted.refresh_costs()` upon failure injection and snapshot restoration.
- **Verification Evidence:**
  - Verified via 1-trial (12-row) deterministic smoke test in [`smoke_test_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5b/smoke_test_results.csv).
