# SCIENTIFIC STATUS REPORT: CLAIMS TAXONOMY & AUDIT TRAIL

**Project:** Empirical Investigation of Calibration-Aware Routing & Telemetry Drift in Superconducting Quantum Processors  
**Status Date:** October 2026  
**Audience:** ISEF Judges, Independent Reviewers, and Reproducibility Engineers  
**Governing Standard:** Zero-tolerance for unverified provenance, data leakage, basis incommensurability, or synthetic extrapolation.

---

## 1. Executive Summary & Defensible Core Finding

This repository has transitioned from an unverified "quantum advantage" narrative into a rigorous, ISEF-ready methodology and empirical evaluation project. 
All historical claims of quantum compiler superiority, catastrophic entanglement collapse, and high-accuracy discrete regime forecasting have been formally audited and permanently retracted.

### The Strongest Defensible Scientific Form:
> **“We implemented a heavy-hex-compatible routing prototype and an observable-based simulation-only ZNE demonstration. In deterministic matched-layout compilation examples, the evaluated routing modes had equal depth. The historical continuous-telemetry benchmark showed a metric-dependent MAE/RMSE tradeoff between persistence and tested models.”**

Pending independent physical QPU execution and prospective multi-week coupler logging:
- **Do NOT claim a forecast-aware coupler router:** The historical continuous telemetry dataset lacks two-qubit CZ coupler error rates.
- **Do NOT claim a general routing null result:** Identical depths in single-pass deterministic scripts reflect transpiler configuration artifacts and equal depth does not measure noisy execution fidelity; moreover, physical placement was held fixed and not experimentally manipulated.
- **Do NOT claim an architecture-accurate physical calibration result:** Coupler operational status varies across real physical recalibrations, and stored local counts are an unverified local artifact lacking independent QPU execution provenance.

---

## 2. Taxonomy of Claims

### Category A: Permanently Retracted / Invalidated Claims
These claims have been conclusively disproven by code and hardware audits. They MUST NOT be cited or presented as valid findings:

| Retracted Claim | Original Asserted Value | Actual Audited Reality | Root Cause / Invalidation Mechanism |
| :--- | :---: | :---: | :--- |
| **Circuit Depth Reduction** | -36.68% depth over IBM Level 3 | **+3.66 depth overhead** (+18.2%) | **Basis Incommensurability:** Custom router emitted un-decomposed `cp` gates. When compiled into physical native basis (`['cz', 'rz', 'sx', 'x']`), depth expands from 21 to 40 for QFT. |
| **Mitigated Fidelity Superiority** | 99.90% vs 97.69% | Equivalent within $\pm 0.5\%$ ($p < 10^{-15}$) | **Unphysical ZNE Target:** Extrapolated classical statevector pure-state projection rather than physical Hermitian observables $\langle O \rangle$, combined with un-decomposed gates. |
| **Next-Interval Regime Forecasting** | 86.19% accuracy | **80.89%** (worse than 90.17% majority baseline) | **Spatial Row Leakage:** Model predicted row $i+1$, which was qubit $q+1$ within the contemporaneous snapshot, not future time $t+1$. |
| **State 3 "Catastrophic Entanglement Collapse"** | Discovered discrete physical regime | **Clustering Artifact** | Data collection script ran a single 2-qubit Bell circuit and broadcast the scalar across all 156 qubits. Real superconducting QPUs do not exhibit chip-wide collapse with stable $T_1/T_2$. |
| **Per-Qubit Bell Fidelity Tracking** | Continuous tracking per physical qubit | **Single Chip-Wide Scalar** | Conflated global 2-qubit Bell pair measurements with individual qubit telemetry. |
| **Universal Persistence Dominance** | LOCF wins universally | **Metric-dependent tradeoff** | LOCF wins MAE (85.4% combined, 86.1% physical), but regularized autoregression (Ridge AR(3) and AR(2) Ridge [mislabeled VAR(1)]) wins RMSE (85.4% combined, 80.6% physical across 240-row evaluation). |
| **Demonstrated Hardware Superiority / Fault Tolerance** | Demonstrated compiler hardware superiority | **No verified hardware evidence** | Stored local execution counts lack authenticated runtime provenance; local simulation demonstrates observable recovery under simulated noise only. |

---

## 3. Defensible Empirical Findings (Strictly Bounded Language)

