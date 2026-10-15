# Phase 6: IBM Quantum Hardware Pilot Preregistration

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Document:** Deliverable 2 — Hardware Pilot Preregistration  
**Date:** October 12, 2026  
**Auditor / Principal Investigator:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Backend:** `ibm_marrakesh` (156-qubit Heron r2 Physical Quantum Processor)  
**Status:** **FROZEN PRIOR TO JOB SUBMISSION**  

---

## 1. Objective & Non-Negotiable Rules

The objective of this pilot experiment is to rigorously and adversarially determine whether our calibration-aware compiler (L1) produces superior physical execution outcomes compared with IBM Qiskit Level 3 transpilation and a calibration-blind ablation baseline on actual physical IBM quantum hardware.

### Non-Negotiable Preregistration Rules:
1. **Physical Processor Exclusivity:** No claim of hardware validation shall be made unless and until physical circuits have executed on a physical quantum processor (`ibm_marrakesh`).
2. **Result Isolation:** Historical Phase 5C simulator artifacts and Phase 4 benchmarks must not be modified or substituted.
3. **Hypothesis Integrity:** Hypotheses, primary endpoints, statistical tests, and exclusion criteria are frozen prior to hardware job submission. No post-hoc alteration of analysis protocols is permitted.
4. **Secret Protection:** IBM API tokens, CRN credentials, and other secrets must never be logged, printed, or committed.
5. **Budget Safeguard:** The hardware pilot budget is strictly capped at 18 circuits $\times$ 1,024 shots = 18,432 total shots in a single batched job, requiring explicit user authorization before dispatch.

---

## 2. Formal Hypotheses

### Primary Hypothesis 1 ($H_{1}$ — Compiler Advantage over IBM Baseline):
- **Null Hypothesis ($H_{1,0}$):** On physical hardware (`ibm_marrakesh`), the mean paired performance difference between Arm B (L1 Calibration-Aware) and Arm A (IBM Level 3) is less than or equal to zero:
  $$\Delta_{B-A} = \mu_{\text{Metric}}(B) - \mu_{\text{Metric}}(A) \le 0$$
- **Alternative Hypothesis ($H_{1,1}$):** Calibration-aware L1 routing yields a statistically significant improvement in physical output fidelity over IBM Level 3:
  $$\Delta_{B-A} > 0$$

### Primary Hypothesis 2 ($H_{2}$ — Calibration Weighting Intervention):
- **Null Hypothesis ($H_{2,0}$):** The calibration-aware weighting mechanism in Arm B does not outperform the calibration-blind topological ablation in Arm C:
  $$\Delta_{B-C} = \mu_{\text{Metric}}(B) - \mu_{\text{Metric}}(C) \le 0$$
- **Alternative Hypothesis ($H_{2,1}$):** Incorporating live calibration telemetry into SABRE placement and routing yields a statistically significant improvement over calibration-blind topological routing:
  $$\Delta_{B-C} > 0$$

---

## 3. Experimental Arms & Pipeline Controls

| Arm ID | Designation | Placement & Routing Strategy | Target Decomposer | Calibration Telemetry |
| :---: | :---: | :---: | :---: | :---: |
| **Arm A** | **IBM Level 3 Baseline** | Qiskit `transpile(..., optimization_level=3)` with VF2Layout and SABRE swap routing | Native Heron Target (`rz`, `sx`, `x`, `cz`, `measure`) | IBM Transpiler Target Model |
| **Arm B** | **L1 Calibration-Aware** | `RealHardwareL1Router` with live $T_1$, $T_2$, readout, and CZ gate error weighting | Target Decomposer with identity layout unrolling into native CZ basis | Live `ibm_marrakesh` calibration snapshot |
| **Arm C** | **L1 Ablation (Blind)** | Same `RealHardwareL1Router` code, but with uniform node scores ($1.0$) and uniform edge costs ($1.0$) | Same Target Decomposer with identity layout unrolling into native CZ basis | Calibration weights disabled (`use_calibration=False`) |

### Pipeline Invariance Control:
Arm B and Arm C share identical routing logic, beam search width ($B = 4$), lookahead weights ($W_1 = 0.5, W_2 = 0.25$), and peephole optimization. The **only** active intervention between Arm B and Arm C is the calibration-aware weight assignment versus uniform topological distance.

---

## 4. Workload Specification

The pilot evaluates 6 distinct logical workloads spanning 2 canonical circuit families:

1. **GHZ Family (Entanglement & Readout Parity):**
   - `ghz_3q`: 3 qubits, 2 logical CNOTs, depth 4.
   - `ghz_4q`: 4 qubits, 3 logical CNOTs, depth 5.
   - `ghz_5q`: 5 qubits, 4 logical CNOTs, depth 6.
2. **QFT Family (All-to-All Phase Interference & Routing Stress):**
   - `qft_3q`: 3 qubits, 3 Hadamards, 3 controlled-phase gates ($6$ CNOT equivalents).
   - `qft_4q`: 4 qubits, 4 Hadamards, 6 controlled-phase gates ($12$ CNOT equivalents).
   - `qft_5q`: 5 qubits, 5 Hadamards, 10 controlled-phase gates ($20$ CNOT equivalents).

