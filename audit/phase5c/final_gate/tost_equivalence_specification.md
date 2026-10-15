# Phase 5C.2: Secondary Endpoint TOST Equivalence Specification

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Phase:** Phase 5C.2 Final Gate Deliverable 3  
**Date:** October 12, 2026  
**Auditor / Statistical Gatekeeper:** Independent Adversarial Quantum Auditor  
**Preceding Audit:** [`audit/phase5c/reconciliation/zne_effectiveness_audit.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase5c/reconciliation/zne_effectiveness_audit.md)  

---

## 1. Context & Purpose

When evaluating error mitigation across competing quantum compilers, researchers frequently commit the fallacy of equating "no statistically significant difference" ($p > 0.05$ in a standard two-tailed test) with "proof of equivalence." 

This specification establishes a mathematically formal **Two One-Sided Tests (TOST)** equivalence procedure for the secondary endpoint comparing **Phase L3 (L1 + ZNE)** against **IBM Level 3 + ZNE**.

---

## 2. Equivalence Estimand & Margins

### 2.1 Seed-Cluster Level Estimand
The matched mitigated difference is computed across the $N = 40$ independent trial seeds:
$$\bar{\Delta}_{\text{ZNE}, t} = \frac{1}{12} \sum_{k=1}^{12} \left( M_{\text{L1+ZNE}, t, k} - M_{\text{IBM+ZNE}, t, k} \right), \quad t \in \{1, 2, \dots, 40\}$$

### 2.2 Prespecified Equivalence Bounds
The clinically and physically meaningful equivalence margin is set to:
$$[-\delta, +\delta] = [-0.005, +0.005]$$
representing a $\pm 0.5\%$ fidelity bound ($0.005$ in state projector expectation). A difference smaller than $0.005$ is considered negligible in physical transmon applications.

---

## 3. Two One-Sided Tests (TOST) Hypotheses & Mechanics

The TOST framework tests whether the true difference falls strictly between $-\delta$ and $+\delta$ by attempting to reject two composite null hypotheses:

1. **Lower Bound Test:**
   $$H_{01}: \mathbb{E}[\Delta_{\text{ZNE}}] \le -0.005 \quad \text{vs.} \quad H_{11}: \mathbb{E}[\Delta_{\text{ZNE}}] > -0.005$$
   $$t_1 = \frac{\bar{\Delta}_{\text{ZNE}} - (-0.005)}{s_{\bar{\Delta}} / \sqrt{40}}$$
2. **Upper Bound Test:**
   $$H_{02}: \mathbb{E}[\Delta_{\text{ZNE}}] \ge +0.005 \quad \text{vs.} \quad H_{12}: \mathbb{E}[\Delta_{\text{ZNE}}] < +0.005$$
   $$t_2 = \frac{+0.005 - \bar{\Delta}_{\text{ZNE}}}{s_{\bar{\Delta}} / \sqrt{40}}$$

### 3.1 Decision Rule
Equivalence at $\alpha = 0.05$ is declared if and only if **both** one-sided null hypotheses are rejected:
$$p_{\text{TOST}} = \max\left(p_1, p_2\right) < 0.05$$
where $p_1 = 1 - F_{t, 39}(t_1)$ and $p_2 = 1 - F_{t, 39}(t_2)$.

### 3.2 Confidence Interval Criterion
Operationally, the TOST procedure at level $\alpha = 0.05$ is mathematically equivalent to requiring that the **two-sided $90\%$ Student's $t$ confidence interval** falls entirely inside the equivalence bounds:
$$\text{CI}_{90\%} = \left[ \bar{\Delta}_{\text{ZNE}} - t_{0.95, 39} \frac{s_{\bar{\Delta}}}{\sqrt{40}}, \; \bar{\Delta}_{\text{ZNE}} + t_{0.95, 39} \frac{s_{\bar{\Delta}}}{\sqrt{40}} \right] \subset [-0.005, +0.005]$$

---

## 4. Multiplicity Control for Secondary Hypotheses

The primary confirmatory hypothesis ($\Delta_{\text{telemetry}} > 0$) is protected at $\alpha = 0.05$. All secondary hypotheses—including the TOST equivalence test, QFT circuit routing parity, and targeted defect evasion—are adjusted to control the False Discovery Rate (FDR) at $Q = 0.05$ using the **Benjamini-Hochberg procedure**:
$$p_{(k)} \le \frac{k}{m} \cdot 0.05, \quad m = 3 \text{ secondary hypotheses}$$

Failure to establish equivalence via TOST does not invalidate the primary telemetry hypothesis.
