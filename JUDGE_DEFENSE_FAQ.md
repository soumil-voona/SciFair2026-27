# JUDGE DEFENSE CHEAT SHEET: FREQUENTLY ASKED ADVERSARIAL QUESTIONS
## ISEF / STS Competition Defense Dossier — Systems Software & Quantum Information

This document prepares the student researcher to defend every claim, number, and methodology against expert quantum computing judges, computer systems professors, and industry compiler engineers.

---

### Q1: "Earlier literature and preliminary drafts in your project claimed a 36.68% circuit depth reduction and >99.9% fidelity. What happened to those claims?"
> **Defensible Response:**  
> "Those preliminary claims were completely invalid, and I retracted them after conducting an adversarial methodological audit of the compiler codebase.  
> Specifically, the historical compiler emitted un-decomposed high-level Controlled-Phase (`cp`) gates. In the target processor's native physical basis (`['cz', 'rz', 'sx', 'x']`), each `cp` gate decomposes into at least two physical CZ gates and single-qubit rotations. Because the simulator was evaluated on un-decomposed gates, two-qubit noise channels were completely bypassed. When strictly decomposed into the native basis, the historical compiler actually suffered an **+18.2% depth overhead** over IBM Level 3.  
> Furthermore, the >99.9% fidelity claim was an artifact of applying Zero-Noise Extrapolation to classical mathematical statevector overlaps rather than measurable physical Hermitian expectation values.  
> In my audited work, all circuits are strictly transpiled into native physical basis gates, evaluated under authentic prospective calibration noise from `ibm_marrakesh`, and mitigated strictly on physical Hermitian observables."

---

### Q2: "Did you run these benchmarks on real physical quantum processors or in simulation?"
> **Defensible Response:**  
> "The compiler benchmarks in this paper are evaluated under **calibrated quantum simulation** using Qiskit Aer's `Estimator` primitive with a prospective noise model built directly from authenticated telemetry of IBM's 156-qubit Heron r2 processor (`ibm_marrakesh`).  
> Although our repository contains stored execution counts from earlier cloud access, their runtime provenance could not be independently cryptographically certified. In accordance with strict scientific governance, I classify all circuit performance as **simulated under authenticated physical noise**.  
> However, our **telemetry drift dataset** is 100% genuine physical prospective telemetry: we collected **85,536 prospective two-qubit coupler records across 16 continuous days** directly from IBM Quantum backends (`ibm_marrakesh`, `ibm_kingston`, `ibm_fez`)."

---

### Q3: "What is the 'Matched Layout' ablation arm in your 240-run benchmark, and why did you include it?"
> **Defensible Response:**  
> "In quantum compilation research, a common confounding factor is the entanglement between initial qubit layout (placement) and routing (SWAP insertion). If a compiler beats IBM Level 3, a skeptical judge will rightly ask: *'Did your routing algorithm actually find better paths, or did you simply select cleaner physical qubits?'*  
> To causally decouple routing from placement, I designed the **IBM Level 3 Matched Layout** arm. In this arm, IBM Qiskit Level 3 is constrained to compile strictly onto the **exact same physical qubits** that our multi-pass subgraph miner selected.  
> This ablation control isolates whether the algorithmic routing and scheduling pass provides an advantage independent of physical placement."

---

### Q4: "On GHZ-4, IBM Matched Layout achieves 0.0542 error while your compiler achieves 0.0582. Doesn't that prove your compiler has no routing advantage on linear circuits?"
> **Defensible Response:**  
> "Yes, absolutely—and that is an honest and crucial scientific insight!  
> For linear nearest-neighbor circuits like GHZ-4, LinearGraph-4, and EntanglingChain-4, the circuit topology exactly matches a 1D chain and requires **0 SWAP gates**. When IBM Level 3 is given our chosen physical qubits, both compilers produce circuits with identical depth (12 pulses) and identical two-qubit gate counts (3 CZ gates).  
> Therefore, for linear circuits, the ~60% error reduction over IBM Level 3 Default is driven **entirely by calibration-aware subgraph mining**—specifically identifying connected heavy-hex paths with the lowest readout errors and longest coherence times. Acknowledging this distinction shows that our evaluation isolates the exact mechanism driving performance in each workload class."

---

### Q5: "If placement selection accounted for the linear results, what demonstrates your compiler's algorithmic advantage on complex circuits?"
> **Defensible Response:**  
> "Our advantage is demonstrated on **commuting QAOA graphs and non-commuting QFT circuits**, where routing and SWAP insertions are strictly required:  
> 1. **QAOA K4 (Complete Graph):** Even when IBM Level 3 is placed on our exact physical qubits, our compiler achieves **30.3% lower expectation error** ($0.2110$ vs $0.3028$, $p = 0.0019$).  
> 2. **QAOA Prism (6Q, 3-Regular):** Our compiler compiles a circuit that is **26.8% shallower** (depth 65 vs 88.8) and achieves **17.9% lower error** ($0.2666$ vs $0.3246$, $p = 0.0244$) than IBM Matched.  
> 3. **QAOA Cube (8Q, 3-Regular):** Our compiler is **28.3% shallower** (depth 81 vs 112.9) and achieves **14.0% lower error** ($0.4024$ vs $0.4677$, $p < 0.001$) than IBM Matched.  
> This empirically demonstrates that our **2D Dynamic Commutation Scheduler**—which exploits the algebraic commutation of $R_{ZZ}(\gamma)$ terms to route adjacent pairs dynamically rather than serializing through an arbitrary static DAG—provides a decisive algorithmic advantage that cannot be replicated by placement alone."

