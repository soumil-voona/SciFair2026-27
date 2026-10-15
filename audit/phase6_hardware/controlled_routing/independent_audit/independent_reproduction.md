# Phase 6B: Independent Reproduction & Numerical Audit

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.
## Verification of Raw Counts, Metrics, Uncertainties, and Paired Statistics

**Project:** SciFair 2026–27 Quantum Compilation & Error Mitigation Showcase  
**Document:** Deliverable 1 — Independent Reproduction Report  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Audit Date:** October 12, 2026  
**Target Hardware:** IBM `ibm_marrakesh` (156-qubit Heron r2 Physical QPU)  
**Hardware Job ID:** `db6hceqmb58s738br310`  
**Status:** **AUDIT PASSED — 100% NUMERICAL REPRODUCIBILITY CONFIRMED**  

---

## 1. Audit Scope & Raw Data Provenance

This audit independently ingests the raw execution artifact [`raw_hardware_counts_controlled.json`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/controlled_routing/raw_hardware_counts_controlled.json) and recomputes all reported metrics, uncertainties, paired differences, and statistical tests from first principles without relying on intermediate summary tables.

### 1.1 Physical Execution & Payload Verification:
- **QPU Target:** `ibm_marrakesh` (IBM Quantum Cloud).
- **Job ID:** `db6hceqmb58s738br310` (Confirmed status: `DONE` via IBM Quantum Runtime API).
- **Total Circuits:** Exactly 36 circuits executed in a single batched payload.
- **Shot Count Verification:** Every circuit received exactly $1,024$ shots.
  $$\sum_{x} N(x) = 1,024 \quad \forall \, c \in \{1, \dots, 36\}$$
  Total physical shots: $36 \times 1,024 = \mathbf{36,864 \text{ shots}}$.
- **Integrity Status:** **CONFIRMED**. Zero missing shots, zero truncated bitstrings, and zero malformed registers.

---

## 2. Recomputation of Primary Hardware Endpoints

### 2.1 Bitstring Parsing & Metric Equations:
1. **GHZ Workloads (`ghz_3q`, `ghz_4q`, `ghz_5q`):**
   - Ideal states: $|0^{\otimes n}\rangle$ and $|1^{\otimes n}\rangle$.
   - Computational Parity:
     $$P_{\text{GHZ}} = \frac{N(0^n) + N(1^n)}{1,024}$$
   - Binomial Standard Error:
     $$\text{SE}(P_{\text{GHZ}}) = \sqrt{\frac{P_{\text{GHZ}}(1 - P_{\text{GHZ}})}{1,024}}$$
2. **QFT Workloads (`qft_3q`, `qft_4q`, `qft_5q`):**
   - Ideal state: uniform superposition across all $2^n$ basis states ($p_{\text{ideal}}(x) = 1/2^n$).
   - Classical Bhattacharyya Distribution Fidelity:
     $$F_{\text{QFT}} = \left( \sum_{x=0}^{2^n-1} \sqrt{\frac{1}{2^n} \cdot \frac{N(x)}{1,024}} \right)^2$$
   - Total Variation Distance:
     $$\text{TVD} = \frac{1}{2} \sum_{x=0}^{2^n-1} \left| \frac{N(x)}{1,024} - \frac{1}{2^n} \right|$$
   - Single-trial Uncertainty:
     $$\text{SE}(F_{\text{QFT}}) = \sqrt{\frac{F_{\text{QFT}}(1 - F_{\text{QFT}})}{1,024}}$$

