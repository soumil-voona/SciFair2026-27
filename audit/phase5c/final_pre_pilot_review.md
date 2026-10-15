# Phase 5C: Final Pre-Pilot Adversarial Audit Review

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Phase:** Phase 5C Deliverable 1  
**Date:** October 12, 2026  
**Auditor / Gatekeeper:** Independent Adversarial Quantum Auditor & ISEF Gatekeeper  
**Preceding Audit Deliverables:**  
- Phase 5A: [`audit/phase5a/adversarial_review.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5a/adversarial_review.md) (Decision: NO-GO)  
- Phase 5B: [`audit/phase5b/repair_log.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5b/repair_log.md), [`audit/phase5b/pilot_gate.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5b/pilot_gate.md)  
- Phase 5C Retests: [`audit/phase5c/independent_retest_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/independent_retest_results.csv), [`audit/phase5c/gate_checklist.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/gate_checklist.csv)  

---

## 1. Executive Gate Decision: CONDITIONAL GO FOR PILOT

Following adversarial reinspection of the codebase, execution of an independent 32-test deterministic verification suite ([`independent_retest_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/independent_retest_results.csv)), and rigorous auditing of statistical, simulator, and routing implementations, the final gate decision is:

### **CONDITIONAL GO FOR PILOT BENCHMARK ($N = 10$)**

All fatal software blockers identified in Phase 5A and Phase 5B have been repaired and independently verified to machine precision ($0$ test failures across 32 deterministic checks). However, authorization for execution of the $N = 10$ pilot benchmark is granted **strictly conditioned upon scientific boundaries and reporting constraints** detailed in Section 5.

---

## 2. Independent Inspection & Verification Summary

