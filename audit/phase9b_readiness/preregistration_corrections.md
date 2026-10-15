# Phase 9B: Preregistration Hardening and Specification Corrections

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Calibration Forecasting and Adaptive Compilation  
**Deliverable:** `audit/phase9b_readiness/preregistration_corrections.md`  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Date:** October 12, 2026  
**Status:** **AUDIT COMPLETE — CRITICAL CORRECTIONS FORMALIZED AND LOCKED**

---

## 1. Executive Summary: Scope of Corrections

Phase 9 successfully established the core architecture for prospective data collection and evaluation. However, an adversarial review of [`data_schema_and_quality_checks.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase9_collection_design/data_schema_and_quality_checks.md) and [`routing_validation_design.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase9_collection_design/routing_validation_design.md) identified six physical, statistical, and engineering vulnerabilities:
1. **Unconditional Rejection of Apparent $T_2 > 2T_1$ Anomalies:** The proposed schema validator raised fatal exceptions and threatened to discard valid physical records when automated Ramsey fits yielded $T_2 > 2.2T_1$.
2. **Double-Counting of Coupler Degrees of Freedom:** The protocol treated 352 directed coupling edges as independent parameters, ignoring that native CZ interactions on IBM Heron are symmetric and physical links are undirected.
3. **Ambiguity in Units and Normalization:** Potential confusion between raw seconds and analytical microseconds ($\mu\text{s}$), raw Hz and GHz.
4. **Unsupported Measurement-Noise Rationale for the 10% Skill Threshold:** Phase 9 justified the 10% skill score threshold by citing transmon spectroscopic repeatability noise without an empirical repeatability trial in the repository.
5. **Overstated SWAP-vs-Decoherence Calculations:** The claim that a SWAP penalty is universally 40x decoherence savings was stated without explicit contextualization as an illustrative engineering model.
6. **Compiler Intervention Rate Mischaracterization:** The 15% compiler intervention threshold was not explicitly qualified as an engineering decision gate.

This document formally resolves each issue with rigorous physical theory, empirical evidence, and locked preregistration updates.

---

## 2. Correction 1: Scientifically Justified $T_2$ vs. $T_1$ Validation Policy

### 2.1 The Theoretical Limit vs. Experimental Reality
In textbook quantum open systems theory with Markovian white noise, the total transverse relaxation rate $\Gamma_2 = 1/T_2$ is governed by longitudinal energy relaxation $\Gamma_1 = 1/T_1$ and pure dephasing $\Gamma_\phi = 1/T_\phi$:
$$\frac{1}{T_2} = \frac{1}{2T_1} + \frac{1}{T_\phi} \implies T_2 \le 2T_1 \quad (\text{since } \Gamma_\phi \ge 0)$$

However, in real-world transmon automated calibration telemetry, **apparent values of $T_2 > 2T_1$ are routinely observed**:
1. **Asynchronous Spectroscopy:** In automated facility tune-up pipelines, $T_1$ (inversion recovery) and $T_2$ (Ramsey or Hahn echo) are not measured simultaneously. They are calibrated sequentially, often separated by minutes or hours. In transmon processors, microscopic two-level systems (TLS) defect frequencies wander via spectral diffusion. A qubit may have $T_1 = 150\,\mu\text{s}$ when measured at 02:15 UTC, and subsequent Ramsey spectroscopy at 02:30 UTC may measure $T_2 = 320\,\mu\text{s}$ because a strongly coupled TLS fluctuator hopped off-resonance.
2. **Dynamical Decoupling and Echo Sequences:** While free Ramsey decay satisfies $T_2^* \le 2T_1$, spin-echo sequences ($T_{2E}$) filter out low-frequency $1/f$ flux noise, allowing $T_{2E}$ to approach the $2T_1$ limit.
3. **Finite-Sample Least-Squares Fit Uncertainty:** Automated fitting routines fit decaying sinusoids $A \exp(-t/T_2) \cos(\omega t + \phi) + B$. At low signal-to-noise ratios or weak Ramsey oscillations, the parameter uncertainty $\sigma_{T_2}$ can be $15\text{--}25\%$. A true $T_2 \approx 1.8 T_1$ can easily yield an estimated point fit of $2.1\text{--}2.3 T_1$.

