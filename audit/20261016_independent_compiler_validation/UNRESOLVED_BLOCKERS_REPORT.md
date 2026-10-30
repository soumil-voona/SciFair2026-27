# UNRESOLVED BLOCKERS & PRE-COMPETITION READINESS REPORT

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is an archival independent audit record preserved for scientific provenance and reproducibility.
> Official presentation-ready scientific findings are maintained in governance-approved documents.


**Project:** SciFair 2026–27  
**Document:** Unresolved Blockers, Compliance Checklist & Pre-Competition Action Plan  
**Author:** Lead Reproducibility Reviewer & Quantum Methodologist  
**Audit Date:** October 16, 2026  
**Audience:** Project Lead, Scientific Advisors, and ISEF SRC/IRB Compliance Officers  

---

## 1. Executive Summary

This document enumerates the remaining technical, empirical, and governance blockers that must be formally resolved before submitting or presenting this project at Intel/Regeneron ISEF or regional science competitions.

### Readiness Status:
- **Governance & Retraction Audit:** **100% COMPLETE.** All invalid legacy claims (depth reduction, pure-state ZNE, spatial regime leakage, catastrophic collapse) have been formally retracted.
- **Independent Benchmark Reproduction:** **100% COMPLETE.** Phase A Bell and GHZ results have been independently reproduced, and the causal mechanism (readout error confinement via initial placement) has been rigorously established.
- **Fair Baseline & Routing Comparison:** **100% COMPLETE.** 14 workloads across 6 compiler arms have been executed, proving that under matched layout, IBM Qiskit Level 3 achieves identical performance in 5% of the runtime, and outperforms subgraph confinement on routing-forcing workloads.
- **Physical QPU Execution Provenance:** **UNRESOLVED / BLOCKED.** No independently authenticated physical hardware runs exist for the compilation benchmark suite.
- **Multi-Week Prospective Coupler Logging:** **IN PROGRESS.** Coupler logging is active, but historical multi-week analysis remains restricted to single-qubit telemetry.

---

## 2. Inventory of Unresolved Blockers

### Blocker 1 (CRITICAL): Absence of Authenticated Physical QPU Execution Records
- **Description:** All compiler benchmark data in `continuous_compiler_benchmark_results.csv` and our comprehensive 14-circuit benchmark suite were generated on a local Qiskit Aer simulator with a calibrated NoiseModel. None were executed on real IBM Quantum hardware. Furthermore, stored count files in `audit/phase6_hardware/` lack independent cryptographic cloud provenance.
- **Competition Risk:** Claiming "demonstrated performance on IBM Quantum hardware" or "tested on 156-qubit ibm_marrakesh" when data derive solely from local Aer simulations constitutes a severe scientific ethics violation under ISEF rules.
- **Remediation Requirement:**
  1. If physical IBM Quantum access is available: Preregister a protocol, submit the 14 circuits to `ibm_marrakesh` using `qiskit_ibm_runtime.SamplerV2`, and save the raw job IDs, execution timestamps, and signed IBM API payloads.
  2. If physical execution is unavailable or cost-prohibitive: The presentation and paper must explicitly and prominently state:
     > *"All compiler performance metrics represent calibrated local density-matrix/shot simulations on IBM Quantum hardware calibration snapshots, not direct physical QPU executions."*

---

### Blocker 2 (HIGH): Telemetry Longitudinal Gap (Missing 2Q Coupler Errors in Historical Data)
- **Description:** The historical dataset (`derived_calibrations_migrated.csv`, 151,607 rows across 991 snapshots over 18 days) contains only single-qubit parameters ($T_1, T_2$, readout error, $x$-gate error). It contains **zero** two-qubit coupler error rates ($\epsilon_{\text{cz}}$) or gate durations.
- **Impact on Forecasting Claims:**
  - One cannot claim "forecast-aware routing" on the historical dataset because the historical dataset does not log the variables that dictate routing decisions ($\epsilon_{\text{cz}}$).
  - Coupler error rates are available only in the prospective canonical snapshot (`data/prospective_canonical/canonical_coupler_telemetry.csv`, Oct 13, 2026).
- **Remediation Requirement:**
  - Restrict all time-series forecasting claims strictly to single-qubit drift ($T_1, T_2, \text{readout error}$).
  - Do not claim dynamic forecast-driven routing until a prospective campaign logs multi-week longitudinal coupler telemetry.

---

### Blocker 3 (MEDIUM): Display Board & Abstract Sanitization
- **Description:** Legacy project abstracts, early poster drafts, notebook entries, or slide decks may still contain superseded claims, including:
  - "36.68% depth reduction over IBM Level 3" (Refuted by basis decomposition).
  - "99.90% state fidelity via ZNE" (Refuted by classical pure-state extrapolation artifact).
  - "86.19% regime forecasting accuracy" (Refuted by spatial adjacent-qubit leakage).
  - "Discovery of State 3 catastrophic chip-wide entanglement collapse" (Refuted by single-scalar broadcast artifact).
- **Competition Risk:** Judges who probe any of these numbers will quickly expose the underlying methodological flaws.
- **Remediation Requirement:**
  - Complete an exhaustive audit of all physical presentation materials, ensuring every chart and claim matches the values in `CORRECTED_SCIENTIFIC_THESIS.md` and `CIRCUIT_LEVEL_RESULTS_TABLE.md`.

---

### Blocker 4 (LOW): Automated Governance Test Suite Updates
- **Description:** The project's automated test suite (`tests/test_scientific_governance.py` and `tests/test_audit_regressions.py`) currently tests legacy refusal and forecasting schemas, but does not yet assert that the 14-circuit comprehensive compiler results maintain immutable hashes and logical equivalence passes.
- **Remediation Requirement:**
  - Add a dedicated regression test asserting that `comprehensive_benchmark_results.csv` and `phase_a_reproduced_results.csv` exist, match their cryptographic hashes, and have 100% PASS on logical equivalence.

---

## 3. Pre-Competition Action Plan & Checklist

| Action Item | Responsible Role | Target Completion | Verification Artifact |
| :--- | :--- | :---: | :--- |
| **1. Update Project Abstract & Presentation Slides** | Lead Student Author | 7 Days Prior to Fair | Signed abstract adhering to bounded language in `CORRECTED_SCIENTIFIC_THESIS.md`. |
| **2. Physical QPU Execution or Explicit Simulation Labeling** | Quantum Methodologist | 5 Days Prior to Fair | Verified IBM job IDs or bold disclaimer: "Calibrated Local Simulation". |
| **3. Automated Test Suite Integration** | Software Engineer | 3 Days Prior to Fair | Unit test verifying reproducibility of all 14 benchmark circuits. |
| **4. Final Judge Rehearsal (Adversarial Q&A)** | Advisor / Mentor | 2 Days Prior to Fair | Mock defense defending negative results and placement vs. routing identification. |

---

## 4. Final Recommendation to the Project Lead

The greatest strength of this project is its extraordinary transition from an unverified, artifact-laden narrative into a masterclass in scientific rigor and reproducibility. 
Judges at top-tier fairs like ISEF respect nothing more than a student researcher who uncovered a subtle methodological flaw in their own project, designed rigorous controlled experiments to isolate the causal mechanism, and honestly reported a defensible finding.

By presenting this work as an **empirical identification of the placement vs. routing boundary on heavy-hex quantum architectures**, the student presents a mature, publication-grade contribution to quantum computing.