### 2.1 Scope of Codebase Inspection
The audit independently inspected source code, execution logs, and evidence artifacts across five core modules:
1. **Measurement & Transpilation Layout:** [`routing/validation/demo_validation.py`](file:///Users/soumil/Desktop/SciFair2026-27/routing/validation/demo_validation.py) (`get_qiskit_layout()`, terminal measurement inspection, `final_index_layout()` semantics).
2. **Strict Physical Simulation:** [`audit/showcase/strict_simulator.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/strict_simulator.py) (composite Markovian noise channel, thermal relaxation physical bounds, CPTP Kraus verification, native basis gate enforcement).
3. **ZNE Engine & Unitary Folding:** [`audit/showcase/showcase_zne.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_zne.py) (prespecified bounded optimization via `curve_fit`, elimination of linear/hybrid substitutions, realized scale proxy calculation, unitary preservation).
4. **SABRE Placement & Routing:** [`routing/router_v2.py`](file:///Users/soumil/Desktop/SciFair2026-27/routing/router_v2.py) and [`audit/showcase/showcase_l1_router.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_l1_router.py) (dynamic Dijkstra lookahead cache refresh, macrostate penalties, unweighted ablation purity).
5. **Benchmark Execution Harness:** [`audit/showcase/run_showcase_benchmark.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/run_showcase_benchmark.py) (hardware snapshot restoration invariant, active target selection, realized scale forwarding).

### 2.2 Independent Retest Suite Execution
An independent deterministic test script ([`run_independent_verification.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/run_independent_verification.py)) was executed, generating 32 verifiable unit evaluations recorded in [`independent_retest_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/independent_retest_results.csv):
- **Workstream A (Measurement Correctness):** 8/8 tests passed ($\Delta < 4.5 \times 10^{-16}$).
- **Workstream B (Noise Model & State Restoration):** 7/7 tests passed (CPTP verified, active mild/severe scaling verified, restoration $\Delta = 0.00\times 10^0$).
- **Workstream C (Routing & Ablation Fairness):** 5/5 tests passed (Dijkstra penalty increase $> 200$, cache restoration verified, defect evasion verified, ablation pure, grid verified).
- **Workstream D (ZNE & Unitary Folding):** 10/10 tests passed (unitary preservation $\Delta < 2.3 \times 10^{-16}$, bounded fit $0 \le A \le 1, \alpha \ge 0$, explicit fail-closed handling on unphysical/NaN data).
- **Workstream E (Data Integrity):** 2/2 tests passed (schema validated, paired structure confirmed).

---

## 3. Separation of Review Categories

A critical requirement of this audit is to strictly separate **implementation correctness**, **simulator realism**, and **scientific validity**:

```
+---------------------------------------------------------------------------------+
|                                 AUDIT TAXONOMY                                  |
+---------------------------------------------------------------------------------+
| 1. Implementation Correctness:  Did the code execute the intended algorithm?    |
| 2. Simulator Realism:           Does the model accurately mimic physical device?|
| 3. Scientific Validity:         Are the drawn research conclusions defensible?  |
+---------------------------------------------------------------------------------+
```

### 3.1 Implementation Correctness (STATUS: RESOLVED / PASS)
- **Measurement Mapping:** `get_qiskit_layout()` correctly parses terminal measurement instructions and aligns with `TranspileLayout.final_index_layout()`. Ideal projectors evaluate to $1.000000000000$ ($\Delta < 10^{-15}$) across GHZ, QFT, and SWAP circuits.
- **Active Channel Modification:** Mild ($1.5\times$) and severe ($T_1=1\mu\text{s}$) failure injections actively alter the physical Kraus operators consumed by the simulator ($\Delta_{\text{mild}} = 1.18 \times 10^{-4}$, $\Delta_{\text{severe}} = 3.61 \times 10^{-2}$).
- **State Restoration:** Reversion of `hw.qubit_properties` and Dijkstra caches restores the exact nominal baseline with zero residual leakage ($\Delta = 0.00$).
- **Routing Cache Refresh:** Updating macrostate penalties dynamically triggers `refresh_costs()`, actively steering SWAP lookahead costs away from degraded zones.
- **Prespecified ZNE Primary Estimator:** Constrained Monotonic Exponential ($0 \le A \le 1, \alpha \ge 0$) is unconditionally enforced as the primary estimator. Estimator switching and silent clipping have been completely removed.

### 3.2 Simulator Realism (STATUS: BOUNDED / SYNTHETIC EMULATOR)
- **Grid Architecture:** The simulated device (`QuantumHardwareGraph`) is an **idealized 12x13 2D Cartesian grid (156 qubits)** with degree $\le 4$, **NOT an IBM heavy-hex processor** (such as IBM Marrakesh, Heron, or Eagle).
- **Noise Channel Interpretation:** The noise model is a sequential Markovian composition of thermal relaxation and gate depolarization:
  $$\mathcal{E}_{\text{composite}} = \mathcal{E}_{\text{depol}} \circ \mathcal{E}_{\text{thermal}}$$
  While mathematically valid and completely positive trace preserving (CPTP), it is an idealized theoretical model. It excludes non-Markovian memory effects, spatial and frequency crosstalk, spectator qubit phase shifts, and state leakage.
- **Readout Error Exclusion:** Direct density matrix simulation evaluates the exact state projector expectation value $\text{Tr}(\rho P_{\text{ideal}})$ without classical shot sampling. Consequently, readout POVM sampling error is excluded from state tracing.

### 3.3 Scientific Validity (STATUS: CORRECTED / RESTRICTED)
- **Retraction of False Superiority Claims:** The earlier claim that "IBM Level 3 suffers a 10% crash rate while L1 achieves 100% crash immunity" was completely debunked as an artifact of measuring IBM circuits on the wrong physical wires. When measured on the correct wires, IBM Level 3 achieves noiseless fidelity of $1.00$ and statistically outperforms L1 routing on nominal circuits ($0.9759$ vs $0.9575$, $p = 0.0013$). All claims of IBM crashes or L1 crash immunity are formally retracted.
- **Telemetry Value Claim:** The claim that calibration-aware routing outperforms calibration-blind ablation is scientifically defensible, as severe localized defects trigger significant lookahead cost increases (+203.58) that steer routing away from high-error nodes.
- **Scale Proxies:** Ratios of CX counts ($N_{\text{CX,folded}} / N_{\text{CX,base}}$) are approximate proxies, not guaranteed physical noise scales.

---

## 4. Itemized Audit Findings Across Workstreams

### Workstream A: Measurement Correctness
- **Finding:** In earlier versions, virtual qubits were assumed to remain on their initial physical wires. For QFT Trials 2 & 3, Qiskit transpiled SWAPs that permuted wires, causing ideal projectors to be evaluated on wrong physical wires and artificially collapsing fidelity to $0.50$.
- **Resolution Verified:** In `demo_validation.py:145-179`, `get_qiskit_layout()` maps terminal classical bit measurements to physical qubits, cross-checked against `final_index_layout()`. Verified across 9 independent configurations (GHZ, QFT seeds 1–3, asymmetric chain across 3 disjoint placements) with absolute error $< 4.5 \times 10^{-16}$.

### Workstream B: Noise Model & Scenario Restoration
- **Finding:** Earlier simulator code selected between thermal relaxation and depolarizing channels via mutually exclusive `if/else` branches. Mild failure injections altered only readout and gate error, leaving $T_1/T_2$ untouched.
- **Resolution Verified:** Implemented sequential composite Markovian channels (`strict_simulator.py:57-140`). Mild bursts actively scale $T_1/T_2$ by $1.5\times$ (`demo_validation.py:137-139`), producing a measurable fidelity delta ($\Delta = 1.18 \times 10^{-4}$). Coupler edge infidelity actively depresses 2Q expectation ($\Delta = 5.69 \times 10^{-2}$). Complete snapshot restoration confirmed ($\Delta = 0.00$).

### Workstream C: Routing Cache & Fair Comparisons
- **Finding:** Shortest-path distance matrices were computed once at router initialization and never refreshed upon failure injection. Lookahead costs were completely blind to injected burst penalties.
- **Resolution Verified:** Implemented `refresh_costs()` in `router_v2.py` and `showcase_l1_router.py`. Injecting a severe failure on node 13 increases path distance between adjacent nodes 12 and 14 from $0.0239$ to $203.6002$, steering qubit placement to nodes $[9, 21]$. Unweighted ablation confirmed to use pure unweighted graph hop distance.

### Workstream D: ZNE Correctness & Unitary Folding
- **Finding:** Phase 4B protocol was abandoned in favor of unconstrained `np.polyfit`, silent clipping via `np.clip()`, and hybrid model switching when Richardson exceeded 1.0. Small CX circuits collapsed to 0-fold scales.
- **Resolution Verified:** Enforced Prespecified Constrained Monotonic Exponential fit ($0 \le A \le 1.0, \alpha \ge 0.0$) via `scipy.optimize.curve_fit` as the sole primary registered estimator. Realized scale proxies ($1.0, 2.33, 3.0$) are dynamically tracked and forwarded. Non-convergent data reports `fit_converged = False`, `primary_estimate = None`, and `selected_model = "fit_failed"`, completely eliminating silent clipping or linear substitutions. Unitary process fidelity is preserved to machine precision ($\Delta < 2.3 \times 10^{-16}$).

### Workstream E: Statistical & Data Integrity
- **Finding:** Summary metrics exhibited transcription drift, and comparisons lacked paired difference structures.
- **Resolution Verified:** The 12-row smoke test dataset ([`smoke_test_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5b/smoke_test_results.csv)) was validated for row provenance and zero missing parameters. Paired statistical analysis protocol prespecifies paired differences $\Delta_i$, Cohen's $d_z$, Wilcoxon signed-rank tests, and programmatic summary regeneration ([`statistical_protocol_review.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/statistical_protocol_review.md)).