### 2.2 Locked Validation Policy: Flag, Do Not Discard
- **Fatal Exception Rule Permanently Removed:** The validator shall **never** raise a fatal exception, drop a qubit row, or abort ingestion due to an apparent $T_2 > 2T_1$ fit.
- **Explicit QA Flag:** Any observation where $T_2 > 2.0 \times T_1$ shall be recorded with `flag_t2_exceeds_2t1 = TRUE` in `canonical_qubit_telemetry.csv`.
- **Provenance Retention:** Both raw $T_1$ and $T_2$ values are preserved exactly as reported by the QPU provider. Downstream models may choose to filter, clip, or model flagged instances with full transparency.

---

## 3. Correction 2: Units, Scaling, and Conversion Paths

To eliminate numerical ambiguities between hardware properties and machine learning representations, the ingestion and analytical pipeline enforces a dual-column architecture:

| Telemetry Field | Raw API Name / Type | Raw Unit | Analytical Column Name | Analytical Unit | Conversion Formula |
| :--- | :--- | :---: | :--- | :---: | :---: |
| **Relaxation Time ($T_1$)** | `t1` (float) | Seconds ($s$) | `t1_us` | Microseconds ($\mu\text{s}$) | $\text{val} \times 10^6$ |
| **Dephasing Time ($T_2$)** | `t2` (float) | Seconds ($s$) | `t2_us` | Microseconds ($\mu\text{s}$) | $\text{val} \times 10^6$ |
| **Qubit Frequency** | `frequency` (float) | Hertz (Hz) | `frequency_ghz` | Gigahertz (GHz) | $\text{val} / 10^9$ |
| **Readout Pulse Length** | `readout_length` (float) | Seconds ($s$) | `readout_length_ns` | Nanoseconds (ns) | $\text{val} \times 10^9$ |
| **Single-Qubit Gate Length**| `gate_length('sx')` (float)| Seconds ($s$) | `sx_gate_length_ns` | Nanoseconds (ns) | $\text{val} \times 10^9$ |
| **Two-Qubit Gate Length** | `gate_length('cz')` (float)| Seconds ($s$) | `cz_gate_length_ns` | Nanoseconds (ns) | $\text{val} \times 10^9$ |
| **Readout Error Rate** | `readout_error` (float) | $[0, 1]$ | `readout_error` | Dimensionless | Raw value preserved |
| **Native 1Q Gate Error** | `gate_error('sx')` (float) | $[0, 1]$ | `sx_gate_error` | Dimensionless | Raw value preserved |
| **Native 2Q Gate Error** | `gate_error('cz')` (float) | $[0, 1]$ | `cz_gate_error` | Dimensionless | Raw value preserved |

**Rule:** Raw units (`_seconds`, `_hz`) and converted analytical units (`_us`, `_ghz`, `_ns`) are persisted simultaneously with explicit provenance.

---

## 4. Correction 3: Physical Symmetry of Coupler Telemetry

### 4.1 Investigation of Reverse-Direction Coupler Edges
On IBM Heron r2 architecture (`ibm_marrakesh`), the native two-qubit gate is Controlled-Z (`cz`). Controlled-Z is a diagonal, symmetric entangling unitary:
$$U_{\text{CZ}} = |00\rangle\langle 00| + |01\rangle\langle 01| + |10\rangle\langle 10| - |11\rangle\langle 11|$$

In Qiskit's `Target` representation, the coupling map is expressed as a directed graph containing 352 directed edges for 156 physical qubits. Forensic audit of [`backend_and_calibration_snapshot.json`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/backend_and_calibration_snapshot.json) (lines 964–976) demonstrates:
```json
"0->1": 0.015000537099521788,
"1->0": 0.015000537099521788,
"1->2": 0.007694499192321791,
"2->1": 0.007694499192321791
```
For every coupled pair $(u, v)$, the gate infidelity $\epsilon_{\text{CZ}}(u, v) \equiv \epsilon_{\text{CZ}}(v, u)$ and gate duration $t_{\text{CZ}}(u, v) \equiv t_{\text{CZ}}(v, u)$ are **identical**.

