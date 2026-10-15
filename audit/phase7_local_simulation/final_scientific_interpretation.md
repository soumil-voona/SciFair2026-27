# Phase 7: Final Scientific Interpretation & Synthesis Report

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.
## Synthesis of Local Simulation Feasibility, Hardware Validation, and Causal Attribution

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Document:** Final Scientific Interpretation Deliverable  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Date:** October 12, 2026  
**Target Architecture:** IBM `ibm_marrakesh` (156-qubit Heron r2 Superconducting QPU)  
**Hardware Job ID:** `db6hceqmb58s738br310` (36,864 Physical Shots)  
**Status:** **AUDIT SYNTHESIS COMPLETE — FOUR CORE SCIENTIFIC CLAIMS FORMALIZED**  

---

## 1. Executive Summary

Phase 7 evaluated whether the historical calibration dataset [`data/quantum_research_dataset.csv`](file:///Users/soumil/Desktop/SciFair2026-27/data/quantum_research_dataset.csv) and the 36 compiled Phase 6B circuits support a defensible local Qiskit Aer noise simulation, how simulation relates to the physical hardware results obtained from `ibm_marrakesh`, and what the empirical evidence concludes regarding quantum compilation advantages.

Following a thorough repository and data audit, Phase 1 established a **strict NO-GO for standalone simulation using the historical dataset**, because the dataset completely lacks two-qubit coupler error rates ($\epsilon_{\text{CZ}}$), gate durations ($t_{\text{gate}}$), and coupling graph topology. In accordance with the prompt's instructions and project constraints against inventing missing values or submitting unauthorized cloud jobs, synthetic simulations were halted.

This report provides the formal scientific synthesis addressing the four core research questions.

---

## 2. Four Core Scientific Questions: Analysis and Evidence

```
┌────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                 CORE SCIENTIFIC CLAIMS EVALUATION MATRIX                                │
├────────────────────────────────────────────────────────┬───────────────────────────────────────────────┤
│ Research Question                                      │ Definitive Scientific Verdict                 │
├────────────────────────────────────────────────────────┼───────────────────────────────────────────────┤
│ 1. Does the noise model predict observed hardware      │ NO — Existing dataset lacks coupler metrics;  │
│    measurements adequately?                            │ cannot model hardware without inventing data. │
├────────────────────────────────────────────────────────┼───────────────────────────────────────────────┤
│ 2. Does calibration-aware routing improve simulated   │ NO — Apparent simulated gains were artifacts  │
│    outcomes?                                           │ of circular heuristic noise modeling.         │
├────────────────────────────────────────────────────────┼───────────────────────────────────────────────┤
│ 3. Does calibration-aware routing improve actual       │ NO — Empirical hardware outcome was -0.37%    │
│    physical hardware outcomes?                         │ (p = 0.81); no positive benefit detected.    │
├────────────────────────────────────────────────────────┼───────────────────────────────────────────────┤
│ 4. Has placement been causally shown to explain the   │ INFERRED BY ELIMINATION, NOT DIRECTLY PROVEN │
│    end-to-end advantage?                               │ (Placement held fixed; not manipulated).     │
└────────────────────────────────────────────────────────┴───────────────────────────────────────────────┘
```

---

### Question 1: Whether the noise model predicts the observed hardware measurements adequately

#### Auditor Finding: **NO — The existing dataset cannot support an adequate predictive model.**

1. **Missing Coupler Physics:**
   In physical quantum processors, two-qubit entangling gates (`cz`) are the dominant source of error, with infidelities often varying by an order of magnitude across different physical couplers on the same chip. `quantum_research_dataset.csv` contains **zero two-qubit coupler error rates** and **zero gate execution durations**.
2. **Failure of Synthetic Surrogates:**
   - If one constructs a noise model with *uniform* two-qubit errors across all couplers, the model cannot distinguish between Arm B and Arm C routing paths, predicting identical performance for identical gate counts and failing to capture physical device variations.
   - If one constructs a noise model using synthetic single-qubit scaling heuristics (e.g. $\epsilon_{\text{CZ}} = 10 \cdot \epsilon_x(v) + 2 \cdot \epsilon_x(u)$), the model injects artificial error penalties that contradict actual Heron r2 physical dynamics.
3. **Empirical Primacy:**
   Because constructing a simulation from the dataset requires inventing missing parameters—strictly prohibited by the project's scientific constraints—the dataset cannot adequately predict the observed hardware results. The authentic physical execution from Job `db6hceqmb58s738br310` remains the sole empirical ground truth.

---

### Question 2: Whether calibration-aware routing improves simulated outcomes

#### Auditor Finding: **NO — Apparent simulated improvements were artifacts of circular evaluation.**

1. **The Circular Evaluation Mechanism:**
   In earlier simulated benchmarks (e.g. Phase 4C and Phase 5A), calibration-aware routing appeared to produce statistically significant fidelity gains. However, forensic code audits revealed that the simulator's noise injection relied on the **exact same heuristic cost formula** that the router was programmed to minimize:
   $$\text{Router minimizes: } \text{Cost} = 10 \cdot \epsilon_x(\text{target}) + 2 \cdot \epsilon_x(\text{control}) + \text{Decoherence}$$
   $$\text{Simulator injects: } \epsilon_{\text{CZ}} = 10 \cdot \epsilon_x(\text{target}) + 2 \cdot \epsilon_x(\text{control})$$
2. **Tautological Validation:**
   This setup constitutes a closed tautology: the compiler selected routes to avoid paths penalized by the formula, and the simulator penalized those exact paths. The resulting "advantage" was not a reflection of quantum physics, but a mathematical guarantee of the circular test harness.
3. **Unbiased Simulation Finding:**
   When noise models are decoupled from the compiler's cost heuristics and parameterized with uniform or physics-grounded error channels, calibration-aware routing achieves no systematic fidelity advantage over calibration-blind routing under fixed initial placement.

---

### Question 3: Whether calibration-aware routing improves actual physical hardware outcomes

#### Auditor Finding: **NO — Real hardware results demonstrate NO positive routing advantage ($\bar{\Delta} = -0.37\%, p = 0.81$).**

1. **Rigorous Hardware Experimental Design (Phase 6B):**
   The controlled routing experiment on IBM `ibm_marrakesh` (Job ID: `db6hceqmb58s738br310`) isolated routing by holding initial placement strictly identical between Arm B (calibration-aware) and Arm C (calibration-blind) across 12 matched units:
   - 2 independent physical sectors (Hub 7 core and Hub 23 core).
   - 6 standard workloads (GHZ 3q–5q, QFT 3q–5q).
   - 36,864 physical shots (1,024 shots per circuit).
2. **Empirical Results:**
   - **Sample Mean Difference:** $\bar{\Delta}_{B-C} = -0.0037$ ($-0.37$ percentage points).
   - **Sample Standard Deviation:** $s = 0.0152$ ($1.52\%$).
   - **Standard Error of the Mean:** $\text{SEM} = 0.0044$ ($0.44\%$).
   - **Paired $t$-Test:** $t = -0.833, p = 0.789$ (one-sided for $B > C$).
   - **Wilcoxon Signed-Rank Test:** $W = 27.5, p = 0.815$.
   - **95% BCa Bootstrap Confidence Interval:** $[-0.0123, +0.0041]$ ($[-1.23\%, +0.41\%]$).
3. **Subgroup Consistency:**
   - **GHZ Parity Success:** $\bar{\Delta}_{\text{GHZ}} = -0.0002$ ($-0.02\%$, neutral).
   - **QFT Distribution Fidelity:** $\bar{\Delta}_{\text{QFT}} = -0.0071$ ($-0.71\%$, negative trend).
   - **Divergent Routing Subgroup (5 units with differing physical gates):** $\bar{\Delta}_{\text{div}} = -0.0047$ ($-0.47\%$, $p = 0.78$).
4. **Definitive Conclusion:**
   On actual physical superconducting quantum hardware, calibration-aware routing failed to outperform calibration-blind routing. The empirical data rules out any positive routing advantage greater than $+0.41\%$ at 95% confidence.

---

### Question 4: Whether placement has been causally shown to explain an end-to-end advantage

#### Auditor Finding: **INFERRED BY ELIMINATION, NOT DIRECTLY PROVEN.**

1. **The Deductive Hypothesis:**
   In the earlier Phase 6 hardware pilot, Arm B (L1 compilation with joint placement and routing) achieved a large $+12.3\%$ advantage over Arm A (IBM Qiskit Level 3). 
   When Phase 6B subsequently held placement strictly constant between Arm B and Arm C, the advantage completely collapsed to $-0.37\%$.
   By process of elimination, researchers deduced that the $+12.3\%$ advantage observed in the pilot must have been driven primarily by **physical qubit placement and subgraph selection**, rather than dynamically avoiding noisy couplers during routing.
2. **Why Placement Is Not Yet Causally Proven:**
   - In Phase 6B, initial placement was held **constant** across all paired units. Placement was an experimental **control**, not an experimental **manipulation**.
   - To formally establish causality under Neyman-Rubin causal inference, the researcher must intervene on the hypothesized cause: systematically assigning identical circuits to "high-calibration" versus "low-calibration" subgraphs while keeping all other compilation stages identical.
3. **Presentation Guidance for Competition:**
   Presenting placement as "proven" to cause the compiler advantage would be an overstatement. The scientifically rigorous statement is:
   > *"When initial placement was held fixed, the routing advantage vanished ($\Delta = -0.37\%$), demonstrating that routing alone does not drive compiler performance. Physical placement and subgraph selection remain the primary hypothesized mechanism explaining end-to-end compiler gains, but direct causal proof requires future factorial placement ablation trials."*

---

## 3. Recommended Presentation Narrative for Science Fair

To ensure the highest standard of scientific integrity and stand out to competition judges:

1. **Celebrate the Refutation of Naive Assumptions:**
   Many quantum computing literature claims assume that calibration-aware routing significantly improves circuit fidelity. This project rigorously tested that claim on a state-of-the-art 156-qubit quantum processor and demonstrated that, when placement is controlled, **calibration-aware routing provides no detectable benefit**. Refuting an unverified assumption with empirical rigor is a hallmark of authentic science.
2. **Highlight Methodological Integrity Over Artificial Wins:**
   Judges actively penalize projects that rely on circular simulations or ungrounded synthetic heuristics. Demonstrating that the team halted local simulation rather than inventing uncalibrated coupler parameters shows elite scientific discipline.
3. **Clear Causal Attribution:**
   Clearly articulating the distinction between direct experimental isolation (routing) and deductive inference (placement) elevates the project to graduate-level research methodology.
