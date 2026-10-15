# Phase 7: Noise Model Data Gaps & Feasibility Audit

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.
## Comprehensive Gap Analysis of `quantum_research_dataset.csv` for Qiskit Aer Noise Modeling

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Document:** Deliverable — Noise Model Data Gaps & Feasibility Audit  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Date:** October 12, 2026  
**Calibration Dataset:** [`data/quantum_research_dataset.csv`](file:///Users/soumil/Desktop/SciFair2026-27/data/quantum_research_dataset.csv) (185,227 rows)  
**Target Architecture:** IBM `ibm_marrakesh` (156-qubit Heron r2 Processor)  
**Status:** **FEASIBILITY AUDIT COMPLETE — CRITICAL FATAL DATA GAPS IDENTIFIED**  

---

## 1. Executive Summary: Why the Dataset Cannot Support a Defensible Noise Model

The approximately 185,000-row calibration dataset [`data/quantum_research_dataset.csv`](file:///Users/soumil/Desktop/SciFair2026-27/data/quantum_research_dataset.csv) **cannot support a physically defensible, unbiased Qiskit Aer noise model** for evaluating the Phase 6B controlled routing experiment on `ibm_marrakesh`.

### Fatal Deficiencies:
1. **Total Absence of Two-Qubit / Coupler Error Rates ($\epsilon_{\text{CZ}}$):**
   The dataset contains **zero coupling-edge metrics** for any physical pair $(u, v)$. In the Phase 6B controlled routing experiment, the initial qubit layout was held strictly identical across Arms B and C. The **sole causal intervention** was the choice of physical routing path (which couplers to traverse with native `cz` gates). A noise model without coupler-specific error rates cannot evaluate the treatment effect.
2. **`bell_fidelity` Cannot Inform Two-Qubit Gate Noise:**
   Audit of collection code [`data/calibData.py`](file:///Users/soumil/Desktop/SciFair2026-27/data/calibData.py) confirms that `bell_fidelity` is an unconstrained 2-qubit Bell circuit executed once per cron run on whatever arbitrary pair Qiskit transpiled, and broadcast identically across all 156 qubits. It contains zero coupler-specific spatial information and cannot be converted into directed CZ error rates.
3. **Total Absence of Gate Execution Durations ($t_{\text{gate}}$):**
   Physical thermal relaxation and dephasing channels ($T_1, T_2$) require exact gate execution durations. The dataset contains zero gate duration records. Hardcoding arbitrary durations (e.g. 300 ns when Heron CZ duration is 68 ns) fundamentally distorts decoherence dynamics.
4. **Missing Native Single-Qubit SX Error Rates:**
   The 36 frozen circuits contain 1,038 `sx` gates, but the dataset only records `x_gate_error`.
5. **Strict Project Constraints Forbid Inventing Data:**
   The audit rules strictly mandate: *"Do not invent missing gate-error values, gate durations, coupling properties, or calibration snapshots."* and *"Do not submit any IBM Quantum jobs."* Without inventing data or querying IBM, these gaps cannot be filled.

---

## 2. Granular Data Gap Matrix

| Required Physical Parameter | Present in `quantum_research_dataset.csv`? | Actual Dataset Representation | Impact on Aer Simulation | Required Remediation / Minimum Data |
| :--- | :---: | :--- | :--- | :--- |
| **Qubit Relaxation ($T_1$)** | **YES** | `T1` column, stored in **seconds** (mean $171.0\,\mu\text{s}$, range $3.8$–$498.8\,\mu\text{s}$). | Can parameterize 1Q/2Q thermal relaxation Kraus operators. | None. Verified in seconds. |
| **Qubit Dephasing ($T_2$)** | **YES** | `T2` column, stored in **seconds** (mean $97.7\,\mu\text{s}$, range $1.1$–$699.5\,\mu\text{s}$). | Can parameterize pure dephasing Kraus operators. | None. Verified in seconds. |
| **Single-Qubit X Error** | **YES** | `x_gate_error` column (mean $1.45\%$, median $0.038\%$). | Can parameterize depolarizing error on `x` gates (only 10 gates across all 36 circuits). | None for `x`. |
| **Single-Qubit SX Error** | **NO** | **MISSING.** Only `x_gate_error` is logged. | 1,038 `sx` gates in circuits. Simulating `sx` requires assuming an unverified scaling (e.g., $0.5 \times \epsilon_x$). | Must query `props.gate_error('sx', [q])` from IBM backend target. |
| **Two-Qubit CZ Error** | **NO** | **COMPLETELY MISSING.** No edge columns exist. | **FATAL GAP.** Circuits use 482 `cz` gates across 8 active couplers. The model cannot distinguish Arm B from Arm C. | Must query `props.gate_error('cz', [u, v])` across directed edges from IBM target. |
| **Two-Qubit Gate Duration** | **NO** | **COMPLETELY MISSING.** | Cannot compute two-qubit thermal relaxation without hardcoding arbitrary durations. | Must query `props.gate_length('cz', [u, v])` (68 ns on Heron). |
| **Single-Qubit Gate Duration** | **NO** | **COMPLETELY MISSING.** | Cannot compute single-qubit thermal relaxation without hardcoded arbitrary durations. | Must query `props.gate_length('sx', [q])` (36 ns on Heron). |
| **Readout Error Matrix** | **PARTIAL** | Scalar `readout_error` (average assignment error). | Only supports symmetric bit-flip noise ($P(0\|1) = P(1\|0)$). Ignores transmon $|1\rangle \to |0\rangle$ relaxation during readout. | Query full state measurement transition probabilities from backend. |
| **Coupling Graph Topology** | **NO** | **MISSING.** Only single qubit indices ($0 \dots 155$) tracked. | NoiseModel cannot associate 2Q Kraus channels with coupling map. | Must bind backend `coupling_map`. |

---

## 3. Dissecting `bell_fidelity`

### 3.1 Provenance Audit in `data/calibData.py`
The exact code that generated `bell_fidelity` was audited in [`data/calibData.py:L19-L73`](file:///Users/soumil/Desktop/SciFair2026-27/data/calibData.py#L19-L73):
```python
# Build Bell circuit
qc = QuantumCircuit(2)
qc.h(0)
qc.cx(0, 1)
qc.measure_all()

# Transpile without layout constraints
qc_t = transpile(qc, backend=backend, optimization_level=1)

# Execute 4,000 shots on hardware
job = sampler.run([qc_t], shots=4000)
result = job.result()
counts = result[0].data.meas.get_counts()
fidelity = (counts.get("00", 0) + counts.get("11", 0)) / sum(counts.values())

# Broadcast identical scalar to all qubits
for qubit in range(num_qubits):
    rows = {
        "backend": backend.name,
        "timestamp": props.last_update_date.isoformat(),
        "qubit": qubit,
        ...
        "bell_fidelity": fidelity
    }
```

### 3.2 Physical and Mathematical Non-Invertibility:
1. **Total Spatial Non-Locality:** `bell_fidelity` reflects an execution on an unknown 2-qubit pair selected by Qiskit's heuristic transpiler. Qubit 0, Qubit 70, and Qubit 155 all have the exact same `bell_fidelity` in every row of that snapshot. It contains **zero information** about whether coupler $(16, 23)$ is superior to coupler $(22, 23)$.
2. **Conflation of Physical Noise Channels:** Bell parity is a composite function of multiple error mechanisms:
   $$F_{\text{Bell}} \approx (1 - \epsilon_{\text{SPAM}, q_0}) (1 - \epsilon_{\text{SPAM}, q_1}) (1 - \epsilon_{H}) (1 - \epsilon_{\text{CX}}) e^{-(t_{\text{circuit}}/T_1 + t_{\text{circuit}}/T_2)}$$
   Attempting to extract a CZ gate error from $F_{\text{Bell}}$ requires untangling SPAM errors, single-qubit errors, and decoherence on unknown physical qubits.
3. **Architecture Mismatch:** On IBM Heron processors (`ibm_marrakesh`), CNOT is not a native gate; it is decomposed into single-qubit rotations and a native `cz` gate. The transpiled circuit executed a multi-gate decomposition on an unspecified coupler.
4. **Scientific Integrity Mandate:** Using $1 - \text{bell\_fidelity}$ as a proxy for CZ gate error across arbitrary couplers would be **scientifically invalid and technically fraudulent**.

---

## 4. Key Duplication and Timestamp Structure

- Total rows for `ibm_marrakesh`: 63,812 rows.
- Unique timestamps (`props.last_update_date`): 329 snapshots.
- **Duplicate Rows:** Exactly 13,060 duplicate `(timestamp, qubit)` rows exist.
- **Mechanisms:**
  - Automated cron job ran hourly (`data/run_collection.sh`).
  - IBM recalibrates physical QPUs approximately once every 8 to 24 hours.
  - When the cron ran between official IBM recalibrations, `props.last_update_date` was unchanged, but a new Bell test was executed and all 156 qubits were appended again with the unchanged timestamp.
- **Consequence for Historical Modeling:** The dataset represents 329 daily calibration states sampled repeatedly with varying Bell test execution noise, not 63,812 independent hardware states.

---

## 5. Repository Snapshot Review

We evaluated whether existing repository snapshots contain the missing coupler calibrations:
- [`backend_and_calibration_snapshot.json`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/backend_and_calibration_snapshot.json):
  - Contains `cz_gate_errors_sample` with only 10 directed pairs (`0->1`, `1->0`, `1->2`, `2->1`, `2->3`, `3->2`, `3->4`, `3->16`, `4->3`, `4->5`).
  - Of the 16 directed couplers used by the frozen circuits, **only `(3, 16)` is present**. The remaining 15 directed edges are missing.
  - Gate durations are completely absent.
- [`refreshed_calibration_snapshot.json`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/controlled_routing/refreshed_calibration_snapshot.json):
  - Contains single-qubit metrics only.
  - Contains **zero two-qubit CZ gate error rates**.
  - Gate durations are completely absent.

---

## 6. Failure Modes of Synthetic Approximations

If one were to bypass these data gaps by adopting ungrounded approximations, the simulation would suffer from severe failure modes:

### Failure Mode 1: Uniform Two-Qubit Error Rates
- *Approximation:* Set $\epsilon_{\text{CZ}}(u, v) = 0.01$ for all couplers.
- *Consequence:* Completely erases the physical difference between high-fidelity and low-fidelity couplers. Arm B routes through specific couplers to avoid noise; a uniform model renders the routing intervention completely meaningless, producing simulated differences that reflect only gate count and circuit depth rather than calibration awareness.

### Failure Mode 2: Reusing the Router's Heuristic Formula (Tautological Simulation)
- *Approximation:* Set $\epsilon_{\text{CZ}}(u, v) = 10 \cdot \epsilon_x(v) + 2 \cdot \epsilon_x(u)$.
- *Consequence:* This is the exact heuristic formula that the router was programmed to optimize. The simulation becomes a closed circle: the router optimizes the heuristic, the simulator injects noise based on the heuristic, and the simulation falsely "proves" the router wins. This directly contradicts the physical hardware evidence, which showed no routing advantage ($\bar{\Delta}_{B-C} = -0.37\%$).

### Failure Mode 3: Hardcoding Arbitrary Gate Durations
- *Approximation:* Hardcode $t_{\text{CZ}} = 300\,\text{ns}$ and $t_{\text{1Q}} = 50\,\text{ns}$.
- *Consequence:* Heron r2 physical CZ gates execute in 68 ns, and SX gates execute in 36 ns. Inflating gate durations by 4.4x artificially inflates thermal relaxation and dephasing, distorting the relative weighting of decoherence versus depolarizing gate errors.

---

## 7. Minimum Additional Data Required for a Defensible Model

To construct a physically grounded, defensible Qiskit Aer noise model for `ibm_marrakesh`, the following physical backend telemetry must be obtained from an official IBM calibration snapshot:

1. **Coupler CZ Error Rates:** `props.gate_error('cz', [u, v])` for all 16 directed pairs active in the frozen circuits:
   - Sector 1: `(5, 6)`, `(6, 5)`, `(6, 7)`, `(7, 6)`, `(7, 8)`, `(8, 7)`, `(7, 17)`, `(17, 7)`
   - Sector 2: `(3, 16)`, `(16, 3)`, `(16, 23)`, `(23, 16)`, `(22, 23)`, `(23, 22)`, `(23, 24)`, `(24, 23)`
2. **Native Gate Durations:**
   - `props.gate_length('cz', [u, v])` (typically 68 ns on Heron r2)
   - `props.gate_length('sx', [q])` (typically 36 ns on Heron r2)
   - `props.readout_length(q)` (typically ~2,684 ns on Heron r2)
3. **Native Single-Qubit SX Errors:** `props.gate_error('sx', [q])` for the 10 active physical qubits.
4. **Full Coupling Map:** Complete 352 directed edges of the 156-qubit heavy-hex lattice.
5. **Coupler Calibration Timestamp Match:** Verification that coupler calibrations correspond to the same calibration epoch as the execution job.
