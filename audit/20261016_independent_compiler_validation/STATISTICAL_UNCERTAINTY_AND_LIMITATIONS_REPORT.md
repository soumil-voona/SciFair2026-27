# STATISTICAL UNCERTAINTY & METHODOLOGICAL LIMITATIONS REPORT

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is an archival independent audit record preserved for scientific provenance and reproducibility.
> Official presentation-ready scientific findings are maintained in governance-approved documents.


**Project:** SciFair 2026–27  
**Investigation:** Independent Uncertainty Quantification & Methodological Boundaries of Compiler Optimization  
**Author:** Independent Reproducibility Reviewer & Quantum Methodologist  
**Audit Date:** October 16, 2026  
**Target Processor:** `ibm_marrakesh` (Heron r2 156-qubit heavy-hex)  
**Governing Standard:** ISEF Scientific Assessment & Rigorous Statistical Governance  

---

## 1. Statistical Uncertainty Framework

To satisfy rigorous scientific standards, any reported difference between compiler optimization strategies must be evaluated against four distinct, compounding sources of statistical and physical variance:

```
Total Variance = (Monte Carlo Shot Noise) + (Seed Heuristic Variance) + (Spatial Hardware Heterogeneity) + (Temporal Calibration Drift)
```

### 1.1 Monte Carlo Shot Noise & Standard Errors
When measuring an expectation value $\langle O \rangle$ of a Pauli operator with eigenvalues $\pm 1$ over $N_{\text{shots}}$ independent measurements, the shot outcomes $X_i \in \{-1, +1\}$ constitute a bounded Bernoulli/binomial process:
$$\text{Var}(\langle O \rangle) = \frac{1 - \langle O \rangle^2}{N_{\text{shots}}}$$
The standard error of the mean (SE) is:
$$\sigma_{\langle O \rangle} = \sqrt{\frac{1 - \langle O \rangle^2}{N_{\text{shots}}}}$$

#### Quantitative Bounds Across Evaluated Shot Regimes:
- **Phase A (100,000 Shots):**
  - For Bell State ($\langle ZZ \rangle \approx 0.95$): $\sigma = \sqrt{\frac{1 - 0.95^2}{100,000}} \approx 0.00099$ ($0.10\%$).
  - For GHZ-6 ($\langle Z^{\otimes 6} \rangle \approx 0.82$): $\sigma = \sqrt{\frac{1 - 0.82^2}{100,000}} \approx 0.00181$ ($0.18\%$).
  - **Verdict:** Observed reproduction discrepancies ($|\Delta| \le 0.0031$) are entirely within $1.7 \times$ shot-noise standard error. No unexplained numerical discrepancies exist.
- **Phase B/C/D (20,000 Shots):**
  - For $\langle O \rangle \approx 0.90$: $\sigma \approx 0.00308$ ($0.31\%$).
  - For $\langle O \rangle \approx 0.50$: $\sigma \approx 0.00612$ ($0.61\%$).
  - **Verdict:** Any observed difference $|\Delta| < 0.012$ ($2\sigma$) cannot reject the null hypothesis of compiler equivalence at the $p < 0.05$ confidence level.

### 1.2 Transpiler Heuristic & Seed Variance
SABRE routing and layout algorithms are stochastic heuristics that depend heavily on the pseudorandom seed.
- In our multi-seed evaluation ($N_{\text{trials}} = 20$ seeds, $42 \le s \le 61$), Qiskit Level 3 transpiled depth and gate counts varied significantly across seeds:
  - For `QFT_6Q`: Transpiled depth ranged from **112** to **141** (a $25.9\%$ swing); CZ count ranged from **48** to **52**.
  - For `QAOA_Prism_6Q`: Transpiled depth ranged from **78** to **96** (a $23.1\%$ swing); CZ count ranged from **25** to **34**.
- **Scientific Implication:** Evaluating a compiler on a single fixed seed (e.g. `seed_transpiler=42`) introduces substantial selection bias. Single-pass comparisons reflect random seed fluctuations rather than deterministic algorithmic superiority.

### 1.3 Spatial Heterogeneity of Heavy-Hex Processors
Superconducting quantum processors exhibit pronounced spatial heterogeneity in physical coherence metrics:
- On `ibm_marrakesh` (2026-10-13 snapshot):
  - Qubit readout error rates vary by **a factor of 28.5** across the chip: $\min(p_{\text{ro}}) = 0.00183$ (Qubit 5) vs $\max(p_{\text{ro}}) = 0.0521$ (Qubit 88).
  - Coupler CZ gate errors vary by **two orders of magnitude**: operational couplers range from $\epsilon_{\text{cz}} = 0.00127$ ($0.13\%$) to $0.050$ ($5.0\%$).
