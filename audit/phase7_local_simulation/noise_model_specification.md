# Phase 7: Qiskit Aer Noise Model Theoretical Specification

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.
## Architecture, Mathematical Formulation, and Parameter Provenance Protocol

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Document:** Deliverable — Noise Model Theoretical Specification  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Date:** October 12, 2026  
**Target Processor:** IBM `ibm_marrakesh` (156-qubit Heron r2 Physical Processor)  
**Status:** **SPECIFICATION FROZEN — PENDING PHYSICAL COUPLER DATA REMEDIATION**  

---

## 1. Architectural Scope & Purpose

This specification defines the exact mathematical structure, Kraus channel decompositions, and parameter bindings required to construct a physically grounded, defensible local Qiskit Aer noise model for IBM Heron r2 architectures (`ibm_marrakesh`).

### Scope of Simulated Circuits:
- 36 compiled circuits from Phase 6B across 12 matched units.
- Active physical qubits: 10 physical transmon qubits (`{3, 5, 6, 7, 8, 16, 17, 22, 23, 24}`).
- Native basis operations:
  - Virtual $Z$: `rz` (zero duration, zero physical error).
  - Single-qubit drive: `sx` ($\pi/2$ pulse, duration $t_{\text{SX}} = 36\,\text{ns}$).
  - Single-qubit $\pi$ pulse: `x` ($t_{\text{X}} = 36\,\text{ns}$, present only in Arm A).
  - Two-qubit entangling gate: `cz` (duration $t_{\text{CZ}} = 68\,\text{ns}$).
  - Transmon readout: `measure` (duration $t_{\text{meas}} \approx 2,684\,\text{ns}$).

---

## 2. Mathematical Noise Channel Decompositions

A physically defensible noise model on superconducting transmon architectures decomposes gate noise into two distinct, physically motivated processes: **thermal relaxation/dephasing during gate execution** and **residual coherent/depolarizing gate infidelity**.

### 2.1 Thermal Relaxation & Pure Dephasing Channel ($\mathcal{E}_{\text{relax}}$)
For any quantum gate executing over duration $t_{\text{gate}}$ on physical qubit $q$ characterized by relaxation time $T_1(q)$ and dephasing time $T_2(q)$ (where $T_2(q) \le 2 T_1(q)$):

The pure dephasing rate is:
$$\frac{1}{T_\phi(q)} = \frac{1}{T_2(q)} - \frac{1}{2 T_1(q)}$$

The single-qubit thermal relaxation channel is modeled using Kraus operators $M_0, M_1, M_2$:
$$M_0 = \begin{pmatrix} 1 & 0 \\ 0 & \sqrt{e^{-t_{\text{gate}}/T_1}} \end{pmatrix}$$
$$M_1 = \begin{pmatrix} 0 & \sqrt{1 - e^{-t_{\text{gate}}/T_1}} \\ 0 & 0 \end{pmatrix}$$
$$M_2 = \begin{pmatrix} 0 & 0 \\ 0 & \sqrt{e^{-t_{\text{gate}}/T_1} (1 - e^{-t_{\text{gate}}/T_\phi})} \end{pmatrix}$$

For two-qubit operations (`cz`), the relaxation channel is the tensor product of single-qubit relaxation channels:
$$\mathcal{E}_{\text{relax}}^{2Q}(u, v) = \mathcal{E}_{\text{relax}}(u) \otimes \mathcal{E}_{\text{relax}}(v)$$
evaluated over $t_{\text{gate}} = t_{\text{CZ}}(u, v)$.

### 2.2 Single-Qubit Depolarizing Channel ($\mathcal{E}_{\text{depol}}^{1Q}$)
For native single-qubit rotations (`sx`, `x`), residual infidelity beyond thermal relaxation is represented as a single-qubit depolarizing channel:
$$\mathcal{E}_{\text{depol}}^{1Q}(\rho) = (1 - p_{1Q}) \rho + \frac{p_{1Q}}{3} \left( X \rho X + Y \rho Y + Z \rho Z \right)$$
where $p_{1Q} \approx \frac{4}{3} (\epsilon_{\text{gate}} - \epsilon_{\text{relax}})$.

