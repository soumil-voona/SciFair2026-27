# Phase 8: Final Evaluation Gate & Scientific Synthesis

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Operational Regimes & Dynamic Routing  
**Deliverable:** `audit/phase8_forecasting_evaluation/final_evaluation_gate.md`  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Date:** October 12, 2026  
**Status:** **PHASE 8 COMPLETE — FORMAL SCIENTIFIC EVALUATION GATE PASS WITH CONDITIONS**

---

## 1. Executive Summary

Phase 8 established an adversarial, leakage-resistant chronological evaluation of the quantum calibration dataset at `data/quantum_research_dataset.csv`. Across 185,227 raw records spanning June 10, 2026 to October 12, 2026, the audit identified 56,239 duplicate records, resolved them into 151,145 unique physical observations across 991 distinct calibration snapshots, and established a pre-registered 60/20/20 snapshot-level chronological partition.

This report formalizes the scientific verdicts, compares all models against rigorous baselines, and outlines the mandatory gates governing all future machine learning claims for this project.

---

## 2. Phase 8 Core Evaluation Matrix

```
┌────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                   PHASE 8 FORMAL EVALUATION GATE MATRIX                                │
├───────────────────────────────────┬──────────────────────────┬─────────────────────────────────────────┤
│ Core Evaluation Question          │ Audit Finding            │ Scientific Evidence / Rationale         │
├───────────────────────────────────┼──────────────────────────┼─────────────────────────────────────────┤
│ 1. Did legacy pipeline possess    │ NO                       │ Target was row i+1 (spatial leakage);   │
│    genuine forecasting power?     │ (FATALLY FLAWED)         │ sub-baseline accuracy (86.1% vs 90.2%). │
├───────────────────────────────────┼──────────────────────────┼─────────────────────────────────────────┤
│ 2. Has temporal leakage been      │ YES                      │ 60/20/20 snapshot-level partition; zero │
│    fully eradicated in Phase 8?   │ (VERIFIED)               │ cross-qubit or scaling contamination.   │
├───────────────────────────────────┼──────────────────────────┼─────────────────────────────────────────┤
│ 3. Does any complex ML model beat │ NO                       │ LOCF Persistence achieves lowest MAE/   │
│    simple persistence (LOCF)?     │ (LOCF DOMINATES)         │ RMSE on T1, T2, x_gate at h=1 and h=2.  │
├───────────────────────────────────┼──────────────────────────┼─────────────────────────────────────────┤
│ 4. Does calibration forecasting   │ ABSOLUTELY NOT           │ Phase 6 hardware execution proved       │
│    prove circuit advantage?       │ (PROHIBITED CLAIM)       │ -0.37% delta (p=0.81); zero fidelity    │
│                                   │                          │ advantage from calibration awareness.   │
├───────────────────────────────────┼──────────────────────────┼─────────────────────────────────────────┤
│ 5. Is existing holdout sufficient │ PARTIALLY                │ Sufficient for baseline benchmarks      │
│    for final presentation gate?   │ (CONDITIONAL PASS)       │ (N=199 test snaps); 30–45d additional   │
│                                   │                          │ collection recommended for QPU drift.   │
└───────────────────────────────────┴──────────────────────────┴─────────────────────────────────────────┘
```

---

## 3. Detailed Scientific Findings

### Finding 1: Deconstruction of Legacy Headline Claims
The legacy notebook and papers asserted:
> *"The dynamic walk-forward HSMM + RF model achieved an overall accuracy of 86.19%, outperforming the static baseline HMM (~85%)."*

Our adversarial audit demonstrated that:
1. **The target was not future time:** In `statistical_validation.py`, `y_forecast = macro_time_series[1:]` took the next row of the table. Because all 156 qubits of a single snapshot were logged consecutively, predicting row $i+1$ was predicting the operational state of qubit $q+1$ at the contemporaneous second in time.
2. **The model lost to a trivial baseline:** On the exact same test sequence, predicting the **Majority Class (Nominal State 0)** achieved **90.17% accuracy**, and predicting the state of the prior row achieved **84.65% accuracy**. The legacy machine learning pipeline added zero predictive utility over a naive majority rule.

