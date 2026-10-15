# Phase 6B.1: Final Statistical and Intervention Integrity Gate

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.
## Pre-Dispatch Verification & Causal Control Certification

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Document:** Deliverable — Final Statistical & Intervention Integrity Gate  
**Date:** October 12, 2026  
**Auditor / Principal Investigator:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Backend:** `ibm_marrakesh` (156-qubit Heron r2 Physical QPU, IBM Quantum)  
**Status:** **AUDIT COMPLETE — ALL CHECKS PASSED — EXECUTION PAUSED AWAITING EXPLICIT USER AUTHORIZATION**  

---

## 1. Executive Summary & Governance Compliance

This audit provides the final pre-submission verification of the Phase 6B controlled routing experiment. In strict accordance with the preregistered governance rules:
- **No hardware jobs were submitted, queued, or scheduled.**
- **The frozen preregistration and Phase 6 pilot artifacts were not modified.**
- All 36 compiled circuits, 12 matched experimental units, compiler passes, and statistical assumptions were comprehensively audited for causal and statistical validity.

### Integrity Gate Verdict Table:
| Verification Gate | Focus Area | Required Criterion | Status |
| :---: | :--- | :--- | :---: |
| **Gate 1** | **Intervention Isolation** | Arm B and Arm C differ strictly in the routing cost function; no placement or secondary routing differences. | **PASS** |
| **Gate 2** | **Physical Subgraph & Layout** | Subgraphs are connected on physical heavy-hex target; all 3 arms start from identical initial layouts. | **PASS** |
| **Gate 3** | **Experimental Unit Audit** | Units are 12 matched workload-subgraph pairs; no shot-level pseudoreplication; block structure respected. | **PASS** |
| **Gate 4** | **Endpoint & Analysis Direction** | Registered endpoints ($P_{\text{GHZ}}, F_{\text{QFT}}$), directional hypotheses, and BH multiplicity control verified. | **PASS** |
| **Gate 5** | **Power & Precision Limits** | Realistically quantifies detectable effect sizes ($d_z \approx 0.75$, $\Delta \ge 2\%$) and bounds generalizability. | **PASS** |
| **Gate 6** | **Backend & Payload Readiness** | Live backend query, refreshed snapshot captured, payload size (36 circuits) and shot budget verified. | **PASS** |
| **Overall** | **Final Gate Determination** | All criteria satisfied. No unresolved blockers. | **READY FOR AUTHORIZATION** |

---

## 2. Gate 1: Verification of Isolated Routing Intervention

### 2.1 Pass-by-Pass Pipeline Comparison (Arm B vs Arm C):
We audited the source code of `controlled_l1_router.py` and `routing/router_v2.py` across every compiler stage:

| Stage | Arm B (Treatment: Calibration-Aware) | Arm C (Active Control: Calibration-Blind) | Invariance Status |
| :--- | :--- | :--- | :---: |
| **1. Logical Input** | Logical DAG from `build_logical_circuit()` (`logical_sha256`) | Identical Logical DAG (`logical_sha256`) | **PASS** (Bit-identical) |
| **2. Initial Placement** | Fixed mapping $\{i \mapsto p_i\}$ from registered manifest | Identical fixed mapping $\{i \mapsto p_i\}$ | **PASS** (Bit-identical) |
| **3. Placement Bypass** | `find_optimal_mapping()` completely bypassed | `find_optimal_mapping()` completely bypassed | **PASS** (Zero placement intervention) |
| **4. Routing Beam Search** | $B = 4$, lookahead weights $W_1 = 0.5, W_2 = 0.25$ | $B = 4$, lookahead weights $W_1 = 0.5, W_2 = 0.25$ | **PASS** (Identical hyperparameters) |
| **5. Routing Cost Objective** | **Decoherence Negative Log-Fidelity:**<br/>$\text{Cost} = 900\,\text{ns} \cdot \frac{1/T_1 + 2/T_2}{3} + \text{Penalties}$ | **Pure Topological Hop Distance:**<br/>Unit edge cost ($1.0$), unweighted shortest path | **PASS (INTENDED INTERVENTION)** |
| **6. Downstream Peephole** | Identical `_optimize_peephole()` cancellation | Identical `_optimize_peephole()` cancellation | **PASS** (Identical passes) |
| **7. Basis Decomposer** | Qiskit `transpile(..., optimization_level=1)` with identity layout `range(156)` | Identical Qiskit `transpile(..., optimization_level=1)` with identity layout `range(156)` | **PASS** (Identical target unrolling) |
| **8. Secondary Rerouting** | **Zero.** Qiskit treats physical layout as complete; no SWAPs added. | **Zero.** Qiskit treats physical layout as complete; no SWAPs added. | **PASS** (No secondary routing) |
| **9. Measurement Semantics** | Measured on active physical qubit into logical classical bit register | Measured on active physical qubit into logical classical bit register | **PASS** (Identical clbit mapping) |

