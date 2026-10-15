# Phase 6B: Controlled Routing Ablation Preregistration

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.
## Isolating Calibration-Aware Routing from Physical Qubit Placement

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Document:** Deliverable 1 — Controlled Routing Hardware Preregistration  
**Date:** October 12, 2026  
**Auditor / Principal Investigator:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Backend:** `ibm_marrakesh` (156-qubit Heron r2 Physical Quantum Processor, IBM Quantum)  
**Status:** **FROZEN PRIOR TO HARDWARE JOB SUBMISSION**  

---

## 1. Executive Summary & Preservation of Pilot Interpretation

In the initial Phase 6 hardware pilot, our primary evaluation compared end-to-end compiler pipelines. However, in that pilot, the calibration-aware router (Arm B) and calibration-blind ablation (Arm C) selected different physical qubit subsets because calibration weights were active during initial subgraph placement as well as routing. Consequently, performance differences between Arm B and Arm C in the pilot were confounded by physical placement (differing coherence times $T_1, T_2$ and readout error rates across distinct hardware sectors).

**Phase 6B** resolves this causal ambiguity by establishing a strictly controlled ablation experiment. Physical qubit placement is fixed identically across all arms using an outcome-independent, pre-registered topological rule. The **sole experimental intervention** between Arm B and Arm C is the routing cost objective.

### Non-Negotiable Rules & Safeguards:
1. **Pilot Preservation:** The frozen Phase 6 pilot preregistration, 18 compiled circuits, manifests, and results remain completely untouched and frozen as an end-to-end benchmark.
2. **Physical QPU Target:** Confirmatory claims require execution on physical IBM hardware (`ibm_marrakesh`).
3. **Hypothesis & Protocol Freeze:** Hypotheses, primary endpoints, subgraph layouts, and statistical rules are frozen prior to hardware dispatch.
4. **Credential & Secret Protection:** IBM Cloud API tokens, instance CRNs, and secrets must never be logged, printed, or committed.
5. **Budget Safeguard:** The Phase 6B hardware budget is strictly capped at **36 circuits $\times$ 1,024 shots = 36,864 total shots** in a single batched job, requiring explicit user authorization before execution. No jobs are submitted during design/validation.

---

## 2. Causal Architecture & Comparison Arms

| Arm ID | Designation | Initial Placement Strategy | Routing Objective Function | Downstream Basis Decomposer |
| :---: | :---: | :---: | :---: | :---: |
| **Arm B** | **L1 Calibration-Aware Routing** *(Treatment)* | **Identical Fixed Layout** (Registered Subgraph) | Calibration-weighted decoherence cost model: $\text{Cost}_{\text{SWAP}} = - \log(P_{\text{success}})$ based on live $T_1, T_2$, Macro_State penalties, and CZ error rates | Native Heron target (`rz`, `sx`, `x`, `cz`, `measure`) unrolled at `optimization_level=1` with identity layout |
| **Arm C** | **L1 Calibration-Blind Routing** *(Active Control)* | **Identical Fixed Layout** (Registered Subgraph) | Pure topological hop-count cost model: unit edge weights ($1.0$) and uniform node scores ($1.0$) | **Identical** Native Heron target unrolled at `optimization_level=1` with identity layout |
| **Arm A** | **IBM Level 3 Reference** *(External Baseline)* | **Identical Fixed Layout** (Registered Subgraph) | Qiskit Level 3 heuristic routing (SABRE) starting from identical layout | Native Heron target unrolled via Qiskit `optimization_level=3` |

### Pipeline Invariance Guarantee (Arms B vs C):
Between Arm B and Arm C, the following parameters are held strictly constant:
- **Logical Input Circuits:** Bit-for-bit identical logical DAGs and SHA-256 hashes.
- **Physical Initial Layout:** Identical logical-to-physical qubit mapping on the identical physical heavy-hex subgraph.
- **Backend Target & Coupling Map:** Identical 156-qubit `ibm_marrakesh` coupling graph.
- **Gate Translation Basis:** Native Heron basis (`rz`, `sx`, `x`, `cz`, `measure`).
- **Non-Routing Passes:** Identical peephole optimization and identity-layout basis unrolling.
- **Measurement Semantics:** Measurement on physical qubit $p$ routes into classical bit $c = \text{layout}^{-1}(p)$, preserving identical logical measurement semantics.
- **Execution Shots:** Identical 1,024 shots per circuit executed within the same batched job.

