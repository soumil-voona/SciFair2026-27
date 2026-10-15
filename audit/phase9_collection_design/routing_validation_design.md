# Phase 9: Decoupled Routing and Compilation Validation Design

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Calibration Forecasting and Adaptive Compilation  
**Deliverable:** `audit/phase9_collection_design/routing_validation_design.md`  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Date:** October 12, 2026  
**Status:** **EXPERIMENTAL DESIGN COMPLETE — GOVERNANCE AND METHODOLOGICAL DECOUPLING SPECIFIED**

---

## 1. Executive Rationale: The Fallacy of Transitive Success

A critical methodological vulnerability identified in earlier project phases was the assumption of **transitive utility**:
$$\text{If Model Forecasts Telemetry Well} \implies \text{Compiler Makes Better Decisions} \implies \text{Circuit Runs with Higher Fidelity}$$

### Why This Implication Fails in Superconducting Quantum Processors:
1. **The SWAP Penalty Paradox:** On physical heavy-hex superconducting architectures (such as IBM Heron r2), two-qubit connectivity is sparse (average degree $\approx 2.3$). Each logical two-qubit operation between non-adjacent qubits requires physical SWAP routing. On Heron, every SWAP decomposes into **exactly 3 native CZ gates**:
   $$\text{Infidelity Per SWAP} \approx 1 - (1 - \epsilon_{\text{CZ}})^3 \approx 3 \times \epsilon_{\text{CZ}} \approx 1.5\%\text{--}3.0\%$$
   If a predictive model accurately forecasts that qubit $q_A$ will experience a minor $T_1$ degradation from $150\,\mu\text{s}$ to $120\,\mu\text{s}$ (a decoherence penalty of $\approx 0.05\%$ per gate), a naive calibration-aware router will detour around $q_A$. If that detour requires just **one additional SWAP gate**, it injects 3 extra CZ gates, inflicting an entangling loss of $\approx 2.0\%$. **The accurate forecast causes a net physical degradation of nearly 40x the predicted noise savings.**
2. **Topological Invariance:** On linear subgraphs, symmetric star topologies, or small algorithmic units (e.g., 2-to-3 qubit subcircuits), there may exist only one valid embedding or shortest path. In such regimes, even wildly varying calibration predictions produce **identical routing decisions** ($\text{Arm B} \equiv \text{Arm C}$).
3. **Rigorous Separation Mandate:**
   To maintain absolute scientific integrity, the research program formally decouples validation into **three independent, non-transitive tiers**. Success at Tier 1 does not imply success at Tier 2, and success at Tier 2 does not imply success at Tier 3.

---

## 2. The Three-Tier Decoupled Evaluation Framework

```
┌──────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                THREE-TIER SCIENTIFIC VALIDATION FRAMEWORK                        │
├─────────────────────────┬──────────────────────────────────┬─────────────────────────────────────┤
│ Validation Tier         │ Core Scientific Question         │ Evaluated Output / Endpoint         │
├─────────────────────────┼──────────────────────────────────┼─────────────────────────────────────┤
│ **TIER 1**              │ Does the model forecast future   │ Skill Score relative to LOCF        │
│ *Telemetry Forecasting* │ calibration telemetry better     │ (MAE and RMSE on $T_1, T_2,         │
│                         │ than persistence (LOCF)?         │ $\epsilon_{\text{RO}}, \epsilon_{\text{CZ}}$).           │
├─────────────────────────┼──────────────────────────────────┼─────────────────────────────────────┤
│ **TIER 2**              │ Do forecasted values alter the   │ Compilation Divergence:             │
│ *Compiler Intervention* │ compiler's physical layout and   │ Layout Jaccard distance, native CZ  │
│                         │ SWAP routing decisions?          │ gate delta, active coupler overlap. │
├─────────────────────────┼──────────────────────────────────┼─────────────────────────────────────┤
│ **TIER 3**              │ Do those altered compiler        │ Empirical Quantum Endpoint:         │
│ *Hardware Execution*    │ decisions improve physical       │ Parity fidelity, Hellinger distance,│
│                         │ execution on real QPUs?          │ or quantum state tomography.        │
└─────────────────────────┴──────────────────────────────────┴─────────────────────────────────────┘
```

