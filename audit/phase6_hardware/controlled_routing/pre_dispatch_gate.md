# Phase 6B: Pre-Dispatch Audit Gate & Recommendation

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.
## Controlled Hardware Routing Ablation Gate Review

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Document:** Deliverable 6 — Pre-Dispatch Audit Gate & Recommendation  
**Date:** October 12, 2026  
**Auditor / Principal Investigator:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Backend:** `ibm_marrakesh` (156-qubit Heron r2 Target)  
**Status:** **AUDIT PASSED — EXECUTION PAUSED AWAITING EXPLICIT USER AUTHORIZATION**  

---

## 1. Audit Gate Checklist & Verification Criteria

| Gate Check # | Verification Criterion | Requirement | Verification Method | Status |
| :---: | :--- | :--- | :--- | :---: |
| **G1** | **Pilot Preservation** | Phase 6 pilot preregistration, 18 circuits, manifests, and results must remain 100% intact and unedited. | File hash and timestamp audit of `audit/phase6_hardware/` parent directory. | **PASSED** |
| **G2** | **Causal Isolation** | Initial layout and physical qubits must be 100% identical between Arm B and Arm C for every workload. | Inspection of `fixed_subgraph_and_layout_manifest.csv` and `paired_compilation_manifest.csv`. | **PASSED** |
| **G3** | **Compiler Pass Invariance** | Arms B and C share identical routing beam search, lookahead weights, peephole pass, and basis decomposer. | Line-by-line pass audit documented in `compiler_intervention_audit.md`. | **PASSED** |
| **G4** | **Noiseless Equivalence** | All 36 compiled circuits must produce ideal logical states on noiseless simulator with zero register inversion. | Qiskit `AerSimulator` execution documented in `noiseless_equivalence_report.md`. | **PASSED** |
| **G5** | **Physical QPU Target** | Backend must be real physical Heron r2 QPU (`ibm_marrakesh`), operational, with valid calibration. | Live query to IBM Quantum Runtime API. Status: `operational=True`, `pending_jobs=0`. | **PASSED** |
| **G6** | **Calibration Freeze** | Calibration snapshot must be frozen and SHA-256 checksummed prior to compilation. | Snapshot SHA-256: `e32385a92110e650cdfd1cb624d7bbe0e597648e5758471074135c6ca57e8ad2`. | **PASSED** |
| **G7** | **Authorized Budget Cap** | Shot budget strictly capped at 36 circuits $\times$ 1,024 shots = 36,864 shots in exactly 1 batched job. | Verification of circuit count in `paired_compilation_manifest.csv`. | **PASSED** |
| **G8** | **Job Dispatch Pause** | **Zero hardware jobs submitted during design and validation.** | Verified: No IBM runtime jobs submitted; execution scripts primed but idle. | **PASSED** |

---

## 2. Parent Phase 6 Pilot Integrity Verification

A strict prerequisite for Phase 6B is ensuring that the initial pilot experiment remains unaltered:
- Parent directory: `audit/phase6_hardware/`
- Frozen pilot files:
  - `hardware_preregistration.md` (SHA-256 preserved)
  - `compiled_circuit_manifest.csv` (18 pilot circuits preserved)
  - `circuits/` (18 pilot `.qasm` files preserved)
  - `hardware_job_manifest.csv` & `hardware_results.csv` (Preserved)
- Phase 6B is completely encapsulated within its own subfolder:
  `audit/phase6_hardware/controlled_routing/`

---

## 3. Physical QPU Target Status

- **Processor Name:** `ibm_marrakesh`
- **Architecture:** IBM Heron r2 (156 physical qubits, heavy-hex topology, native `cz` gates)
- **Status:** **Operational**
- **Pending Jobs in Queue:** `0` (Minimal queue latency expected)
- **Calibration Status:** Active calibration window verified

---

## 4. Workload & Experimental Unit Allocation

The controlled ablation comprises **12 matched units** $\times$ **3 arms** = **36 compiled circuits**:

| Sector | Hub Node | Subgraph Nodes | Workloads Evaluated | Arm A (IBM L3 Fixed) | Arm B (L1 Calib Fixed) | Arm C (L1 Blind Fixed) | Total Circuits |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Sector 1 (Alpha)** | Qubit 7 | `[7, 6, 8, 17, 5]` | GHZ (3, 4, 5q), QFT (3, 4, 5q) | 6 circuits | 6 circuits | 6 circuits | **18 circuits** |
| **Sector 2 (Beta)** | Qubit 23 | `[23, 16, 22, 24, 3]` | GHZ (3, 4, 5q), QFT (3, 4, 5q) | 6 circuits | 6 circuits | 6 circuits | **18 circuits** |
| **Total** | — | — | **12 matched units** | **12 circuits** | **12 circuits** | **12 circuits** | **36 circuits** |

- **Nominal Shots per Circuit:** 1,024
- **Total Shots Authorized:** $36 \times 1,024 = \mathbf{36,864 \text{ shots}}$
- **Batching:** 1 single job via `SamplerV2` with pseudorandom arm interleaving.

---

## 5. Audit Gate Recommendation

### Final Determination: **CONDITIONAL GO — READY FOR AUTHORIZED DISPATCH**

All compilation, pass audit, noiseless equivalence, and preregistration deliverables are complete and verified. The experimental design strictly isolates calibration-aware routing from physical placement across 12 matched units in 2 independent topological sectors.

### Required Next Action:
In compliance with non-negotiable governance rules, **physical hardware dispatch is paused**. Execution of `run_controlled_hardware_experiment.py` requires **explicit user authorization**.