### 2.3 Two-Qubit Directed Depolarizing Channel ($\mathcal{E}_{\text{depol}}^{2Q}$)
For native `cz` gates executed on directed physical coupler $(u, v)$, two-qubit gate infidelity calibrated via randomized benchmarking ($\epsilon_{\text{CZ}}(u, v)$) is represented as a two-qubit depolarizing channel:
$$\mathcal{E}_{\text{depol}}^{2Q}(\rho) = (1 - p_{2Q}) \rho + \frac{p_{2Q}}{15} \sum_{i, j \in \{I, X, Y, Z\}, (i,j) \ne (I,I)} (P_i \otimes P_j) \rho (P_i \otimes P_j)$$
where $p_{2Q} \approx \frac{16}{15} (\epsilon_{\text{CZ}}(u, v) - \epsilon_{\text{relax}}^{2Q})$.

### 2.4 Readout Assignment Error POVM ($\mathcal{E}_{\text{RO}}$)
Readout errors are modeled via a classical stochastic transition matrix on physical qubit $q$:
$$\Pi_q = \begin{pmatrix} P(0|0) & P(0|1) \\ P(1|0) & P(1|1) \end{pmatrix}$$
where $P(1|0)$ is the excitation error and $P(0|1)$ is the relaxation error during readout.

---

## 3. Parameter Binding and Physical Coupler Mapping

To instantiate this model for the 36 Phase 6B circuits, the following physical parameters must be bound to the 10 active qubits and 8 active couplers:

### 3.1 Qubit Physical Telemetry (10 Qubits):
- Sector 1: Physical Qubits `[5, 6, 7, 8, 17]`
- Sector 2: Physical Qubits `[3, 16, 22, 23, 24]`
- Required parameters per qubit:
  - $T_1(q)$ (relaxation time, seconds)
  - $T_2(q)$ (dephasing time, seconds)
  - $\epsilon_{\text{SX}}(q)$ (SX gate error rate)
  - $t_{\text{SX}}(q)$ (SX gate duration, 36 ns)
  - Readout transition matrix $\Pi_q$

### 3.2 Directed Coupler Telemetry (16 Directed Edges):
- Sector 1 Edges:
  - `(5, 6)` and `(6, 5)`
  - `(6, 7)` and `(7, 6)`
  - `(7, 8)` and `(8, 7)`
  - `(7, 17)` and `(17, 7)`
- Sector 2 Edges:
  - `(3, 16)` and `(16, 3)`
  - `(16, 23)` and `(23, 16)`
  - `(22, 23)` and `(23, 22)`
  - `(23, 24)` and `(24, 23)`
- Required parameters per directed edge $(u, v)$:
  - $\epsilon_{\text{CZ}}(u, v)$ (randomized benchmarking error rate for native CZ)
  - $t_{\text{CZ}}(u, v)$ (CZ gate duration, 68 ns)

---

## 4. Provenance Protocol: Separation of Data Flows

To maintain scientific integrity and prevent circularity, simulation parameters must adhere to the three-way data separation protocol:

| Data Role | Source | Variables | Restrictions |
| :--- | :--- | :--- | :--- |
| **Routing Input** | Historical compile snapshot (`backend_and_calibration_snapshot.json`) | $T_1, T_2$, heuristic node scores | Read-only input to router; frozen. |
| **Simulator Parameters** | Physical IBM calibration snapshot matching execution epoch | Directed $\epsilon_{\text{CZ}}(u, v)$, $\epsilon_{\text{SX}}(q)$, $T_1, T_2$, gate lengths | Must come from physical RB calibration, **never** from the router's heuristic formula. |
| **Validation Benchmark** | Real physical hardware counts (`raw_hardware_counts_controlled.json`) | Physical bitstrings from Job `db6hceqmb58s738br310` | Completely isolated from noise model design. Model must not be tuned or fit to these outcomes. |

---

## 5. Feasibility Status & Remediation Roadblock

### Why the Specification Cannot Currently Be Instantiated:
1. `quantum_research_dataset.csv` contains **zero directed coupler error rates** ($\epsilon_{\text{CZ}}$) and **zero gate durations**.
2. Saved repository snapshots contain only 10 sample edges, missing 15 out of the 16 directed couplers used in the circuits.
3. The project's strict rules forbid:
   - Inventing missing values.
   - Querying IBM Quantum live to fetch the missing properties.
   - Using synthetic heuristics.

### Conclusion:
This specification stands as the verified, complete reference architecture. In accordance with the Phase 1 audit mandate, simulation execution remains suspended until complete physical coupler calibration data is supplied.
