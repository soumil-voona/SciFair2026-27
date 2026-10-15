# Phase 6 Pre-Dispatch Audit: Hardware Shot Budget & Submission Structure Validation

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation Showcase  
**Document:** Deliverable 5 — Submission Budget Validation  
**Date:** October 12, 2026  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Backend:** `ibm_marrakesh` (156-Qubit Heron r2 Physical Processor)  

---

## 1. Experimental Workload & Shot Budget Audit

The proposed physical hardware submission was verified against [`hardware_preregistration.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/hardware_preregistration.md):

| Budget Component | Preregistered Specification | Runner Script Implementation | Verification Status |
| :--- | :---: | :---: | :---: |
| **Logical Workload Families** | 2 families (GHZ, QFT) | 2 families (GHZ, QFT) | **PASS** |
| **Workload Qubit Scales** | 3 scales ($3, 4, 5$ qubits) | 3 scales ($3, 4, 5$ qubits) | **PASS** |
| **Total Distinct Workloads** | 6 workloads | 6 workloads | **PASS** |
| **Experimental Arms** | 3 arms (A, B, C) | 3 arms (A, B, C) | **PASS** |
| **Total Compiled Circuits** | **18 circuits** | **18 circuits** | **PASS** |
| **Shots per Circuit** | **1,024 shots** | **1,024 shots** | **PASS** |
| **Total Planned Physical Shots** | **18,432 shots** | **18,432 shots** | **PASS** |
| **Runtime Jobs Scheduled** | **1 batched job** | **1 batched job** | **PASS** |

---

## 2. Runner Script Safeguards & Duplicate Job Prevention

The execution engine in [`run_hardware_pilot.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/run_hardware_pilot.py) was audited for fail-safe protections:

1. **Single-Invocation Enforcement:**
   `sampler.run(submitted_circuits, shots=shots)` is invoked exactly once within the execution flow. There are no `while` loops, automated retry blocks, or fallback loops wrapping the submission call.
2. **Deterministic Circuit Count:**
   The submitted list is hard-coded to the 18 specific circuit IDs loaded directly from the manifest. It cannot dynamically spawn additional circuits.
3. **Fail-Fast Error Handling:**
   If authentication, network connection, or backend submission encounters an exception, Python raises the error immediately and halts execution without re-queueing.
4. **Idempotent Artifact Generation:**
   Output files (`hardware_job_manifest.csv`, `raw_hardware_counts.json`, `hardware_results.csv`) are written only after the single job completes and returns its result.

---

## 3. IBM Runtime Constraints, Quotas, and Cost Estimates

### Monthly Execution Allocation:
- **IBM Quantum Platform Open Plan:** Accounts on open instances receive an allocation of **10 minutes (600 seconds) of QPU execution time per month**.
- **Financial Cost:** Zero direct monetary charges ($0.00) are billed for runs executed within the open quota.
- **Estimated QPU Consumption:**
  - 18 circuits with circuit depths ranging from 10 to 144.
  - At 1,024 shots each on Heron r2, actual physical pulse gate duration and readout integration is estimated at **10 to 25 seconds of QPU time**.
  - This constitutes approximately **$1.7\% - 4.2\%$ of the monthly open allowance**.

### Latency & Queue Delay Caveats:
While `ibm_marrakesh` currently displays **0 pending jobs** in the public queue:
- Server-side pulse compilation, validation, and control electronic scheduling introduce unavoidable end-to-end network latency.
- Total wall-clock elapsed time from dispatch to local counts retrieval is realistically expected to be **1 to 5 minutes**, even with an empty queue.

---

## 4. Auditor Pre-Dispatch Confirmation

No quantum hardware jobs have been submitted, queued, or scheduled during this audit. The runner script remains disarmed and awaits explicit user authorization.
