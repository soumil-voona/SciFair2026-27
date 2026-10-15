# Phase 6B: Endpoint Definition & Dependence Structure Audit

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.
## Evaluating Multi-Family Aggregation, Clustering, and Statistical Dependence

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Document:** Deliverable 3 — Endpoint & Dependence Structure Audit  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Audit Date:** October 12, 2026  
**Target Hardware:** IBM `ibm_marrakesh` (156-qubit Heron r2 Target)  
**Status:** **AUDIT COMPLETE — LIMITATIONS CLASSIFIED & FORMAL SENSITIVITY CONDUCTED**  

---

## 1. Audit of the Primary Endpoint Definition

### 1.1 The Multi-Family Aggregation Question:
In the Phase 6B preregistration and execution report, the primary pooled estimand was defined as:
$$\bar{\Delta}_{B-C} = \frac{1}{12} \sum_{i=1}^{12} \left( Y_i(B) - Y_i(C) \right)$$
where $Y_i \in \{P_{\text{GHZ}}, F_{\text{QFT}}\}$.

#### Methodological Critique:
1. **Physical Non-Equivalence of Metrics:**
   - **GHZ Computational Parity ($P_{\text{GHZ}}$):** Measures 2-state global phase coherence in the computational basis ($N(0^n) + N(1^n)$). It is extremely sensitive to bit flips and global phase damping across all $n$ qubits.
   - **QFT Distribution Fidelity ($F_{\text{QFT}}$):** Measures the Bhattacharyya overlap against an ideal uniform distribution ($p(x) = 1/2^n$). Because the QFT state on $|0^n\rangle$ is an equal superposition across all $2^n$ states, high-order phase angles cancel, giving it a baseline fidelity close to $1.00$ even under moderate depolarizing noise.
2. **Variance Heterogeneity:**
   - The sample standard deviation of GHZ deltas is $s_{\text{GHZ}} = 0.0175$, with individual values ranging from $-0.0215$ to $+0.0195$.
   - The sample standard deviation of QFT deltas is $s_{\text{QFT}} = 0.0132$, with individual values ranging from $-0.0324$ to $+0.0043$.
3. **Preregistration Compliance:**
   - Combining the metrics into a single pooled test was preregistered in Section 2 and Section 7 of the Statistical Analysis Plan (`statistical_analysis_plan.md`).
   - However, the preregistration also explicitly mandated family-specific evaluations as secondary confirmatory contrasts.
4. **Audit Classification:** **LIMITATION**. Pooling $P_{\text{GHZ}}$ and $F_{\text{QFT}}$ creates a unitless composite score, but family-stratified reporting is scientifically required.

---

## 2. Disaggregated Family-Specific Analysis

To ensure complete scientific integrity, we report the two workload families separately:

### 2.1 GHZ Entanglement Family ($N = 6$ units):
- **Workloads:** `ghz_3q`, `ghz_4q`, `ghz_5q` across Sector 1 Alpha and Sector 2 Beta.
- **Sample Mean Difference:**
  $$\bar{\Delta}_{B-C, \text{GHZ}} = \mathbf{-0.00016 \pm 0.00714 \quad (-0.02\%)}$$
- **Sample SD:** $s = 0.01749 \quad (1.75\%)$
- **Paired Student's t-Test:** $t = -0.023, \quad p_{\text{1-sided}} = 0.5087, \quad p_{\text{2-sided}} = 0.9827$
- **Wilcoxon Signed-Rank Test (One-Sided):** $W = 9.5, \quad \mathbf{p = 0.5938}$
- **Arm B vs Arm A (IBM L3 Fixed):** $\bar{\Delta}_{B-A} = +0.00746 \pm 0.00624 \quad (p = 0.2031)$
- **Finding:** In the GHZ family, Arm B and Arm C are indistinguishable ($\bar{\Delta} = -0.02\%, p = 0.59$). Calibration-aware routing provides no detectable parity advantage.

### 2.2 QFT Phase Interference Family ($N = 6$ units):
- **Workloads:** `qft_3q`, `qft_4q`, `qft_5q` across Sector 1 Alpha and Sector 2 Beta.
- **Sample Mean Difference:**
  $$\bar{\Delta}_{B-C, \text{QFT}} = \mathbf{-0.00714 \pm 0.00537 \quad (-0.71\%)}$$
