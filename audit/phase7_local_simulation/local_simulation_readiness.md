# Phase 7: Local Simulation Readiness & Environment Inspection Report

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.
## Feasibility Assessment of Qiskit Aer Noise Modeling for Controlled Routing Validation

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Document:** Deliverable — Local Simulation Readiness Report  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Date:** October 12, 2026  
**Environment:** macOS (Apple Silicon), Python 3.14.8 (`/Users/soumil/Desktop/SciFair2026-27/venv/bin/python`), Qiskit 2.4.2, Qiskit Aer 0.17.2, Qiskit IBM Runtime 0.47.0  
**Target Processor:** IBM `ibm_marrakesh` (156-qubit Heron r2 Superconducting QPU)  
**Status:** **INSPECTION COMPLETE — FORMAL AUDIT VERDICT: NO-GO FOR LOCAL NOISE SIMULATION**  

---

## 1. Executive Summary & Audit Determination

The objective of Phase 7 is to evaluate whether the historical backend calibration dataset ([`data/quantum_research_dataset.csv`](file:///Users/soumil/Desktop/SciFair2026-27/data/quantum_research_dataset.csv)) and frozen Phase 6B compiled circuits can support a defensible local Qiskit Aer noise simulation, validate simulation predictions against the physical hardware results from IBM `ibm_marrakesh` (Job ID: `db6hceqmb58s738br310`), and test historical calibration sensitivity.

### Formal Auditor Determination:
```
========================================================================================
                          PHASE 7 SIMULATION READINESS GATE
========================================================================================
  [ NO-GO ]  Standalone simulation using historical calibration dataset
             - Zero two-qubit / coupling-edge CZ error rates across all 352 edges.
             - Zero gate execution durations (t_gate) for any native gate.
             - Zero coupling graph topology / directed edge properties.
             - Zero native single-qubit SX gate error rates (only x_gate_error).
             - bell_fidelity is an unconstrained 2Q global scalar broadcast to all 
               qubits; it cannot be legitimately converted into a CZ error rate.
             
  [ MANDATE ] In accordance with Phase 1 instructions and Strict Constraints:
             - "Do not invent missing gate-error values, gate durations, coupling 
                properties, or calibration snapshots."
             - "Stop after this phase if the dataset cannot support a defensible 
                noise model. Explain exactly what is missing and the minimum data needed."
             
             EXECUTION MUST STOP AFTER PHASE 1. NO SYNTHETIC SIMULATION WILL BE RUN.
========================================================================================
```

> [!CAUTION]
> Attempting to simulate the 36 Phase 6B circuits solely from `quantum_research_dataset.csv` would require inventing synthetic two-qubit CZ gate errors, guessing gate durations, and hallucinating coupling topologies. In Phase 6B, the **entire causal intervention** separating Arm B (calibration-aware) from Arm C (calibration-blind) is the physical routing choice across specific couplers. A noise model lacking physical coupler calibration cannot distinguish the arms without introducing synthetic or circular heuristics.

---

## 2. Environment & Repository Inspection

The audit environment and dependencies were verified:
- **Repository Root:** `/Users/soumil/Desktop/SciFair2026-27`
- **Active Virtual Environment:** `/Users/soumil/Desktop/SciFair2026-27/venv/bin/python`
- **Python Version:** 3.14.8 (`[Clang 21.0.0 (clang-2100.3.34.2)]`)
- **Qiskit Core:** `2.4.2`
- **Qiskit Aer:** `0.17.2`
- **Qiskit IBM Runtime:** `0.47.0`
- **Hardware Dataset Path:** [`data/quantum_research_dataset.csv`](file:///Users/soumil/Desktop/SciFair2026-27/data/quantum_research_dataset.csv) (24,101,657 bytes, 185,227 rows)
- **Frozen Physical Results:** [`audit/phase6_hardware/controlled_routing/hardware_results_controlled.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/controlled_routing/hardware_results_controlled.csv)
- **Raw Physical Counts:** [`audit/phase6_hardware/controlled_routing/raw_hardware_counts_controlled.json`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/controlled_routing/raw_hardware_counts_controlled.json) (Job `db6hceqmb58s738br310`, 36,864 shots)
- **Independent Audit Artifacts:** [`audit/phase6_hardware/controlled_routing/independent_audit/`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/controlled_routing/independent_audit/)

---

## 3. Systematic Verification of the Six Phase 1 Requirements

### 3.1 Dataset Row Count, Schema, Range, Coverage, Missingness, and Duplicates
- **Total Dataset Rows:** 185,227 rows.
- **Dataset Schema:** `backend, timestamp, qubit, T1, T2, readout_error, x_gate_error, bell_fidelity`.
- **Backend Coverage:**
  - `ibm_marrakesh`: 63,812 rows (156 qubits: 0 to 155).
  - `ibm_kingston`: 62,790 rows (155 qubits: 0 to 154).
  - `ibm_fez`: 58,625 rows (155 qubits: 0 to 154).
- **Timestamp Span:** 2026-06-10 22:46:24-05:00 to 2026-10-12 11:22:41-05:00 (123 calendar days).
- **Missingness:** 0 null values across all columns and backends.
- **Duplicate Observations:**
  - `ibm_marrakesh`: 13,060 duplicate `(timestamp, qubit)` rows across 329 unique timestamps.
  - `ibm_kingston`: 9,850 duplicate `(timestamp, qubit)` rows across 343 unique timestamps.
  - `ibm_fez`: 11,172 duplicate `(timestamp, qubit)` rows across 319 unique timestamps.

### 3.2 Physical Units of $T_1$ and $T_2$
- **Inspection of Collection Code:** [`data/calibData.py`](file:///Users/soumil/Desktop/SciFair2026-27/data/calibData.py) queries `props.t1(qubit)` and `props.t2(qubit)` directly from Qiskit backend properties.
- **Storage Unit:** Stored in **seconds** (floating point).
- **Summary Metrics (`ibm_marrakesh`):**
  - $T_1$: Mean = $1.710 \times 10^{-4}\,\text{s}$ ($171.0\,\mu\text{s}$), Min = $3.84\,\mu\text{s}$, Max = $498.82\,\mu\text{s}$, Median = $161.29\,\mu\text{s}$.
  - $T_2$: Mean = $9.772 \times 10^{-5}\,\text{s}$ ($97.72\,\mu\text{s}$), Min = $1.14\,\mu\text{s}$, Max = $699.52\,\mu\text{s}$, Median = $77.34\,\mu\text{s}$.
- **Verification:** Values are **not** stored in microseconds; any simulator Kraus generator must ingest them as seconds or explicitly convert to nanoseconds matching gate lengths.

### 3.3 Repeated Rows: Timestamps vs. Duplicate Observations
- **Root Cause Identified in `data/calibData.py` & `data/run_collection.sh`:**
  - Collection script executed on an hourly cron schedule (`0 * * * *`).
  - The script records `timestamp = props.last_update_date.isoformat()`.
  - IBM physical backend calibrations update only every 8 to 24 hours.
  - When the cron job executed between IBM recalibration events, `props.last_update_date` remained unchanged. However, the script executed a new Bell test and appended all 156 qubits with the old timestamp to `quantum_research_dataset.csv`.
- **Implication:** The 63,812 rows for `ibm_marrakesh` do not represent 63,812 independent hardware calibration events, but rather 329 distinct calibration states sampled repeatedly with varying Bell test execution noise.

### 3.4 Per-Coupler Two-Qubit Errors, Gate Durations, and Native Gate Calibration
- **Coupling-Edge Two-Qubit Error Rates ($\epsilon_{\text{CZ}}$):** **COMPLETELY ABSENT (0%)**. The dataset contains zero edge fields.
- **Native Single-Qubit SX Error Rates ($\epsilon_{\text{SX}}$):** **COMPLETELY ABSENT (0%)**. Only `x_gate_error` was logged.
- **Gate Execution Durations ($t_{\text{gate}}$):** **COMPLETELY ABSENT (0%)**. No gate duration is recorded for any operation.
- **Coupling Graph Topology:** **COMPLETELY ABSENT (0%)**. No edge list or adjacency matrix is stored.

### 3.5 Provenance and Mathematical Invalidity of `bell_fidelity`
Source code inspection of [`data/calibData.py:L19-L65`](file:///Users/soumil/Desktop/SciFair2026-27/data/calibData.py#L19-L65) documents the exact provenance of `bell_fidelity`:
```python
qc = QuantumCircuit(2)
qc.h(0)
qc.cx(0, 1)
qc.measure_all()
qc_t = transpile(qc, backend=backend, optimization_level=1)
job = sampler.run([qc_t], shots=4000)
fidelity = (counts.get("00", 0) + counts.get("11", 0)) / total

for qubit in range(num_qubits):
    rows = { ... "bell_fidelity": fidelity }  # BROADCAST IDENTICALLY TO ALL QUBITS
```
1. **Total Spatial Non-Locality:** The Bell circuit was transpiled by Qiskit Level 1 onto an unconstrained, arbitrary physical qubit pair. The resulting scalar parity was broadcast identically across all 156 qubits in that snapshot. It contains zero spatial information regarding specific couplers.
2. **Conflated Error Mechanisms:** $F_{\text{Bell}}$ reflects state preparation and measurement (SPAM) on two qubits, single-qubit Hadamard gate noise, multi-gate transmon CNOT decomposition (SX, RZ, CZ), and thermal decoherence across the circuit duration.
3. **Mathematical Irreversibility:** It is mathematically impossible to isolate or invert a directed physical CZ coupler error rate from this scalar.
4. **Auditor Finding:** Converting $1 - \text{bell\_fidelity}$ into a CZ gate error rate would be scientifically unfounded and technically fraudulent.

### 3.6 Physical Gates and Physical Qubits Used in Frozen Phase 6B Circuits
Inspection of the 36 frozen QASM files in [`audit/phase6_hardware/controlled_routing/circuits/`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/controlled_routing/circuits/):
- **Physical Qubits Used:** Exactly 10 physical qubits across the 156-qubit Heron lattice:
  - Sector 1 (alpha Hub 7): `{5, 6, 7, 8, 17}`
  - Sector 2 (beta Hub 23): `{3, 16, 22, 23, 24}`
- **Native Gate Inventory Across All 36 Circuits:**
  - Single-qubit `sx`: **1,038 operations**
  - Single-qubit `rz`: **1,022 operations** (virtual Z, zero duration)
  - Two-qubit `cz`: **482 operations**
  - Measurement `measure`: **144 operations**
  - Barrier `barrier`: **12 operations**
  - Single-qubit `x`: **10 operations** (present only in Arm A Level 3 transpiler unrolling)
- **Active Couplers Utilized:** Exactly 8 undirected physical couplers (16 directed edges):
  - Sector 1: `(5, 6)`, `(6, 7)`, `(7, 8)`, `(7, 17)`
  - Sector 2: `(3, 16)`, `(16, 23)`, `(22, 23)`, `(23, 24)`

---

## 4. The Tripartite Data Provenance Architecture

To prevent circular reasoning, confounding, and data leakage, the three data flows of the investigation are strictly separated:

```mermaid
flowchart TD
    subgraph Flow1 ["Data Flow 1: Compiler Routing Telemetry"]
        R1["Backend Snapshot / Telemetry"] --> R2["ControlledHardwareL1Router"]
        R2 --> R3["Decoherence-Weighted Cost vs Hop Metric"]
        R3 --> R4["36 Frozen Compiled Circuits (QASM)"]
    end

    subgraph Flow2 ["Data Flow 2: Simulator Noise Modeling (Qiskit Aer)"]
        S1["Qiskit Aer NoiseModel"]
        S2["T1, T2 Thermal Relaxation Kraus"]
        S3["1Q Depolarizing Errors (sx, x)"]
        S4["2Q Depolarizing Errors (cz on physical couplers)"]
        S5["Exact Gate Execution Durations (cz: 68ns, sx: 36ns)"]
        S2 & S3 & S4 & S5 --> S1
        S1 --> S6["Simulated Expectation Values / Shot Distributions"]
    end

    subgraph Flow3 ["Data Flow 3: Empirical Ground Truth Validation"]
        P1["IBM Quantum QPU: ibm_marrakesh"]
        P2["Job db6hceqmb58s738br310 (36,864 shots)"]
        P3["Physical Measured Fidelity (hardware_results_controlled.csv)"]
        P1 --> P2 --> P3
    end

    R4 -. "Executed On" .-> P1
    R4 -. "Input To" .-> S1
    S6 -. "Benchmark Comparison" .-> P3
```

1. **Routing Telemetry:** Guided beam search path selection using live/snapshot properties.
2. **Simulator Parameters:** Physics-based Kraus channels representing device decoherence and gate infidelities.
3. **Physical Measurements:** Real physical superconducting QPU execution outcomes (Job ID `db6hceqmb58s738br310`). Physical ground truth is sovereign and cannot be superseded by simulation.

---

## 5. The Circular Evaluation Trap

In early project phases (e.g. Phase 5A audit, `phase5a/noise_and_restoration_audit.csv`), simulation was configured with a synthetic two-qubit error proxy:
$$\epsilon_{\text{edge}} = 10 \cdot \epsilon_{x}(v) + 2 \cdot \epsilon_{x}(u)$$
If an Aer noise model derives two-qubit gate errors from this exact heuristic formula, the simulation becomes a **closed tautology**:
1. The compiler selects routing paths that minimize the heuristic formula.
2. The simulator penalizes routing paths based on the heuristic formula.
3. The simulation reports that the compiler "wins" with high statistical significance.
4. Physical hardware testing reveals that the compiler achieved **zero positive advantage** ($\bar{\Delta}_{B-C} = -0.37\%, p = 0.81$).

Under the strict constraints of this audit, **re-introducing synthetic CZ error formulas is strictly prohibited.**

---

## 6. Inspection of Repo Backend Snapshots

We examined whether the repository's saved JSON snapshots could provide the missing data:
1. [`audit/phase6_hardware/backend_and_calibration_snapshot.json`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/backend_and_calibration_snapshot.json):
   - Contains a sample of only 10 directed CZ edges (`cz_gate_errors_sample`).
   - Out of the 16 directed couplers used by the frozen circuits, **only 1 pair `(3, 16)` is present**. The remaining 15 directed edges are missing.
   - Contains zero gate duration fields.
2. [`audit/phase6_hardware/controlled_routing/refreshed_calibration_snapshot.json`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/controlled_routing/refreshed_calibration_snapshot.json):
   - Contains single-qubit $T_1$, $T_2$, `readout_error`, and `sx_gate_error`.
   - Contains **zero two-qubit CZ gate error rates**.
   - Contains zero gate duration fields.

Thus, neither the historical CSV nor the saved JSON snapshots in the repository possess the physical two-qubit coupler calibrations required to model the circuits.

---

## 7. Formal Gate Verdict & Next Steps

### Final Verdict: **NO-GO FOR LOCAL NOISE SIMULATION**
In accordance with the prompt's explicit mandate:
> *"Stop after this phase if the dataset cannot support a defensible noise model. Explain exactly what is missing and the minimum data needed."*

Execution stops after Phase 1. No synthetic Aer simulation will be executed. Phase 2 (noise model construction), Phase 3 (simulated hardware validation), and Phase 4 (historical simulation robustness) are **NOT JUSTIFIED** because their prerequisite data cannot be obtained without violating the strict constraint against inventing uncalibrated values or submitting unauthorized IBM Quantum jobs.

All findings, data gaps, theoretical specifications, and scientific interpretations are formally frozen in:
- [`calibration_dataset_profile.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase7_local_simulation/calibration_dataset_profile.csv)
- [`noise_model_data_gaps.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase7_local_simulation/noise_model_data_gaps.md)
- [`noise_model_specification.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase7_local_simulation/noise_model_specification.md)
- [`final_scientific_interpretation.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase7_local_simulation/final_scientific_interpretation.md)
