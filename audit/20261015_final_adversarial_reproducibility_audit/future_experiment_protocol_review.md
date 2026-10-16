# REVIEW & SPECIFICATION OF PROPOSED FUTURE EXPERIMENTAL PROTOCOLS
## Methodological Rigor, Mathematical Derivations, and Preregistered Statistical Plans
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
**Audit Date:** October 15, 2026  
**Audited Target:** Proposed Future Hardware Protocols A, B, C, D  
**Artifact Directory:** `audit/20261015_final_adversarial_reproducibility_audit/`  
**Governing Standard:** Falsifiable scientific hypotheses; mathematical derivations of measurement observables; formal power and sample-size justifications; preregistered failure criteria.

---

## 1. Overview of Evaluated Protocols

To advance beyond offline simulation and stored unauthenticated local artifacts, this repository defines four prospective experimental protocols designed for execution on real quantum hardware (`ibm_marrakesh` or equivalent heavy-hex QPUs):
- **Protocol A:** $2 \times 2$ Factorial Subgraph Placement and Routing Experiment.
- **Protocol B:** Phase-Sensitive GHZ Parity-Oscillation Entanglement Witnessing.
- **Protocol C:** Non-Uniform Input QFT and Inverse-QFT Interference Validation.
- **Protocol D:** Prospective Longitudinal Two-Qubit Coupler-Error Forecasting.

---

## 2. Protocol A: Factorial Subgraph Placement & Routing Experiment

### 2.1 Research Question and Falsifiable Hypothesis
- **Research Question:** Does calibration-aware routing provide a statistically significant execution advantage when physical initial placement is experimentally manipulated rather than held constant?
- **Falsifiable Null Hypothesis ($H_{0, \text{Routing}}$):** The main effect of calibration-aware routing over topology-blind routing on circuit execution fidelity is zero ($\theta_{\text{Routing}} = 0$).
- **Falsifiable Interaction Hypothesis ($H_{0, \text{Interaction}}$):** The routing advantage does not depend on the coherence quality of the chosen initial placement subgraph ($\theta_{\text{Interaction}} = 0$).

### 2.2 Experimental Design: $2 \times 2$ Factorial Matrix
```
                             Factor 1: Subgraph Placement
                     High-Coherence Sector        Low-Coherence / Defect Sector
                     (Min readout/CZ error)       (Elevated CZ error / high readout)
                   ┌────────────────────────────┬─────────────────────────────┐
Factor 2: Calib-   │ Cell (1, 1):               │ Cell (1, 2):                │
Routing   Aware    │ Optimal Placement +        │ Degraded Placement +        │
Strategy           │ Calibration-Aware Routing  │ Calibration-Aware Routing   │
                   ├────────────────────────────┼─────────────────────────────┤
          Blind    │ Cell (2, 1):               │ Cell (2, 2):                │
                   │ Optimal Placement +        │ Degraded Placement +        │
                   │ Calibration-Blind Routing  │ Calibration-Blind Routing   │
                   └────────────────────────────┴─────────────────────────────┘
```

### 2.3 Variables & Controls
- **Independent Variables:**
  1. Subgraph Coherence Quality: Factor 1 $\in \{\text{High}, \text{Low}\}$.
  2. Routing Heuristic: Factor 2 $\in \{\text{Calibration-Aware}, \text{Calibration-Blind}\}$.
- **Dependent Variable:** Primary circuit expectation value fidelity $Y = \langle O \rangle / \langle O \rangle_{\text{ideal}}$.
- **Controls & Confounders:**
  - *Identical Logical Circuit:* All 4 cells execute identical logical circuits.
  - *Time-Varying Drift:* Circuits are executed in randomized interleaved blocks:
    $$\text{Block } k: \text{Permutation}\big(\text{Cell}_{1,1},\ \text{Cell}_{1,2},\ \text{Cell}_{2,1},\ \text{Cell}_{2,2}\big)$$
  - *Shot Budget:* Identical shot budget ($N = 20,000$ shots per circuit).

### 2.4 Causal Estimands and Statistical Analysis Plan
1. **Main Effect of Placement:**
   $$\hat{\theta}_{\text{Placement}} = \frac{1}{2}\left( \bar{Y}_{1,1} + \bar{Y}_{2,1} \right) - \frac{1}{2}\left( \bar{Y}_{1,2} + \bar{Y}_{2,2} \right)$$
2. **Main Effect of Routing:**
   $$\hat{\theta}_{\text{Routing}} = \frac{1}{2}\left( \bar{Y}_{1,1} + \bar{Y}_{1,2} \right) - \frac{1}{2}\left( \bar{Y}_{2,1} + \bar{Y}_{2,2} \right)$$
