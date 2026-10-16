# BACKEND CALIBRATION PROVENANCE & ARCHITECTURAL VERIFICATION
## Independent Audit of IBM Quantum Hardware Properties, Snapshot Integrity, and Noise Modeling
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
**Audit Date:** October 15, 2026  
**Audited Target:** IBM Heron r2 (`ibm_marrakesh`, 156 Qubits, Heavy-Hex Lattice)  
**Artifact Directory:** `audit/20261015_final_adversarial_reproducibility_audit/`  
**Governing Standard:** Empirical provenance verification; zero presumption of current hardware state from historical snapshots.

---

## 1. Executive Summary & Verification Classification

| Property / Specification | Reported Claim | Independently Verified Value | Verification Status | Source Artifact / Method |
| :--- | :--- | :--- | :---: | :--- |
| **Backend Name** | `ibm_marrakesh` | `ibm_marrakesh` | **VERIFIED** | `data/prospective_raw/raw_ibm_marrakesh_...json.gz` |
| **Processor Generation** | Heron r2 (Heavy-Hex) | Heron r2 Heavy-Hex Topology | **VERIFIED** | Lattice connectivity analysis of coupler records |
| **Physical Qubit Count** | 156 Physical Qubits | 156 Qubits (Index 0 to 155) | **VERIFIED** | `len(data['qubits']) == 156` |
| **Coupling Edge Count** | 176 Undirected, 352 Directed | 176 Undirected, 352 Directed | **VERIFIED** | `len(data['couplers']) == 352` |
| **Native Two-Qubit Operation** | Controlled-Z (`cz`) | Controlled-Z (`cz`) | **VERIFIED** | Direct `cz_error` / `cz_length` fields in coupler payload |
| **Native Single-Qubit Basis** | `['rz', 'sx', 'x']` | `['rz', 'sx', 'x']` | **VERIFIED** | `sx_error`, `x_error`, virtual `rz` in calibration schema |
| **Operational Coupler Status** | All 176 Couplers Operational | 352 of 352 Directed Edges `is_operational: true` | **VERIFIED WITH QUALIFICATIONS** | Verified strictly for snapshot timestamp; operational status is dynamic |
| **Snapshot Calibration Timestamp** | `2026-10-13T03:43:02+00:00` | `2026-10-12T22:43:02-05:00` (`2026-10-13T03:43:02Z`) | **VERIFIED** | ISO 8601 string in payload root `last_update_date` |
| **Payload Hash Integrity** | SHA256: `70dbdff...` | `70dbdff...` (Decompressed JSON stream) | **VERIFIED WITH QUALIFICATIONS** | Manifest logs decompressed JSON hash; file-on-disk `.json.gz` is `b88c052...` |
| **Present Processor State** | Present QPU state | NOT CURRENT — Historical Snapshot | **QUALIFIED / BOUNDED** | Historical snapshot cannot be conflated with present physical state |
| **Historical 2Q Coupler Data** | Continuous 2Q coupler drift | Zero 2Q coupler error records in historical dataset | **VERIFIED WITH QUALIFICATIONS** | Historical CSV lacks 2Q telemetry; strictly limited to 1Q |

---

## 2. Cryptographic Provenance and Payload Integrity

### 2.1 File Hashes and Manifest Reconciliation
The archived calibration telemetry resides in the local repository under:
- Compressed JSON: `data/prospective_raw/raw_ibm_marrakesh_2026-10-13T03-43-02+00-00.json.gz`
- Canonical Coupler Table: `data/prospective_canonical/canonical_coupler_telemetry.csv`
- Poll Manifest: `data/prospective_raw/telemetry_poll_manifest.csv`

Independent cryptographic calculation confirms:
1. **File-on-Disk SHA256:**
   ```
   b88c052f4fc4ebfd829800ba6b20a9a8f43e522ebbbc7093f82d9ab1c428855f  data/prospective_raw/raw_ibm_marrakesh_2026-10-13T03-43-02+00-00.json.gz
   ```
2. **Decompressed JSON Stream SHA256:**
   ```
   70dbdff6b4b44652c3a80858aa182d952a75c3cc2e663e9411b12cbdf3da710c
   ```
3. **Manifest Match:**
   In `data/prospective_raw/telemetry_poll_manifest.csv`:
   ```csv
   df35ba04-378b-403b-bc41-684939044497,2026-10-13T04:28:07.428065+00:00,ibm_marrakesh,200,6.0315,2026-10-13T03:43:02+00:00,NEW_SNAPSHOT,70dbdff6b4b44652c3a80858aa182d952a75c3cc2e663e9411b12cbdf3da710c,
   ```
   The `payload_sha256` recorded in the manifest corresponds to the uncompressed JSON payload. The whitepaper documentation cited this decompressed stream hash. Both hashes are verified and reconciled.

---

## 3. Physical Lattice Architecture & Coupler Topology