---

## 3. Formal Hypotheses

### Primary Hypothesis ($H_{\text{Routing}}$ — Calibration-Aware Routing Causal Advantage):
- **Null Hypothesis ($H_{0, \text{Routing}}$):** When initial physical layout is held strictly constant, calibration-aware routing (Arm B) produces an average physical execution fidelity less than or equal to calibration-blind topological routing (Arm C):
  $$\Delta_{B-C} = \mu_{\text{Metric}}(B) - \mu_{\text{Metric}}(C) \le 0$$
- **Alternative Hypothesis ($H_{1, \text{Routing}}$):** Calibration-aware routing yields a statistically significant improvement in physical output fidelity over calibration-blind routing:
  $$\Delta_{B-C} > 0$$

### Secondary Reference Hypothesis ($H_{\text{Ref}}$ — Comparison to IBM Level 3 under Fixed Layout):
- **Null Hypothesis ($H_{0, \text{Ref}}$):** Arm B does not outperform IBM Level 3 (Arm A) when starting from the identical fixed initial layout:
  $$\Delta_{B-A} = \mu_{\text{Metric}}(B) - \mu_{\text{Metric}}(A) \le 0$$
- **Alternative Hypothesis ($H_{1, \text{Ref}}$):** Arm B achieves superior fidelity to IBM Level 3 under the identical fixed layout:
  $$\Delta_{B-A} > 0$$

*Note:* Arm B vs Arm A reflects differences across compiler implementations (SABRE lookahead parameters, SWAP decomposition rules, basis optimization level), whereas Arm B vs Arm C strictly isolates the calibration cost function.

---

## 4. Matched Workloads & Experimental Units

The experiment defines **12 independent experimental units** spanning 2 distinct topological heavy-hex sectors and 6 canonical workloads:

### Preselected Sectors (Outcome-Independent Topological Rule):
- **Sector 1 (Alpha Sector — Hub 7 Core):**
  - Physical nodes: `[7, 6, 8, 17, 5]`
  - Selection rule: Centered at degree-3 heavy-hex hub node 7, spanning 1-hop branching neighbors 6, 8, 17, and 2-hop extension 5.
  - Subgraph properties: Fully connected tree/star embedding with 3-way branching choices.
- **Sector 2 (Beta Sector — Hub 23 Core):**
  - Physical nodes: `[23, 16, 22, 24, 3]`
  - Selection rule: Centered at degree-3 heavy-hex hub node 23, spanning 1-hop branching neighbors 16, 22, 24, and 2-hop extension 3.
  - Subgraph properties: Fully connected tree/star embedding with 3-way branching choices.

### Workload Suite:
1. `ghz_3q`: 3 qubits, 2 CNOTs (depth 4)
2. `ghz_4q`: 4 qubits, 3 CNOTs (depth 5)
3. `ghz_5q`: 5 qubits, 4 CNOTs (depth 6)
4. `qft_3q`: 3 qubits, 3 Hadamards, 3 controlled-phase gates
5. `qft_4q`: 4 qubits, 4 Hadamards, 6 controlled-phase gates
6. `qft_5q`: 5 qubits, 5 Hadamards, 10 controlled-phase gates

**Experimental Unit Count:** $2 \text{ sectors} \times 6 \text{ workloads} = 12 \text{ matched units}$.  
**Total Circuit Count:** $12 \text{ units} \times 3 \text{ arms} = 36 \text{ compiled circuits}$.

---

## 5. Primary Endpoints & Evaluation Metrics