### 4.2 Resolution: Elimination of Coupler Pseudo-Replication
1. **Physical Degrees of Freedom:** The 156-qubit Heron r2 processor contains **exactly 176 physical tunable couplers**, not 352 independent physical devices.
2. **Relational Schema Requirement:** In `canonical_coupler_telemetry.csv`, every record shall contain:
   - `edge_u` and `edge_v` (directed representation for compiler compatibility).
   - `undirected_coupler_id = f"{min(u,v)}-{max(u,v)}"` (canonical physical identifier).
   - `is_reverse_direction = (u > v)` (boolean flag).
3. **Statistical Modeling Constraint:** All statistical analysis, loss metrics (MAE/RMSE), and hypothesis testing on coupler forecasting must be evaluated across the **176 independent physical couplers**. Evaluating all 352 directed edges would artificially duplicate sample sizes and violate independence assumptions.

---

## 5. Correction 4: Refined Justification for the 10% Skill-Score Threshold

In Phase 9, `forecasting_preregistration.md` asserted that the 10% minimum skill score threshold was justified by "transmon spectroscopic measurement repeatability noise." 

### Adversarial Audit Finding:
The repository does not contain an empirical repeatability study quantifying the coefficient of variation for back-to-back calibration runs on `ibm_marrakesh`. Grounding a formal preregistered gate on an uncited external measurement noise estimate is scientifically unrigorous.

### Corrected Justification:
The 10% Skill Score threshold is formally retained, but redefined as a **Prespecified Engineering Decision Criterion**:
> **PREREGISTERED CRITERION:** Deploying a machine learning calibration forecaster into a production quantum compilation pipeline incurs substantial engineering overhead: feature store latency, model inference compute, periodic retraining infrastructure, and the risk of catastrophic routing failure under distribution shift. Simple persistence (LOCF) requires zero compute, zero memory, and zero retraining. Therefore, a predictive model must achieve at least a **10% error reduction over LOCF** ($\text{Skill Score} = 1 - \frac{\text{MAE}_{\text{model}}}{\text{MAE}_{\text{LOCF}}} \ge 0.10$) on the held-out test set to demonstrate sufficient practical utility to justify production deployment. If a model achieves statistical significance ($p < 0.05$) but an error reduction below 10%, it is classified as *statistically detectable but practically insufficient*.

---

## 6. Correction 5: Contextualization of the SWAP-vs-Decoherence Model

In Phase 9, `routing_validation_design.md` stated:
> *"The accurate forecast causes a net physical degradation of nearly 40x the predicted noise savings."*

### Scientific Hardening:
This ratio ($40\times$) depends on specific assumed gate durations ($t_{\text{CZ}} = 68\text{ ns}$), gate infidelities ($\epsilon_{\text{CZ}} \approx 0.7\%$), and a specific baseline $T_1$ shift ($150\,\mu\text{s} \to 120\,\mu\text{s}$). 
- **Correction:** The SWAP-versus-decoherence tradeoff is formally labeled as an **illustrative analytical model**. 
- The universal scientific claim is: **On sparse architectures where each SWAP requires 3 native entangling gates, the entangling error of routing detours is of first order ($3 \times \epsilon_{2\text{Q}} \approx 1\text{--}3\%$), whereas single-qubit decoherence differences over short gate durations are of second order ($t_{\text{gate}} / T_1 \approx 10^{-4}$). Therefore, calibration-aware routers must not prioritize minor $T_1$ differences at the expense of additional SWAP gates.**

---

## 7. Correction 6: Compiler Intervention Threshold Definition

In Phase 9, Tier 2 required that at least 15% of compiled circuits differ between Forecast and LOCF ($R_{\text{int}} \ge 0.15$).
- **Correction:** This 15% threshold is explicitly labeled as a **prespecified engineering decision threshold**, designed to prevent dispatching expensive quantum hardware jobs when compilation output is effectively insensitive to the forecasted telemetry. It is not an intrinsic physical constant.
- **Independence of Tiers Confirmed:** Tier 1 success (forecasting skill) does **NOT** qualify the project for Tier 2 or Tier 3 claims. Each tier requires independent empirical verification.
