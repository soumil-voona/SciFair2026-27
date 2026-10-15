# Phase 6 Pre-Dispatch Audit: Backend & Calibration Snapshot Validation

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation Showcase  
**Document:** Deliverable 4 — Backend Snapshot Validation  
**Date:** October 12, 2026  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Backend:** `ibm_marrakesh` (156-Qubit Heron r2 Physical Processor)  

---

## 1. Live Environment & Backend Identity

A live query against IBM Quantum Platform was conducted via `qiskit_ibm_runtime` without secret logging:

| Parameter | Saved Snapshot | Live Backend State | Match / Verification |
| :--- | :---: | :---: | :---: |
| **Backend Name** | `ibm_marrakesh` | `ibm_marrakesh` | **PASS (Exact Match)** |
| **Physical Processor** | `simulator = False` | `simulator = False` | **PASS (Physical Hardware)** |
| **Processor Architecture** | Heron r2 | Heron r2 | **PASS** |
| **Physical Qubit Count** | 156 | 156 | **PASS (Exact Match)** |
| **Operational Status** | Operational (`True`) | Operational (`True`) | **PASS** |
| **Pending Job Queue** | 0 jobs | 0 jobs | **PASS (Immediate Execution Available)** |
| **Coupling Graph Edges** | 352 directed edges | 352 directed edges | **PASS (Exact Match)** |

---

## 2. Calibration Telemetry & Timestamp Drift Analysis

### Snapshot vs. Live Timestamps:
- **Saved Calibration Snapshot Timestamp:** `2026-10-12 01:48:37-05:00`
- **Live Backend Calibration Timestamp:** `2026-10-12 11:13:58-05:00`
- **Status:** **DISCREPANCY (Expected Routine Maintenance)**

### Drift Assessment:
IBM quantum processors undergo automatic automated re-calibration cycles approximately every 8–12 hours. The live backend received a routine automated calibration update at `11:13:58-05:00` (approximately 30 minutes prior to this pre-dispatch audit).

### Impact on Hardware Compatibility & Defect List:
1. **Instruction Set:** Unchanged. The live target continues to support `['rz', 'sx', 'x', 'cz', 'id', 'delay', 'reset', 'measure']`.
2. **Coupling Connectivity:** Unchanged. 352 directed edges across the 156-qubit heavy-hex lattice.
3. **Defective Qubit Census:**
   - Saved snapshot: Qubits 94 and 130 lacked $T_1$; qubits 82, 113, and 130 lacked $T_2$.
   - Live backend: Qubits 94 and 130 lack $T_1$; qubits 82, 113, and 130 lack $T_2$.
   - **The defective qubit set is 100% identical.**
4. **Circuit Compatibility:** All 18 frozen compiled circuits were re-tested against the live target instruction rules. **All 18 circuits remain 100% compliant with no unsupported operations.**

### Auditor Policy Determination:
In accordance with Rule 6, the frozen circuits must **NOT** be silently recompiled to match the new calibration timestamp. Compiling against pre-run telemetry and running against the live machine accurately reflects real-world deployment where compile-time calibration models experience temporal drift.
