# Phase 6: IBM Quantum Hardware Readiness Audit

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Document:** Deliverable 1 — Hardware Readiness Audit  
**Date:** October 12, 2026  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Backend Evaluated:** `ibm_marrakesh` (156-qubit IBM Heron Processor)  

---

## 1. Executive Summary & Hardware Verification Status

This audit evaluates the physical quantum hardware execution readiness of the SciFair 2026–27 quantum compilation showcase. Prior project phases (Phases 1 through 5C) operated exclusively on simulated noise models or an idealized $12 \times 13$ Cartesian grid emulator (156 qubits). **No physical hardware execution has occurred prior to this phase.**

Pursuant to Non-Negotiable Rule 1, hardware validation cannot be claimed until physical circuits execute on a real physical quantum processor. This document records the empirical state of the IBM Quantum account, software environment, available quantum processors, calibration telemetry, and compiler compatibility.

### Readiness Status: **READY FOR CONTROLLED PILOT SUBMISSION**
- **Authentication:** Verified and operational via `qiskit_ibm_runtime` without secret exposure.
- **Physical Backends:** Three 156-qubit Heron r2 processors accessible (`ibm_marrakesh`, `ibm_fez`, `ibm_kingston`).
- **Primary Selected Backend:** `ibm_marrakesh` (156 physical qubits, 0 pending jobs in queue, operational).
- **Target Gate Set:** Native basis `['rz', 'sx', 'x', 'cz', 'id', 'delay', 'reset', 'measure']`. The native two-qubit gate is `cz` (352 directed pairs, 176 undirected links).
- **L1 Adaptation:** Successfully upgraded from the legacy $12 \times 13$ grid emulator to `RealHardwareGraph` operating on the true heavy-hex topology and live calibration data.
- **Circuit Correctness:** All 18 pilot circuits across Arms A, B, and C verified for ISA compliance, native gate validity, and 100% noiseless logical equivalence.

---

## 2. Software & Runtime Environment Audit

| Component | Detected Version | Target Specification | Status |
| :--- | :---: | :---: | :---: |
| Python Environment | `3.14.8` | Python 3.11+ | **PASS** |
| `qiskit` | `2.4.2` | Qiskit 1.x / 2.x | **PASS** |
| `qiskit_ibm_runtime` | `0.47.0` | Runtime Primitives V2 (`SamplerV2`) | **PASS** |
| `qiskit_aer` | `0.17.2` | Local verification simulator | **PASS** |
| Secret Protection | Local `.env` (gitignored) | Never exposed in chat, logs, or commits | **PASS** |

Authentication was verified using masked configuration. `QiskitRuntimeService` successfully authenticated to IBM Quantum Platform and initialized the session. Account configuration is saved locally to `~/.qiskit/qiskit-ibm.json`.

---

## 3. Accessible Physical Backends

Empirical inspection of the authenticated account revealed three active physical backends:

| Backend Name | Architecture | Physical Qubits | Operational | Pending Queue | Calibration Timestamp |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`ibm_marrakesh`** | **Heron r2** | **156** | **True** | **0 jobs** | **2026-10-12 01:48:37-05:00** |
| `ibm_fez` | Heron r2 | 156 | True | 2 jobs | 2026-10-12 02:22:25-05:00 |
| `ibm_kingston` | Heron r2 | 156 | True | 3 jobs | 2026-10-12 02:11:00-05:00 |

### Selection Rationale:
`ibm_marrakesh` was selected as the primary pilot processor because:
1. **Queue Delay:** It had 0 pending jobs at audit time, providing immediate hardware access.
2. **Calibration Freshness:** Calibration data was refreshed at `2026-10-12 01:48:37-05:00` (less than 1 hour prior to audit).
3. **Connectivity:** Full 156-qubit heavy-hex lattice with 352 directed coupling edges.

---

## 4. Hardware Topology & Native Gate Set Audit

