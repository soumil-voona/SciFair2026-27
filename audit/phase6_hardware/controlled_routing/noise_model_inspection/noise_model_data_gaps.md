# Phase 6B: Noise Model Data Gaps & Feasibility Audit

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.
## Assessment of `quantum_research_dataset.csv` for Qiskit Aer Noise Modeling

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Document:** Deliverable — Noise Model Data Gaps & Feasibility Audit  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Audit Date:** October 12, 2026  
**Calibration Dataset:** `data/quantum_research_dataset.csv` (185,227 rows)  
**Target Hardware:** IBM `ibm_marrakesh` (156-qubit Heron r2 Architecture)  
**Status:** **FEASIBILITY AUDIT COMPLETE — CRITICAL DATA GAPS IDENTIFIED**  

---

## 1. Executive Summary: Can the Dataset Build a Defensible Noise Model?

### Auditor Determination: **NO — NOT IN ITS CURRENT FORM**
The approximately 185,000-row calibration dataset [`data/quantum_research_dataset.csv`](file:///Users/soumil/Desktop/SciFair2026-27/data/quantum_research_dataset.csv) **cannot support a physically defensible, unbiased Qiskit Aer noise model** for simulating the three compiler arms (A, B, C) on `ibm_marrakesh`.

### Key Reasons:
1. **Zero Two-Qubit / Coupling Edge Calibration Data:** The dataset contains **zero coupling-edge error rates** ($\epsilon_{\text{CZ}}$) and zero directed edge metrics for any physical pair $(u, v)$. In Phase 6B, the **entire causal intervention** between Arm B and Arm C is the choice of which physical couplers to traverse with native `cz` gates. Without coupler-specific error rates, a noise model cannot evaluate the routing treatment.
2. **`bell_fidelity` Cannot Inform Two-Qubit Gate Noise:** Source code inspection of collection script [`data/calibData.py`](file:///Users/soumil/Desktop/SciFair2026-27/data/calibData.py) reveals that `bell_fidelity` is a single scalar execution of a 2-qubit Bell circuit on an unconstrained, default layout that was **broadcast identically across all 156 qubits**. It contains zero coupler-specific information, conflates SPAM and single-qubit errors, and cannot be converted into native `cz` gate errors.
3. **Zero Gate Durations:** Physical thermal relaxation channels require gate execution times ($t_{\text{gate}}$). The dataset contains zero gate length fields.
4. **Missing Native `sx` Gate Errors:** Circuits use `sx`, `rz`, `x`, `cz`, but the dataset only records `x_gate_error`.

---

## 2. Granular Data Gap Matrix

| Required Physical Calibration Parameter | Present in `quantum_research_dataset.csv`? | Actual Dataset Representation | Impact on Qiskit Aer Simulation | Required Remediation / Minimum Data |
| :--- | :---: | :--- | :--- | :--- |
| **Qubit Relaxation Time ($T_1$)** | **YES** | `T1` column, stored in **seconds** (mean $171\,\mu\text{s}$, range $3.8$ to $498.8\,\mu\text{s}$). | Supported for 1Q/2Q thermal relaxation Kraus operators. | None. Verified in seconds. |
| **Qubit Dephasing Time ($T_2$)** | **YES** | `T2` column, stored in **seconds** (mean $97.7\,\mu\text{s}$, range $1.1$ to $699.5\,\mu\text{s}$). | Supported for pure dephasing Kraus operators. | None. Verified in seconds. |
| **Single-Qubit X Gate Error** | **YES** | `x_gate_error` column (mean $1.45\%$, median $0.038\%$). | Can inform 1Q depolarizing channel on `x` gates. | None for X gate. |
| **Single-Qubit SX Gate Error** | **NO** | **MISSING.** Only `x_gate_error` is tracked. | Phase 6B circuits heavily utilize `sx` gates. Simulating `sx` requires assuming an unverified scaling (e.g. $0.5 \times \epsilon_x$). | Must query `props.gate_error('sx', [q])` from IBM backend target. |
| **Two-Qubit Native CZ Gate Error** | **NO** | **COMPLETELY MISSING.** No edge error columns exist. | **CRITICAL FAILURE.** The compiler arms differ by routing through edge $(16, 23)$ vs $(22, 23)$, or $(7, 8)$ vs $(7, 17)$. A model without coupler errors cannot differentiate the arms. | Must query `props.gate_error('cz', [u, v])` across all 352 directed edges from IBM target. |
| **Two-Qubit Gate Duration** | **NO** | **COMPLETELY MISSING.** | Cannot compute two-qubit thermal relaxation without hardcoding arbitrary gate lengths (e.g. assuming 300 ns when Heron CZ is actually 68 ns). | Must query `props.gate_length('cz', [u, v])` from IBM target. |
| **Single-Qubit Gate Duration** | **NO** | **COMPLETELY MISSING.** | Cannot compute single-qubit thermal relaxation without hardcoded arbitrary durations. | Must query `props.gate_length('sx', [q])` (36 ns on Heron). |
| **Readout Error Matrix** | **PARTIAL** | Only scalar `readout_error` (average assignment error). | Only supports symmetric bit-flip noise ($P(0\|1) = P(1\|0)$). Cannot model asymmetric thermal relaxation during readout. | Query `props.readout_error` and state transition probabilities from backend. |
| **Coupling Graph Topology** | **NO** | **MISSING.** Only single qubit indices ($0 \dots 155$) tracked. | NoiseModel cannot associate 2Q Kraus channels with coupling map. | Must bind backend `coupling_map`. |

---

## 3. Dissecting `bell_fidelity`

### 3.1 Provenance & Collection Code Inspection:
The origin of `bell_fidelity` was audited in [`data/calibData.py`](file:///Users/soumil/Desktop/SciFair2026-27/data/calibData.py):
```python
# Lines 19-23: Build Bell circuit
qc = QuantumCircuit(2)
qc.h(0)
qc.cx(0, 1)
qc.measure_all()

# Line 32: Transpile per backend without initial layout constraints
qc_t = transpile(qc, backend=backend, optimization_level=1)

# Lines 34-45: Execute on hardware and compute parity
sampler = Sampler(mode=backend)
job = sampler.run([qc_t], shots=4000)
result = job.result()
counts = result[0].data.meas.get_counts()
fidelity = (counts.get("00", 0) + counts.get("11", 0)) / sum(counts.values())

# Lines 54-66: Broadcast identical scalar across all 156 qubits
for qubit in range(num_qubits):
    rows = {
        "backend": backend.name,
        "timestamp": props.last_update_date.isoformat(),
        "qubit": qubit,
        ...
        "bell_fidelity": fidelity  # <--- EXACT SAME SCALAR BROADCAST TO ALL QUBITS
    }
```

### 3.2 Why `bell_fidelity` Cannot Inform Two-Qubit Noise:
1. **Total Spatial Non-Locality:** `bell_fidelity` reflects an execution on whatever arbitrary 2-qubit pair Qiskit chose during transpilation. Qubit 0, Qubit 70, and Qubit 155 all have the exact same `bell_fidelity` in every row of that snapshot. It contains **zero information** about whether coupler $(16, 23)$ is superior to coupler $(22, 23)$.
2. **Conflated Noise Mechanisms:** Bell-state parity is a composite observation:
   $$F_{\text{Bell}} \approx (1 - \epsilon_{\text{SPAM}, 0}) (1 - \epsilon_{\text{SPAM}, 1}) (1 - \epsilon_{H}) (1 - \epsilon_{CX}) (1 - \epsilon_{\text{Decoherence}})$$
   Inverting $F_{\text{Bell}}$ to extract a CZ gate error requires untangling single-qubit errors, readout assignment errors, and decoherence.
3. **Architecture Mismatch:** On IBM Heron (`ibm_marrakesh`), CNOT is not a native gate; it is decomposed into `cz` and single-qubit rotations. `bell_fidelity` reflects this multi-gate decomposition on an unknown coupler.
4. **Auditor Mandate:** Treating $1 - \text{bell\_fidelity}$ as a CZ error rate across arbitrary couplers would be **scientifically invalid and technically fraudulent**.

---

## 4. Key Duplication & Timestamp Structure

- Total rows for `ibm_marrakesh`: 63,812 rows.
- Unique timestamps (`props.last_update_date`): 329 snapshots.
- **Duplicate Rows:** Exactly 13,060 duplicate `(timestamp, qubit)` entries exist.
- **Root Cause:** IBM recalibrates physical QPUs approximately once every 12 to 24 hours. The automated collection script executed on an hourly cron job. When the cron ran between official IBM recalibrations, `props.last_update_date` had not changed, but a new Bell test was executed and all 156 qubits were appended again.
- **Implication:** The dataset does not represent 63,812 independent hardware states, but 329 unique daily calibration states sampled repeatedly with varying Bell test results.

---

## 5. What Approximations Would Be Required If Forced to Simulate?

If one were forced to build an Aer noise model using *strictly* the columns of `quantum_research_dataset.csv`, the following ungrounded approximations would be required:

1. **Synthetic CZ Errors:** Invent a uniform CZ error across all 352 edges (e.g. setting $\epsilon_{\text{CZ}} = 0.01$ or deriving it from single-qubit errors via a heuristic like $10 \times \epsilon_x$).
   - *Consequence:* Completely eliminates coupler-specific calibration differences, rendering the simulation unable to distinguish Arm B from Arm C.
2. **Hardcoded Gate Durations:** Hardcode $t_{\text{1Q}} = 35\,\text{ns}$ and $t_{\text{2Q}} = 300\,\text{ns}$.
   - *Consequence:* Distorts true Heron r2 physical dynamics, where CZ gate length is 68 ns and single-qubit length is 36 ns.
3. **Symmetric Readout POVM:** Model readout assignment errors as symmetric bit flips $P(0|1) = P(1|0) = \text{readout\_error}$.
   - *Consequence:* Ignores known asymmetric relaxation $|1\rangle \to |0\rangle$ during transmon measurement.

**Auditor Warning:** A simulation constructed with these approximations would not measure physical compiler reality. It would merely evaluate how circuits perform against hardcoded synthetic assumptions.

---

## 6. Minimum Additional Backend Data Required

To construct a scientifically defensible, physically grounded Aer noise model for `ibm_marrakesh`, the following live backend target fields must be queried:

1. **Coupling Map:** Directed edge list `backend.coupling_map.get_edges()` (352 directed edges).
2. **Coupler CZ Error Rates:** `props.gate_error('cz', [u, v])` for all active couplers.
3. **Native Gate Durations:**
   - `props.gate_length('cz', [u, v])` (68 ns)
   - `props.gate_length('sx', [q])` (36 ns)
   - `props.readout_length(q)` (~2,684 ns)
4. **Single-Qubit SX Errors:** `props.gate_error('sx', [q])` for all active qubits.
5. **Coupler Calibration Timestamps:** Verification that coupler errors match the snapshot date.
