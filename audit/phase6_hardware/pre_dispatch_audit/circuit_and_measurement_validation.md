# Phase 6 Pre-Dispatch Audit: Circuit Equivalence & Measurement Semantics Validation

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation Showcase  
**Document:** Deliverable 3 — Circuit Equivalence & Measurement Validation  
**Date:** October 12, 2026  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Backend:** `ibm_marrakesh` (156-Qubit Heron r2 Architecture)  

---

## 1. Scope of Validation

All 18 frozen compiled circuits from [`audit/phase6_hardware/compiled_circuit_manifest.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/compiled_circuit_manifest.csv) were subjected to rigorous independent adversarial verification:
1. Instruction target compliance on `ibm_marrakesh`.
2. Physical-to-classical measurement register mapping.
3. Noiseless logical equivalence via `AerSimulator` ($10,000$ shots).
4. Bitstring indexing and metric calculation alignment.

---

## 2. Instruction Set & Target Compliance

Every instruction in all 18 compiled circuits was verified against the live target dictionary of `ibm_marrakesh`:
- **Allowed Native Basis Gates:** `rz`, `sx`, `x`, `cz`, `id`, `delay`, `reset`, `measure`.
- **Two-Qubit Instructions:** Strictly `cz` on valid physical coupling pairs $(u, v) \in \text{CouplingMap}$.
- **Result:** **100% PASS.** No non-native gates (e.g., raw CNOTs, SWAPs, or arbitrary unitaries) remain in the compiled physical circuits. Every two-qubit CZ gate resides on an existing physical link.

---

## 3. Terminal Classical Bit Mapping & Permutation Tracking

A common failure mode in quantum compilation is measuring physical qubits into the wrong classical bits after permutation by SWAP gates.

### Mapping Rule:
In Qiskit, bitstring counts are keyed in little-endian format:
$$\text{Bitstring} = c_{n-1} c_{n-2} \dots c_1 c_0$$
where $c_i$ is the measurement outcome of logical qubit $q_i$.

### Verification Procedure:
For each circuit, we traced the movement of logical qubit $l$ to its final physical position $p = \text{final\_layout}[l]$. We verified that the final measurement instruction is:
$$\text{measure } q[p] \longrightarrow c[l]$$
This guarantees that bit $l$ in the output bitstring always corresponds to logical qubit $l$.

---

## 4. Workload-Specific Metrics & Noiseless Verification

### 4.1 GHZ Workload Validation ($N = 9$ circuits)
- **Prepared State:** $|\text{GHZ}_n\rangle = \frac{1}{\sqrt{2}}(|0^n\rangle + |1^n\rangle)$.
- **Target Bitstrings:** $00\dots 0$ and $11\dots 1$.
- **Registered Metric:** GHZ Population Parity $P_{\text{GHZ}} = \frac{N(0^n) + N(1^n)}{N_{\text{total}}}$.
- **Ideal Noiseless Target:** $P_{\text{GHZ}} = 1.0000$ ($50\%$ on $0^n$, $50\%$ on $1^n$).

#### Empirical Noiseless Audit Results ($10,000$ shots):
| Circuit Identifier | Physical Qubits | $P(0^n)$ | $P(1^n)$ | $P_{\text{GHZ}}$ | Status |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `ghz_3q_a_ibm_l3` | `[14, 15, 19]` | 0.4970 | 0.5030 | **1.0000** | **PASS** |
| `ghz_3q_b_l1_calib` | `[5, 6, 7]` | 0.5046 | 0.4954 | **1.0000** | **PASS** |
| `ghz_3q_c_l1_ablation` | `[0, 1, 2]` | 0.4899 | 0.5101 | **1.0000** | **PASS** |
| `ghz_4q_a_ibm_l3` | `[14, 15, 19, 35]` | 0.4962 | 0.5038 | **1.0000** | **PASS** |
| `ghz_4q_b_l1_calib` | `[5, 6, 7, 8]` | 0.5101 | 0.4899 | **1.0000** | **PASS** |
| `ghz_4q_c_l1_ablation` | `[0, 1, 2, 3]` | 0.4957 | 0.5043 | **1.0000** | **PASS** |
| `ghz_5q_a_ibm_l3` | `[14, 15, 19, 34, 35]` | 0.4933 | 0.5067 | **1.0000** | **PASS** |
| `ghz_5q_b_l1_calib` | `[5, 6, 7, 8, 9]` | 0.5002 | 0.4998 | **1.0000** | **PASS** |
| `ghz_5q_c_l1_ablation` | `[0, 1, 2, 3, 4]` | 0.4969 | 0.5031 | **1.0000** | **PASS** |

---

### 4.2 QFT Workload Validation ($N = 9$ circuits)
- **Input State:** $|0^n\rangle$.
- **Ideal Output State:** $\text{QFT}|0^n\rangle = \frac{1}{\sqrt{2^n}}\sum_{x=0}^{2^n-1}|x\rangle$.
- **Ideal Distribution:** Uniform probability $p_{\text{ideal}}(x) = \frac{1}{2^n}$ for all $x \in \{0, 1\}^n$.
- **Primary Metric:** Classical Bhattacharyya Fidelity:
  $$F_{\text{QFT}} = \left( \sum_{x=0}^{2^n-1} \sqrt{\frac{1}{2^n} \hat{p}(x)} \right)^2$$
- **Secondary Metric:** Total Variation Distance:
  $$\text{TVD} = \frac{1}{2}\sum_{x=0}^{2^n-1} \left| \hat{p}(x) - \frac{1}{2^n} \right|$$

#### Empirical Noiseless Audit Results ($10,000$ shots):
| Circuit Identifier | States Populated | $F_{\text{QFT}}$ | TVD | Status |
| :--- | :---: | :---: | :---: | :---: |
| `qft_3q_a_ibm_l3` | 8 / 8 | **1.0000** | 0.0032 | **PASS** |
| `qft_3q_b_l1_calib` | 8 / 8 | **0.9999** | 0.0076 | **PASS** |
| `qft_3q_c_l1_ablation` | 8 / 8 | **0.9998** | 0.0105 | **PASS** |
| `qft_4q_a_ibm_l3` | 16 / 16 | **0.9996** | 0.0168 | **PASS** |
| `qft_4q_b_l1_calib` | 16 / 16 | **0.9995** | 0.0167 | **PASS** |
| `qft_4q_c_l1_ablation` | 16 / 16 | **0.9995** | 0.0180 | **PASS** |
| `qft_5q_a_ibm_l3` | 32 / 32 | **0.9993** | 0.0201 | **PASS** |
| `qft_5q_b_l1_calib` | 32 / 32 | **0.9992** | 0.0235 | **PASS** |
| `qft_5q_c_l1_ablation` | 32 / 32 | **0.9985** | 0.0328 | **PASS** |

---

## 5. Critical Pre-Dispatch Discovery: QASM Parser Defect

During independent verification, attempting to reload the QASM files via default `qiskit.qasm2.loads()` failed with:
```text
QASM2ParseError: 'sx' is not defined in this scope
```
The IBM native gate `sx` is a Qiskit standard library extension in OpenQASM 2.0 and requires `custom_instructions=qiskit.qasm2.LEGACY_CUSTOM_INSTRUCTIONS`.
- **Remediation:** [`run_hardware_pilot.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/run_hardware_pilot.py) was updated to explicitly supply `custom_instructions=qiskit.qasm2.LEGACY_CUSTOM_INSTRUCTIONS`.
- **Verification:** All 18 QASM files now load, validate, and execute cleanly with zero errors.