- **Sample SD:** $s = 0.01315 \quad (1.32\%)$
- **Paired Student's t-Test:** $t = -1.330, \quad p_{\text{1-sided}} = 0.8796, \quad p_{\text{2-sided}} = 0.2409$
- **Wilcoxon Signed-Rank Test (One-Sided):** $W = 4.0, \quad \mathbf{p = 0.9219}$
- **Arm B vs Arm A (IBM L3 Fixed):** $\bar{\Delta}_{B-A} = -0.00408 \pm 0.00322 \quad (p = 0.8438)$
- **Finding:** In the QFT family, Arm B is on average **$0.71\%$ worse** than Arm C, because the calibration router inserted longer SWAP paths to detour around noisy couplers, accumulating extra decoherence that degraded distribution fidelity.

---

## 3. Experimental Unit & Dependence Structure Audit

### 3.1 The Factorial Block Structure:
The 12 units are not 12 independent draws from an infinite population of quantum circuits. They are structured as a **$2 \times 6$ factorial design**:
- **Factor 1 (Sector):** Sector 1 Alpha (Hub 7 core) vs Sector 2 Beta (Hub 23 core).
- **Factor 2 (Workload):** GHZ-3, GHZ-4, GHZ-5, QFT-3, QFT-4, QFT-5.

```
Sector 1 Alpha: [ghz_3q], [ghz_4q], [ghz_5q], [qft_3q], [qft_4q], [qft_5q]  (N = 6)
Sector 2 Beta:  [ghz_3q], [ghz_4q], [ghz_5q], [qft_3q], [qft_4q], [qft_5q]  (N = 6)
```

### 3.2 Evaluation of Independence Assumptions:
1. **Sector Clustering:**
   - Units in Sector 1 share the physical hardware noise of qubits `[7, 6, 8, 17, 5]`.
   - Units in Sector 2 share the physical hardware noise of qubits `[23, 16, 22, 24, 3]`.
   - Sector 1 Mean $\Delta_{B-C}$: $\mathbf{-0.0004 \pm 0.0050}$ ($p = 0.5781$).
   - Sector 2 Mean $\Delta_{B-C}$: $\mathbf{-0.0069 \pm 0.0074}$ ($p = 0.8594$).
2. **Workload DAG Clustering:**
   - Each logical circuit DAG is evaluated twice (once in Sector 1, once in Sector 2).
   - This creates paired correlation between Sector 1 and Sector 2 for the same workload.
3. **Defense of the Paired Difference Metric:**
   - By taking the within-unit paired difference $D_{i,j} = Y_{i,j}(B) - Y_{i,j}(C)$ for workload $i$ and sector $j$, the common sector noise baseline and common workload complexity baseline are subtracted out:
     $$Y_{i,j}(\text{Arm}) = \mu + \alpha_i + \beta_j + \tau_{\text{Arm}} + \epsilon_{i,j}$$
     $$D_{i,j} = Y_{i,j}(B) - Y_{i,j}(C) = (\tau_B - \tau_C) + (\epsilon_{i,j,B} - \epsilon_{i,j,C})$$
   - Thus, pairing controls for unit-level main effects.

### 3.3 Linear Mixed-Effects Sensitivity Model:
We estimated an ordinary least squares / mixed regression model on $D_i$:
$$D_i = \beta_0 + \beta_{\text{QFT}} \cdot \mathbb{I}(\text{Family} = \text{QFT}) + \beta_{\text{Beta}} \cdot \mathbb{I}(\text{Sector} = \text{Beta}) + e_i$$

| Parameter | Coefficient | Standard Error | $t$-statistic | $p$-value ($> |t|$) | 95% Confidence Interval |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Intercept ($\beta_0$)** | $+0.0031$ | $0.0080$ | $+0.386$ | $0.709$ | $[-0.015, +0.021]$ |
| **Family (QFT vs GHZ)** | $-0.0070$ | $0.0091$ | $-0.762$ | $0.466$ | $[-0.028, +0.014]$ |
| **Sector (Beta vs Alpha)** | $-0.0064$ | $0.0091$ | $-0.703$ | $0.500$ | $[-0.027, +0.014]$ |

**Inference:** Neither family nor sector shows a statistically significant interaction with treatment effect ($p > 0.46$). The estimated treatment effect remains tightly centered around zero regardless of model specification.

---

## 4. Auditor Determination on Endpoint & Dependence

1. **Endpoint Pooling:** Combining GHZ and QFT into an overall scalar is a simplification limitation, but disaggregating the families confirms that **neither family shows a positive treatment effect** ($\bar{\Delta}_{\text{GHZ}} = -0.02\%$, $\bar{\Delta}_{\text{QFT}} = -0.71\%$).
2. **Dependence Structure:** The $2 \times 6$ block structure does not artificially inflate significance because the paired test already yields non-significant results ($p = 0.81$). Accounting for clustering via regression confirms that the null result is robust.
3. **No Pseudoreplication:** Individual shots were never treated as independent experimental units.
