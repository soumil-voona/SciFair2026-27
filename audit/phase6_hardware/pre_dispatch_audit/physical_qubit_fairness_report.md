# Phase 6 Pre-Dispatch Audit: Physical Qubit Selection & Comparison Fairness Report

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation Showcase  
**Document:** Deliverable 2 — Physical Qubit Selection Fairness Audit  
**Date:** October 12, 2026  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Backend:** `ibm_marrakesh` (156-Qubit Heron r2 Architecture)  

---

## 1. Physical Layout Observations Across Arms

An inspection of [`audit/phase6_hardware/compiled_circuit_manifest.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/compiled_circuit_manifest.csv) demonstrates that each experimental arm selects distinct physical qubit subsets across the 156-qubit lattice of `ibm_marrakesh`:

| Workload | Arm A (IBM Level 3) Physical Qubits | Arm B (L1 Calib) Physical Qubits | Arm C (L1 Ablation) Physical Qubits | Qubit Overlap |
| :--- | :---: | :---: | :---: | :---: |
| **GHZ-3q** | `[14, 15, 19]` | `[5, 6, 7]` | `[0, 1, 2]` | 0% |
| **GHZ-4q** | `[14, 15, 19, 35]` | `[5, 6, 7, 8]` | `[0, 1, 2, 3]` | 0% |
| **GHZ-5q** | `[14, 15, 19, 34, 35]` | `[5, 6, 7, 8, 9]` | `[0, 1, 2, 3, 4]` | 0% |
| **QFT-3q** | `[14, 15, 19]` | `[5, 6, 7]` | `[0, 1, 2]` | 0% |
| **QFT-4q** | `[14, 15, 19, 35]` | `[5, 6, 7, 8]` | `[2, 3, 4, 16]` | 0% |
| **QFT-5q** | `[14, 15, 19, 34, 35]` | `[4, 5, 6, 7, 8]` | `[1, 2, 3, 4, 16]` | ~20% (B & C share 4) |

---

## 2. Preregistration Consistency & Registered Estimand

### Does the Preregistration Permit Different Physical Qubit Subsets?
**Yes.** Section 3 of [`hardware_preregistration.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/hardware_preregistration.md) explicitly defines:
- **Arm A:** Qiskit transpilation at `optimization_level=3` with VF2Layout and SABRE swap routing on the full backend target. (VF2 chooses the physical layout).
- **Arm B:** `RealHardwareL1Router` executing calibration-aware placement and routing.
- **Arm C:** `RealHardwareL1Router` executing calibration-blind topological placement and routing.

The registered experimental design explicitly specifies autonomous physical qubit layout selection for all three arms.

### What Does the Registered Estimand Actually Measure?

In compiler literature, there are two distinct scientific questions:

#### Question 1: End-to-End Compiler Comparison
> *"Which complete compilation system (initial layout search + routing + decomposition) produces superior physical execution outcomes when given an unmapped logical circuit and the physical backend target?"*

#### Question 2: Isolated Routing Intervention Comparison
> *"Holding initial physical layout, physical qubit quality, and decomposition strictly identical, does calibration-aware SWAP routing outperform calibration-blind topological SWAP routing?"*

### Critical Auditor Finding:
**The frozen Phase 6 pilot answers Question 1 (End-to-End Compiler Comparison), NOT Question 2 (Isolated Routing Intervention).**

Because Arm A, Arm B, and Arm C place circuits on different physical qubits:
1. **Physical Qubit Quality:** Qubits $5, 6, 7, 8$ have lower average readout error ($1.1\%$) and higher $T_1$ ($270\,\mu\text{s}$) than qubits $0, 1, 2, 3$ (average readout error $1.8\%$, $T_1 = 180\,\mu\text{s}$).
2. **Coupling-Edge Quality:** The CZ gate errors between qubits $5-6$ ($0.74\%$) and $6-7$ ($0.88\%$) differ from those between $14-15$ ($0.95\%$) and $0-1$ ($1.5\%$).
3. **Confounding with Layout:** Any observed performance difference between Arm B and Arm C conflates the **placement advantage** (placing on better qubits) with the **routing advantage** (steering SWAPs through better edges).

---

## 3. Threat to Validity & Controlled Interpretation

If the physical hardware run demonstrates that $\text{Metric}(B) > \text{Metric}(C)$:
- **Valid Conclusion:** The calibration-aware compiler pipeline as an integrated system outperforms the calibration-blind pipeline on physical hardware.
- **INVALID / Overclaiming Conclusion:** *"Calibration-aware SWAP routing alone is proven superior to topological routing on identical qubits."*

### Recommendation:
The research report and ISEF presentation must state clearly:
> *"The Phase 6 physical hardware pilot measures the full end-to-end compiler performance. It demonstrates the combined benefit of calibration-aware placement and routing. A future confirmatory study with fixed initial layouts is required to isolate routing independently of placement."*
