# Phase 4A: Quantum Noise Model Specification

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Status:** Validated  
**Module:** [`audit/phase4/repaired_simulator.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase4/repaired_simulator.py), [`audit/phase4/repaired_scenario.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase4/repaired_scenario.py)  
**Date:** October 10, 2026  
**Auditor / Engineer:** Independent Verification & Repair Gatekeeper  

---

## 1. Overview & Architecture

To resolve the noise omission and invariance defects identified in the Phase 3 and Phase 3B audits, the Phase 4 simulation pipeline implements a physically grounded, composite noise model for transmon quantum processors.

### 1.1 Native Basis Operations
The physical hardware target basis is strictly restricted to:
$$\mathcal{B}_{\text{native}} = \{\text{cx}, \text{rz}, \text{sx}, \text{x}, \text{measure}, \text{barrier}\}$$
Any circuit containing non-native gates (such as un-decomposed Hadamard, SWAP, or Controlled-Phase gates) raises an immediate `ValueError` via `validate_circuit_native_basis()`.

### 1.2 Gate Timing Conventions
Gate durations reflect standard fixed-frequency superconducting transmon benchmarks:
- **Single-Qubit Physical Gates ($\text{sx}, \text{x}$):** $\tau_{1Q} = 35\text{ ns}$ ($35 \times 10^{-9}\text{ s}$).
- **Single-Qubit Virtual Gates ($\text{rz}$):** $\tau_{RZ} = 0\text{ ns}$ (implemented via frame changes; duration 0, error 0).
- **Two-Qubit Entangling Gates ($\text{cx}$):** $\tau_{2Q} = 300\text{ ns}$ ($300 \times 10^{-9}\text{ s}$).
- **Measurement Operations ($\text{measure}$):** Readout integration time modeled through assignment error probabilities.

---

## 2. Channel Formulations

To prevent the accidental omission of coupler and single-qubit errors that compromised previous benchmark versions, the repaired simulator composes **incoherent thermal relaxation** with **residual depolarizing error** for every native instruction.

### 2.1 Single-Qubit Operations ($\text{sx}, \text{x}$)
For a physical qubit $p$ with longitudinal relaxation time $T_1$, transverse dephasing time $T_2$, and single-qubit gate error $p_{1Q} = \text{x\_gate\_error}$:

1. **Thermal Relaxation Channel ($\mathcal{E}_{\text{thermal,1Q}}$):**
   Evaluated over $\tau_{1Q} = 35\text{ ns}$ with the physical constraint $T_2 \le 2 T_1$:
   $$\mathcal{E}_{\text{thermal,1Q}}(\rho) = \sum_{k} E_k \rho E_k^\dagger$$
   representing amplitude damping with probability $p_{\text{reset}} = 1 - e^{-\tau_{1Q}/T_1}$ and pure dephasing with rate determined by $T_\phi^{-1} = T_2^{-1} - (2T_1)^{-1}$.
2. **Depolarizing Control Noise ($\mathcal{E}_{\text{depol,1Q}}$):**
   $$\mathcal{E}_{\text{depol,1Q}}(\rho) = (1 - p_{1Q})\rho + \frac{p_{1Q}}{3} \left( X \rho X + Y \rho Y + Z \rho Z \right)$$
3. **Composite Application:**
   $$\mathcal{E}_{1Q} = \mathcal{E}_{\text{depol,1Q}}(p_{1Q}) \circ \mathcal{E}_{\text{thermal,1Q}}(T_1, T_2, \tau_{1Q})$$

### 2.2 Two-Qubit Operations ($\text{cx}$)
For a physical CNOT gate executed across control qubit $p_0$ and target qubit $p_1$:

1. **Two-Qubit Thermal Relaxation Channel ($\mathcal{E}_{\text{thermal,2Q}}$):**
   Tensor product of relaxation channels across the two participating qubits over $\tau_{2Q} = 300\text{ ns}$:
   $$\mathcal{E}_{\text{thermal,2Q}} = \mathcal{E}_{\text{thermal,1Q}}(T_{1,0}, T_{2,0}, \tau_{2Q}) \otimes \mathcal{E}_{\text{thermal,1Q}}(T_{1,1}, T_{2,1}, \tau_{2Q})$$