### 2.2 Circuit Hash Analysis:
- In units with non-branching topologies (e.g. `ghz_3q_sector1_alpha`, `qft_3q_sector1_alpha`), the topological shortest path coincides with the calibration-optimal path, resulting in identical compiled hashes (`compiled_sha256`).
- In units with branching topologies (e.g. `ghz_5q_sector1_alpha`, `qft_4q_sector1_alpha`, `ghz_3q_sector2_beta`, `ghz_5q_sector2_beta`, `qft_3q_sector2_beta`, `qft_5q_sector2_beta`), the routing decisions diverge, generating distinct physical circuits that traverse different physical couplers and nodes.

**Gate 1 Verdict:** **PASS**. The only variable differentiating Arm B and Arm C is the routing cost function.

---

## 3. Gate 2: Physical Coupling & Connectedness Verification

Both preselected sectors were verified against the live and frozen coupling maps of `ibm_marrakesh` (156 qubits, 176 undirected edges):

### Sector 1 (Alpha Sector — Hub 7 Core):
- **Physical Nodes:** `[7, 6, 8, 17, 5]`
- **Subgraphs by Qubit Size:**
  - $n = 3$: `[7, 6, 8]` $\to$ Edges: `{(6, 7), (7, 8)}`. **Connected line graph**.
  - $n = 4$: `[7, 6, 8, 17]` $\to$ Edges: `{(6, 7), (7, 8), (7, 17)}`. **Connected star graph** centered at degree-3 hub 7.
  - $n = 5$: `[7, 6, 8, 17, 5]` $\to$ Edges: `{(5, 6), (6, 7), (7, 8), (7, 17)}`. **Connected tree graph** spanning hub 7 and branch extension 5.
- **Initial Layout:** $\{0 \mapsto 7, 1 \mapsto 6, 2 \mapsto 8, 3 \mapsto 17, 4 \mapsto 5\}$.
- **Verification:** All 3 arms (A, B, C) begin from this exact layout.

### Sector 2 (Beta Sector — Hub 23 Core):
- **Physical Nodes:** `[23, 16, 22, 24, 3]`
- **Subgraphs by Qubit Size:**
  - $n = 3$: `[23, 16, 22]` $\to$ Edges: `{(16, 23), (22, 23)}`. **Connected line graph**.
  - $n = 4$: `[23, 16, 22, 24]` $\to$ Edges: `{(16, 23), (22, 23), (23, 24)}`. **Connected star graph** centered at degree-3 hub 23.
  - $n = 5$: `[23, 16, 22, 24, 3]` $\to$ Edges: `{(3, 16), (16, 23), (22, 23), (23, 24)}`. **Connected tree graph** spanning hub 23 and branch extension 3.
- **Initial Layout:** $\{0 \mapsto 23, 1 \mapsto 16, 2 \mapsto 22, 3 \mapsto 24, 4 \mapsto 3\}$.
- **Verification:** All 3 arms (A, B, C) begin from this exact layout.

**Gate 2 Verdict:** **PASS**. All subgraphs are strictly connected, feasible on the physical processor, and initialized identically across all arms.

---

## 4. Gate 3: Statistical Experimental Unit Audit

### 4.1 Structure of the Experimental Units:
The 12 experimental units are generated as a $2 \times 6$ factorial block design:
$$\text{Sector} \in \{\text{Sector 1 Alpha}, \text{Sector 2 Beta}\} \quad \times \quad \text{Workload} \in \{\text{GHZ-3, 4, 5}, \text{QFT-3, 4, 5}\}$$