**Total Experimental Circuits:** $6 \text{ workloads} \times 3 \text{ arms} = 18 \text{ compiled circuits}$.

---

## 5. Primary Endpoints & Evaluation Metrics

### GHZ Workload Endpoint:
The primary registered metric for GHZ workloads is the **GHZ Population Parity** in the computational basis:
$$P_{\text{GHZ}} = \frac{N(0^n) + N(1^n)}{N_{\text{total}}}$$
- Ideal noiseless reference: $P_{\text{GHZ}} = 1.0000$.
- Single-trial binomial standard error:
  $$\text{SE}(P_{\text{GHZ}}) = \sqrt{\frac{P_{\text{GHZ}}(1 - P_{\text{GHZ}})}{N_{\text{shots}}}}$$

### QFT Workload Endpoint:
Because QFT on input state $|0^n\rangle$ produces an exact equal superposition across all $2^n$ basis states ($p_{\text{ideal}}(x) = 1/2^n$), the primary registered metrics are:
1. **Classical Bhattacharyya Fidelity ($F_{\text{QFT}}$):**
   $$F_{\text{QFT}} = \left( \sum_{x=0}^{2^n-1} \sqrt{\frac{1}{2^n} \hat{p}(x)} \right)^2$$
   (Ideal noiseless reference: $F_{\text{QFT}} = 1.0000$).
2. **Total Variation Distance ($\text{TVD}_{\text{QFT}}$):**
   $$\text{TVD}_{\text{QFT}} = \frac{1}{2} \sum_{x=0}^{2^n-1} \left| \hat{p}(x) - \frac{1}{2^n} \right|$$
   (Ideal noiseless reference: $\text{TVD} = 0.0000$).

---

## 6. Execution Protocol & Budget Safeguards

### Hardware Execution Budget:
- **Selected Physical Backend:** `ibm_marrakesh` (Heron r2, 156 qubits).
- **Nominal Shots per Circuit:** 1,024 shots.
- **Total Circuits:** 18 circuits.
- **Total Shots:** $18 \times 1,024 = 18,432$ shots.
- **Job Count:** Exactly **1 batched job** via `SamplerV2`.
- **Expected Execution Time:** Approximately 10–25 seconds of QPU time.

### Interleaving Schedule:
To prevent temporal calibration drift from biasing comparisons between arms, the 18 circuits are batched in interleaved order:
```text
Index  0: ghz_3q_arm_a_ibm_l3
Index  1: ghz_3q_arm_b_l1_calib
Index  2: ghz_3q_arm_c_l1_ablation
Index  3: ghz_4q_arm_a_ibm_l3
Index  4: ghz_4q_arm_b_l1_calib
Index  5: ghz_4q_arm_c_l1_ablation
Index  6: ghz_5q_arm_a_ibm_l3
Index  7: ghz_5q_arm_b_l1_calib
Index  8: ghz_5q_arm_c_l1_ablation
Index  9: qft_3q_arm_a_ibm_l3
Index 10: qft_3q_arm_b_l1_calib
Index 11: qft_3q_arm_c_l1_ablation
Index 12: qft_4q_arm_a_ibm_l3
Index 13: qft_4q_arm_b_l1_calib
Index 14: qft_4q_arm_c_l1_ablation
Index 15: qft_5q_arm_a_ibm_l3
Index 16: qft_5q_arm_b_l1_calib
Index 17: qft_5q_arm_c_l1_ablation
```

---

## 7. Statistical Analysis Plan

1. **Paired Differences:** Compute paired differences $\Delta_{B-A} = \text{Metric}_B - \text{Metric}_A$ and $\Delta_{B-C} = \text{Metric}_B - \text{Metric}_C$ for each workload.
2. **Summary Statistics:** Report mean paired difference, standard error of the mean, and 95% Student's $t$ confidence interval.
3. **Hypothesis Testing:**
   - Paired Student's $t$-test (parametric).
   - Wilcoxon signed-rank test (non-parametric).
   - Effect size: Cohen's $d_z = \frac{\bar{\Delta}}{s_{\Delta}}$.
4. **Power & Sample Size Limitation:** Because this is an $N = 6$ workload pilot, statistical tests will be interpreted with appropriate caution. A non-significant result will be treated as inconclusive (pilot underpowered for subtle effects) rather than proof of equivalence.

---

## 8. Stopping Rules & Error Handling

1. **Unregistered Gate:** If any submitted circuit contains instructions not in `backend.target`, abort submission.
2. **QPU Execution Failure:** If the IBM Quantum job returns an error or is cancelled by the queue manager, record the exact error payload in [`hardware_job_manifest.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/hardware_job_manifest.csv). Do not retry without investigating the root cause.
3. **No Retrospective cherry-picking:** All 18 circuit results must be reported in full, regardless of whether they favor L1 or the baseline.
