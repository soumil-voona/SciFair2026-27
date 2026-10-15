# SCIENTIFIC STATUS REPORT: CLAIMS TAXONOMY & AUDIT TRAIL

**Project:** Empirical Investigation of Calibration-Aware Routing & Telemetry Drift in Superconducting Quantum Processors  
**Status Date:** October 2026  
**Audience:** ISEF Judges, Independent Reviewers, and Reproducibility Engineers  
**Governing Standard:** Zero-tolerance for unverified provenance, data leakage, basis incommensurability, or synthetic extrapolation.

---

## 1. Executive Summary

This repository has transitioned from an unverified "quantum advantage" narrative into a rigorous, ISEF-ready negative-result and methodology project. 
All historical claims of quantum compiler superiority, catastrophic entanglement collapse, and high-accuracy discrete regime forecasting have been formally audited and permanently retracted.

The audited scientific reality confirms:
1. **Dynamic Calibration-Aware Routing:** Under strictly controlled physical placement on a 156-qubit heavy-hex processor (`ibm_marrakesh`), no statistically significant difference was detected in this limited study ($\bar{\Delta} = -0.37\%, p = 0.81$, 95% BCa CI $[-1.23\%, +0.41\%]$) between calibration-aware routing (Arm B) and calibration-blind routing (Arm C). The result is consistent with no incremental routing effect under this design on compact heavy-hex subgraphs.
2. **Placement Hypothesis:** Physical placement was not manipulated in a factorial experiment; its role in driving end-to-end compiler performance remains a hypothesis inferred by elimination.
3. **Device Telemetry Drift Forecasting:** Complex statistical models (GMM, HSMM, Random Forests) fail to outperform naive **Last Observation Carried Forward (LOCF / Persistence)** at operational forecasting horizons ($h \in \{1, 2, 3\}$). The legacy 86.19% forecast accuracy was an artifact of spatial row leakage across adjacent qubits at contemporaneous timestamps, performing worse than a zero-parameter majority-class baseline (90.17%).
4. **Benchmarking Methodology:** Previous claims of 36.68% circuit depth reduction and >99.9% fidelity were artifacts of basis incommensurability (un-decomposed high-level `cp` gates bypassing noise models) and unphysical pure-state Zero-Noise Extrapolation. Furthermore, stored counts in local JSON files represent unverified local artifacts rather than certified physical QPU execution until independently retrieved and verified via immutable IBM Quantum Runtime metadata.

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
| **Demonstrated Hardware Superiority / Fault Tolerance** | Demonstrated compiler hardware superiority | **No incremental routing effect detected ($\bar{\Delta} = -0.37\%, p = 0.81$)** | Controlled routing experiment under fixed layout yielded a negative point estimate with upper bound $< +0.41\%$. |

---

## 3. Defensible Empirical Findings (Strictly Bounded Language)

| Claim Target | Strictly Supported Metric & Language | Evidence Status | Methodological Limitations |
| :--- | :--- | :--- | :--- |
| **Routing Comparison** | In the stored-count analysis, no statistically significant difference was detected between Arm B and Arm C under this limited fixed-placement design. The result is consistent with no detectable incremental routing effect under these conditions ($\bar{\Delta} = -0.0037 \pm 0.0044, p = 0.81$). | Stored local execution artifacts — unauthenticated provenance (`hardware_results_controlled.csv`, unverified Job ID `db6hceqmb58s738br310`). | Evaluated on fixed placement across 12 matched units ($N=12$). Stored local count artifacts are not independently authenticated QPU evidence. The associated job identifier and immutable execution metadata must be retrieved independently before physical-execution claims can be made. |
| **Placement Role** | Placement was not experimentally manipulated. Its contribution remains an untested hypothesis. | Indirect inference by comparing unablated pilot to fixed-placement pilot. | A future factorial experiment independently manipulating placement and routing is required. |
| **Persistence Baseline** | On this bounded historical evaluation, LOCF was at least as accurate as the tested autoregressive baseline in Mean Absolute Error (MAE) for the reported metrics, backends, and horizons. When evaluated on Root Mean Squared Error (RMSE), Ridge exhibits lower error than LOCF across several horizons and backends, reflecting Ridge's shrinkage toward conditional means under heavy-tailed drift. | Evaluated on derived migrated calibrations (`derived_calibrations_migrated.csv`, 151,607 records across `ibm_fez`, `ibm_kingston`, and `ibm_marrakesh`, 199 held-out snapshots; stratified in `reproduced_forecasting_metrics.csv`). | Limited to historical dataset; lacks edge-specific 2Q coupler calibrations. |
| **GHZ Target Population** | Computational-basis target-population score; not an entanglement or state-fidelity estimate ($0.872$ to $0.896$ across tested sectors). | Stored local execution artifacts (`raw_hardware_counts_controlled.json`). | **Population score only:** Cannot detect relative-phase errors or certify genuine entanglement. |
| **QFT Output Distribution** | Classical computational-basis distribution similarity to uniform; not state fidelity and not phase-sensitive QFT validation ($0.945$ to $0.999$). | Stored local execution artifacts (`raw_hardware_counts_controlled.json`). | **Classical distribution similarity only:** Cannot detect phase-gate failures; binomial uncertainty formula is invalid for multinomial distributions. |

---

## 4. Provenance Classification Matrix

```
┌───────────────────────────────┬────────────────────────────┬─────────────────────────────┬───────────────────────────┐
│ Workload / Dataset            │ Physical Source Attribution│ Provenance Verification     │ Permissible Claim Scope   │
├───────────────────────────────┼────────────────────────────┼─────────────────────────────┼───────────────────────────┤
│ Controlled Routing Pilot      │ ibm_marrakesh (Heron r2)   │ Stored local execution      │ Unverified artifact:      │
│ (Phase 6B, 36 circuits)       │ unverified job identifier  │ artifacts — unauthenticated │ Routing effect = -0.37%   │
│                               │                            │ provenance                  │ in stored samples         │
├───────────────────────────────┼────────────────────────────┼─────────────────────────────┼───────────────────────────┤
│ Longitudinal Telemetry        │ IBM Quantum API historical │ 151,145 unique key records  │ Drift benchmarking;       │
│ (185,227 records)             │ calibration download logs  │ 991 snapshots across 3 QPUs │ LOCF baseline evaluation  │
├───────────────────────────────┼────────────────────────────┼─────────────────────────────┼───────────────────────────┤
│ Confirmatory Simulation       │ Qiskit Aer (Local Density  │ 40 seeds, 480 rows          │ Local noisy simulation;   │
│ (Phase 5C, 480 runs)          │ Matrix Simulator)          │ No QPU job ID               │ NOT physical hardware     │
├───────────────────────────────┼────────────────────────────┼─────────────────────────────┼───────────────────────────┤
│ Legacy 100-run Grand Bench    │ Qiskit Aer (4-qubit slice) │ Retracted legacy code       │ INVALIDATED: Un-decomposed│
│ (benchmark_l3_100runs.csv)    │ Uncalibrated simulation    │ Incommensurate CP basis     │ gates, unphysical ZNE     │
└───────────────────────────────┴────────────────────────────┴─────────────────────────────┴───────────────────────────┘
```