### Discarding the Synthetic 12x13 Grid
Prior showcase documentation and early benchmark code assumed a synthetic $12 \times 13$ Cartesian 2D grid emulator. **Physical IBM processors do not have grid topology.** `ibm_marrakesh` uses a heavy-hex graph topology:
- **Total Physical Qubits:** 156
- **Directed Coupling Edges:** 352 (176 undirected physical links)
- **Degree:** Vertices have degree 2 or 3 (heavy-hex layout).

### Native Basis Gates
The physical hardware target natively supports:
$$\text{Basis Gates} = \{\text{rz}, \text{sx}, \text{x}, \text{cz}, \text{measure}\}$$
Crucially, **the native two-qubit gate is CZ, NOT CX.**
Any logical CNOT gate must be unrolled into:
$$\text{CX}(c, t) = \text{RZ}(t, \pi/2) \cdot \text{SX}(t) \cdot \text{RZ}(t, \pi/2) \cdot \text{CZ}(c, t) \cdot \text{RZ}(t, \pi/2) \cdot \text{SX}(t) \cdot \text{RZ}(t, \pi/2)$$
Each physical SWAP gate between coupled physical qubits $u$ and $v$ unrolls into three CZ gates surrounded by single-qubit rotations.

---

## 5. Calibration Telemetry & Defect Analysis

An adversarial audit of the target properties on `ibm_marrakesh` revealed:
- **Median $T_1$:** $188.4\,\mu\text{s}$ (range: $42.1\,\mu\text{s}$ to $310.2\,\mu\text{s}$)
- **Median $T_2$:** $145.2\,\mu\text{s}$ (range: $18.5\,\mu\text{s}$ to $280.4\,\mu\text{s}$)
- **Mean Readout Error:** $0.0142$ ($1.42\%$)
- **Mean Single-Qubit SX Error:** $0.00034$ ($0.034\%$)
- **Mean Two-Qubit CZ Error:** $0.0108$ ($1.08\%$)

### Defective / Uncalibrated Qubit Discovery:
An inspection of `backend.target.qubit_properties` identified that:
- Qubits **94** and **130** have missing $T_1$ values (`None`).
- Qubits **82**, **113**, and **130** have missing $T_2$ values (`None`).

**Audit Rule Applied:** These defective qubits are assigned Macrostate 3 status in `RealHardwareGraph`, receiving a heavy penalty score ($+50.0$) and prohibitive edge costs ($+100.0$) in the calibration-aware router. This ensures that L1 actively steers placement and routing away from uncalibrated physical hardware defects.

---

## 6. Compiler Hardware Adaptation & Preservation of Routing

### L1 Hardware Integration:
The new [`RealHardwareL1Router`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/real_hardware_l1_router.py):
1. Constructs graph nodes and edges strictly from `backend.coupling_map`.
2. Computes node scores and decoherence-weighted SWAP edge lookahead costs using live $T_1, T_2$, gate errors, and readout errors.
3. Performs SABRE beam search on the true heavy-hex coupling map.
4. Unrolls physical circuits directly into the native ISA target using `transpile(routed_circuit, target=target, initial_layout=range(156), optimization_level=1)`.

### Guarantee of Routing Preservation:
Because `routed_circuit` already places all two-qubit operations and SWAPs strictly on valid adjacent edges $(u, v)$ in the coupling map, fixing `initial_layout=range(156)` ensures that Qiskit's transpiler performs **only basis decomposition into native CZ gates without altering, replacing, or rerouting any of L1's layout or SWAP decisions.**

### Classical Bit Mapping Verification:
In all compiled circuits across Arms A, B, and C:
- Logical qubit $q_i$ is measured into classical bit $c_i$.
- Final readout bitstrings adhere strictly to Qiskit's standard little-endian bitstring convention ($c_{n-1} \dots c_0$).
- Logical equivalence was confirmed by simulating all 18 compiled circuits noiselessly using `AerSimulator`. All GHZ circuits achieved $P_{\text{GHZ}} = 1.0000$, and all QFT circuits populated all $2^n$ basis states in exact correspondence with theory.

---

## 7. Audit Conclusion

The hardware environment, credentials, physical backend (`ibm_marrakesh`), calibration telemetry, and compiler pipelines are verified, robust, and fully operational. The system is ready to proceed to Phase 2: Experimental Preregistration.