| Claim Target | Strictly Supported Metric & Language | Evidence Status | Methodological Limitations |
| :--- | :--- | :--- | :--- |
| **Routing Comparison** | In deterministic matched-layout compilation examples, the evaluated routing modes had equal depth. This does not establish that routing lacks advantage, as depth is only one dimension and calibrated noisy execution was not evaluated in that script. | Deterministic transpile script (`l1_controlled_benchmark.py`) and unauthenticated stored local execution counts (`hardware_results_controlled.csv`). | Single-pass heuristic without pass weights; placement was held fixed and not experimentally manipulated; stored local count artifacts are not independently authenticated QPU evidence. |
| **Placement Role** | Placement selection was held constant rather than experimentally manipulated. Its causal role in compiler performance remains an untested hypothesis. | Inferred by comparing fixed-placement pilot to unablated pilot. | Factorial $2 \times 2$ experiment independently manipulating placement and routing path is required. |
| **Telemetry Forecasting Tradeoff** | Across 240 evaluated scenarios (4 backends, 4 metrics, 3 horizons), LOCF achieves lower MAE in 85.4% of cases due to median preservation under heavy-tailed drift, while Ridge (47.9%) and VAR(1) (37.5%) achieve lower RMSE in 85.4% of cases due to variance reduction and mean shrinkage under squared loss. | Evaluated on derived migrated calibrations (`derived_calibrations_migrated.csv`, 151,607 records across 3 QPUs, 199 held-out snapshots; stratified in `reproduced_forecasting_metrics.csv`). | Dataset lacks 2Q coupler errors ($\epsilon_{CZ}$); findings apply strictly to 1Q properties ($T_1, T_2, \text{readout error}, \text{x gate error}$). |
| **Coupler Topology & Calibration** | 156-qubit heavy-hex coupling map and edge-specific CZ error rates are loaded from an authenticated snapshot (`2026-10-13T03:43:02+00:00`, 176 operational couplers). | Gzipped JSON payload (`data/prospective_raw/raw_ibm_marrakesh_2026-10-13T03-43-02+00-00.json.gz`). | Coupler operational status varies across real physical recalibrations; single snapshot does not establish permanent operationality. |
| **Hermitian Observable ZNE** | Demonstrates error mitigation on physical Hermitian observables ($\langle ZZ \rangle, \langle Z^{\otimes N} \rangle, \langle X_0 Z_1 \rangle$) using unitary pulse/gate folding across scale factors $s \in [1.0, 2.0, 3.0]$ under a calibrated local noise model. | Local Qiskit Aer simulation with calibrated depolarizing, thermal, and readout channels. | Local simulation-only demonstration; not physical hardware execution; does not prove general hardware fault tolerance. |

---

## 4. Provenance Classification Matrix

```
┌───────────────────────────────┬────────────────────────────┬─────────────────────────────┬───────────────────────────┐
│ Workload / Dataset            │ Physical Source Attribution│ Provenance Verification     │ Permissible Claim Scope   │
├───────────────────────────────┼────────────────────────────┼─────────────────────────────┼───────────────────────────┤
│ Controlled Routing Pilot      │ ibm_marrakesh (Heron r2)   │ Stored local execution      │ Unverified artifact:      │
│ (Phase 6B, 36 circuits)       │ unverified job identifier  │ artifacts — unauthenticated │ Stored counts only;       │
│                               │                            │ provenance                  │ No physical claim         │
├───────────────────────────────┼────────────────────────────┼─────────────────────────────┼───────────────────────────┤
│ Longitudinal Telemetry        │ IBM Quantum API historical │ 151,145 unique key records  │ 1Q drift benchmarking;    │
│ (151,607 records, 240 rows)   │ calibration download logs  │ 991 snapshots across 3 QPUs │ MAE/RMSE tradeoff         │
├───────────────────────────────┼────────────────────────────┼─────────────────────────────┼───────────────────────────┤
│ Prospective Coupler Snapshot  │ IBM Quantum API prospective│ Gzip JSON payload with      │ Heavy-hex topology;       │
│ (Oct 13, 2026)                │ telemetry collector        │ SHA256 manifest verification│ Single snapshot CZ errors │
├───────────────────────────────┼────────────────────────────┼─────────────────────────────┼───────────────────────────┤
│ Continuous Multi-Pass Compiler│ Local Qiskit Aer simulator │ Architecture-accurate noise │ Calibrated simulation;    │
│ & Hermitian ZNE Benchmark     │ with snapshot parameters   │ model from Oct 13 snapshot  │ NOT physical hardware     │
└───────────────────────────────┴────────────────────────────┴─────────────────────────────┴───────────────────────────┘
```