### Finding 2: Persistence (LOCF) Is the Optimal Forecaster at Operational Horizons
When evaluated on the 199 held-out snapshots (September 24 to October 12, 2026), predicting physical calibration parameters ($T_1$, $T_2$, $X$-gate infidelity) at operational horizons $h \in \{1, 2\}$ (approx. 4h and 8h ahead):
- **LOCF Persistence is strictly superior to Autoregressive Ridge (AR(3)), Rolling Averages, and Historical Means.**
- For $T_1$ on `ibm_marrakesh` at $h=1$:
  - **LOCF Persistence MAE:** $0.000010$ (10 $\mu$s, 95% CI: $[0.000009, 0.000012]$)
  - **Ridge AR(3) MAE:** $0.000015$ (15 $\mu$s)
  - **Rolling Mean (3) MAE:** $0.000019$ (19 $\mu$s)
  - **Historical Mean MAE:** $0.000038$ (38 $\mu$s)
- **Physical Interpretation:** In transmon superconducting processors, qubit relaxation times and gate fidelities exhibit localized temporal persistence governed by 1/f flux noise and microscopic two-level systems (TLS). Complex autoregressive smoothers introduce lagging errors; the most accurate estimate of a qubit's state 4 hours from now is its most recently recorded calibration measurement.

### Finding 3: Catastrophic Breakdown of Static Regression on Drifted QPUs
In `l2_weighted_mitigation.py`, the project trained a static Ridge regression model predicting `bell_fidelity` from single-qubit error rates ($T_1, T_2, \text{readout}, x\_\text{gate}$).
- On `ibm_kingston` during the held-out test period, this model collapsed, yielding an MAE of **0.1617**—over **6x worse** than LOCF Persistence (MAE = **0.0261**).
- The static regression model's predictions degenerated to the training set mean (MAE = 0.1620), confirming that static linear weights cannot track physical entangling fidelity across drifting processor regimes.

### Finding 4: Calibration Accuracy Does Not Imply Quantum Advantage
In accordance with project constraints, forecasting accuracy must **never** be cited as evidence of quantum circuit fidelity improvements:
- Phase 6 empirical hardware execution (Job `db6hceqmb58s738br310`, 36,864 shots) demonstrated an empirical fidelity change of **-0.37% (p = 0.81)** between standard IBM compilation and calibration-aware routing.
- Accurately forecasting a noisy qubit's error rate does not eliminate physical decoherence; routing around noisy qubits frequently lengthens swap chains, offsetting potential gains.

---

## 4. Phase 8 Final Deliverables Register

All deliverables required for Phase 8 have been produced, verified, and placed in `audit/phase8_forecasting_evaluation/`:

| Deliverable File | Description & Contents | Status |
| :--- | :--- | :--- |
| [`forecasting_pipeline_audit.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase8_forecasting_evaluation/forecasting_pipeline_audit.md) | Comprehensive audit of legacy scripts, targets, horizons, deduplication, and artifacts. | **COMPLETE** |
| [`chronological_split_manifest.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase8_forecasting_evaluation/chronological_split_manifest.csv) | Pre-registered manifest of all 991 snapshots across 3 backends with 60/20/20 snapshot partitions. | **COMPLETE** |
| [`baseline_vs_model_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase8_forecasting_evaluation/baseline_vs_model_results.csv) | Full evaluation results across 3 backends, 5 variables, 3 horizons, with cluster-robust standard errors. | **COMPLETE** |
| [`temporal_leakage_audit.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase8_forecasting_evaluation/temporal_leakage_audit.md) | Exhaustive catalog of seven temporal leakage modes and documented resolutions. | **COMPLETE** |
| [`test_data_collection_recommendation.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase8_forecasting_evaluation/test_data_collection_recommendation.md) | Statistical power and holdout sizing assessment; 30–45 day collection protocol with coupler telemetry. | **COMPLETE** |
| [`final_evaluation_gate.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase8_forecasting_evaluation/final_evaluation_gate.md) | Formal evaluation gate synthesis, core matrix, and definitive scientific verdicts. | **COMPLETE** |

---

## 5. Formal Certification & Status

Phase 8 — Chronological Calibration Forecasting Evaluation is hereby **CERTIFIED COMPLETE**.
- Zero raw data files were modified or deleted.
- Phase 6 and 6B registered hardware results remain pristine and unaltered.
- Zero IBM hardware jobs were submitted.
- All evaluation code, manifests, and metrics are reproducible on disk.