2. **Coupler Depolarizing Noise ($\mathcal{E}_{\text{depol,2Q}}$):**
   The coupler error rate $p_{cx}$ is extracted directly from the hardware graph edge:
   $$p_{cx} = \text{hw\_graph.graph.edges}[p_0, p_1][\text{"error"}]$$
   Applied as a 2-qubit depolarizing channel:
   $$\mathcal{E}_{\text{depol,2Q}}(\rho) = (1 - p_{cx})\rho + \frac{p_{cx}}{15} \sum_{P \in \{I, X, Y, Z\}^{\otimes 2} \setminus \{II\}} P \rho P$$
3. **Composite Application:**
   $$\mathcal{E}_{2Q} = \mathcal{E}_{\text{depol,2Q}}(p_{cx}) \circ \mathcal{E}_{\text{thermal,2Q}}$$
   This ensures that degraded coupler edges actively impact the density matrix during simulation.

### 2.3 Measurement Readout Error
Readout assignment error $p_{ro} = \text{readout\_error}$ represents the probability of incorrect state discrimination ($|0\rangle \leftrightarrow |1\rangle$). It is modeled on each measured physical wire as a classical bit-flip channel prior to projective measurement:
$$\mathcal{E}_{ro}(\rho) = (1 - p_{ro})\rho + p_{ro} X \rho X$$

---

## 3. Failure Injection & Severity Specifications

In [`repaired_scenario.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase4/repaired_scenario.py), regional failure injection targets a cluster of physical qubits and couplers within a 2-hop radius around a designated center node:

### 3.1 Severity Regimes

| Telemetry Property | Baseline (Nominal) | Mild Failure (Drift) | Severe Failure (Collapse) | Physical Rationale |
| :--- | :---: | :---: | :---: | :--- |
| **Coherence $T_1, T_2$** | $80\text{--}150\text{ }\mu\text{s}$ | $T_1 / 1.5, \; T_2 / 1.5$ | $\max(1.0\mu\text{s}, T_1 / 20.0)$ | Coherence degrades actively under both mild and severe regimes. |
| **Single-Qubit Gate Error ($p_{1Q}$)** | $0.0003$ ($0.03\%$) | $\min(0.50, p_{1Q} \times 1.5)$ | $\min(0.50, p_{1Q} \times 20.0)$ | Microwave control-line drift and crosstalk heating. |
| **Coupler Error ($p_{cx}$)** | $0.008\text{--}0.012$ ($1\%$) | $\min(0.80, p_{cx} \times 1.5)$ | $\min(0.80, p_{cx} \times 20.0)$ | Frequency crowding or cross-resonance drive breakdown. |
| **Readout Error ($p_{ro}$)** | $0.010$ ($1.0\%$) | $\min(0.50, p_{ro} \times 1.5)$ | $\min(0.50, p_{ro} \times 20.0)$ | Resonator line attenuation drift. |
| **Graph Macro-State** | `State 0` (Nominal) | `State 1` (Drift) | `State 3` (Collapse) | Signals telemetry cost function to penalize routing. |

### 3.2 Guarantee of Monotonic Degradation Ordering
Because $T_1$ and $T_2$ decrease monotonically while gate, coupler, and readout errors increase monotonically across regimes:
$$\text{Noise}(\text{Baseline}) < \text{Noise}(\text{Mild}) < \text{Noise}(\text{Severe})$$
For any fixed circuit whose active layout intersects the failure zone, the pure-state projector expectation value satisfies:
$$\langle \hat{P}_{\text{ideal}} \rangle_{\text{baseline}} > \langle \hat{P}_{\text{ideal}} \rangle_{\text{mild}} > \langle \hat{P}_{\text{ideal}} \rangle_{\text{severe}}$$
This ordering is verified deterministically in [`validation_tests.py:test_06`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase4/validation_tests.py#L222-L263).