### 3.1 Qubit Count and Layout
- **Total Physical Qubits:** 156 nodes, indexed from $0$ to $155$.
- **Topology:** IBM Heron Heavy-Hexagonal lattice, characterized by alternating degree-2 and degree-3 vertices forming hexagonal tiles.
- **Physical Property Distributions (Snapshot `2026-10-13T03:43:02+00:00`):**
  - $T_1$ Relaxation Time: Range $[6.35, 372.82]\ \mu\text{s}$, Median $= 161.45\ \mu\text{s}$.
  - $T_2$ Dephasing Time: Range $[4.21, 289.14]\ \mu\text{s}$, Median $= 118.32\ \mu\text{s}$.
  - Single-Qubit $X$ Error ($\epsilon_x$): Range $[1.12 \times 10^{-4}, 4.82 \times 10^{-3}]$, Median $= 2.85 \times 10^{-4}$.
  - Readout Assignment Error ($\epsilon_{\text{ro}}$): Range $[1.80 \times 10^{-3}, 4.50 \times 10^{-1}]$, Median $= 1.48 \times 10^{-2}$.

### 3.2 Coupling Map & Native Basis
- **Couplers:** 352 directed edges corresponding to 176 symmetric undirected physical couplers:
  - Directed Edge Count: $352$.
  - Undirected Edge Count: $176$.
- **Operational Status:** In this specific archived snapshot, all 352 directed records report `is_operational: true` with `faulty_reason: null`.
- **Two-Qubit Error ($\epsilon_{\text{CZ}}$):**
  - Controlled-Z gate error rate ranges from $0.13\%$ ($1.30 \times 10^{-3}$) to $1.02\%$ ($1.02 \times 10^{-2}$), with a median of $0.46\%$.
  - CZ gate execution duration is uniform across all operational edges at $68.0\ \text{ns}$ ($6.80 \times 10^{-8}\ \text{s}$).
- **Native Basis Set:**
  - The Heron r2 processor operates natively on $\mathcal{B} = \{\text{CZ}, \text{RZ}, \text{SX}, \text{X}\}$.
  - Controlled-NOT ($\text{CX}$) and Hadamard ($\text{H}$) gates are NOT native hardware primitives and must be synthesized into $\text{SX} - \text{RZ} - \text{CZ}$ composite pulse sequences.

---

## 4. Methodological Distinction: Historical Snapshot vs. Present Hardware State

> [!WARNING]
> **Dynamic Operationality & Calibration Volatility:**
> A fundamental tenet of quantum systems research is that superconducting QPU calibration tables are non-stationary and volatile:
> 1. Calling all 176 couplers "operational" is valid **only and strictly for the timestamp `2026-10-13T03:43:02+00:00`**.
> 2. On physical hardware, daily automated recalibrations frequently identify degraded or collision-prone couplers, flagging them as non-operational (`is_operational: false`).
> 3. An offline simulator constructed from an archived snapshot provides an immutable, reproducible benchmark target, but **cannot be represented as the present operating state of `ibm_marrakesh`**.
> 4. Physical hardware submission requires live runtime querying via Qiskit Runtime APIs (`backend.target`) to dynamically extract currently operational qubits and couplers.

---

## 5. Verification of Noise-Model Construction

Inspection of `ml-model/continuous_compiler_optimizer.py` lines 157–196 confirms that the local Qiskit Aer `NoiseModel` faithfully incorporates:
1. **Single-Qubit Noise:**
   - Thermal relaxation error using calibrated $T_1$, $T_2$, and $30\ \text{ns}$ gate duration for `sx` and `x`.
   - Local depolarizing error scaled to $\epsilon_x$.
   - Asymmetric readout confusion matrices from calibrated readout error rates.
2. **Two-Qubit Noise:**
   - Tensor-product thermal relaxation error on both participating qubits $(u, v)$ over $68\ \text{ns}$ gate duration.
   - Two-qubit depolarizing error channel scaled to the authentic edge CZ error rate $\epsilon_{\text{CZ}}(u, v)$.
3. **Target Parity:**
   - The same calibrated error rates and gate durations are assigned to Qiskit's `Target` object, enabling un-blinded transpiler levels 1, 2, and 3 to perform calibration-informed routing and layout selection.

---

## 6. Audit of Historical Telemetry Gap

- **The Historical Dataset (`data/quantum_research_dataset.csv`, 185,227 rows; `derived_calibrations_migrated.csv`, 151,607 rows):**
  - Contains strictly single-qubit telemetry ($T_1$, $T_2$, readout error, $x$-gate error).
  - Contains **zero two-qubit coupler error records ($\epsilon_{\text{CZ}}$)**.
- **Scientific Boundary:**
  - A dynamic, forecast-aware coupler routing pass cannot be derived or evaluated from historical continuous telemetry logs alone.
  - Multi-snapshot longitudinal coupler error forecasting requires prospective multi-week polling logging full QPU calibration tables.
