# Phase 5C.3: Final Scientific Gate Decision & Reporting Integrity Sign-Off

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Phase:** Phase 5C.3 Final Audit Deliverable 4  
**Date:** October 12, 2026  
**Auditor:** Independent Adversarial Statistical Auditor  
**Associated Artifacts:**  
- Primary Dataset: [`audit/confirmatory/confirmatory_benchmark_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/confirmatory/confirmatory_benchmark_results.csv)  
- Reproduced Cluster Dataset: [`audit/phase5c/final_audit/reproduced_cluster_statistics.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/final_audit/reproduced_cluster_statistics.csv)  
- Independent Reproduction: [`audit/phase5c/final_audit/independent_reproduction.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/final_audit/independent_reproduction.md)  
- Secondary Endpoint Audit: [`audit/phase5c/final_audit/secondary_endpoint_audit.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/final_audit/secondary_endpoint_audit.md)  
- Power Claim Audit: [`audit/phase5c/final_audit/power_claim_audit.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/final_audit/power_claim_audit.md)  

---

## 1. Formal Classification of Material Scientific Claims

In accordance with rigorous statistical audit standards, every material empirical claim from the Phase 5C.2 confirmatory benchmark has been audited against the raw $480$-row dataset and independent cluster statistics ($N = 40$).

```
+---------------------------------------------------------------------------------------------------------------+
|                               AUDIT CLASSIFICATION OF MATERIAL RESEARCH CLAIMS                                 |
+--------------------------+-----------------------+-------------------+----------------------------------------+
| Research Claim           | Empirical Metric      | Audit Verdict     | Scientific Rationale                   |
+--------------------------+-----------------------+-------------------+----------------------------------------+
| 1. Dynamic Telemetry     | Delta = +3.33% ± 2.80%| VERIFIED          | Statistically significant (p = 2.16e-9)|
|    Protection Gain       | t = 7.5100, dz = 1.187|                   | 100% win rate across 40 seeds.         |
+--------------------------+-----------------------+-------------------+----------------------------------------+
| 2. ZNE Equivalence       | Diff = +0.04% ± 0.05% | VERIFIED          | 90% CI [+0.00028, +0.00057] strictly   |
|    (L1+ZNE vs IBM+ZNE)   | TOST p < 1.0e-15      |                   | inside [-0.005, +0.005] margin.        |
+--------------------------+-----------------------+-------------------+----------------------------------------+
| 3. Targeted Defect Evade | t = 0.6622, p = 0.5088| UNSUPPORTED /     | Absence of evidence is not parity;     |
|    "Parity Confirmed"    | (cl: t=0.80, p=0.426) | OVERTURNED        | no equivalence margin prespecified.    |
+--------------------------+-----------------------+-------------------+----------------------------------------+
| 4. Complex QFT Routing   | Row Win Rate: 44.2%   | VERIFIED WITH     | 106/240 rows won, but IBM holds small  |
|    Competitive Parity    | Cluster diff = -0.82% | QUALIFICATION     | statistically significant mean lead.   |
+--------------------------+-----------------------+-------------------+----------------------------------------+
| 5. Unmitigated Compiler  | IBM: 0.9514 vs 0.9426 | VERIFIED          | IBM leads overall on compact circuits  |
|    Overall Baseline      | diff = -0.0088 (p<1e-13)                   | (GHZ depth 7 / 3 CX vs 10 / 6 CX).     |
+--------------------------+-----------------------+-------------------+----------------------------------------+
| 6. Historical "IBM 10%   | Historical Showcase   | RETRACTED         | Measurement wire permutation error     |
|    Crash Rate" Claims    | Pipeline              | PERMANENTLY       | identified in Phase 5A and repaired.   |
+--------------------------+-----------------------+-------------------+----------------------------------------+
```

---

## 2. Separation of Core Scientific Questions

To maintain scientific integrity, researchers and presentation materials must explicitly distinguish between three separate empirical questions:

### Question 1: Does calibration-aware routing protect against transmon failure bursts?
- **Answer:** **YES (DECISIVELY PROVEN).**
- **Evidence:** Comparing the calibration-aware L1 router directly against the identical unweighted ablation router on identical perturbed graphs isolates the causal effect of telemetry integration. Calibration awareness yields a $+3.33\% \pm 2.80\%$ fidelity gain ($t = 7.5100, p = 2.16 \times 10^{-9}$), outperforming ablation in $100\%$ ($40/40$) of seed clusters.

### Question 2: Does L1 outperform IBM Level 3 in unmitigated baseline fidelity?
- **Answer:** **NO (IBM LEADS ON AVERAGE BY $0.88\%$).**
- **Evidence:** Across the full $480$-trial benchmark, IBM Level 3 achieves $0.9514 \pm 0.0298$ compared to $0.9426 \pm 0.0315$ for L1 ($t = -11.9103, p = 1.45 \times 10^{-14}$). IBM's advantage is concentrated in compact circuits (GHZ), where IBM's SABRE pass synthesizes native circuits with only 3 CX gates, whereas L1 inserts 1 SWAP (6 CX gates). On multi-hop QFT circuits, L1 is highly competitive, winning $44.2\%$ of trials outright, though IBM retains a modest $0.82\%$ average lead.

### Question 3: Are the two compiler pipelines equivalent after ZNE?
- **Answer:** **YES (EQUIVALENCE PROVEN UNDER TOST).**
- **Evidence:** Both compilers, when paired with the Prespecified Constrained Monotonic Exponential ZNE engine, reach $> 99.6\%$ average fidelity. The matched cluster-level difference is $+0.04\% \pm 0.05\%$, and its two-sided $90\%$ confidence interval $[+0.000285, +0.000574]$ falls entirely within the physical equivalence margin of $[-0.005, +0.005]$ ($p_{\text{TOST}} < 10^{-15}$).

---

## 3. Mandatory Platform & Simulation Statement

All presentation boards, publications, abstracts, and lab notebooks must include the following platform statement verbatim:

> **Mandatory Platform Statement:**  
> *"All experiments were conducted on an idealized 12x13 2D Cartesian grid emulator (156 qubits) driven by transmon calibration drift telemetry, NOT physical IBM hardware and NOT an IBM heavy-hex processor."*

### Scientific Boundaries:
- No claims of physical dilution refrigerator validation are permitted.
- No claims of universal compiler superiority are permitted.
- Findings are causally bounded to the transmon drift parameters, noise models, and Cartesian grid topologies evaluated.

---

## 4. Required Reporting Corrections for Project Presentations

1. **Deprecate "Parity Confirmed" for Targeted Defects:**  
   Replace all claims of "Targeted Defect Evade Parity Confirmed ($p = 0.5088$)" with "No statistically significant difference detected between compilers on targeted custom defects (inconclusive)."
2. **Contextualize QFT Performance:**  
   When highlighting the $44.2\%$ QFT win rate, prominently report alongside it the cluster-level paired difference showing IBM's $0.82\%$ average lead ($p = 1.79 \times 10^{-6}$).
3. **Clarify Uncertainty Notation:**  
   Explicitly label all uncertainty intervals as standard deviation ($\text{Mean} \pm \text{SD}$) or standard error ($\text{SEM}$), rather than ambiguous $\pm$ notations.
4. **Clarify Missing-Data Policy:**  
   Adopt the formal Complete-Cluster Protocol and confirm that 0 observations were missing in the confirmatory benchmark.

---

## 5. Final Gate Sign-Off

### **FINAL AUDIT DECISION: SCIENTIFIC GATE CLOSED (PASS)**

The confirmatory benchmark results have been independently reproduced with mathematical precision. The core primary hypothesis—that calibration-aware dynamic routing provides statistically significant protection against hardware failure bursts—is decisively confirmed ($p = 2.16 \times 10^{-9}$, Cohen's $d_z = 1.187$). Secondary equivalence under ZNE is formally confirmed under TOST ($p < 10^{-15}$). 

With all historical reporting errors corrected, all unmitigated compiler trade-offs transparently contextualized, and the simulation platform clearly disclaimed, the SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase meets the highest standards of scientific rigor.