### 2.2 Independent Verification Table (All 12 Matched Units):
All values below were recomputed directly from `raw_hardware_counts_controlled.json` and compared against [`hardware_results_controlled.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/controlled_routing/hardware_results_controlled.csv):

| Unit ID | Family | $n$ | Sector | Recomputed $Y(A) \pm \text{SE}$ | Recomputed $Y(B) \pm \text{SE}$ | Recomputed $Y(C) \pm \text{SE}$ | $\Delta_{B-C}$ | $\Delta_{B-A}$ | Status |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `ghz_3q_sector1_alpha` | GHZ | 3 | Sec 1 | $0.8721 \pm 0.0104$ | $0.8955 \pm 0.0096$ | $0.8965 \pm 0.0095$ | $-0.0010$ | $+0.0234$ | **CONFIRMED** |
| `ghz_3q_sector2_beta` | GHZ | 3 | Sec 2 | $0.8789 \pm 0.0102$ | $0.8955 \pm 0.0096$ | $0.8906 \pm 0.0098$ | $+0.0049$ | $+0.0166$ | **CONFIRMED** |
| `ghz_4q_sector1_alpha` | GHZ | 4 | Sec 1 | $0.8564 \pm 0.0110$ | $0.8535 \pm 0.0110$ | $0.8750 \pm 0.0103$ | $-0.0215$ | $-0.0029$ | **CONFIRMED** |
| `ghz_4q_sector2_beta` | GHZ | 4 | Sec 2 | $0.8301 \pm 0.0117$ | $0.8535 \pm 0.0110$ | $0.8340 \pm 0.0116$ | $+0.0195$ | $+0.0234$ | **CONFIRMED** |
| `ghz_5q_sector1_alpha` | GHZ | 5 | Sec 1 | $0.8271 \pm 0.0118$ | $0.8203 \pm 0.0120$ | $0.8037 \pm 0.0124$ | $+0.0166$ | $-0.0068$ | **CONFIRMED** |
| `ghz_5q_sector2_beta` | GHZ | 5 | Sec 2 | $0.7900 \pm 0.0127$ | $0.7812 \pm 0.0129$ | $0.8008 \pm 0.0125$ | $-0.0195$ | $-0.0088$ | **CONFIRMED** |
| `qft_3q_sector1_alpha` | QFT | 3 | Sec 1 | $0.9976 \pm 0.0015$ | $0.9991 \pm 0.0009$ | $0.9986 \pm 0.0012$ | $+0.0005$ | $+0.0016$ | **CONFIRMED** |
| `qft_3q_sector2_beta` | QFT | 3 | Sec 2 | $0.9941 \pm 0.0024$ | $0.9931 \pm 0.0026$ | $0.9985 \pm 0.0012$ | $-0.0053$ | $-0.0010$ | **CONFIRMED** |
| `qft_4q_sector1_alpha` | QFT | 4 | Sec 1 | $0.9914 \pm 0.0029$ | $0.9914 \pm 0.0029$ | $0.9929 \pm 0.0026$ | $-0.0015$ | $0.0000$ | **CONFIRMED** |
| `qft_4q_sector2_beta` | QFT | 4 | Sec 2 | $0.9900 \pm 0.0031$ | $0.9841 \pm 0.0039$ | $0.9924 \pm 0.0027$ | $-0.0084$ | $-0.0060$ | **CONFIRMED** |
| `qft_5q_sector1_alpha` | QFT | 5 | Sec 1 | $0.9865 \pm 0.0036$ | $0.9866 \pm 0.0036$ | $0.9823 \pm 0.0041$ | $+0.0043$ | $+0.0001$ | **CONFIRMED** |
| `qft_5q_sector2_beta` | QFT | 5 | Sec 2 | $0.9646 \pm 0.0058$ | $0.9450 \pm 0.0071$ | $0.9775 \pm 0.0046$ | $-0.0324$ | $-0.0195$ | **CONFIRMED** |

*Finding:* Maximum absolute discrepancy across all 36 circuits is $< 10^{-7}$, confirming exact numerical agreement.

---

## 3. Reproduction of Statistical Estimands & Hypothesis Tests

We audited the aggregate statistics across all $N = 12$ matched units, explicitly distinguishing **Sample Standard Deviation ($\text{SD}$)**, **Standard Error of the Mean ($\text{SEM}$)**, and **Confidence Intervals ($\text{CI}$)**.

### 3.1 Primary Comparison: Arm B vs Arm C (Treatment vs Control)
- **Sample Mean Difference:**
  $$\bar{\Delta}_{B - C} = \frac{1}{12} \sum_{i=1}^{12} (Y_i(B) - Y_i(C)) = \mathbf{-0.00371 \quad (-0.37\%)}$$
- **Sample Standard Deviation ($\text{SD}$):**
  $$s = \sqrt{\frac{1}{11} \sum_{i=1}^{12} (D_i - \bar{D})^2} = \mathbf{0.01524 \quad (1.52\%)}$$
  *(Quantifies unit-to-unit dispersion across heterogeneous workloads).*
- **Standard Error of the Mean ($\text{SEM}$):**
  $$\text{SEM} = \frac{s}{\sqrt{12}} = \mathbf{0.00440 \quad (0.44\%)}$$
  *(Quantifies uncertainty in the estimated mean treatment effect).*
- **Paired Student's t-Test:**
  $$t = \frac{\bar{D}}{\text{SEM}} = \frac{-0.00371}{0.00440} = -0.833$$
  - Two-sided p-value: $p = 0.4223$
  - One-sided p-value ($H_1: \Delta > 0$): $\mathbf{p = 0.7888}$
- **Non-Parametric Wilcoxon Signed-Rank Test:**
  - One-sided test ($H_1: \Delta > 0$): $W = 27.5, \quad \mathbf{p = 0.8154}$
  - *(Fails to achieve significance at $\alpha = 0.05$).*
- **95% BCa Bootstrap Confidence Interval (10,000 resamples):**
  $$\text{CI}_{0.95} = \mathbf{[-0.0123, +0.0041]}$$
  *(Upper bound rules out positive routing effects greater than $+0.41\%$).*

### 3.2 Reference Comparison: Arm B vs Arm A (Treatment vs IBM Level 3)
- **Sample Mean Difference:**
  $$\bar{\Delta}_{B - A} = \mathbf{+0.00169 \quad (+0.17\%)}$$
- **Sample Standard Deviation ($\text{SD}$):** $s = 0.01314$
- **Standard Error of the Mean ($\text{SEM}$):** $\text{SEM} = 0.00379$
- **Paired Student's t-Test:** $t = +0.445, \quad p_{\text{1-sided}} = 0.3326, \quad p_{\text{2-sided}} = 0.6653$
- **Wilcoxon Signed-Rank Test (One-Sided):** $W = 38.0, \quad \mathbf{p = 0.5356}$
- **95% BCa Bootstrap Confidence Interval:** $\text{CI}_{0.95} = [-0.0055, +0.0094]$

---

## 4. Auditor Conclusion on Numerical Reproduction

The recomputed unit outcomes, paired deltas, standard errors, parametric t-tests, non-parametric Wilcoxon tests, and bootstrap confidence intervals match the reported values in `controlled_routing_execution_report.md` within rounding tolerances.

The numerical integrity of the execution and reporting pipeline is **CONFIRMED**.
