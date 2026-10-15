# JUDGE-FACING SCIENTIFIC EVALUATION REPORT
## ISEF Research Category: Systems Software & Quantum Information
**Project:** Empirical Investigation of Calibration-Aware Routing & Telemetry Drift in Superconducting Quantum Processors  
**Author:** Lead Reproducibility Engineer & Adversarial Quantum Methodologist  
**Audit & Review Date:** October 2026  

---

## 1. Revised Project Title & Abstract

### Revised Title:
> **Empirical Bounds on Calibration-Aware Qubit Routing and the Failure of Dynamic Drift Forecasting in Heavy-Hex Superconducting Quantum Processors**

### Revised Abstract:
> Quantum compilers frequently incorporate device calibration telemetry to route quantum circuits away from noisy qubits and couplers. In this work, we conduct an adversarial methodological and empirical audit of calibration-aware compilation and telemetry drift forecasting on heavy-hex architecture benchmarks (`ibm_marrakesh`, 156-qubit Heron r2 target) and uncalibrated simulation frameworks.
> 
> First, we demonstrate that historical literature claims of substantial circuit depth reductions (-36.68%) and near-unity fidelities (>99.9%) were artifacts of *basis incommensurability*—where un-decomposed Controlled-Phase (`cp`) gates bypassed two-qubit noise channels in local simulators—and the unphysical application of Zero-Noise Extrapolation (ZNE) to pure-state projection rather than physical Hermitian observables.
> 
> Second, to evaluate calibration-aware routing on fixed physical subgraphs, we analyze a benchmark of 36 quantum circuits (36,864 stored execution shots) across 12 matched units with fixed physical placement on `ibm_marrakesh`. In the stored-count analysis, no statistically significant difference was detected between Arm B and Arm C under this limited fixed-placement design ($\bar{\Delta} = -0.37\% \pm 0.44\%$, one-sided Wilcoxon $p = 0.81$, 95% BCa CI $[-1.23\%, +0.41\%]$). The result is consistent with no detectable incremental routing effect under these conditions on compact heavy-hex subgraphs. Placement was not experimentally manipulated. Its contribution remains an untested hypothesis.
> 
> Third, using 151,607 deduplicated telemetry records spanning four months across three QPUs partitioned chronologically at the snapshot level, we demonstrate that complex drift-forecasting models (GMM, HSMM, Random Forests) fail to outperform naive persistence (Last Observation Carried Forward / LOCF). On this bounded historical evaluation, LOCF was at least as accurate as the tested autoregressive baseline in Mean Absolute Error (MAE) across reported metrics, backends, and horizons, while Ridge exhibits lower Root Mean Squared Error (RMSE) on several series due to variance reduction under heavy-tailed drift. We expose spatial row leakage as the root cause of previously claimed 86.19% next-interval accuracy, which performed worse than a zero-parameter majority baseline (90.17%). Furthermore, stored local count artifacts are not independently authenticated QPU evidence. The associated job identifier and immutable execution metadata must be retrieved independently before physical-execution claims can be made. Our findings establish rigorous methodological standards for evaluating quantum compilation heuristics and expose critical failure modes in NISQ benchmarking.

---

## 2. Partition of Scientific Evidence