- **The Causal Confound:** Because parity observable attenuation scales exponentially with readout error ($\approx \prod (1 - 2 p_{\text{ro}})$), placing a circuit on qubits with $p_{\text{ro}} \sim 0.002$ vs $p_{\text{ro}} \sim 0.02$ causes an immediate $\sim 8\%\text{--}15\%$ swing in measured expectation value, completely dominating the effect of gate error or routing paths.

---

## 2. Methodological Boundaries & Limitations

### 2.1 Conflation of Initial Placement with Routing Advantage
- **The Core Methodological Flaw:** Previous reports asserted that the "Continuous Multi-Pass Compiler" demonstrated a routing and compilation advantage over IBM Qiskit Level 3.
- **The Audited Reality:** On all evaluated linear circuits (Bell, GHZ-4, GHZ-6, LinearGraph, EntanglingChain), routing was completely inactive (0 SWAPs inserted). The observed gain was purely a placement effect driven by BFS pre-selection of low-readout qubits.
- **The Factorial $2 \times 2$ Necessity:** To scientifically separate placement from routing, experiments must employ a factorial design:
  - $(A_1, B_1)$: Default Layout + Default Routing
  - $(A_1, B_2)$: Default Layout + Calibration-Aware Routing
  - $(A_2, B_1)$: Low-Noise Layout + Default Routing (Matched Layout)
  - $(A_2, B_2)$: Low-Noise Layout + Calibration-Aware Routing
- Our evaluation proved that $(A_2, B_1)$ (Qiskit Level 3 on the matched layout) produces identical results to $(A_2, B_2)$, disproving the existence of a routing advantage on these circuits.

### 2.2 Incommensurability in Constrained Subgraph Routing
- In Phase C, when routing-forcing workloads (QFT and QAOA) were evaluated:
  - The Continuous Multi-Pass Compiler constrained the circuit to a preselected 1D linear subgraph of the heavy-hex chip.
  - On 8-qubit QFT, this 1D constraint forced **108 CZ gates** and depth **250**.
  - In contrast, unconstrained IBM Qiskit Level 3 StrongerSearch explored the 2D heavy-hex coupling topology, discovering placements that required only **87 CZ gates** and depth **181** ($27.6\%$ lower depth).
- **Limitation:** Greedy subgraph selection based solely on 1Q readout error can be counter-productive for complex non-local circuits: by packing qubits into a narrow linear chain, it destroys the topological routing flexibility of the 2D heavy-hex lattice.

### 2.3 Classical Observables vs State Fidelity
- State fidelity $F(\rho, \psi_{\text{ideal}}) = \langle \psi_{\text{ideal}} | \rho | \psi_{\text{ideal}} \rangle$ cannot be directly measured on physical quantum processors without exponential state tomography or classical simulation of the ideal statevector.
- In this investigation, all metrics are strictly evaluated on physical Hermitian observables $\langle O \rangle = \text{Tr}(\rho O)$ whose expectation values are measurable from polynomial shot samples.
- However, for circuits where the observable is diagonal in the computational basis ($\langle Z^{\otimes n} \rangle$), classical bit flips from readout error masquerade as decoherence. Phase errors (e.g. in $Z$ or $S$ gates) do not attenuate computational basis populations, necessitating non-diagonal observables (e.g. $\langle X^{\otimes n} \rangle$ for QFT) or inversion circuits.

### 2.4 Simulation vs Physical Hardware Execution
- All evaluations in this audit were performed using `qiskit_aer.primitives.Estimator` parameterized by a genuine calibration snapshot.
- While the noise model accurately captures single-qubit thermal relaxation, depolarizing channels, coupler CZ errors, and readout errors, it does **not** simulate:
  1. Multi-qubit spectator crosstalk (correlated $ZZ$ phase drift from active neighboring couplers).
  2. Coherent non-Markovian noise and non-stationary two-level fluctuators (TLFs).
  3. Control pulse distortion and leakage into non-computational states ($|2\rangle$).
- **Boundary:** Findings from calibrated local simulations demonstrate algorithmic properties under modeled noise, but **do not constitute physical hardware proof**.

---

## 3. Summary of Statistical Bounds

| Analysis Dimension | Statistical Threshold | Empirical Status | Methodological Implication |
| :--- | :---: | :---: | :--- |
| **Phase A Reproduction** | $|\Delta| \le 0.003$ ($2\sigma$) | **Verified** | Original numerical results replicate within shot noise. |
| **Placement vs. Routing** | $\bar{\Delta}_{\text{Cont} - \text{L3Matched}} = 0.0000$ | **Confirmed Equal** | Performance difference between Continuous and IBM L3 is 100% placement. |
| **Routing Advantage (Hop vs Calib)** | $p < 0.05$ (Two-sided t-test) | **Not Significant** ($p = 0.79$) | Calibration-weighted routing does not outperform hop-count routing across 14 workloads. |
| **QFT/QAOA Circuit Scaling** | Depth & CZ gate reduction | **IBM L3 Strong Wins** | IBM L3 Strong achieves 20%–35% lower depth on routing-forcing workloads. |
