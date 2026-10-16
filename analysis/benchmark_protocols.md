# QUANTUM BENCHMARK PROTOCOLS: PREREGISTERED SCIENTIFIC SPECIFICATIONS
## Toward Valid Entanglement Witnessing, Phase-Sensitive Compilation, and Factorial Causal Attribution

**Document:** `analysis/benchmark_protocols.md`  
**Status:** **PREREGISTERED PROTOCOL SPECIFICATION (NOT EXECUTED)**  
**Governing Principle:** No execution on physical quantum hardware without explicit authorization and preregistered hypothesis criteria.

---

## 1. Phase-Sensitive GHZ Verification Protocol

### 1.1 The Invalidation of Computational-Basis Population ($P_{\text{GHZ}}$)
The historical metric used in this repository for $n$-qubit GHZ states is:
$$P_{\text{target}} = \frac{N(|0^{\otimes n}\rangle) + N(|1^{\otimes n}\rangle)}{\text{Total Shots}}$$
**Physical Defect:** $P_{\text{target}}$ measures only diagonal population in the computational basis. It cannot distinguish a coherent quantum entangled state:
$$|\text{GHZ}_n\rangle = \frac{1}{\sqrt{2}}(|0^{\otimes n}\rangle + |1^{\otimes n}\rangle)$$
from a completely classical statistical mixture:
$$\rho_{\text{sep}} = \frac{1}{2}|0^{\otimes n}\rangle\langle 0^{\otimes n}| + \frac{1}{2}|1^{\otimes n}\rangle\langle 1^{\otimes n}|$$
A completely dephased system with zero entanglement yields $P_{\text{target}} = 1.0$.

### 1.2 Proposed Phase-Sensitive Coherence Protocol (Protocol B)
True genuine multipartite entanglement (GME) requires measuring off-diagonal density matrix elements:
$$\rho_{00\dots0, 11\dots1} = |\rho_{01}| e^{i\phi_0}$$
The state fidelity is bounded by:
$$F(\rho, |\text{GHZ}_n\rangle) = \frac{1}{2}(P_{0^n} + P_{1^n}) + |\rho_{01}| = \frac{1}{2}(P_{0^n} + P_{1^n} + C)$$
Where $C = 2|\rho_{01}|$ is the **parity oscillation contrast**, measured via collective rotation:
1. After preparing the $n$-qubit GHZ candidate state, apply a single-qubit phase rotation $R_z(\phi)$ to each qubit followed by Hadamard gates $H^{\otimes n}$ (or collective rotation $R_\phi(\pi/2)^{\otimes n}$):
   $$U(\phi) = \bigotimes_{j=1}^n \left( H \cdot R_z(\phi) \right)$$
2. Measure the multi-qubit parity operator in the computational basis:
   $$\Pi = \bigotimes_{j=1}^n \sigma_z^{(j)}$$
3. Measure expectation $\langle \Pi(\phi) \rangle$ across at least $M \ge 2n$ phase angles $\phi_k = \frac{k\pi}{n}$ over $\phi \in [0, 2\pi]$:
   $$\langle \Pi(\phi) \rangle = C \cos(n\phi + \phi_0)$$
4. Extract the oscillation contrast $C$ via sinusoidal fit.
5. **Entanglement Certification Criterion:** Genuine multipartite entanglement is certified if and only if:
   $$F_{\text{GHZ}} = \frac{1}{2}(P_{0^n} + P_{1^n} + C) > 0.50 \quad \text{with } p < 0.01$$

---

## 2. Phase-Sensitive Quantum Fourier Transform (QFT) Protocol (Protocol C)

### 2.1 The Invalidation of Uniform-Distribution Similarity
The historical QFT test initialized the all-zero state $|0^{\otimes n}\rangle$, applied the QFT circuit, and measured computational-basis bitstrings, comparing the output histogram to a uniform distribution ($p(x) = 1/2^n$).
**Physical Defect:** 
$$\text{QFT}|0^{\otimes n}\rangle = \frac{1}{\sqrt{2^n}} \sum_{x=0}^{2^n-1} |x\rangle$$
All basis states have identical probabilities ($1/2^n$) with zero relative phase. In a faulty quantum compiler where all Controlled-Phase (`cp` or `cz`) entangling rotations fail or are omitted, the circuit reduces to independent Hadamard gates $H^{\otimes n}|0\dots0\rangle$, which produces the EXACT same uniform distribution! Thus, the historical benchmark cannot detect phase-gate failures or compile-time phase distortions.