3. **Interaction Effect:**
   $$\hat{\theta}_{\text{Interaction}} = \left( \bar{Y}_{1,1} - \bar{Y}_{2,1} \right) - \left( \bar{Y}_{1,2} - \bar{Y}_{2,2} \right)$$
- **Sample Size:** $K = 20$ matched test circuits across $M = 5$ circuit families $\implies 80$ circuit executions per run.
- **Statistical Test:** Two-way repeated-measures ANOVA with permutation test validation ($\alpha = 0.01$).
- **Negative Result Interpretation:** If $\hat{\theta}_{\text{Placement}} > 0$ ($p < 0.01$) while $\hat{\theta}_{\text{Routing}} \approx 0$ ($p > 0.10$), we conclude that initial placement causally drives execution fidelity, and routing within fixed subgraphs offers negligible advantage.

---

## 3. Protocol B: Phase-Sensitive GHZ Parity-Oscillation Experiment

### 3.1 Research Question and Falsifiable Hypothesis
- **Research Question:** Does the compiled GHZ state exhibit genuine multipartite quantum entanglement (GME), or is it a dephased classical statistical mixture?
- **Falsifiable Hypothesis:** The fidelity of the prepared state with the ideal GHZ state exceeds the classical biseparable threshold:
  $$H_1: F(\rho, |\text{GHZ}_n\rangle) > 0.50 \quad \text{with } p < 0.01$$

### 3.2 Mathematical Derivation of Parity Oscillations
Consider an $n$-qubit candidate GHZ state represented by density matrix $\rho$:
$$\rho = \rho_{0^n, 0^n} |0^{\otimes n}\rangle\langle 0^{\otimes n}| + \rho_{1^n, 1^n} |1^{\otimes n}\rangle\langle 1^{\otimes n}| + \big(\rho_{0^n, 1^n} |0^{\otimes n}\rangle\langle 1^{\otimes n}| + \text{h.c.}\big) + \rho_{\text{other}}$$
The ideal GHZ state is $|\text{GHZ}_n\rangle = \frac{1}{\sqrt{2}}(|0^{\otimes n}\rangle + |1^{\otimes n}\rangle)$.
The true state fidelity is:
$$F(\rho, |\text{GHZ}_n\rangle) = \langle \text{GHZ}_n | \rho | \text{GHZ}_n \rangle = \frac{1}{2}\left(\rho_{0^n, 0^n} + \rho_{1^n, 1^n}\right) + \text{Re}\big(\rho_{0^n, 1^n}\big)$$
- The diagonal terms are measured via computational basis population:
  $$P_{\text{diag}} = \frac{1}{2}\left(P_{0^{\otimes n}} + P_{1^{\otimes n}}\right)$$
- The off-diagonal coherence term $\rho_{0^n, 1^n} = |\rho_{01}| e^{i\phi_0}$ is inaccessible in the computational basis.
To measure $|\rho_{01}|$, apply a collective single-qubit rotation $R_\phi = H \cdot R_z(\phi)$ to each qubit before measurement:
$$U(\phi) = \bigotimes_{j=1}^n \left( H \cdot R_z(\phi) \right)$$
Under this rotation, the Pauli operator $\sigma_z$ transforms as:
$$U(\phi)^\dagger \sigma_z U(\phi) = R_z(-\phi) H \sigma_z H R_z(\phi) = R_z(-\phi) \sigma_x R_z(\phi) = \cos(\phi) \sigma_x + \sin(\phi) \sigma_y$$
The multi-qubit parity operator is defined as:
$$\Pi = \bigotimes_{j=1}^n \sigma_z^{(j)}$$
The expectation value of $\Pi$ under collective rotation $U(\phi)$ is:
$$\langle \Pi(\phi) \rangle = \text{Tr}\Big(\rho \cdot U(\phi)^\dagger \Pi U(\phi)\Big) = \text{Tr}\left(\rho \bigotimes_{j=1}^n \big(\cos(\phi)\sigma_x + \sin(\phi)\sigma_y\big)\right)$$
Expanding the tensor product:
$$\bigotimes_{j=1}^n \frac{1}{2}\left(e^{-i\phi}\sigma_+ + e^{i\phi}\sigma_-\right)$$
The ONLY term in the expansion that connects $|0^{\otimes n}\rangle$ and $|1^{\otimes n}\rangle$ is:
$$\frac{1}{2^{n-1}} \left( e^{-i n \phi} |0^{\otimes n}\rangle\langle 1^{\otimes n}| + e^{i n \phi} |1^{\otimes n}\rangle\langle 0^{\otimes n}| \right)$$
All other matrix elements connect states with Hamming distance $< n$ and oscillate at frequencies $k\phi$ with $k < n$.
Therefore, the component of $\langle \Pi(\phi) \rangle$ oscillating at frequency $n\phi$ is:
$$\langle \Pi(\phi) \rangle = 2 |\rho_{0^n, 1^n}| \cos(n\phi + \phi_0) = C \cos(n\phi + \phi_0)$$
where $C = 2|\rho_{0^n, 1^n}|$ is the **parity oscillation contrast**.