---

## 3. Tier 1: Calibration Telemetry Forecasting Validation

- **Question:** Does $\mathcal{M}$ predict physical calibration parameters at future elapsed time $t_{\text{exec}} = t_0 + \Delta t$ with lower error than $\text{LOCF}$?
- **Treatment:** Predictions generated by the pre-registered model $\hat{y}_{\mathcal{M}}(t_{\text{exec}})$.
- **Control:** Persistence baseline $\hat{y}_{\text{LOCF}}(t_{\text{exec}}) = y(t_0)$.
- **Pre-registered Success Criteria:**
  1. Statistically significant error reduction ($p < 0.05$, paired Wilcoxon test on snapshot blocks).
  2. Minimum effect size: $\text{Skill Score} = 1 - \frac{\text{MAE}_{\mathcal{M}}}{\text{MAE}_{\text{LOCF}}} \ge 10\%$.
  3. No tail risk: $\text{RMSE}_{\mathcal{M}} \le 1.05 \times \text{RMSE}_{\text{LOCF}}$.
- **Gate Rule:** If Tier 1 fails, **the forecasting model is formally rejected**. Tier 3 hardware execution using model forecasts shall not be dispatched.

---

## 4. Tier 2: Compiler Decision Intervention Validation

Even if Tier 1 succeeds, one must prove that the forecast exerts a non-trivial causal influence on compilation output before spending hardware resources.

### 4.1 Four-Arm Comparative Compiler Framework
To isolate causal mechanisms, compilation shall run across four distinct arms starting from identical logical quantum circuits:

| Compiler Arm | Layout Strategy | Cost Function for SWAP Routing | Information State at Compile Time |
| :--- | :--- | :--- | :--- |
| **Arm A (IBM L3)** | Qiskit Level 3 Heuristic | VF2Layout + SABRE heuristic | IBM default transpiler target model |
| **Arm B (LOCF)** | Controlled Router | Decoherence cost weighted by $\hat{y}_{\text{LOCF}}(t_0)$ | Most recently published calibration |
| **Arm C (Blind Control)** | Controlled Router | Uniform topological weights ($1.0$) | Pure graph distance (hop count) |
| **Arm D (Forecast)** | Controlled Router | Decoherence cost weighted by $\hat{y}_{\mathcal{M}}(t_{\text{exec}})$ | Model forecast for scheduled execution time |

### 4.2 Divergence Metrics (Offline Verification)
Before hardware execution, evaluate compilation divergence on a benchmark suite of $M = 30$ representative circuits (2 to 12 qubits, varying depths):
1. **Layout Divergence (Jaccard Distance):**
   $$D_{\text{layout}}(\text{Arm D}, \text{Arm B}) = 1 - \frac{|Q_{\text{D}} \cap Q_{\text{B}}|}{|Q_{\text{D}} \cup Q_{\text{B}}|}$$
   where $Q_{\text{Arm}}$ is the set of physical qubits assigned to logical operands.
2. **Native CZ Count Delta:**
   $$\Delta N_{\text{CZ}} = N_{\text{CZ}}(\text{Arm D}) - N_{\text{CZ}}(\text{Arm B})$$
3. **Active Coupler Overlap:**
   $$\text{Overlap}_{\text{couplers}} = \frac{|E_{\text{D}} \cap E_{\text{B}}|}{|E_{\text{D}} \cup E_{\text{B}}|}$$
4. **Intervention Rate ($R_{\text{int}}$):**
   $$R_{\text{int}} = \frac{1}{M} \sum_{k=1}^{M} \mathbb{I}\left(\text{Circuit}_k(\text{Arm D}) \not\equiv \text{Circuit}_k(\text{Arm B})\right)$$

### 4.3 Tier 2 Gate Decision Rule
- If $R_{\text{int}} < 0.15$ (fewer than 15% of compiled circuits differ between Forecast and LOCF), compilation is insensitive to forecasted drift.
- **Verdict:** Proceeding to hardware execution is unmotivated because the treatment cannot produce differential physical effects.

---

## 5. Tier 3: Controlled Quantum Hardware Execution Experiment

