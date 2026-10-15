# Phase 6: Limitations, Architectural Deviations, and Execution Controls

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation Showcase  
**Document:** Deliverable 9 — Limitations and Deviations  
**Date:** October 12, 2026  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  

---

## 1. Key Architectural Deviations from Prior Phases

### Deviation 1: Replacement of 12x13 Cartesian Grid with Heavy-Hex Topology
- **Prior Phases (Phases 1–5C):** The project historically relied on a synthetic $12 \times 13$ 2D Cartesian grid emulator (156 qubits) where each interior node had 4 orthogonal neighbors.
- **Phase 6 Reality:** Real IBM Quantum processors (specifically the 156-qubit Heron architecture used in `ibm_marrakesh`, `ibm_fez`, and `ibm_kingston`) have a **heavy-hexagonal coupling map** with 352 directed edges (176 undirected links). Vertices have degree 2 or 3, drastically restricting routing paths compared to a 4-degree grid.
- **Resolution:** `RealHardwareGraph` was constructed directly from `backend.coupling_map`, ensuring that all routing passes operated exclusively on real physical couplings.

### Deviation 2: Native Basis Transition from CX to CZ
- **Prior Phases:** Assumed native basis `['rz', 'sx', 'x', 'cx']`.
- **Phase 6 Reality:** IBM Heron processors feature native `cz` gates instead of `cx` gates.
- **Resolution:** The hardware compiler decomposes all two-qubit operations and SWAPs into native `cz` gates and single-qubit rotations. Each physical SWAP between coupled qubits requires exactly 3 native CZ gates.

### Deviation 3: Defective and Uncalibrated Qubits
- **Prior Telemetry Datasets:** Telemetry CSVs contained synthetic or smoothed values across all 156 qubits.
- **Phase 6 Reality:** On live `ibm_marrakesh`, qubits 94 and 130 lacked $T_1$ values, and qubits 82, 113, and 130 lacked $T_2$ values.
- **Resolution:** Defective qubits were identified during the pre-run audit and assigned Macrostate 3 status with penalty $+50.0$ and edge penalty $+100.0$, ensuring that calibration-aware routing steers around uncalibrated components.

---

## 2. Experimental Execution Controls

### Interleaving Schedule:
Circuits are submitted in a single batched array with interleaved arms:
$$\{W_1^A, W_1^B, W_1^C, W_2^A, W_2^B, W_2^C, \dots, W_6^A, W_6^B, W_6^C\}$$
This ensures that any temporal drift or dynamic fluctuations during execution affect all three arms symmetrically within the single hardware job session.

### Classical Bit Ordering Verification:
All circuits map logical qubit $q_i$ to classical bit $c_i$. Bitstring extraction strictly respects Qiskit's standard little-endian order ($c_{n-1} \dots c_0$). Logical correctness was verified prior to submission using noiseless statevector simulation ($100\%$ ideal parity on GHZ and exact uniform state population on QFT).

---

## 3. Methodological Limitations

1. **Pilot Sample Size ($N = 6$):** The pilot examines 6 workloads (3 GHZ and 3 QFT). While adequate for detecting large effects and verifying hardware feasibility, statistical tests have limited power for small effect sizes.
2. **Shot Noise:** At 1,024 shots per circuit, the binomial standard error on a measurement near $P = 0.5$ is $\approx 1.56\%$.
3. **No Unwarranted State Fidelity Claims:** Measured population parity ($P_{\text{GHZ}}$) and classical output fidelity ($F_{\text{QFT}}$) reflect computational basis output distributions and do not claim full quantum state tomography or arbitrary state fidelity.
