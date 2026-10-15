# Phase 4C: Independent Adversarial Verification Report

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** Quantum Compilation & Zero-Noise Extrapolation Showcase Benchmark  
**Phase:** Phase 4C — Independent Adversarial Verification & Final Pilot Authorization Gate  
**Date:** October 11, 2026  
**Auditor:** Independent Adversarial Scientific Auditor  
**Target Directory:** [`audit/phase4c/`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase4c/)  
**Primary Artifacts:**
- [`independent_adversarial_suite.py`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase4c/independent_adversarial_suite.py)
- [`adversarial_test_results.json`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase4c/adversarial_test_results.json)
- [`final_authorization_gate.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase4c/final_authorization_gate.md)

---

## 1. Executive Summary & Adversarial Mandate

The Phase 4A and Phase 4B reviews reported passing unit tests and validated the repair of critical software bugs (measurement permutation tracking, noise channel bypass, mild failure invariance, and silent ZNE clipping). However, a passing unit test does not establish scientific validity.

As an adversarial scientific auditor, this investigation independently inspected source code, executed stress tests, and challenged theoretical assumptions.

### Key Adversarial Findings

1. **Measurement Mapping Verification (Audit 1):** Verified that the repaired measurement mapping eliminates the SWAP mis-tracking bug. Using `initial_layout` collapses observable fidelity to $0.250000$, whereas `repaired_mapping` achieves exact noiseless fidelity $1.000000000000000$ ($\Delta < 10^{-15}$). However, a critical assumption was identified: the mapping assumes logical qubit $i$ is measured into classical bit $meas[i]$. If classical bits are reordered arbitrarily, the mapping conflates classical bit indices with logical qubits.
2. **Refutation of the "Upper Bound" Noise Claim (Audit 2):** Phase 4B claimed that composing thermal relaxation with depolarizing noise derived from reported randomized benchmarking (RB) values forms a "conservative upper bound" on physical gate infidelity. **This claim is scientifically false and is formally retracted.**
   - Qiskit's `depolarizing_error(p, n)` defines infidelity as $r = \frac{2^n - 1}{2^n} p$. Because `repaired_simulator.py` passed reported error $r$ directly as $p$, the simulated depolarizing channel produces only **50% of the 1Q RB error** ($0.50\times$) and **75% of the 2Q coupler error** ($0.75\times$).
   - As a result, the composite channel infidelity ($r_{\text{comp}} = 0.000251$) is actually **lower** than the reported RB error alone ($r_{\text{RB}} = 0.000300$).
   - Coherent errors (over-rotations, crosstalk) have diamond norm distances scaling as $\epsilon_\diamond \sim \sqrt{r} \gg r$. No Markovian composite model can mathematically upper-bound coherent physical device infidelity.
   - The model must be reclassified as a **phenomenological composite Markovian noise model**.
3. **Topology and Benchmark Asymmetry (Audit 3):** The simulated graph is confirmed to be an **idealized 156-qubit Cartesian 2D grid** (undirected degree min 2, max 4, mean 3.68), completely distinct from the physical IBM Marrakesh heavy-hex processor (degree $\le 3$). Furthermore, the custom L1 router uses hard additive penalties ($+50$ node penalty, $+100$ edge penalty) for degraded macrostates that are withheld from Qiskit's `Target`, creating an informational asymmetry.
4. **ZNE Model Stress-Testing (Audit 4):** CX gate folding strictly preserves circuit unitaries. However, the prespecified Constrained Monotonic Exponential model ($A e^{-\alpha s}$, $0 \le A \le 1, \alpha \ge 0$) is **strictly restricted to positive projector/fidelity observables**. It completely collapses ($A \to 0$) on negative expectation values (such as Pauli observables). Furthermore, the simulation is deterministic (density matrix expectation values without shot noise); on hardware with finite sampling, non-monotonic fluctuations will trigger the $\alpha = 0$ boundary constraint.

---

## 2. Audit 1 — Independent Verification of Measurement and Layout Correctness

### 2.1 Contrast Test: Repaired Mapping vs. Initial Layout
An independent test was constructed using a 3-qubit permutation-asymmetric circuit requiring routing SWAPs:
$$\lvert \psi \rangle = \frac{1}{\sqrt{2}} (\lvert 101 \rangle + \lvert 111 \rangle)$$
The target coupling is a linear chain $0 - 1 - 2$. Executing $CX(0, 2)$ forces the compiler to insert a SWAP between wires 0 and 1.
- **Transpiled Final Placement:** Logical qubit 0 resides on physical wire 0; logical qubit 1 resides on physical wire 2; logical qubit 2 resides on physical wire 1 (`{0: 0, 1: 2, 2: 1}`).
- **Repaired Measurement Mapping:** Extracts `{0: 0, 1: 2, 2: 1}` from `measure p -> meas[i]`.
  $$\langle P_{\text{ideal}} \rangle = 1.000000000000000 \quad (\Delta = 2.22 \times 10^{-16})$$
- **Naive Initial Layout (`{0: 0, 1: 1, 2: 2}`):**
  $$\langle P_{\text{ideal}} \rangle = 0.250000000000000 \quad (\Delta = -0.750000)$$
- **Conclusion:** **PASS**. The repaired measurement mapping definitively resolves the SWAP mis-tracking bug.

### 2.2 Classical Bit Reordering Limitation
In [`repaired_measurement.py:31-37`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase4/repaired_measurement.py#L31-L37):
```python
p_qubit = circuit.find_bit(inst.qubits[0]).index
c_bit = circuit.find_bit(inst.clbits[0]).index
if c_bit < num_logical:
    mapping[c_bit] = p_qubit
```
- **Adversarial Check:** A circuit measuring $q_0 \to c_1$ and $q_1 \to c_0$ was passed to `extract_transpiled_measurement_mapping`.
- **Result:** Returned `{0: 1, 1: 0}`. The mapping treats classical bit index $c$ as logical qubit $c$.
- **Scientific Limitation:** The mapping is strictly valid when the logical circuit uses standard `measure_all()` convention ($q_i \to meas[i]$). If a circuit explicitly reorders classical registers, classical bit indices will be conflated with logical qubits. This boundary condition must be enforced as a pipeline invariant.

### 2.3 Partial Measurement Handling
When a circuit contains fewer measurement operations than logical qubits (`len(meas_map) < num_logical`):
- `get_subsystem_logical_to_physical_mapping()` detects the length mismatch and falls back to Qiskit's `_layout.final_index_layout()`.
- If the circuit was routed by a custom router that does not attach a Qiskit `_layout` object, it falls back to `{i: i}` unless `custom_final_layout` is explicitly provided.

---

## 3. Audit 2 — Challenge the Composite Noise Model

### 3.1 Depolarizing Channel Parameter Conversion Discrepancy
In Qiskit, `depolarizing_error(param, num_qubits)` parameterizes the channel as:
$$\mathcal{E}(\rho) = (1 - \lambda)\rho + \lambda \frac{I}{2^n}$$
The average gate fidelity $F_{\text{avg}}$ and average gate infidelity $r$ are given by:
$$F_{\text{avg}} = 1 - r = 1 - \frac{2^n - 1}{2^n} \lambda \implies r = \frac{2^n - 1}{2^n} \lambda$$
To achieve an average gate infidelity equal to reported randomized benchmarking error $r_{\text{RB}}$, the depolarizing parameter must be:
$$\lambda = \frac{2^n}{2^n - 1} r_{\text{RB}}$$
- For 1 qubit ($n=1, d=2$): $\lambda = 2 r_{\text{RB}}$.
- For 2 qubits ($n=2, d=4$): $\lambda = \frac{4}{3} r_{\text{edge}}$.

**The Source Code Discrepancy:**
In [`repaired_simulator.py:147`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase4/repaired_simulator.py#L147) and [`repaired_simulator.py:180`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase4/repaired_simulator.py#L180):
- `get_1q_depolarizing_channel(err_1q)` passes `err_1q` directly as $\lambda$.
  $$\text{Actual Channel Infidelity: } r_{\text{actual}} = \frac{1}{2} \text{err}_{1Q} = 0.50 \times \text{Reported RB Error}$$
- `get_2q_depolarizing_channel(err_cx)` passes `err_cx` directly as $\lambda$.
  $$\text{Actual Channel Infidelity: } r_{\text{actual}} = \frac{3}{4} \text{err}_{CX} = 0.75 \times \text{Reported Coupler Error}$$

### 3.2 Formal Refutation of the "Conservative Upper Bound" Claim
Phase 4B claimed: *"The composite noise model superimposes thermal relaxation and depolarizing gate errors to establish a rigorous, conservative noise envelope (upper bound)."*

**Empirical Refutation:**
Evaluated with typical calibration telemetry ($T_1 = 250\mu\text{s}, T_2 = 150\mu\text{s}, \tau_{1Q} = 35\text{ns}, r_{\text{RB}} = 0.0003$):
- Thermal Relaxation Infidelity alone: $r_{\text{therm}} = 1.011 \times 10^{-4}$.
- Simulated Depolarizing Infidelity: $r_{\text{depol}} = 1.500 \times 10^{-4}$ (due to the 50% parameter scaling).
- Composite Channel Infidelity:
  $$r_{\text{comp}} = 1.0 - F_{\text{avg}}(\mathcal{E}_{\text{depol}} \circ \mathcal{E}_{\text{therm}}) = \mathbf{0.000251}$$
- **Finding:** $r_{\text{comp}} = 0.000251 < r_{\text{RB}} = 0.000300$.
- Because of the parameter scaling factor, the composite channel infidelity is **lower** than the reported RB error alone.

**Theoretical Refutation (Coherent & Non-Markovian Errors):**
Even if the parameter were scaled by $2\times$ ($r_{\text{comp}} \to 0.000401$), Markovian average gate infidelity does not upper-bound physical device infidelity:
- A coherent over-rotation of angle $\theta = \sqrt{8 r_{\text{RB}}} \approx 0.049\text{ rad}$ produces an average infidelity of $r = 0.0003$.
- However, its diamond norm distance is $\epsilon_\diamond \approx \theta \approx 0.049$, which is over **100 times larger** than the Markovian diamond distance ($2 r = 0.0006$).
- Coherent errors, spectator crosstalk, and non-Markovian low-frequency flux noise can cause constructive interference along deep circuits, degrading physical fidelity far worse than any composite Markovian model.

> [!CAUTION]
> **Formal Retraction:** The claim that the composite noise model is a "conservative upper bound on total physical gate infidelity" is retracted. The model is correctly characterized as a **phenomenological composite Markovian noise model**.

### 3.3 Channel Physical Validity & Trace Preservation
- Evaluated Choi matrices across baseline, mild ($1.5\times$), and severe ($20\times$) degradation regimes.
- Minimum Choi eigenvalue is strictly non-negative ($\lambda_{\min} \ge 0.00 \times 10^{-12}$).
- Trace preservation $\operatorname{Tr}(\mathcal{E}(\rho)) = 1$ holds to machine precision ($< 10^{-16}$).
- The channels are completely positive and trace-preserving (CPTP).

---

## 4. Audit 3 — Verify Routing and Topology Claims

### 4.1 Topology Verification
- **Simulated Hardware Graph:** Built by `QuantumHardwareGraph("ibm_marrakesh", num_qubits=156, width=12, height=13)`.
- **Lattice Structure:** A Cartesian 2D grid with bidirectional edges.
- **Degree Distribution:**
  - Undirected degree: $\min = 2$ (corners), $\max = 4$ (interior), $\text{mean} = 3.68$.
  - In/out degree: $\min = 2$, $\max = 4$, total directed degree up to 8.
- **Physical IBM Marrakesh Contrast:** Physical IBM Heron processors use a **heavy-hexagonal lattice** where physical qubits have degree at most 3 (vertices have degree 2 or 3).
- **Finding:** The simulated graph has higher connectivity than the physical device. Routing on a 2D grid requires fewer SWAPs than routing on a heavy-hex graph.

### 4.2 Benchmark Fairness & Scoring Asymmetry
Inspected `ShowcaseL1Router` vs. standard Qiskit transpilation in `audit/showcase/run_showcase_benchmark.py`:
- In `routing/hardware_graph.py:119-126`, degraded physical qubits receive explicit macrostate penalty scores:
  - `Macro_State == 1`: Readout multiplier $8.0\times$, state penalty $+1.5$.
  - `Macro_State == 2`: Gate multiplier $6.0\times$, state penalty $+1.5$.
  - `Macro_State == 3`: State penalty **$+50.0$** (nodes) and **$+100.0$** (edges).
- `ShowcaseL1Router` uses these penalty terms in its A* beam search heuristic to actively steer paths away from degraded regions.
- In contrast, Qiskit's `Target` (constructed via `build_target` in `demo_validation.py:83`) receives only effective physical gate error rates:
  $$\text{eff\_cx\_err} = 1.0 - (1.0 - cx\_err) e^{-300\text{ns}/\min(T_1, T_2)}$$
  Qiskit `Target` **never receives the $+50.0$ or $+100.0$ macrostate penalty**.
- **Finding:** The comparison between L1 Router and standard Qiskit transpilation is an **asymmetric information benchmark**: L1 Router possesses prior knowledge of the discrete operational macrostate and applies heavy avoidance penalties, whereas Qiskit is given only physical error rates. This must be disclosed as an explicit research condition.

---

## 5. Audit 4 — Stress-Testing the Prespecified ZNE Estimator

The primary prespecified mitigation estimator is:
$$\hat{E}_{\text{mitigated}} = A, \quad \text{fitted from } E(s) = A e^{-\alpha s} \quad \text{with } 0.0 \le A \le 1.0, \; \alpha \ge 0.0$$

A stress suite evaluated 6 canonical edge-case profiles with scale factors $s \in [1.0, 2.0, 3.0]$:

| Stress Profile | Input $\vec{E} = [E_1, E_2, E_3]$ | Raw Linear | Raw Richardson | Constrained Exp ($A$) | Fitted $\alpha$ | Convergence | Primary Assessment |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **A. Monotonic Decay** | $[0.95, 0.90, 0.85]$ | $1.0000$ | $1.0000$ | **$1.0000$** | $0.0535$ | **True** | **PASS:** Recovers exact ideal fidelity. |
| **B. Noisy / Non-Monotonic** | $[0.85, 0.88, 0.80]$ | $0.8933$ | $0.7100$ | **$0.8935$** | $0.0290$ | **True** | **PASS:** Constrained Exp outperforms Richardson ($0.7100$), which collapsed due to curvature. |
| **C. Nearly Flat** | $[0.999, 0.998, 0.998]$ | $0.9993$ | $1.0010$ | **$0.9993$** | $0.0005$ | **True** | **PASS:** Bounded within physical limits; avoids Richardson overshoot. |
| **D. Deep Collapse** | $[0.0625, 0.0625, 0.0625]$ | $0.0625$ | $0.0625$ | **$0.0625$** | $0.0001$ | **True** | **PASS (HONEST):** Reports unmitigated collapse ($0.0625$); error vs. ideal ($0.9375$) is disclosed. |
| **E. Negative Expectation** | $[-0.50, -0.60, -0.70]$ | $-0.4000$ | $-0.4000$ | **$0.0000$** | $14.25$ | **True** | **CRITICAL LIMITATION:** Fails completely on negative observables; hits $A=0$ boundary. |
| **F. Anomalous Growth** | $[0.60, 0.70, 0.80]$ | $0.5000$ | $0.5000$ | **$0.7000$** | $0.0000$ | **True** | **BOUNDARY HIT:** Enforcing $\alpha \ge 0$ collapses model to horizontal mean ($A=0.7000$). |

### 5.1 Critical Limitations of the Prespecified Estimator
1. **Observable Domain Restriction:** The constrained exponential model $A e^{-\alpha s}$ ($0 \le A \le 1$) is **strictly restricted to projector expectation values and fidelity metrics** ($\langle P \rangle \in [0, 1]$). It cannot be used for general Pauli expectation values (such as $\langle Z \rangle \in [-1, 1]$) without affine shifting:
   $$\tilde{E} = \frac{\langle O \rangle + 1}{2}$$
2. **Deterministic Simulation Context:** The current simulation pipeline computes deterministic statevector/density-matrix expectation values (equivalent to $N_{\text{shots}} = \infty$). It does not simulate statistical finite-sampling shot noise. On physical hardware, shot noise ($\sigma \sim 1/\sqrt{N}$) can create non-monotonic profiles (like Profile B), where the estimator may hit the $\alpha = 0$ boundary.

---

## 6. Audit Classification Matrix

| Finding ID | Domain | Classification | Citation | Description |
| :--- | :--- | :---: | :--- | :--- |
| **F-01** | Measurement Mapping | **PASS** | `test_adv_1_1` | Repaired mapping tracks SWAPs to machine precision ($\Delta < 10^{-15}$). Naive layout drops to $0.25$. |
| **F-02** | Classical Bit Reordering | **PASS (RESTRICTED)** | `test_adv_1_2` | Pipeline invariant: Valid only when $q_i \to meas[i]$ convention (`measure_all()`) is used. |
| **F-03** | Depolarizing Conversion | **FAIL (DOCUMENTED)** | `test_adv_2_1` | Conflation of $p$ with $r$: actual channel infidelity is $0.50\times$ (1Q) and $0.75\times$ (2Q) of reported calibration values. |
| **F-04** | Upper Bound Claim | **FAIL (RETRACTED)** | `test_adv_2_2` | Retracted claim of "conservative upper bound". Model reclassified as phenomenological composite Markovian model. |
| **F-05** | Channel CPTP Validity | **PASS** | `test_adv_2_3` | All Kraus channels have non-negative Choi eigenvalues and trace preservation to $< 10^{-16}$. |
| **F-06** | Topology Definition | **PASS (RECLASSIFIED)** | `test_adv_3_1` | Confirmed 156-qubit 2D grid ($\text{deg} \le 4$). Physical IBM Marrakesh claims prohibited. |
| **F-07** | Router Scoring Asymmetry | **PASS (DISCLOSED)** | `prepilot_review.md:§3` | Custom router possesses macrostate penalty prior knowledge ($+50/+100$) not provided to Qiskit `Target`. |
| **F-08** | ZNE Unitary Folding | **PASS** | `test_adv_4_1` | CX folding strictly preserves logical unitary equivalence at scales $s=2.0$ and $s=3.0$. |
| **F-09** | ZNE Observable Domain | **PASS (RESTRICTED)** | `test_adv_4_2` | Constrained exponential valid exclusively for $\langle P \rangle \in [0, 1]$. Negative Pauli observables unsupported. |
| **F-10** | Deterministic Execution | **PASS (DOCUMENTED)** | `adversarial_test_results.json` | Density-matrix evaluation has zero shot noise ($N_{\text{shots}} = \infty$). |

---

## 7. Sign-off and Gate Recommendation

See [`audit/phase4c/final_authorization_gate.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase4c/final_authorization_gate.md) for the final gate determination and pilot authorization conditions.