If and only if Tier 1 and Tier 2 successfully pass their respective gates, a prospective hardware trial shall be scheduled.

### 5.1 Experimental Endpoints and Target Circuits
- **Target Processor:** `ibm_marrakesh` (156-qubit Heron r2).
- **Target Circuits:** 6 algorithmic families exhibiting branched routing choices:
  - 4-qubit GHZ State (entanglement and multi-qubit readout).
  - 5-qubit Linear Cluster State (coupler sequence sensitivity).
  - 6-qubit Quantum Fourier Transform (dense two-qubit interaction graph).
  - 4-qubit Bernstein-Vazirani (oracle routing).
  - 6-qubit Grover Search iteration (multi-controlled gate decomposition).
  - 8-qubit Random Clifford sequence (depth and accumulation benchmark).
- **Physical Endpoints:**
  1. **Primary Endpoint:** Experimental Output Hellinger Fidelity:
     $$F_{\text{Hell}}(P_{\text{noisy}}, P_{\text{ideal}}) = \left( \sum_{x} \sqrt{P_{\text{noisy}}(x) P_{\text{ideal}}(x)} \right)^2$$
  2. **Secondary Endpoint:** Parity / Ground-State Population (for GHZ and Cluster states):
     $$F_{\text{parity}} = P(|00\dots0\rangle) + P(|11\dots1\rangle)$$

### 5.2 Confound Mitigation: Interleaved Randomized Block Design
Temporal drift during the execution of a multi-circuit hardware job can introduce systemic bias if arms are executed sequentially.
- **Protocol:** Circuits from all four arms (A, B, C, D) across all circuit families shall be compiled and submitted within a **single batch job**, executed in pseudo-randomized interleaved order:
  $$\text{Queue Order: } \text{Circ}_1^C, \text{Circ}_1^D, \text{Circ}_1^B, \text{Circ}_1^A, \text{Circ}_2^B, \text{Circ}_2^D, \dots$$
- **Repetitions:** 8,192 shots per circuit, repeated across 3 distinct calibration epochs.

### 5.3 Formal Statistical Hypotheses

#### Primary Hardware Hypothesis (Forecast vs. Persistence):
Testing whether forecast-informed routing outperforms the mandatory persistence baseline:
$$H_0^{\text{Primary}}: \mathbb{E}[F_{\text{Hell}}(\text{Arm D}) - F_{\text{Hell}}(\text{Arm B})] \le 0$$
$$H_1^{\text{Primary}}: \mathbb{E}[F_{\text{Hell}}(\text{Arm D}) - F_{\text{Hell}}(\text{Arm B})] > 0$$
- Tested via one-sided paired Wilcoxon signed-rank test across circuits and epochs ($\alpha = 0.05$).

#### Secondary Hardware Hypothesis (Forecast vs. Calibration-Blind):
Testing whether calibration awareness improves on blind graph-distance routing:
$$H_0^{\text{Secondary}}: \mathbb{E}[F_{\text{Hell}}(\text{Arm D}) - F_{\text{Hell}}(\text{Arm C})] \le 0$$
$$H_1^{\text{Secondary}}: \mathbb{E}[F_{\text{Hell}}(\text{Arm D}) - F_{\text{Hell}}(\text{Arm C})] > 0$$

#### Reference Benchmark Comparison (Forecast vs. IBM Level 3):
Exploratory comparison against vendor default compiler:
$$\Delta_{\text{IBM}} = F_{\text{Hell}}(\text{Arm D}) - F_{\text{Hell}}(\text{Arm A})$$

---

## 6. Prohibited Claims and Audit Boundaries

1. **No Transitive Generalization:** Under no circumstances shall a publication claim that "Accurate ML Forecasting Enhances Quantum Computation" unless $H_1^{\text{Primary}}$ is empirically validated on real hardware at $p < 0.05$ with an effect size exceeding the experimental noise floor ($\Delta F \ge 0.02$).
2. **Negative Result Integrity:** If Tier 1 succeeds ($SS > 10\%$) but Tier 3 fails ($\Delta_{\text{D-B}} \le 0$), the project shall report the outcome transparently as evidence of the **SWAP Penalty Paradox in sparse transmon architectures**.
