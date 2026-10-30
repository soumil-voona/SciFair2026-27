# PROTOCOL C QFT INTERFERENCE AUDIT REPORT
## Non-Uniform Input Inverse-QFT Phase Coherence Benchmark

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is an archival independent audit record preserved for scientific provenance and reproducibility.
> Official presentation-ready scientific findings are maintained in governance-approved documents.

**Target Processor:** `ibm_marrakesh` (156 Qubits, Heavy-Hex Topology)  
**Noise Model:** Authenticated Prospective Telemetry Snapshot (`2026-10-13T03:43:02+00:00`)  
**Shots per State:** 20,000  
**Transformation:** Orthogonal input states $|j\rangle$ evaluated through $\text{QFT}_n^\dagger \text{QFT}_n$  

---

### 1. Theoretical Motivation

Historical evaluations of QFT initialized states to $|0^{\otimes n}\rangle$, yielding an equal-amplitude computational basis superposition that cannot detect controlled-phase rotation errors.
Protocol C resolves this limitation by evaluating constructive interference $P(|j\rangle)$ across non-uniform orthogonal computational basis states $|j\rangle$. Phase deviations directly induce destructive interference, leaking amplitude to orthogonal states $k \neq j$.

---

### 2. Empirical Interference Recovery Results

| Workload | Qubits | IBM L3 Def Recovery $P(j)$ | IBM L3 Mat Recovery $P(j)$ | Our Recovery $P(j)$ | Fidelity Gain vs Def | Fidelity Gain vs Matched |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **QFT_4Q** | 4 | 0.8715 | 0.9664 | **0.9655** | **+10.8%** | **+-0.1%** |
| **QFT_6Q** | 6 | 0.8230 | 0.6883 | **0.6889** | **+-16.3%** | **+0.1%** |
