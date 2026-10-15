# METHODOLOGICAL LIMITATIONS & BOUNDARIES

**Project:** Empirical Investigation of Calibration-Aware Routing & Telemetry Drift in Superconducting Quantum Processors  
**Document:** Methodological Limitations & ISEF Scientific Assessment  
**Author:** Lead Reproducibility Engineer & Adversarial Quantum Methodologist  
**Date:** October 2026  

---

## 1. Overview & Research Posture

In scientific research, negative results, disproven hypotheses, and the exposure of methodological artifacts are foundational to the advance of knowledge. This document outlines in plain, precise language the physical and methodological boundaries of the experiments conducted in this repository.

---

## 2. Hardware Benchmark Limitations

### 2.1 Fixed Placement vs. Causal Placement Claims
- **The Observation:** In Phase 6B, when physical placement was held constant across 12 matched units on `ibm_marrakesh`, the observed difference between calibration-aware routing (Arm B) and calibration-blind routing (Arm C) was $\bar{\Delta}_{B-C} = -0.0037 \pm 0.0044$ ($p = 0.81$).
- **The Methodological Boundary:** It is an overreach to assert that placement caused the end-to-end compiler advantage. **Phase 6B did not experimentally manipulate placement**. Placement was held constant at two preselected sectors; it was not systematically varied across high- vs low-coherence regions under identical routing.
- **Scientific Limitation:** Placement was not experimentally manipulated. Its contribution remains an untested hypothesis. Attributing compiler performance to placement is an inference by elimination, not a direct experimental identification. Establishing placement causality requires a factorial experiment where placement and routing are independently manipulated.

### 2.2 Sample Size and Statistical Equivalence
- **The Observation:** Calibration-aware routing did not achieve a statistically significant benefit ($p = 0.81$), with a 95% BCa confidence interval of $[-1.23\%, +0.41\%]$.
- **The Methodological Boundary:** A failure to reject the null hypothesis ($p > 0.05$) does **not** prove that the two routing strategies are equivalent. To claim statistical equivalence, an experiment must preregister an equivalence margin $\pm \delta$ and pass a Two One-Sided Tests (TOST) procedure.
- **Scientific Limitation:** We can state that *no positive routing benefit was detected* and that any positive benefit is bounded to $< 0.41\%$, but we cannot claim mathematical equivalence without a formal TOST design.

### 2.3 Pseudorandom vs. Deterministic Interleaving
- **The Legacy Issue:** Early descriptions claimed a "pseudorandom interleaved execution schedule."
- **The Reality:** The actual execution schedule was deterministic block-cyclic: Circuit 1 Arm A $\to$ Circuit 1 Arm B $\to$ Circuit 1 Arm C $\to$ Circuit 2 Arm A, etc.
- **Scientific Limitation:** While block-cyclic interleaving protects against slow monotonic drift across hours, it is not formally randomized and cannot guard against periodic or cyclic system fluctuations.

---

## 3. Circuit Metric & Measurement Limitations

### 3.1 Computational-Basis GHZ Population vs. Entanglement Witnessing
- **The Metric Used:** For Greenberger-Horne-Zeilinger (GHZ) states, the reported metric is computational-basis population:
  $$P_{\text{GHZ}} = \frac{N(0^n) + N(1^n)}{\text{Total Shots}}$$
- **The Physical Flaw:** $P_{\text{GHZ}}$ only measures diagonal population in the computational basis. It cannot distinguish a coherent quantum superposition:
  $$|\text{GHZ}\rangle = \frac{1}{\sqrt{2}}(|0^n\rangle + |1^n\rangle)$$
  from a completely classical statistical mixture:
  $$\rho_{\text{mix}} = \frac{1}{2}(|0^n\rangle\langle 0^n| + |1^n\rangle\langle 1^n|)$$
  A completely dephased state with zero quantum entanglement will yield $P_{\text{GHZ}} = 1.0$.
- **Scientific Limitation:** Historical and current GHZ results must be labeled strictly as **computational-basis population**, NOT state fidelity or an entanglement witness. True entanglement verification requires off-diagonal coherence measurements, such as parity oscillations:
  $$\langle P(\phi) \rangle = \langle \cos(\phi) \sigma_x + \sin(\phi) \sigma_y \rangle^{\otimes n}$$