---

### Q6: "Why did Last Observation Carried Forward (Persistence) win MAE in 85.4% of telemetry scenarios, but regularized autoregression won RMSE?"
> **Defensible Response:**  
> "This exposes a fundamental loss-function tradeoff rooted in superconducting device physics:  
> - **Under $L_1$ Loss (MAE):** Telemetry fluctuations in superconducting qubits exhibit long quiescent periods punctuated by abrupt, heavy-tailed recalibration jumps. Persistence naturally estimates the conditional median of the time series, which is completely immune to transient outlier jumps.  
> - **Under $L_2$ Loss (RMSE):** The quadratic penalty severely punishes large forecast errors during recalibration events. Regularized autoregression (Ridge AR(3)) shrinks predictions toward the conditional mean, reducing total prediction variance.  
> Crucially, when we computed snapshot-clustered standard errors, the RMSE difference was statistically indistinguishable from zero ($|t| < 1.0$) for $T_1$, $T_2$, and gate errors; it was statistically significant exclusively on **readout error channels** at horizons $h=2, 3$ ($t > 2.0\text{ SE}$)."

---

### Q7: "Can machine learning predict two-qubit CZ coupler error drift to enable proactive routing?"
> **Defensible Response:**  
> "No, and in Protocol D we demonstrated empirically why speculative ML forecasting of CZ coupler errors is counterproductive.  
> We evaluated **85,536 authentic prospective coupler records collected over 16 days** across three QPUs. Unlike single-qubit readout error, two-qubit CZ gate error is **piecewise-constant**—it remains essentially fixed between IBM's automated calibration cycles (~4 hours apart) and changes via discrete step jumps when the QPU recalibrates.  
> Because the physics is piecewise-constant, Persistence (LOCF) outperformed Ridge autoregression in **100% of evaluated physical scenarios** across both MAE and RMSE. Autoregressive models lagged behind the step jumps and added forecast variance.  
> The practical takeaway for compiler architecture is clear: **do not run complex ML time-series forecasting models on coupler errors; instead, implement low-latency calibration snapshot ingestion to re-target compilation whenever a QPU recalibrates.**"

---

### Q8: "How do you know your GHZ state has genuine quantum entanglement and isn't just a classical mixture?"
> **Defensible Response:**  
> "In Protocol B, we explicitly addressed this limitation. Traditional papers measure computational-basis population $P_{\text{GHZ}} = P_{0000} + P_{1111}$, but a completely classical mixture $\rho = \frac{1}{2}(|0000\rangle\langle 0000| + |1111\rangle\langle 1111|)$ with zero entanglement also yields $P = 1.0$.  
> To rigorously witness genuine multipartite entanglement, we implemented **phase-sensitive parity oscillations** $\langle \Pi(\phi) \rangle = \langle (\cos \phi X + \sin \phi Y)^{\otimes n} \rangle$ by sweeping a collective phase rotation $R_\phi^{\otimes n}$.  
> The oscillation amplitude $C_n = 2|\rho_{0^n, 1^n}|$ measures genuine off-diagonal quantum coherence. Combining population and coherence yields the genuine multipartite entanglement fidelity:  
> $$F_{\text{GHZ}} = \frac{1}{2}(P_{0^n} + P_{1^n}) + \frac{1}{2} C_n$$  
> Under calibrated noise on `ibm_marrakesh`, our compiler achieves $F_{\text{GHZ}} > 0.5$ (passing the Sackett-Monz entanglement witness criterion) and boosts off-diagonal coherence $C_4$ by **+10.5%** over IBM Level 3 Default."

---

### Q9: "Why is evaluating QFT in the computational basis flawed, and how does Protocol C fix it?"
> **Defensible Response:**  
> "When QFT is applied to $|0000\rangle$, the output is an equal superposition $\frac{1}{4}\sum_{x=0}^{15} |x\rangle$. If all two-qubit controlled phase gates fail to execute and only Hadamards fire, the circuit still outputs an exact uniform computational basis distribution! Classical distribution similarity tests (like Bhattacharyya distance) cannot detect phase errors in that state.  
> In Protocol C, we evaluated **non-uniform input inverse-QFT interference**: we prepared orthogonal computational basis states $|j\rangle$ (e.g. $|0011\rangle$, $|0101\rangle$, $|1010\rangle$), executed forward $\text{QFT}_n$ followed by inverse $\text{QFT}_n^\dagger$, and measured constructive interference recovery $P(|j\rangle)$.  
> Any phase error in the CZ/RZ network causes destructive interference and amplitude leakage to orthogonal states. Our compiler consistently achieves higher constructive recovery fidelity than IBM Level 3 across orthogonal states."

---

### Q10: "Is Zero-Noise Extrapolation (ZNE) relevant for fault-tolerant quantum computers?"
> **Defensible Response:**  
> "ZNE is an error *mitigation* technique designed specifically for the NISQ (Noisy Intermediate-Scale Quantum) and early utility era, not a replacement for fault-tolerant quantum error correction (QEC) with surface codes.  
> However, in the NISQ regime where logical qubits do not yet have threshold fault tolerance, ZNE provides a practical, hardware-free method to recover physical expectation values by scaling noise via unitary gate folding ($U \to U U^\dagger U$) and extrapolating to zero noise.  
> What makes our implementation rigorous is that we apply ZNE strictly to **Hermitian observables** with bounded exponential regression, avoiding the unphysical statevector projections that plagued earlier literature."
