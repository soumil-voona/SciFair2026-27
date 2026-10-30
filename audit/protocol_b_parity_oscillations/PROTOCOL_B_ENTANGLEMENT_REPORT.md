# PROTOCOL B PARITY OSCILLATION ENTANGLEMENT REPORT
## Phase-Sensitive Off-Diagonal Coherence Verification & GME Witnessing

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is an archival independent audit record preserved for scientific provenance and reproducibility.
> Official presentation-ready scientific findings are maintained in governance-approved documents.

**Target Processor:** `ibm_marrakesh` (156 Qubits, Heavy-Hex Topology)  
**Noise Model:** Authenticated Prospective Telemetry Snapshot (`2026-10-13T03:43:02+00:00`)  
**Shots per Evaluation Point:** 20,000  
**Rotation Sweep:** Collective $R_\phi^{\otimes n} = [R_z(-\phi) H]^{\otimes n}$, phase angle $\phi \in [0, \pi/n]$ across 13 uniform steps  

---

### 1. Entanglement Witnessing Theory & Methodology

Historical computational-basis population ($P_{\text{GHZ}} = P_{0^n} + P_{1^n}$) is vulnerable to classical dephased mixtures that exhibit no quantum entanglement.
Protocol B directly witnesses genuine multipartite entanglement (GME) by sweeping the collective rotation angle $\phi$ and measuring parity oscillations:
$$\langle \Pi(\phi) \rangle = \langle (\cos \phi X + \sin \phi Y)^{\otimes n} \rangle = C_n \cos(n \phi + \phi_0)$$
The fitted oscillation amplitude $C_n = 2 |\rho_{0^n, 1^n}|$ directly measures genuine off-diagonal quantum coherence.
The genuine multipartite entanglement fidelity is given by:
$$F_{\text{GHZ}} = \frac12(P_{0^n} + P_{1^n}) + \frac12 C_n$$
A value of $F_{\text{GHZ}} > 0.5$ rigorously certifies genuine multipartite entanglement according to the Sackett-Monz witness criteria.

---

### 2. Empirical Entanglement Witness Results

| Workload | Qubits | IBM L3 Def Coherence $C_n$ | IBM L3 Mat Coherence $C_n$ | Our Coherence $C_n$ | Coherence Gain vs Def | IBM Def GME Fidelity | Our GME Fidelity | GME Witness (>0.5) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **GHZ_4Q** | 4 | 0.8591 | 0.9415 | **0.9395** | **+9.3%** | 0.8600 | **0.9399** | **PASSED (F > 0.5)** |
| **GHZ_6Q** | 6 | 0.7789 | 0.9107 | **0.9175** | **+17.8%** | 0.7824 | **0.9161** | **PASSED (F > 0.5)** |
