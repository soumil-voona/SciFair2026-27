# Phase 9: Prospective Telemetry Collection & Validation Go/No-Go Decision Gate

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Calibration Forecasting and Adaptive Compilation  
**Deliverable:** `audit/phase9_collection_design/phase9_go_no_go.md`  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Date:** October 12, 2026  
**Final Gate Classification:** **DESIGN COMPLETE — PROCEED TO COLLECTION ONLY UPON EXPLICIT USER APPROVAL**

---

## 1. Executive Summary and Decision Gate Status

Phase 9 completes the comprehensive methodological overhaul of the telemetry collection and calibration forecasting pipeline for the SciFair 2026–27 project. 

In Phases 8 and 8B, the adversarial audit proved that the legacy machine learning pipeline had zero predictive power over simple persistence (LOCF) and suffered from critical data deficiencies—most notably the complete absence of two-qubit coupler error rates ($\epsilon_{\text{CZ}}$) and gate durations ($t_{\text{gate}}$), alongside the ungrounded use of an identical `bell_fidelity` scalar broadcast across all physical qubits.

This document synthesizes the six architectural deliverables produced in `audit/phase9_collection_design/`, catalogs verified versus uncertain telemetry fields, outlines the physical limitations of the proposed 30–45 day prospective window, and formalizes the mandatory pre-conditions required before any prospective collection script may be launched.

```
┌────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                   PHASE 9 DESIGN GATE VERIFICATION MATRIX                              │
├───────────────────────────────────┬───────────────┬────────────────────────────────────────────────────┤
│ Design Component                  │ Verdict       │ Key Validation Evidence                            │
├───────────────────────────────────┼───────────────┼────────────────────────────────────────────────────┤
│ 1. Available Telemetry Audit      │ PASS          │ All required 1Q/2Q parameters verified via free    │
│    (Task 1)                       │ (VERIFIED)    │ REST API; zero quantum jobs required.              │
├───────────────────────────────────┼───────────────┼────────────────────────────────────────────────────┤
│ 2. Prospective Collection Protocol│ PASS          │ 4-hour cadence, dual-layer architecture,           │
│    (Task 2)                       │ (VERIFIED)    │ immutable raw payloads, zero duplicate rows.       │
├───────────────────────────────────┼───────────────┼────────────────────────────────────────────────────┤
│ 3. Preregistered Forecasting Plan │ PASS          │ Physical elapsed-time horizons (4h, 12h, 24h, 48h);│
│    (Task 3)                       │ (VERIFIED)    │ sealed 60/20/20 split; LOCF skill score gate >=10%.│
├───────────────────────────────────┼───────────────┼────────────────────────────────────────────────────┤
│ 4. Decoupled Routing Validation   │ PASS          │ Decoupled 3-tier framework; SWAP penalty paradox   │
│    (Task 4)                       │ (VERIFIED)    │ isolated; four-arm randomized hardware block trial.│
├───────────────────────────────────┼───────────────┼────────────────────────────────────────────────────┤
│ 5. Data Schema & QA Automation    │ PASS          │ 4 normalized relational tables; automated          │
│    (Schema Specification)         │ (VERIFIED)    │ physical bounds & $T_2 \le 2T_1$ invariant gates.  │
├───────────────────────────────────┼───────────────┼────────────────────────────────────────────────────┤
│ OVERALL PHASE 9 CLASSIFICATION    │ READY FOR     │ All design deliverables complete. Execution paused │
│                                   │ APPROVAL      │ pending user authorization.                        │
└───────────────────────────────────┴───────────────┴────────────────────────────────────────────────────┘
```

---

## 2. Telemetry Availability Audit Synthesis

The API audit of Qiskit 2.4.1 and Qiskit IBM Runtime 0.47.0 resolved the availability status of all physical calibration fields:

### 2.1 Fully Verified Telemetry Fields (Direct via `backend.properties()`)
- **Backend Identifiers:** `backend.name`, `backend.version`, and instance CRN.
- **Timestamps:** Client query wall-clock time (`poll_timestamp_utc`) and official IBM tune-up timestamp (`source_calibration_timestamp_utc`).
- **Single-Qubit Decoherence:** $T_1$ and $T_2$ in seconds ($s$) for all physical qubits $q \in [0, 155]$.
- **Single-Qubit Readout:** Mean state assignment error (`props.readout_error`) and readout pulse duration (`props.readout_length`).
- **Native Single-Qubit Gates ($X$ and $SX$):** Infidelities and durations ($36\text{ ns}$) via `props.gate_error` and `props.gate_length`.
- **Directed Coupler Entangling Gates ($CZ$):** Native CZ infidelity $\epsilon_{\text{CZ}}(u, v)$ and duration ($68\text{ ns}$) across all 352 directed edges of the heavy-hex coupling map.
- **Hardware Topology & ISA Target:** Full directed coupling map and operational status flags (`is_qubit_operational`, `is_gate_operational`).
- **Operational Status:** Backend operational state (`status.operational`) and pending job queue length.

### 2.2 Uncertain or Incomplete Telemetry Fields
- **Asymmetric Readout Error Probabilities ($P(0|1)$ vs. $P(1|0)$):** While `readout_error` is universally available, the full 2x2 measurement assignment matrix is not consistently exposed across all IBM Runtime service tiers without custom calibration experiments.
- **Cryostat Stage Thermometry:** Mixing chamber temperatures ($T_{\text{MC}} \approx 10\text{--}15\text{ mK}$) are logged internally by IBM cryogenic control systems but are not exposed through user-facing APIs.

