# Phase 5B: Reproducibility & Statistical Audit Review

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Phase:** Phase 5B Deliverable 6  
**Target Dataset:** [`audit/phase5b/smoke_test_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5b/smoke_test_results.csv)  
**Date:** October 12, 2026  
**Auditor:** Independent Adversarial Quantum Auditor & ISEF Gatekeeper  

---

## 1. Overview & Verification Standards

In accordance with Phase 5B constraints, this review evaluates the reproducibility, data provenance, scenario parity, error handling, and statistical methodologies of the repaired showcase benchmark suite.

**Mandatory Scientific Boundary:** No claims regarding performance superiority, fault tolerance, crash immunity, or statistical significance may be inferred from smoke test data. The smoke test serves exclusively as a deterministic verification gate to establish software correctness and data pipeline integrity.

---

## 2. Row Provenance & Traceability

In [`smoke_test_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5b/smoke_test_results.csv), every row is uniquely identified and fully traceable through its experimental parameters:

| Row Field | Provenance / Deterministic Traceability | Audit Assessment |
| :--- | :--- | :---: |
| **`Trial`** | Integer identifier corresponding to random seed for circuit generation and transpiler initialization (`seed_transpiler=trial`). | **PASS** |
| **`Circuit`** | Logical circuit algorithm (`ghz` or `qft`) compiled via `build_logical_circuit()`. | **PASS** |
| **`Severity`** | Failure injection intensity (`mild` with $1.5\times$ degradation, `severe` with $T_1=1\mu\text{s}$ collapse). | **PASS** |
| **`Failure_Mode`** | Spatial targeting protocol: `random` (uniform lattice BFS), `targeted_ibm` (IBM final layout center), or `targeted_custom` (L1 final layout center). | **PASS** |
| **`Center_Qubit`** | The exact physical qubit index serving as the center of the 2-hop BFS regional failure zone. | **PASS** |
| **`IBM_Depth`, `IBM_CX`** | Native basis gate depth and 2Q count after Level 3 transpilation into `['cx', 'rz', 'sx', 'x']`. | **PASS** |
| **`IBM_Obs`** | State projector expectation value $\text{Tr}(\rho P_{\text{ideal}})$ mapped to correct terminal physical wires via `get_qiskit_layout()`. | **PASS** |
| **`IBM_ZNE_*`** | Raw Richardson, Constrained Exponential, and primary estimates evaluated across realized folding scales. | **PASS** |
| **`L1_Depth`, `L1_CX`, `L1_SWAPs`** | Native metrics from `ShowcaseL1Router` decomposing SABRE routing into physical basis gates. | **PASS** |
| **`L1_Obs`** | Expectation value on final physical layout `comp_l1["final_layout"]`. | **PASS** |
| **`L3_ZNE_*`** | Mitigated expectation values under prespecified Constrained Monotonic Exponential fit. | **PASS** |
| **`Ablation_Unweighted_Obs`** | Expectation value of calibration-blind SABRE router under identical failure scenario. | **PASS** |

---

## 3. Scenario Equivalence & Method Parity

An essential requirement of fair benchmark evaluation is that all competing compilers are evaluated under strictly identical physical hardware perturbations within each experimental run:

1. **Failure State Synchronization:**
   - In [`run_showcase_benchmark.py:92-94`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/run_showcase_benchmark.py#L92-L94), `inject_regional_failure()` is executed once per trial condition before compiling any pipeline.
   - Condition A (IBM Level 3), Condition B (IBM + ZNE), Condition C (L1 Router), Condition D (Phase L3), and Condition E (Ablation) all execute on the exact same perturbed `hw` instance.
2. **Snapshot Restoration Invariant:**
   - After Condition E completes, lines 148–152 restore all original properties from `snapshot` and invoke `hw.update_weights()`, `router_calib.refresh_costs()`, and `router_unweighted.refresh_costs()`.
   - Independently verified in [`noise_injection_validation.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5b/noise_injection_validation.csv#L2-L4): Nominal hardware properties revert with zero residual error ($\Delta < 10^{-12}$).
3. **Decoupled Random State Generation:**
   - Realized folding scales are tracked dynamically per method, preventing non-integer fold discrepancies from biasing cross-pipeline comparisons.

---

## 4. Fail-Closed Error Handling & Visibility

In earlier versions of the codebase, broad `except Exception:` handlers silently caught simulator failures, layout mismatches, and optimization errors, masking severe defects behind fallback approximations.

### Repaired Error Handling Architecture:
1. **Circuit Basis Validation:** [`validate_circuit_native_basis()`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/strict_simulator.py#L10) immediately raises `ValueError` if any non-native gate (`h`, `cp`, `swap`) is encountered, preventing unmodeled noiseless gate bypass.
2. **Density Matrix Simulation Integrity:** In [`measure_observable_subsystem()`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/showcase_zne.py#L60), the silent fallback to `DensityMatrix.from_instruction()` was completely removed. If Qiskit Aer encounters invalid quantum states or memory exhaustion, `RuntimeError` is raised immediately.
3. **ZNE Optimization Transparency:** If `scipy.optimize.curve_fit` fails to converge within 2000 iterations, the solver records `fit_status = "FAILED"`, `fit_converged = False`, and preserves the unmitigated measurement rather than silently substituting a clipped Richardson polynomial.

---

## 5. Statistical Aggregation & Paired Analysis Protocol

To eliminate the statistical reporting anomalies documented in Phase 5A:

### 5.1 Programmatic Regeneration from Raw Rows
All summary metrics must be generated programmatically from the CSV dataset without manual editing:
```python
# Programmatic summary reproduction rule:
mean_obs = df.groupby(["Circuit", "Failure_Mode"])["L1_Obs"].mean()
std_obs = df.groupby(["Circuit", "Failure_Mode"])["L1_Obs"].std(ddof=1)
min_obs = df.groupby(["Circuit", "Failure_Mode"])["L1_Obs"].min()
crash_count = (df["L1_Obs"] < 0.70).sum()
```
*Note:* The minimum value discrepancies found in Phase 5A occurred because summary tables were transcribed manually rather than computed dynamically. Scripted reproduction eliminates transcription drift.

### 5.2 Paired Difference Structure
Because IBM Level 3 and L1 Dynamic Routing are evaluated on identical circuit instances under identical failure bursts, statistical evaluations must utilize **paired difference tests**:
$$\Delta_i = M_{\text{L1}, i} - M_{\text{IBM}, i}$$
- **Test Statistic:** Two-tailed paired $t$-test (`scipy.stats.ttest_rel`) and Wilcoxon signed-rank test.
- **Effect Size:** Cohen's $d_z$ for paired samples:
  $$d_z = \frac{\bar{\Delta}}{s_{\Delta}}$$
- **Confidence Intervals:** 95% confidence intervals on the paired mean difference:
  $$\text{CI}_{95\%} = \bar{\Delta} \pm t_{0.975, N-1} \frac{s_\Delta}{\sqrt{N}}$$
- **Multiplicity Correction:** Benjamini-Hochberg FDR correction across tested sub-regimes.

---

## 6. Audit Verdict

- **Provenance & Traceability:** **PASS**
- **Scenario Equivalence:** **PASS**
- **Fail-Closed Error Handling:** **PASS**
- **Statistical Pipeline Rigor:** **PASS**