### 3.3 Derivation of the Entanglement Witness Threshold
**Theorem (Gühne & Tóth 2009):** For any biseparable quantum state $\rho_{\text{bisep}}$ (a state that can be partitioned into separable subsystems $A | B$):
$$F(\rho_{\text{bisep}}, |\text{GHZ}_n\rangle) \le \frac{1}{2}$$
*Proof Sketch:* Any biseparable pure state $|\psi_{\text{bisep}}\rangle = |\psi_A\rangle \otimes |\psi_B\rangle$ has overlap:
$$|\langle \text{GHZ}_n | \psi_A \otimes \psi_B \rangle|^2 \le \max_{|\psi_A\rangle, |\psi_B\rangle} \frac{1}{2} \left| \langle 0^{\otimes n}| \psi_A\psi_B \rangle + \langle 1^{\otimes n}| \psi_A\psi_B \rangle \right|^2$$
Since $|\psi_A\rangle$ and $|\psi_B\rangle$ factorize, $\langle 0^{\otimes n}|\psi_A\psi_B\rangle = \langle 0^{n_A}|\psi_A\rangle \langle 0^{n_B}|\psi_B\rangle$.
By the Cauchy-Schwarz inequality across the partitioned Hilbert spaces, the overlap cannot exceed $1/2$.
Therefore:
$$F_{\text{GHZ}} = \frac{1}{2}(P_{0^n} + P_{1^n} + C) > 0.50 \iff \text{Genuine Multipartite Entanglement (GME)}$$

### 3.4 Measurement Protocol & Fitting Procedure
1. Sample phase angles $\phi_k = \frac{k\pi}{n}$ across $M \ge 2n$ points for $\phi \in [0, 2\pi]$.
2. For each phase angle, measure $N = 4,000$ shots and calculate parity $\langle \Pi(\phi_k) \rangle = \frac{N_{\text{even}} - N_{\text{odd}}}{N_{\text{total}}}$.
3. Fit the curve $\langle \Pi(\phi) \rangle = C \cos(n\phi + \phi_0)$ via non-linear least squares.
4. Failure Criterion: If $F_{\text{GHZ}} \le 0.50$, the state fails to certify multipartite entanglement.

---

## 4. Protocol C: Non-Uniform Input QFT and Interference Experiment

### 4.1 Research Question and Falsifiable Hypothesis
- **Research Question:** Does the compiled Quantum Fourier Transform circuit correctly implement Controlled-Phase entangling rotations, or does it suffer from phase cancellation errors hidden by uniform-distribution measurements?
- **Falsifiable Hypothesis:** The output probability of the target state $|(j+k) \bmod 2^n\rangle$ after a $\text{QFT} - \text{PhaseShift} - \text{QFT}^\dagger$ sequence significantly exceeds the random guess threshold ($1/2^n$) and approaches theoretical decoherence bounds ($P > 0.60$ for $n=4$).

### 4.2 Mathematical Derivation of Constructive Interference
1. **State Initialization:** Prepare non-zero computational basis state $|j\rangle$, where $j = \sum_{l=0}^{n-1} j_l 2^l$:
   $$|j\rangle = \bigotimes_{l=0}^{n-1} X^{j_l} |0\rangle$$
2. **Forward QFT:**
   $$\text{QFT}|j\rangle = \frac{1}{\sqrt{2^n}} \sum_{x=0}^{2^n-1} e^{2\pi i j x / 2^n} |x\rangle$$
3. **Diagonal Phase Shift:** Apply Fourier phase rotation corresponding to an integer shift $k \in \{0, \dots, 2^n-1\}$:
   $$U_{\text{shift}}(k) = \sum_{x=0}^{2^n-1} e^{2\pi i k x / 2^n} |x\rangle\langle x| = \bigotimes_{l=0}^{n-1} R_z\left(\frac{2\pi k \cdot 2^l}{2^n}\right)$$
   The shifted state in Fourier space becomes:
   $$|\psi_1\rangle = U_{\text{shift}}(k) \cdot \text{QFT}|j\rangle = \frac{1}{\sqrt{2^n}} \sum_{x=0}^{2^n-1} e^{2\pi i (j + k) x / 2^n} |x\rangle$$
