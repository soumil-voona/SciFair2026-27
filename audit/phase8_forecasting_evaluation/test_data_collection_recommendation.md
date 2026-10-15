# Phase 8: Future Calibration Data Collection & Holdout Sizing Recommendation

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Operational Regimes & Dynamic Routing  
**Deliverable:** `audit/phase8_forecasting_evaluation/test_data_collection_recommendation.md`  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Date:** October 12, 2026  
**Status:** **RECOMMENDATIONS FORMALIZED — COLLECTION SPECIFICATION SPECIFIED**

---

## 1. Executive Assessment: Adequacy of Existing Holdout Snapshots

Task 8 requires determining whether the existing dataset at `data/quantum_research_dataset.csv` contains enough distinct calibration snapshots for a defensible final holdout, and formulating recommendations for additional collection if necessary.

### Holdout Snapshot Inventory
Under the leakage-resistant 60/20/20 chronological partition established in Phase 8, the held-out test partition comprises:
- **`ibm_fez`:** 64 unique snapshots (9,886 evaluated qubit rows), spanning 2026-09-25 03:26 to 2026-10-12 11:22 UTC-5.
- **`ibm_kingston`:** 69 unique snapshots (10,695 evaluated qubit rows), spanning 2026-09-24 11:32 to 2026-10-12 09:55 UTC-5.
- **`ibm_marrakesh`:** 66 unique snapshots (10,296 evaluated qubit rows), spanning 2026-09-24 23:37 to 2026-10-12 11:13 UTC-5.
- **Total Test Inventory:** **199 distinct snapshots** (30,877 physical qubit observations) spanning approximately **18 calendar days**.

### Statistical Power vs. Physical Representativeness
```
┌────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                              HOLDOUT ADEQUACY DUAL-CRITERIA EVALUATION                                 │
├──────────────────────────────┬────────────────────────┬────────────────────────────────────────────────┤
│ Evaluation Criterion         │ Status                 │ Auditor Scientific Assessment                  │
├──────────────────────────────┼────────────────────────┼────────────────────────────────────────────────┤
│ 1. Statistical Power         │ ADEQUATE (For Baselines│ N = 64–69 snapshot clusters (10,000+ obs) is   │
│    (Detecting Coarse Error)  │ & LOCF Separation)     │ sufficient to reject Historical Mean (p<1e-10).│
├──────────────────────────────┼────────────────────────┼────────────────────────────────────────────────┤
│ 2. Physical Representativeness│ INADEQUATE             │ 18 days is too short to capture monthly drift, │
│    (Defensible Final Gate)   │ (For Production Gate)  │ thermal cycles, or major cryostat retunings.   │
└──────────────────────────────┴────────────────────────┴────────────────────────────────────────────────┘
```

#### Why 18 Calendar Days Is Not Defensible for Final Claims
1. **Superconducting Hardware Drift Cycles:** In fixed-frequency transmon processors (such as IBM's Heron r2 architecture), two-level systems (TLS) defects, quasi-particle poisoning, and flux drift exhibit fluctuations on timescales ranging from minutes to weeks. Major recalibration events (e.g. resonator retunings, mixer recalibrations) occur on bi-weekly or monthly schedules. An 18-day window represents only a single localized operational epoch.
2. **Missing Long-Term Degradation Regimes:** The legacy project claims the ability to forecast "catastrophic operational collapses" (Macrostate 3). However, across the 18-day test period, hardware stayed primarily in nominal operational conditions (>90% State 0). True hardware collapse events are rare anomalies; evaluating collapse detection requires observing multiple independent thermal or maintenance cycles.
3. **Severe Telemetry Gap (Two-Qubit Couplers):** As proven in Phase 7, `quantum_research_dataset.csv` completely lacks two-qubit CZ gate error rates ($\epsilon_{\text{CZ}}$) and gate durations ($t_{\text{gate}}$). Even if single-qubit $T_1/T_2$ forecasting is evaluated on 18 days, the dataset remains fundamentally incomplete for compiling or routing actual multi-qubit circuits.

---

## 2. Recommended Future Data Collection Protocol

To establish a defensible, competition-grade final holdout that permanently withstands adversarial peer review, we recommend deploying an upgraded automated collection protocol.

### Recommendation 1: Collection Duration
- **Target Duration:** **30 to 45 additional calendar days** of continuous calibration collection.
- **Target Snapshot Count:** Minimum of **180 to 270 new unique snapshots per backend** (540 to 810 snapshots across all three QPUs).
- **Justification:** This duration guarantees capture of at least 4 to 6 full bi-weekly IBM recalibration maintenance windows and a sufficient sample of transient TLS fluctuation events.

### Recommendation 2: Sampling Schedule & Cadence
- **Recommended Cadence:** **Every 4 hours (6 times per day)**.
- **Cron Timing:** `0 2,6,10,14,18,22 * * *` (UTC).
- **Justification:** IBM Heron r2 automated recalibrations run approximately every 4 to 8 hours. Polling more frequently than 4 hours creates redundant duplicates (as observed in the legacy dataset's 56,239 duplicate rows). Polling less frequently misses intermediate calibration states.

### Recommendation 3: Deduplication at Ingestion
In the current `data/calibData.py`, every execution unconditionally appends rows to `quantum_research_dataset.csv` even when `props.last_update_date` has not changed.
- **Recommended Modification:**
  ```python
  # Check if backend properties have updated since last logged snapshot
  last_logged_ts = get_latest_recorded_timestamp(backend.name)
  current_update_ts = props.last_update_date.isoformat()
  if current_update_ts == last_logged_ts:
      print(f"Skipping {backend.name}: Calibration timestamp unchanged ({current_update_ts}).")
      return
  ```
- **Benefit:** Eliminates 100% of redundant duplicate rows, saving storage and preventing snapshot leakage.

### Recommendation 4: Schema Upgrade to Capture Two-Qubit Coupler Physics
To make the dataset sufficient for both forecasting and hardware-faithful routing, the collection script must be expanded to log two-qubit coupler properties:
```python
# Expanded telemetry schema for future collection
rows = {
    "backend": backend.name,
    "timestamp": props.last_update_date.isoformat(),
    "qubit": qubit,
    "T1": props.t1(qubit),
    "T2": props.t2(qubit),
    "readout_error": props.readout_error(qubit),
    "x_gate_error": props.gate_error("x", qubit),
    # Newly required coupler telemetry:
    "cz_coupler_errors": get_connected_cz_errors(backend, qubit),
    "gate_durations": get_qubit_gate_durations(backend, qubit),
    "bell_fidelity": fidelity
}
```

### Recommendation 5: Pre-Registration of Evaluation Protocol
Before launching new collection:
1. Pre-register the split boundary dates and evaluation scripts.
2. Freeze the baseline benchmarks (LOCF, Historical Mean, Rolling Averages).
3. Commit never to modify hyper-parameters or model architectures based on the newly collected holdout.

---

## 3. Summary Action Plan

| Step | Action Item | Target Delivery |
| :--- | :--- | :--- |
| **Phase 8 (Current)** | Audit legacy models, establish baseline benchmarks on existing 991 snapshots, freeze results in `baseline_vs_model_results.csv`. | **COMPLETE** |
| **Phase 8B (Next)** | Update `data/calibData.py` with deduplication check and coupler error logging. | Pending approval |
| **Collection Run** | Deploy cron on edge device for 30–45 days across `ibm_marrakesh`, `ibm_kingston`, `ibm_fez`. | Nov–Dec 2026 |
| **Final Holdout Gate** | Run frozen evaluation script on newly collected holdout to determine if any model beats LOCF. | Post-Collection |
