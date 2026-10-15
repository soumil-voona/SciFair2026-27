# Phase 6B: Local Simulation Readiness & Inspection Report

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.
## Feasibility Assessment of Aer Noise Modeling for Controlled Routing

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Document:** Deliverable — Local Simulation Readiness Report  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Inspection Date:** October 12, 2026  
**Environment:** macOS (Apple Silicon), Python 3.14.8, Qiskit 2.4.2, Qiskit Aer 0.17.2  
**Target Processor:** IBM `ibm_marrakesh` (156-qubit Heron r2 Physical QPU)  
**Status:** **INSPECTION COMPLETE — CONDITIONAL NO-GO FOR STANDALONE CSV SIMULATION**  

---

## 1. Executive Summary & Readiness Determination

The objective of this inspection is to determine whether the 185,227-row calibration dataset [`data/quantum_research_dataset.csv`](file:///Users/soumil/Desktop/SciFair2026-27/data/quantum_research_dataset.csv) can be used to construct a local Qiskit Aer noise model to simulate the three Phase 6B compiler arms (Arm A: IBM Level 3, Arm B: L1 calibration-aware, Arm C: L1 calibration-blind).

### Final Readiness Determination:
```
========================================================================================
                          LOCAL SIMULATION READINESS GATE
========================================================================================
  [ NO-GO ]  Standalone simulation using ONLY quantum_research_dataset.csv
             (Lacks 2Q CZ errors, gate lengths, and coupling topology).

  [ CONDITIONAL GO ]  Simulation using Complete IBM Target Calibration Snapshot
                      (Combining verified T1/T2 from dataset with live/snapshotted
                      coupling-edge CZ errors and gate durations from ibm_marrakesh).
========================================================================================
```

> [!WARNING]
> Launching a local Aer simulation based strictly on `quantum_research_dataset.csv` would require inventing synthetic CZ gate errors and hardcoding arbitrary gate durations. Such a simulation would be physically ungrounded and unable to distinguish the physical routing paths traversed by Arm B and Arm C.

---

## 2. Environment & Repository Provenance

The local execution environment was audited and verified:
- **Repository Root:** `/Users/soumil/Desktop/SciFair2026-27`
- **Active Python Environment:** `/Users/soumil/Desktop/SciFair2026-27/venv/bin/python` (Python 3.14.8)
- **Qiskit Core Version:** `2.4.2`
- **Qiskit Aer Version:** `0.17.2`
- **Qiskit IBM Runtime Version:** `0.47.0`
- **Calibration Dataset Path:** `/Users/soumil/Desktop/SciFair2026-27/data/quantum_research_dataset.csv`
- **Total Dataset Size:** 24,101,657 bytes (~24.1 MB, 185,227 rows)
- **Historical Simulator Codebase:** [`audit/showcase/strict_simulator.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/showcase/strict_simulator.py)

---

## 3. The Tripartite Data Provenance Architecture

To prevent data leakage, circular reasoning, and methodological confusion, we formally delineate the three distinct data flows in this investigation:

```mermaid
flowchart TD
    subgraph Flow1 ["Data Flow 1: Routing Telemetry"]
        R1["Backend Snapshot / Calibration Snapshot"] --> R2["RealHardwareGraph / ControlledHardwareL1Router"]
        R2 --> R3["Routing Objective Function (Decoherence Cost vs Hop Count)"]
        R3 --> R4["Phase 6B Compiled Circuits (36 QASM files)"]
    end

    subgraph Flow2 ["Data Flow 2: Simulator Noise Model"]
        S1["Qiskit Aer NoiseModel"]
        S2["T1, T2 (Relaxation Kraus)"]
        S3["Single-Qubit Errors (x, sx)"]
        S4["Two-Qubit Coupler Errors (cz on physical edges)"]
        S5["Gate Execution Durations (cz: 68ns, sx: 36ns)"]
        S2 & S3 & S4 & S5 --> S1
        S1 --> S6["Simulated Expectation Values / Shot Distributions"]
    end

    subgraph Flow3 ["Data Flow 3: Physical Ground Truth Validation"]
        P1["IBM Quantum QPU: ibm_marrakesh"]
        P2["Job ID: db6hceqmb58s738br310 (36,864 shots)"]
        P3["Physical Measured Parity & Fidelity (hardware_results_controlled.csv)"]
        P1 --> P2 --> P3
    end

    R4 -. "Executed On" .-> P1
    R4 -. "Input To" .-> S1
    S6 -. "Benchmark Comparison" .-> P3
```

### 1. The Calibration Data Used by the Routing Algorithm:
- **Origin:** Live backend query at compile time (frozen in `audit/phase6_hardware/backend_and_calibration_snapshot.json`).
- **Telemetry Utilized:** $T_1$, $T_2$, `readout_error`, and `cz` gate error rates.
- **Routing Decision Rule:** Shortest paths in `router_v2.py` are weighted by decoherence rate:
  $$\text{Cost}_{\text{SWAP}} = 900\,\text{ns} \cdot \frac{1/T_1(u) + 2/T_2(u) + 1/T_1(v) + 2/T_2(v)}{3} + \text{Penalties}$$
- **Role:** Guides the beam search to select physical paths.

### 2. The Calibration Data Used to Construct the Simulator's Noise Model:
- **Origin:** Must represent physical Kraus channels for density matrix or Aer shot sampling.
- **Components Required:**
  - $T_1, T_2$ relaxation channels for every active wire.
  - 1Q depolarizing channel on `x` and `sx` operations.
  - 2Q depolarizing channel on `cz` operations matching the specific physical couplers traversed.
  - Exact physical gate durations ($t_{\text{CZ}} = 68\,\text{ns}, t_{\text{SX}} = 36\,\text{ns}$).
- **Role:** Emulates device physics in software.

### 3. The Physical Hardware Measurements Used for Validation:
- **Origin:** Real physical superconducting QPU execution on `ibm_marrakesh` (Job ID: `db6hceqmb58s738br310`).
- **Data Captured:** Exact raw bitstring counts across 36,864 physical shots (frozen in `raw_hardware_counts_controlled.json`).
- **Role:** Empirical ground truth. **Simulation can never replace, supersede, or invalidate this ground truth.**

---

## 4. Methodological Traps: Circularity & Data Leakage

### 4.1 The Circular Evaluation Trap:
In earlier project phases (e.g. Phase 5A audit in `phase5a/noise_and_restoration_audit.csv`), the simulator generated two-qubit CX/CZ errors using a synthetic heuristic formula:
$$\epsilon_{\text{edge}} = 10 \cdot \epsilon_{x}(v) + 2 \cdot \epsilon_{x}(u)$$
If an Aer noise model uses the exact same synthetic formula or heuristic model that the router's cost function optimizes for, the simulation becomes a **closed tautology**:
> *The compiler chooses paths that minimize the heuristic formula $\to$ The simulator injects errors proportional to the heuristic formula $\to$ The simulation falsely "proves" the compiler wins.*

### 4.2 How to Avoid Circularity:
1. Two-qubit gate errors in the simulator must come from **independent physical randomized benchmarking (RB)** calibrated by IBM, **not** derived from single-qubit heuristics.
2. The noise model must not be tuned or fit to match Phase 6B outcomes.
3. The simulator's role must be strictly confined to **predictive benchmarking and sensitivity modeling**, evaluating whether physics-based master equations predict the small negative/neutral difference ($\bar{\Delta} = -0.37\%$) observed on physical hardware.

---

## 5. Verification of Frozen Phase 6B Physical Artifacts

All experimental artifacts from the completed physical Phase 6B experiment remain intact, verified, and untouched:

| Artifact Description | File Path | Verification Status |
| :--- | :--- | :---: |
| **36 Compiled QASM Circuits** | [`audit/phase6_hardware/controlled_routing/circuits/`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/controlled_routing/circuits/) | Verified (36 executable OpenQASM files) |
| **Initial Layout & Subgraph Manifest** | [`fixed_subgraph_and_layout_manifest.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/controlled_routing/fixed_subgraph_and_layout_manifest.csv) | Verified (Sector 1 Hub 7 & Sector 2 Hub 23) |
| **Paired Compilation Manifest** | [`paired_compilation_manifest.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/controlled_routing/paired_compilation_manifest.csv) | Verified (Hashes, depths, CZ counts, SWAPs) |
| **Raw Hardware Execution Counts** | [`raw_hardware_counts_controlled.json`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/controlled_routing/raw_hardware_counts_controlled.json) | Verified (Job `db6hceqmb58s738br310`, 36,864 shots) |
| **Hardware Results Dataset** | [`hardware_results_controlled.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/controlled_routing/hardware_results_controlled.csv) | Verified (All 36 circuit primary metrics) |
| **Physical Execution Report** | [`controlled_routing_execution_report.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/controlled_routing/controlled_routing_execution_report.md) | Verified ($\bar{\Delta} = -0.37\%, p = 0.81$) |
| **Frozen Preregistration** | [`controlled_routing_preregistration.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/controlled_routing/controlled_routing_preregistration.md) | Frozen & Untouched |

---

## 6. Proposed Path Forward for Defensible Noise Modeling

If the research team decides to proceed with local Aer noise modeling, the following two-step protocol must be followed:

### Step 1: Augment Historical Calibration with IBM Target Coupling Data
Because `quantum_research_dataset.csv` provides $T_1$, $T_2$, and `readout_error` across 329 historical snapshots but lacks coupler data:
1. Extract $T_1$, $T_2$, and `readout_error` from `quantum_research_dataset.csv` for the snapshot closest in time to the experiment.
2. Bind directed coupling edge CZ error rates $\epsilon_{\text{CZ}}(u, v)$ and gate durations ($68\,\text{ns}$) from the full backend properties (`backend_and_calibration_snapshot.json` or live IBM Target).
3. Explicitly document that two-qubit parameters are sourced from IBM Target telemetry rather than the CSV.

### Step 2: Historical Snapshot Robustness Testing
Once a defensible noise model architecture is established:
1. Simulate the 36 Phase 6B circuits across multiple historical calibration snapshots from `quantum_research_dataset.csv` (e.g. snapshots spanning June to October 2026).
2. Evaluate whether cross-day fluctuations in $T_1$ and $T_2$ alter the relative performance of Arm B and Arm C.
3. Compare simulated fidelity distributions against the true physical execution data from Job `db6hceqmb58s738br310`.

---

## 7. Inspection Checklist Summary

- [x] Python environment, Qiskit version (2.4.2), and Aer version (0.17.2) confirmed.
- [x] Dataset schema, units (T1/T2 in seconds), row count (185,227), and duplicate keys documented.
- [x] `bell_fidelity` audited and proven invalid as a two-qubit gate error proxy.
- [x] Missing CZ errors, gate lengths, and coupling edge data classified.
- [x] Frozen Phase 6B artifacts verified and preserved without modification.
- [x] Tripartite data provenance established to eliminate circularity.
- [x] Final readiness verdict: **CONDITIONAL NO-GO for CSV-only simulation; APPROVED FOR DESIGN REVIEW**.