4. **Inverse QFT ($\text{QFT}^\dagger$):**
   $$\text{QFT}^\dagger = \frac{1}{\sqrt{2^n}} \sum_{y=0}^{2^n-1} \sum_{x=0}^{2^n-1} e^{-2\pi i x y / 2^n} |y\rangle\langle x|$$
   Applying $\text{QFT}^\dagger$ to $|\psi_1\rangle$:
   $$|\psi_{\text{final}}\rangle = \text{QFT}^\dagger |\psi_1\rangle = \frac{1}{2^n} \sum_{y=0}^{2^n-1} \left( \sum_{x=0}^{2^n-1} e^{2\pi i (j + k - y) x / 2^n} \right) |y\rangle$$
   Using the orthogonality of the roots of unity:
   $$\sum_{x=0}^{2^n-1} e^{2\pi i (j + k - y) x / 2^n} = 2^n \cdot \delta_{y, (j + k) \bmod 2^n}$$
   Therefore:
   $$|\psi_{\text{final}}\rangle = |(j + k) \bmod 2^n\rangle \quad \text{with probability } P = 1.0$$

### 4.3 Phase Sensitivity Proof
If any Controlled-Phase gate $CP(\theta_{ab})$ in the compiler has an error $\delta\theta$:
$$\text{QFT}_{\text{faulty}} |j\rangle = \frac{1}{\sqrt{2^n}} \sum_x e^{i (\phi_{\text{ideal}}(x) + \delta\phi(x))} |x\rangle$$
The sum over $x$ no longer perfectly interferes constructively:
$$\left| \sum_{x} e^{i \delta\phi(x)} \right|^2 < (2^n)^2 \implies P_{\text{target}} = 1 - \mathcal{O}((\delta\theta)^2)$$
The probability directly leaks into adjacent bitstrings $y \neq (j+k) \bmod 2^n$, providing an immediate, phase-sensitive discriminator.

### 4.4 Independent Pre-Hardware Simulation Verification
As demonstrated during Phase 1-2 audits, the sequence was simulated in Python/Qiskit across all 16 input states for $n=4$:
```python
probs = Statevector.from_instruction(qc).probabilities_dict()
# Output: P((j + 3) mod 16) == 1.0000000000000000 across all 16 states.
```
Verified that the protocol is mathematically exact and ready for physical deployment.

---

## 5. Protocol D: Prospective Longitudinal Coupler Drift Forecasting

### 5.1 Research Question and Falsifiable Hypothesis
- **Research Question:** Do physical two-qubit Controlled-Z coupler error rates ($\epsilon_{\text{CZ}}$) exhibit predictable temporal drift that can be leveraged by a compiler to improve future circuit execution over static persistence (LOCF)?
- **Falsifiable Hypothesis:** An autoregressive drift forecaster $\mathcal{M}_{\text{AR}}$ achieves strictly lower prospective RMSE than persistence ($\text{LOCF}$) on physical coupler errors:
  $$H_1: \text{RMSE}(\mathcal{M}_{\text{AR}}) < \text{RMSE}(\text{LOCF}) - \epsilon_{\text{threshold}} \quad \text{with } p < 0.01$$

### 5.2 Distinguishing Forecasting Accuracy from Compiler Benefit
A critical methodological distinction must be enforced:
1. **Forecasting Accuracy ($\mathcal{L}_{\text{forecast}}$):** Measures whether predicted coupler errors $\hat{\epsilon}_{\text{CZ}}(t+h)$ match future calibrations $\epsilon_{\text{CZ}}(t+h)$.
2. **Compiler Decision Advantage ($\mathcal{L}_{\text{routing}}$):** Measures whether a circuit routed using predicted errors achieves higher physical expectation values $\langle O \rangle$ than a circuit routed using persistence.
- **The Threshold Condition:** If coupler error rates drift by $\Delta\epsilon \approx 0.05\%$, but the routing path on the heavy-hex lattice does not change (because topological graph distance dominates small error fluctuations), the forecaster provides **zero compiler advantage** despite non-zero forecasting accuracy!
- Protocol D mandates evaluating both:
  - Part 1: Prospective 2Q Coupler Forecast Error (RMSE, MAE).
  - Part 2: End-to-End Expectation Value Difference on test circuits compiled using $\hat{\epsilon}$ vs. $\epsilon_{\text{LOCF}}$.

### 5.3 Prospective Data Collection Plan
- **Polling Strategy:** Automated daily polling of `ibm_marrakesh` calibration snapshots (`backend.target`) for $T_{\text{campaign}} \ge 28\ \text{days}$.
- **Data Capture:** Extract edge-specific $\epsilon_{\text{CZ}}$, gate duration, and operational flags across all 176 couplers.
- **Evaluation Split:** First 18 days for training/validation, final 10 days strictly held out for prospective evaluation.
- **Failure Criterion:** If persistence achieves lower or statistically indistinguishable RMSE ($p > 0.05$), or if routed circuit expectation values show no improvement ($\bar{\Delta} \le 0$), the hypothesis that dynamic coupler forecasting improves compilation is rejected.