### 3.2 Computational-Basis QFT Evaluation
- **The Metric Used:** The QFT workload initializes the state $|0^{\otimes n}\rangle$ and measures in the computational basis, computing Bhattacharyya distribution similarity against an ideal uniform distribution ($p(x) = 1/2^n$).
- **The Physical Flaw:** Applying QFT to $|0\dots0\rangle$ yields equal-magnitude amplitudes across all basis states with zero phase difference. It is an equal superposition $\frac{1}{\sqrt{2^n}}\sum |x\rangle$. Measuring solely in the computational basis cannot detect phase errors introduced by faulty Controlled-Phase (`cp`) gates. A circuit where all controlled phase rotations fail to execute still outputs an ideal uniform computational basis distribution!
- **Scientific Limitation:** Classical distribution similarity cannot be termed "state fidelity." Validating QFT performance requires an inverse-QFT interference test or non-uniform input states ($|j\rangle$) where phase correctness directly determines measurement outcomes.

### 3.3 Uncertainty Quantification for Multi-Outcome Distributions
- **The Legacy Flaw:** Early code applied a binomial standard error formula $\sqrt{F(1-F)/N}$ to classical distribution fidelity $F_{\text{QFT}}$.
- **The Correction:** Distribution fidelity across $2^n$ outcomes is a multinomial process. Binomial formulas are mathematically invalid for Bhattacharyya distance across multi-qubit histograms.
- **Scientific Limitation:** All distribution uncertainties must be evaluated via non-parametric multinomial bootstrap resampling of shot vectors.

---

## 4. Telemetry Modeling & Forecasting Limitations

### 4.1 Persistence Baseline Dominance (LOCF)
- **The Empirical Reality:** When tested on 199 chronologically partitioned calibration snapshots over 18 days, simple persistence (Last Observation Carried Forward / LOCF) achieved lower MAE and RMSE than autoregressive models (AR(3)), moving averages, or historical means for $T_1$, $T_2$, and single-qubit gate errors at operational horizons ($h=1, 2$).
- **Scientific Limitation:** Superconducting qubit calibration drift is dominated by localized two-level system (TLS) fluctuations and periodic retuning jumps, exhibiting long stationary periods followed by discontinuous changes. Complex statistical models fail to find predictive autoregressive structure in low-frequency calibration snapshots.

### 4.2 Spatial Row Leakage in Legacy Regime Inference
- **The Legacy Flaw:** The legacy claim of 86.19% next-interval accuracy relied on indexing $y = \text{Macro\_State}[1:]$ on an array sorted chronologically by snapshot but where all 156 qubits per snapshot were stored consecutively.
- **The Impact:** Row $i+1$ was not predicting time $t+1$; it was predicting the contemporaneous adjacent physical qubit $q+1$ at time $t$. Because the processor was in the same overall calibration state, predicting row $i+1$ achieved apparent high accuracy while providing negative predictive value over naive majority guessing (90.17%).
- **Scientific Limitation:** Deduplication, grouping by `(backend, qubit)`, and chronological snapshot-level splits are non-negotiable prerequisites for time-series validity.

### 4.3 Missing Two-Qubit Coupler Error Rates in Historical Telemetry
- **The Telemetry Gap:** The historical dataset (`quantum_research_dataset.csv`, 185,227 rows) logged $T_1$, $T_2$, readout error, and single-qubit $x$-gate error, but **zero two-qubit coupler error rates ($\epsilon_{\text{CZ}}$)** and **zero gate execution durations**.
- **The Physical Reality:** In superconducting processors, two-qubit entangling gates are the primary source of operational noise (often an order of magnitude higher error than 1Q gates).
- **Scientific Limitation:** Constructing a local noisy simulator from the historical dataset requires inventing or estimating two-qubit errors via arbitrary heuristics (e.g. $\epsilon_{2Q} \approx 10 \cdot \epsilon_{1Q}$), which is scientifically unviable. Only physical hardware calibration files (`backend.target`) capture true edge-specific coupler errors.

---

## 5. Non-Negotiable Scientific Principles

1. **No Hardware Results Without Raw QPU Artifacts:** A claim of physical quantum execution must be accompanied by an authentic job ID, backend calibration metadata, raw bitstring counts, and execution timestamps.
2. **Strict Basis Accounting:** Any comparison of quantum compilers must enforce identical physical native basis sets (`['cz', 'rz', 'sx', 'x']`). Emitting un-decomposed high-level gates into a simulator is a fatal methodological error.
3. **Physical Observables for Error Mitigation:** Zero-Noise Extrapolation (ZNE) can only be applied to measurable Hermitian expectation values $\langle O \rangle = \text{Tr}(\rho O)$, never to unmeasurable pure-state overlap fidelities.
4. **Honest Reporting of Negative Results:** A hypothesis that fails on hardware is a valid scientific finding. Suppressing negative results in favor of synthetic simulated gains undermines research integrity.