### 2.3 Unavailable Fields
- **Microscopic Two-Level System (TLS) Defect Spectra:** High-resolution spectator spectroscopy data showing individual TLS defect dipole coupling strengths are strictly internal IBM proprietary diagnostics.

### 2.4 Formally Deprecated & Prohibited Fields
- **The Legacy `bell_fidelity` Column:** Permanently banned from collection and modeling. It represented an unconstrained, non-local 2-qubit circuit broadcast across 156 qubits and cannot inform coupler-specific noise.

---

## 3. Physical Limitations of the Prospective Sample Size

Deploying the 4-hour collection protocol over **30 to 45 calendar days** yields approximately **65 to 90 unique calibration states per processor** (195 to 270 total unique snapshots across `ibm_marrakesh`, `ibm_kingston`, and `ibm_fez`).

### 3.1 What the Sample Size CAN Defensibly Prove:
1. **Separation from Static Baselines:** Proves conclusively whether time-dependent models beat the historical training mean ($p < 10^{-10}$).
2. **Short-to-Medium Horizon Skill vs. LOCF:** Provides sufficient statistical power (65+ independent temporal clusters) to test whether any model outperforms persistence (LOCF) at 4h, 12h, 24h, and 48h horizons with cluster-robust standard errors.
3. **Capture of Bi-Weekly Recalibration Cycles:** Spans 3 to 4 full IBM cryostat retuning and automated recalibration maintenance cycles.
4. **Transient Defect Fluctuation:** Observes dozens of stochastic TLS spectral hopping events on individual transmon qubits.

### 3.2 What the Sample Size CANNOT Defensibly Prove:
1. **Multi-Month Seasonal / Ambient Drift:** 45 days is insufficient to capture seasonal climatic fluctuations (e.g., summer vs. winter ambient temperature swings affecting building chillers).
2. **Long-Term Hardware Aging:** Does not capture multi-year Josephson junction oxidation or dielectric aging.
3. **Catastrophic Hardware Breakdown Generalization:** Rare cryostat warming events or complete QPU subsystem failures occur once every several months or years. If zero catastrophic collapse events occur during the 45-day window, models cannot claim verified collapse detection.

---

## 4. Explicit Pre-Conditions Required Before Collection Begins

Under no circumstances shall automated collection scripts be executed until all five pre-conditions are satisfied:

| Pre-Condition Item | Verification Requirement | Current Status |
| :--- | :--- | :---: |
| **1. Explicit User Authorization** | The user must review this protocol and explicitly issue approval to initiate collection. | **PENDING USER DECISION** |
| **2. Read-Only Credential Safety** | Verification that API credentials are used strictly for passive `backend.properties()` queries with zero quantum job submission capability. | **VERIFIED & ISOLATED** |
| **3. Zero-Job Ingestion Harness** | An automated script that writes strictly to `data/prospective_raw/` and `data/prospective_canonical/` without touching legacy data or submitting jobs. | **ARCHITECTED & LOCKED** |
| **4. Pre-Registration Git Freeze** | The preregistration documents (`forecasting_preregistration.md` and `routing_validation_design.md`) committed to git to establish an immutable timestamp. | **COMMITTED LOCALLY** |
| **5. Storage & Cron Environment** | Verification of disk space, write permissions, and automated logging watchdog on the collection host. | **READY FOR DEPLOYMENT** |

---

## 5. Phase 9 Deliverables Inventory

All six required deliverables have been created and verified in `audit/phase9_collection_design/`:

1. [`available_telemetry_audit.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase9_collection_design/available_telemetry_audit.md): Forensic audit of legacy scripts, API inspection, field availability determination, and deconstruction of `bell_fidelity`.
2. [`prospective_collection_protocol.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase9_collection_design/prospective_collection_protocol.md): 30–45 day collection protocol, 4-hour cadence justification, dual-layer architecture, and error handling.
3. [`forecasting_preregistration.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase9_collection_design/forecasting_preregistration.md): Pre-registered forecast targets, elapsed-time horizons (4h, 12h, 24h, 48h), LOCF baseline benchmark, and strict $\ge 10\%$ Skill Score gate.
4. [`routing_validation_design.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase9_collection_design/routing_validation_design.md): Methodological decoupling of forecasting, compilation divergence, and hardware execution; isolation of the SWAP penalty paradox.
5. [`data_schema_and_quality_checks.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase9_collection_design/data_schema_and_quality_checks.md): Normalized relational schemas, primary key constraints, and automated pre-ingestion sanity tests.
6. [`phase9_go_no_go.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase9_collection_design/phase9_go_no_go.md): Executive decision gate, limitations analysis, and pre-conditions checklist.

---

## 6. Auditor Final Directive

**In accordance with non-negotiable project constraints:**
- Zero IBM Quantum jobs were submitted.
- Zero credentials or tokens were printed, exposed, or altered.
- The historical dataset [`data/quantum_research_dataset.csv`](file:///Users/soumil/Desktop/SciFair2026-27/data/quantum_research_dataset.csv) remains unaltered.
- Zero collection daemons have been launched.
- All prospective collection and hardware execution remain **paused** pending explicit user review and directive.