---

## 5. Mandatory Conditions for Pilot Authorization

Execution of a Phase 5C pilot benchmark ($N = 10$) is authorized **strictly subject to the following five mandatory constraints**:

1. **Explicit Hardware Emulator Disclaimer:**
   All pilot reports, figures, and manuscripts must explicitly state:
   > *"Simulations are conducted on an idealized 12x13 2D Cartesian grid emulator (156 qubits) driven by transmon calibration telemetry, NOT physical IBM quantum hardware and NOT an IBM heavy-hex processor."*
2. **Strict Paired Statistical Evaluation:**
   Compiler comparisons must report paired differences $\Delta_i = M_{\text{L1}, i} - M_{\text{IBM}, i}$, Cohen's $d_z$ effect sizes, 95% confidence intervals, and Wilcoxon signed-rank $p$-values. Unpaired aggregate comparisons are forbidden.
3. **No Retracted Superiority Claims:**
   Researchers are strictly prohibited from claiming that "IBM Level 3 crashes" or that "L1 achieves crash immunity." Reporting must objectively present that IBM achieves higher fidelity in nominal regimes while L1 provides defect-evasion resilience in severe localized failure regimes.
4. **Primary Estimator Enforcement:**
   Constrained Monotonic Exponential is unconditionally the primary registered estimator. Raw Richardson and Linear models may be reported alongside it as unconstrained comparators, but may not replace it.
5. **Preserved Artifact Isolation:**
   All pilot outputs must be written to [`audit/phase5c/pilot_benchmark_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/pilot_benchmark_results.csv). Historical Phase 4 and Phase 5A/5B files must remain unaltered.