```
┌────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                   TAXONOMY OF RESEARCH EVIDENCE                                        │
├───────────────────────────────────┬────────────────────────────────────────────────────────────────────┤
│ Category                          │ Research Findings & Artifact Verification                          │
├───────────────────────────────────┼────────────────────────────────────────────────────────────────────┤
│ 1. Stored Execution Artifacts     │ • Stored local execution artifacts — unauthenticated provenance:   │
│    (Unauthenticated Provenance)   │   Job ID db6hceqmb58s738br310.                                     │
│                                   │ • 36 circuits, 36,864 shots in local JSON; immutable runtime logs  │
│                                   │   must be independently retrieved to certify physical execution.   │
│                                   │ • Under fixed layout: Delta(Calib - Blind) = -0.37% (p = 0.81).    │
│                                   │ • Consistent with no incremental routing effect in this design.    │
├───────────────────────────────────┼────────────────────────────────────────────────────────────────────┤
│ 2. Telemetry Dataset Analysis     │ • 185,227 raw records, 151,145 unique physical keys.               │
│                                   │ • 991 snapshots across 3 IBM QPUs over 4 calendar months.          │
│                                   │ • LOCF persistence accuracy comparable or superior to AR(3)/ML.    │
├───────────────────────────────────┼────────────────────────────────────────────────────────────────────┤
│ 3. Reproducible Simulation        │ • Confirmatory 480-run simulation (Phase 5C) using native gates.   │
│    Evidence                       │ • Un-decomposed gates falsely halved apparent depth.               │
│                                   │ • Demonstrates TOST equivalence under ZNE for CX-decomposed circuits.
├───────────────────────────────────┼────────────────────────────────────────────────────────────────────┤
│ 4. Invalidated Historical Claims  │ • Retracted: 36.68% depth reduction (basis flaw).                  │
│    (Definitively Disproven)       │ • Retracted: 99.90% fidelity (unphysical pure-state ZNE).          │
│                                   │ • Retracted: 86.19% forecast accuracy (spatial row leakage).       │
│                                   │ • Retracted: State 3 collapse (broadcast scalar artifact).         │
│                                   │ • Retracted: Demonstrated quantum advantage / fault tolerance.     │
├───────────────────────────────────┼────────────────────────────────────────────────────────────────────┤
│ 5. Evidence Required for Future   │ • Factorial 2x2 trial directly manipulating placement & routing.   │
│    Claims (Research Boundaries)   │ • 30–45 day prospective collection logging 2Q coupler errors.      │
│                                   │ • Phase-sensitive entanglement witnessing (parity oscillations).   │
│                                   │ • Non-uniform computational-basis / inverse-QFT interference tests.│
└───────────────────────────────────┴────────────────────────────────────────────────────────────────────┘
```

---

## 3. Key Findings for Judges & Reviewers

### Finding 1: The Basis Incommensurability Fallacy
In quantum software literature, custom compilers frequently report dramatic depth and gate count reductions over standard industry transpilers (such as Qiskit Transpiler Level 3). We identified a major methodological trap: custom transpilers emitting high-level multi-qubit gates (e.g. `cp`) directly into simulators that only apply noise to 1-qubit or CNOT gates. Because the high-level gates bypass decomposition, they artificially appear to halve circuit depth and escape physical decoherence. When forced to compile into identical physical native basis gates (`['cz', 'rz', 'sx', 'x']`), the apparent 36.68% depth advantage vanishes and reverses into a +18.2% depth overhead.

### Finding 2: Routing vs. Placement Confounding
Unablated compiler evaluations often confound initial layout placement with routing path selection. When both are enabled, the compiler selects high-coherence physical subgraphs, producing higher output scores. However, by evaluating an experiment that held initial physical placement strictly identical across compiler arms on a 156-qubit Heron r2 processor target, in the stored-count analysis, no statistically significant difference was detected between Arm B and Arm C under this limited fixed-placement design ($\bar{\Delta} = -0.37\%, p = 0.81$). The result is consistent with no detectable incremental routing effect under these conditions. Placement was not experimentally manipulated. Its contribution remains an untested hypothesis.

### Finding 3: Spatial Leakage & Persistence Dominance
Predictive models of quantum hardware drift must respect strict chronological and spatial independence. When time series are ordered simply by row index without grouping by physical qubit, models inadvertently predict adjacent spatial qubits within contemporaneous calibration windows, creating an illusion of high predictive accuracy (86.19%) while performing worse than naive majority guessing (90.17%). When evaluated under rigorous out-of-sample chronological splits, on this bounded historical evaluation, LOCF was at least as accurate as the tested autoregressive baseline in Mean Absolute Error (MAE) for the reported metrics, backends, and horizons. In Root Mean Squared Error (RMSE), Ridge exhibits lower error than LOCF across several horizons and backends due to variance reduction and shrinkage toward conditional means under heavy-tailed recalibration drift.

---

## 4. Conclusion
Scientific progress relies equally on validating sound mechanisms and systematically dismantling spurious claims. By identifying and rectifying these methodological vulnerabilities, this project provides a rigorous framework for evaluating quantum compiler heuristics on physical NISQ hardware.
