# Phase 6 Final Pre-Dispatch Audit: Go / No-Go Gate Decision

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation Showcase  
**Document:** Deliverable 6 — Final Pre-Dispatch Gate Decision  
**Date:** October 12, 2026  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Backend:** `ibm_marrakesh` (156-Qubit Heron r2 Physical Quantum Processor)  

---

## 1. Audit Matrix & Individual Check Classifications

| Audit Area | Item Evaluated | Classification | Key Findings & Evidence |
| :--- | :--- | :---: | :--- |
| **Check 1: GHZ-5 L1 Anomaly** | 10 CZ gates vs. 4 in IBM L3 | **PASS** | Root cause diagnosed: greedy degree-ordered placement skipped high-error physical qubit 4 (readout $5.96\%$), causing a hairpin fold requiring 2 SWAPs ($6$ CZs). All SWAPs correctly unrolled, final layout accurately tracked, $100\%$ noiseless parity verified. |
| **Check 2: Physical Qubit Fairness** | Different physical qubits across arms | **PASS (WITH QUALIFICATION)** | The frozen preregistration explicitly specifies autonomous layout selection. The registered estimand measures an **End-to-End Compiler Comparison** (placement + routing), NOT an isolated routing intervention on fixed qubits. |
| **Check 3: Circuit & Measurement Semantics** | Instruction target & measurement mapping | **PASS** | All 18 circuits comply $100\%$ with native basis (`rz, sx, x, cz, measure`). Terminal measurements correctly map physical positions to logical classical registers. All circuits passed noiseless simulation. Parser requirement (`LEGACY_CUSTOM_INSTRUCTIONS`) identified and patched. |
| **Check 4: Backend & Snapshot Integrity** | Live status of `ibm_marrakesh` | **PASS** | Verified physical processor, operational, 0 queue delay, identical coupling map (352 edges) and defective qubit census. Re-calibration timestamp difference (`11:13:58` vs `01:48:37`) noted as routine maintenance; all 18 circuits verified compliant with live target. |
| **Check 5: Budget & Execution Safeguards** | Shot budget & submission structure | **PASS** | Exactly 18 circuits, 1,024 shots each = 18,432 total shots in 1 batched `SamplerV2` job. Runner script verified free of duplicate-submission loops. Estimated QPU time: 10–25s (~$2-4\%$ of monthly quota). |

---

## 2. Final Gate Decision: **CONDITIONAL GO**

### Decision Rationale:
Every critical correctness, target compliance, and execution safeguard check has passed without defect. The frozen experiment is structurally sound, verified against live hardware, and fully ready for execution.

However, the gate is classified as **CONDITIONAL GO** rather than an unconditional GO due to the scientific scope of the physical qubit selection:

### Mandatory Operational & Scientific Conditions:

1. **Estimand Scope Condition:**
   The results of this pilot must be reported strictly as an **End-to-End Compiler Benchmark** (evaluating how each compilation tool performs when allowed to choose its own physical layout and routing). The study **cannot and must not claim** to isolate calibration-aware SWAP routing independently of physical layout choice.
2. **Anomaly Preservation Condition:**
   The 6-CZ SWAP penalty in `ghz_5q_b_l1_calib` must run as compiled without retrospective cherry-picking or manual retuning. It represents an authentic empirical tradeoff in heuristic calibration-aware placement.
3. **Execution Authorization Condition:**
   No physical hardware job has been submitted, queued, or dispatched during this audit. Hardware execution remains blocked until explicit user confirmation is received.

---

## 3. Pre-Dispatch Verification Checksums

- **Preregistration Document:** [`audit/phase6_hardware/hardware_preregistration.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/hardware_preregistration.md)
- **Compiled Circuit Manifest:** [`audit/phase6_hardware/compiled_circuit_manifest.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/compiled_circuit_manifest.csv)
- **Backend Calibration Snapshot:** [`audit/phase6_hardware/backend_and_calibration_snapshot.json`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/backend_and_calibration_snapshot.json)
- **Execution Script Ready:** [`audit/phase6_hardware/run_hardware_pilot.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/run_hardware_pilot.py)