### 4.2 Non-Exchangeability & Clustering Caveat:
- **Workloads are not exchangeable replicates:** A 5-qubit QFT circuit has vastly higher depth and gate count than a 3-qubit GHZ circuit. They test different physical regimes (all-to-all phase interference vs. pairwise entanglement).
- **Sectors are not exchangeable replicates:** Sector 1 has higher coherence ($T_1 \approx 254\,\mu\text{s}$) than Sector 2 ($T_1 \approx 161\,\mu\text{s}$).
- **Audit Requirement:** The analysis must **not** assume that the 12 units are i.i.d. draws from a universe of arbitrary circuits. Instead, the analysis uses **paired differences within each matched unit**:
  $$D_i = Y_i(B) - Y_i(C)$$
  This pairing mathematically removes the unit-level baseline effect (workload difficulty and sector noise level), isolating the within-unit treatment difference.

### 4.3 Prevention of Shot-Level Pseudoreplication:
- Individual shots ($N = 1,024$) are **not** experimental units.
- Resampling or running hypothesis tests across individual shots is strictly prohibited.
- Bootstrap confidence intervals are computed at the **matched unit level** ($N = 12$) via 10,000 cluster resamples, not at the shot level.

**Gate 3 Verdict:** **PASS**. The inferential structure respects the paired, blocked design and prevents pseudoreplication.

---

## 5. Gate 4: Endpoint & Analysis Direction Validation

### 5.1 Primary Endpoints:
- **GHZ Computational Basis Parity:**
  $$P_{\text{GHZ}} = \frac{N(0^n) + N(1^n)}{N_{\text{total}}} \in [0, 1]$$
- **QFT Classical Bhattacharyya Fidelity:**
  $$F_{\text{QFT}} = \left( \sum_{x=0}^{2^n-1} \sqrt{\frac{1}{2^n} \hat{p}(x)} \right)^2 \in [0, 1]$$
- Both metrics are normalized to $[0, 1]$ where $1.0000$ represents ideal noiseless fidelity.

### 5.2 Hypothesis Direction & Multiplicity:
- Primary directional alternative: $\Delta_{B-C} > 0$ (one-sided Wilcoxon signed-rank test, $\alpha = 0.05$).
- Multiplicity control: Benjamini-Hochberg FDR applied across the 4 preregistered contrasts (Overall All-Unit, Divergent Subgroup, GHZ Family, QFT Family).

### 5.3 Diagnostic Role of Negative Controls:
- In $K = 5$ units, Arm B and Arm C produced identical compiled circuits because the topological shortest path coincided with the lowest-noise coupler.
- **Audit Mandate:** These 5 units must be analyzed as **diagnostic controls**, verifying that in the absence of treatment divergence, the empirical difference $\Delta_{B-C} \approx 0$ (subject only to execution noise in the interleaved batch). They must **not** be cited as proof of equivalence across all circuits.
- The active causal test is concentrated on the $K = 7$ divergent routing units.

**Gate 4 Verdict:** **PASS**. Endpoints, hypothesis direction, and negative control interpretations are methodologically sound.

---

## 6. Gate 5: Precision, Power, and Generalizability Boundaries

### 6.1 Statistical Power at $N = 12$:
We quantified the realistic statistical boundaries of the 12-unit sample:
- **Minimum Detectable Effect Size (MDES):** With $N = 12$ units at $\alpha = 0.05$ (one-tailed) and $80\%$ statistical power, the paired t-test can reliably detect a standardized effect size of:
  $$d_z = \frac{\mu_D}{\sigma_D} \approx 0.75$$
  This corresponds to a medium-to-large effect size relative to cross-workload variance.
- **Non-Parametric Wilcoxon Sensitivity:** If all 7 divergent units favor Arm B ($D_i > 0$), the exact sign-test p-value is:
  $$p = (0.5)^7 \approx 0.0078 < 0.01$$
  which achieves significance under $\alpha = 0.05$.
- **Practical Threshold:** As preregistered, an observed difference will only be considered scientifically meaningful if the absolute fidelity gain exceeds:
  $$\bar{\Delta}_{B-C} \ge \Delta_{\text{thresh}} = +0.020 \quad (+2.0\% \text{ absolute gain})$$

