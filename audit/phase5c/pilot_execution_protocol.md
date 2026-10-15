# Phase 5C: Pilot Benchmark Execution Protocol

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Phase:** Phase 5C Deliverable 5  
**Date:** October 12, 2026  
**Auditor / Protocol Author:** Independent Adversarial Quantum Auditor & ISEF Gatekeeper  
**Preceding Deliverables:** [`audit/phase5c/statistical_protocol_review.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/statistical_protocol_review.md)  

---

## 1. Scope & Strict Operating Bounds

This protocol specifies the **frozen experimental configuration** for the future controlled pilot benchmark run ($N = 10$ trials).

### Mandatory Operating Constraints:
1. **Pilot Scope Only:** The pilot benchmark is restricted to exactly $N = 10$ trials ($120$ experimental rows). Do **NOT** launch the full 40-trial, 120-trial, or 900-trial experiment.
2. **Historical Artifact Protection:** The output must be written exclusively to:
   [`audit/phase5c/pilot_benchmark_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/pilot_benchmark_results.csv)
   Under no circumstances may historical showcase artifacts ([`audit/showcase/showcase_benchmark_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_benchmark_results.csv)) or Phase 4/5A/5B reports be modified or overwritten.
3. **Hardware Platform Disclaimer:** All generated reports, logs, and artifacts must explicitly designate the execution platform as an **idealized 12x13 2D Cartesian grid emulator (156 qubits)** parameterized by calibration drift telemetry, **NOT physical IBM hardware** and **NOT an IBM heavy-hex processor**.
4. **Prespecified Estimator Protocol:** The **Constrained Monotonic Exponential Estimator** ($E(s) = A e^{-\alpha s}$, with $0 \le A \le 1, \alpha \ge 0$) must remain the sole primary registered estimator. Unconstrained Richardson and Linear models are recorded exclusively as comparators.

---

## 2. Experimental Factorial Design

The pilot benchmark executes a fully crossed $10 \times 2 \times 2 \times 3$ factorial design yielding exactly $120$ row evaluations:

| Factor | Levels | Parameter Values / Specifications |
| :--- | :---: | :--- |
| **Trials ($N$)** | 10 | Seeds $1, 2, 3, 4, 5, 6, 7, 8, 9, 10$ for circuit generation, transpilation, and folding. |
| **Circuits ($C$)** | 2 | `ghz` (4 qubits, 3 logical CX), `qft` (4 qubits, 12 logical CX / 6 CP). |
| **Severities ($\Sigma$)** | 2 | `mild` ($1.5\times$ degradation of $T_1, T_2$, gate/readout errors), `severe` ($T_1=1\mu\text{s}, T_2=1\mu\text{s}$ collapse). |
| **Failure Modes ($\text{M}$)** | 3 | `random` (uniform lattice BFS center), `targeted_ibm` (IBM final layout center), `targeted_custom` (L1 final layout center). |

**Total Experimental Runs:** $10 \times 2 \times 2 \times 3 = 120$ runs.

---

## 3. Evaluated Compilers (Conditions A through E)

Within every trial row, the exact same perturbed `hw` graph state is evaluated across five distinct compilation pipelines:

### Condition A: Standard IBM Level 3 Transpiler
- Transpiled via `transpile(qc_logical, target=target, optimization_level=3, seed_transpiler=trial)`.
- Final physical placement extracted via `get_qiskit_layout(qc_ibm, 4)`.
- Physical density matrix expectation value evaluated via `measure_observable_subsystem()`.

### Condition B: IBM Level 3 + Prespecified Multi-Model ZNE
- Unitary CX folding via `fold_native_circuit()` at nominal scale targets $[1.0, 2.0, 3.0]$.
- Dynamic recording of realized scale proxies $s_{\text{realized}} = N_{\text{CX,folded}} / N_{\text{CX,base}}$.
- Non-linear bounded fit via `multi_model_zne_extrapolation()` using `scipy.optimize.curve_fit`.

### Condition C: L1 Dynamic Calibration-Aware Router
- Compiled via `ShowcaseL1Router.compile(qc_logical, use_calibration=True)`.
- Recomputed all-pairs shortest path Dijkstra lookahead costs via `refresh_costs()`.
- Decomposed strictly into native basis `['rz', 'sx', 'x', 'cx']`.
- Evaluated on final placement `comp_l1["final_layout"]`.

### Condition D: Corrected L1 + Multi-Model ZNE (Phase L3)
- Unitary CX folding applied to the decomposed physical circuit from Condition C.
- Extrapolated using realized scale proxies and prespecified constrained monotonic exponential fit.

### Condition E (Ablation Baseline): Calibration-Blind Router
- Compiled via `ShowcaseL1Router.compile(qc_logical, use_calibration=False)`.
- Uses pure unweighted graph topological distance, blind to calibration telemetry and failure states.

---

## 4. Hardware Snapshot Restoration Invariant

To guarantee complete scenario independence between consecutive rows:
```python
# Snapshot restoration after every trial row:
for q, props in snapshot.items():
    hw.qubit_properties[q] = dict(props)
hw.update_weights()
router_calib.refresh_costs()
router_unweighted.refresh_costs()
```
The execution pipeline must assert that `hw.qubit_properties` and `router_calib.raw_router.dist_matrix` have reverted to baseline prior to advancing to the next row.

---

## 5. Output CSV Data Schema

The pilot benchmark CSV ([`audit/phase5c/pilot_benchmark_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/pilot_benchmark_results.csv)) must record the following 23 columns for each of the 120 rows:

1. `Trial` (int: 1–10)
2. `Circuit` (str: `ghz` | `qft`)
3. `Severity` (str: `mild` | `severe`)
4. `Failure_Mode` (str: `random` | `targeted_ibm` | `targeted_custom`)
5. `Center_Qubit` (int: 0–155)
6. `IBM_Depth` (int)
7. `IBM_CX` (int)
8. `IBM_Obs` (float: unmitigated fidelity)
9. `IBM_ZNE_Raw_Rich` (float: unconstrained Richardson estimate)
10. `IBM_ZNE_Raw_Exp` (float: constrained exponential estimate $\hat{A}$)
11. `IBM_ZNE_Overshoot` (bool: Richardson $> 1.0$)
12. `IBM_ZNE_Selected_Model` (str: `constrained_exponential` | `fit_failed`)
13. `IBM_ZNE_Selected_Bounded` (float: primary estimate $\hat{A}$)
14. `L1_Depth` (int)
15. `L1_CX` (int)
16. `L1_SWAPs` (int)
17. `L1_Obs` (float: unmitigated fidelity)
18. `L3_ZNE_Raw_Rich` (float: unconstrained Richardson estimate)
19. `L3_ZNE_Raw_Exp` (float: constrained exponential estimate $\hat{A}$)
20. `L3_ZNE_Overshoot` (bool: Richardson $> 1.0$)
21. `L3_ZNE_Selected_Model` (str: `constrained_exponential` | `fit_failed`)
22. `L3_ZNE_Selected_Bounded` (float: primary estimate $\hat{A}$)
23. `Ablation_Unweighted_Obs` (float: calibration-blind baseline fidelity)

---

## 6. Automated Pipeline Stop Rules

The runner script must halt execution immediately upon encountering any of the following critical anomalies:

1. **Non-Native Gate Violation:** Any instruction outside `{'rz', 'sx', 'x', 'cx', 'measure', 'barrier'}` raises `ValueError` immediately.
2. **Noiseless Baseline Drift:** If any noiseless control verification circuit drops below $0.999$, halt immediately.
3. **Incomplete Snapshot Reversion:** If residual property differences between pre-injection baseline and restored state exceed $10^{-10}$, halt immediately.
4. **Simulator Memory Exception:** Any Aer simulation failure raises `RuntimeError` visibly and aborts the pipeline.
5. **Silent Estimator Substitution:** If an exponential fit failure is detected and replaced with another estimator, halt immediately.