### GHZ Workload Endpoint:
The primary metric is **GHZ Computational Parity**:
$$P_{\text{GHZ}} = \frac{N(0^n) + N(1^n)}{N_{\text{total}}}$$
- Ideal noiseless reference: $P_{\text{GHZ}} = 1.0000$.
- Single-trial binomial standard error: $\text{SE}(P_{\text{GHZ}}) = \sqrt{P_{\text{GHZ}}(1 - P_{\text{GHZ}}) / N_{\text{shots}}}$.

### QFT Workload Endpoint:
Because the QFT applied to $|0^n\rangle$ produces an exact equal superposition across all $2^n$ basis states ($p_{\text{ideal}}(x) = 1/2^n$), the primary metric is:
1. **Classical Bhattacharyya Fidelity ($F_{\text{QFT}}$):**
   $$F_{\text{QFT}} = \left( \sum_{x=0}^{2^n-1} \sqrt{\frac{1}{2^n} \hat{p}(x)} \right)^2$$
   - Ideal noiseless reference: $F_{\text{QFT}} = 1.0000$.
2. **Total Variation Distance ($\text{TVD}_{\text{QFT}}$) [Secondary]:**
   $$\text{TVD}_{\text{QFT}} = \frac{1}{2} \sum_{x=0}^{2^n-1} \left| \hat{p}(x) - \frac{1}{2^n} \right|$$

---

## 6. Execution Schedule & Interleaving Protocol

To guard against systematic temporal drift during QPU execution, all 36 circuits will be submitted in a **single batched job** via `SamplerV2`. Circuit execution order within the batch is pseudorandomly interleaved across experimental arms:

```
[Unit 1: A, B, C], [Unit 2: B, C, A], [Unit 3: C, A, B], [Unit 4: A, B, C], ...
```

This guarantees that physical drift (thermal fluctuations, TLS transitions) affects arms symmetrically rather than creating a systematic bias.

### Shot Budget & Execution Parameters:
- **Processor:** `ibm_marrakesh` (Heron r2)
- **Shots per Circuit:** 1,024 shots
- **Total Circuits:** 36 circuits
- **Total Shot Budget:** $36 \times 1,024 = 36,864$ shots
- **Authorized Jobs:** Exactly 1 batched job

---

## 7. Statistical Decision Rules & Power Boundaries

1. **Unit of Analysis:** Matched workload-subgraph units ($N = 12$). Individual shots ($N = 1,024$) must **never** be treated as independent units to prevent pseudoreplication.
2. **Primary Statistical Test:** One-tailed paired Wilcoxon signed-rank test on $\Delta_{B-C}$ across the $N = 12$ experimental units.
3. **Parametric Sensitivity Check:** Paired Student's t-test with 95% bootstrap confidence intervals (BCa, 10,000 resamples).
4. **Significance Level:** $\alpha = 0.05$.
5. **Practical Effect Threshold:** A statistically significant difference is deemed practically meaningful if the mean effect size exceeds:
   $$\bar{\Delta}_{B-C} \ge \Delta_{\text{thresh}} = +0.020 \quad (+2.0\% \text{ fidelity gain})$$
6. **Exploratory / Confirmatory Boundary:** If sample variance across subgraphs exceeds the minimum detectable effect size at $N = 12$, the study will be transparently characterized as an exploratory routing ablation, providing an empirical variance baseline for future large-scale trials.

---

## 8. Exclusion & Missing Data Protocol

1. **Failed QPU Execution:** If the single batched job fails due to IBM system timeout or runtime error, the entire batch must be resubmitted. No selective rerun of individual circuits is permitted.
2. **Calibration Snapshot Shift:** The calibration snapshot SHA-256 is registered as `e32385a92110e650cdfd1cb624d7bbe0e597648e5758471074135c6ca57e8ad2`. If IBM recalibrates before execution, a post-execution calibration snapshot will be retrieved to assess calibration drift.
3. **Incomplete Pairs:** If any circuit in a unit fails validation, the entire unit is excluded from the paired analysis.