### 6.2 Required Conclusion Boundaries:
1. **Scope:** A positive outcome ($p < 0.05, \bar{\Delta} \ge 0.02$) demonstrates that calibration-aware routing provides an advantage over topological routing **under the tested hardware conditions and subgraphs**.
2. **Limits of Generalizability:** This experiment does **not** prove universal compiler superiority across all possible QPUs, full-processor widths (e.g. 156 qubits), or disparate calibration conditions.
3. **Exploratory Label:** If cross-workload variance obscures significance ($p \ge 0.05$), the study must be reported as exploratory, providing an empirical variance baseline for future large-scale multi-QPU designs.

**Gate 5 Verdict:** **PASS**. Limitations in sample size and generalizability are quantitatively bounded and preregistered.

---

## 7. Gate 6: Backend Readiness & Payload Safeguards

### 7.1 Backend Identity & Live Status:
A live query was executed on the IBM Quantum Runtime API immediately prior to this report:
- **Target Backend:** `ibm_marrakesh` (Physical QPU, Heron r2 architecture)
- **Status:** **Operational** (`operational = True`)
- **Queue Depth:** **0 pending jobs**
- **Qubit Count:** 156 physical qubits
- **Target Basis Gates:** `cz`, `rz`, `sx`, `x`, `measure` (100% compatible with compiled circuits)

### 7.2 Calibration Snapshot Integrity:
- **Original Frozen Snapshot:** Saved in `audit/phase6_hardware/backend_and_calibration_snapshot.json` (SHA-256: `e32385a92110e650cdfd1cb624d7bbe0e597648e5758471074135c6ca57e8ad2`).
- **Refreshed Snapshot:** Captured and preserved in `audit/phase6_hardware/controlled_routing/refreshed_calibration_snapshot.json` (SHA-256: `faabc9b901a7799c8ce5302e15035fa27b57eaddf585256950ee654c7358b4f4`).
- **Drift Audit on Active Qubits:** Mean $T_1$ drift across the 10 active qubits is $0.0\%$; mean readout error drifted moderately (e.g. Q6: $0.32\% \to 1.46\%$, Q17: $2.15\% \to 6.02\%$), within normal intra-day physical bounds. The interleaved batch execution schedule guarantees balanced exposure across arms.

### 7.3 Payload Size & Budget Verification:
- **Circuit Payload:** Exactly **36 compiled circuits** (12 units $\times$ 3 arms).
- **Nominal Shots per Circuit:** 1,024 shots.
- **Total Authorized Shot Budget:** $36 \times 1,024 = \mathbf{36,864 \text{ shots}}$.
- **Job Structure:** Exactly **1 batched job** via `SamplerV2`.
- **Anti-Duplicate Safeguard:** `run_controlled_hardware_experiment.py` verifies the absence of `hardware_job_manifest_controlled.csv` before dispatching, preventing accidental duplicate submission.

**Gate 6 Verdict:** **PASS**. Backend operational status, compatibility, snapshot archiving, and budget safeguards are fully verified.

---

## 8. Final Gate Recommendation

### Final Determination: **READY FOR EXPLICIT EXECUTION AUTHORIZATION**

All 6 pre-dispatch integrity gates have been audited and passed without reservation. The experimental protocol strictly decouples placement from routing, adheres to non-parametric paired inference without pseudoreplication, bounds statistical claims, and verifies physical hardware target readiness.

```
========================================================================================
                              PHASE 6B INTEGRITY AUDIT GATE
========================================================================================
  Gate 1: Intervention Isolation (Arm B vs Arm C) ..................... [ PASS ]
  Gate 2: Physical Coupling & Connectedness ............................ [ PASS ]
  Gate 3: Statistical Experimental Unit & Clustering .................. [ PASS ]
  Gate 4: Endpoint & Directional Hypotheses ............................ [ PASS ]
  Gate 5: Statistical Power & Precision Limits ......................... [ PASS ]
  Gate 6: Physical Backend Target & Payload Safeguards ................. [ PASS ]
----------------------------------------------------------------------------------------
  FINAL DETERMINATION: READY FOR AUTHORIZATION
  EXECUTION STATUS:    PAUSED (AWAITING EXPLICIT USER AUTHORIZATION)
========================================================================================
```

> [!IMPORTANT]
> **Governance Notice:** This audit does **not** constitute execution authorization. No hardware jobs were submitted, queued, or scheduled. To proceed with execution on IBM `ibm_marrakesh` (36 circuits, 36,864 shots total), please issue explicit execution authorization.