### 2.2 Proposed Phase-Sensitive QFT Verification Protocol
To verify the physical correctness of multi-qubit phase rotations:
1. **Deterministic Non-Zero Basis State Initialization:** Initialize a known non-zero computational basis state $|j\rangle$ ($j \in \{1, \dots, 2^n-1\}$) by applying physical $X$ gates.
2. **Phase-Shift and Inverse-QFT Interference Test:**
   - Prepare state $|j\rangle$.
   - Execute the transpiled QFT circuit under Candidate Compiler $A$ or $B$.
   - Apply known diagonal phase shifts $R_z(2\pi k / 2^n)$ on register qubits, shifting the state in Fourier space to $|(j+k) \bmod 2^n\rangle$.
   - Apply an independently verified reference $\text{QFT}^\dagger$ (decomposed into native physical basis gates).
   - In the absence of gate errors, constructive interference concentrates the entire output probability onto a single deterministic target bitstring:
     $$|\psi_{\text{final}}\rangle = \text{QFT}^\dagger \cdot R_z\left(\frac{2\pi k}{2^n}\right) \cdot \text{QFT}|j\rangle = |(j+k) \bmod 2^n\rangle$$
   - Evaluate success probability $P(\text{outcome} = (j+k) \bmod 2^n)$. Any phase error or incomplete two-qubit rotation causes destructive interference across the $2^n$ basis states, directly reducing success probability and providing an unambiguous, phase-sensitive benchmark of execution fidelity.

---

## 3. Valid Uncertainty Quantification for Multinomial Distributions

### 3.1 Mathematical Invalidity of Binomial Standard Error for Histograms
The legacy code applied a binomial SE:
$$\text{SE}_{\text{invalid}} = \sqrt{\frac{F(1 - F)}{N_{\text{shots}}}}$$
to the Bhattacharyya distribution similarity $F = \left(\sum_x \sqrt{p_{\text{ideal}}(x) p_{\text{meas}}(x)}\right)^2$.
**Mathematical Defect:** Measuring $N_{\text{shots}}$ across $K = 2^n$ distinct bitstring outcomes is a **multinomial process** with covariance matrix:
$$\text{Cov}(N_i, N_j) = -N_{\text{shots}} p_i p_j \quad (i \neq j)$$
The Bhattacharyya distance is a non-linear, concave functional of all $K$ multinomial proportions. Applying a scalar binomial variance formula ignores the negative cross-bin covariances and produces invalid confidence intervals.

### 3.2 Correct Multinomial Non-Parametric Bootstrap Protocol
For any distribution metric (Total Variation Distance, Bhattacharyya fidelity, cross-entropy):
1. Represent the experimental execution as a categorical frequency vector $\mathbf{n} = (n_1, n_2, \dots, n_K)$ with $\sum n_k = N_{\text{shots}}$.
2. Draw $B = 2,000$ bootstrap replicates from the multinomial distribution:
   $$\mathbf{n}^{*(b)} \sim \text{Multinomial}(N_{\text{shots}}, \mathbf{p}_{\text{meas}})$$
3. Recompute the distribution metric $F^{*(b)}$ for each replicate.
4. Compute empirical standard error:
   $$\widehat{\text{SE}}_{\text{boot}} = \sqrt{\frac{1}{B-1}\sum_{b=1}^B \left(F^{*(b)} - \bar{F}^*\right)^2}$$
5. Compute 95% BCa (bias-corrected and accelerated) confidence intervals.

---

## 4. Preregistered 2x2 Factorial Placement & Routing Experiment

### 4.1 Resolving the Causal Confound
Phase 6B established that when placement is held constant, calibration-aware routing produces no detectable gain ($\bar{\Delta} = -0.37\%, p = 0.81$). To formally prove whether initial physical placement causally drives compiler performance, we specify a full **2x2 Factorial Block Design**:

```
                       Factor 1: Subgraph Placement
                       High-Coherence        Low-Coherence / Defect
                       (Optimal T1/T2)       (Degraded T1 / Defect Link)
                     ┌─────────────────────┬───────────────────────────┐
Factor 2:   Calib-   │ Cell (1, 1):        │ Cell (1, 2):              │
Routing     Aware    │ High Placement +    │ Low Placement +           │
Strategy             │ Calib Routing       │ Calib Routing             │
                     ├─────────────────────┼───────────────────────────┤
            Calib-   │ Cell (2, 1):        │ Cell (2, 2):              │
            Blind    │ High Placement +    │ Low Placement +           │
                     │ Blind Routing       │ Blind Routing             │
                     └─────────────────────┴───────────────────────────┘
```

### 4.2 Causal Estimands
1. **Main Effect of Placement:**
   $$\theta_{\text{Placement}} = \frac{1}{2}\left( \bar{Y}_{1,1} + \bar{Y}_{2,1} \right) - \frac{1}{2}\left( \bar{Y}_{1,2} + \bar{Y}_{2,2} \right)$$
2. **Main Effect of Routing:**
   $$\theta_{\text{Routing}} = \frac{1}{2}\left( \bar{Y}_{1,1} + \bar{Y}_{1,2} \right) - \frac{1}{2}\left( \bar{Y}_{2,1} + \bar{Y}_{2,2} \right)$$
3. **Placement-Routing Interaction:**
   $$\theta_{\text{Interaction}} = \left( \bar{Y}_{1,1} - \bar{Y}_{2,1} \right) - \left( \bar{Y}_{1,2} - \bar{Y}_{2,2} \right)$$

**Hypothesis Decision Rules:**
- If $\theta_{\text{Placement}} > 0$ with $p < 0.01$ and $\theta_{\text{Routing}} \approx 0$, then placement causality is empirically supported.
- If $\theta_{\text{Interaction}} > 0$, calibration-aware routing is beneficial *only* when constrained to degraded topologies.
