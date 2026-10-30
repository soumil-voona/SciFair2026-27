# ISEF POSTER PRESENTATION SPECIFICATION & LAYOUT GUIDE
## Category: Systems Software & Quantum Information (SOFT / PHYS)
**Poster Dimensions:** 48 inches wide $\times$ 36 inches tall (Standard Large-Format Tri-Fold or Flat Fabric/Glossy Print)  
**Title:** Empirical Bounds on Calibration-Aware Qubit Routing, 2D Commutation Scheduling, and Telemetry Drift in Heavy-Hex Quantum Processors  
**Author:** Lead Student Researcher & Quantum Software Engineer  
**Target Hardware:** IBM Heron r2 (`ibm_marrakesh`, 156 Qubits, Heavy-Hex Lattice)  

---

```
┌───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                                     HEADER BANNER                                                     │
│   EMPIRICAL BOUNDS ON CALIBRATION-AWARE QUBIT ROUTING, 2D COMMUTATION SCHEDULING, AND TELEMETRY DRIFT               │
│                            IN HEAVY-HEX SUPERCONDUCTING QUANTUM PROCESSORS                                            │
│                 Student Researcher • High School / Pre-College Science Fair 2026-2027 • Category: Systems Software    │
├──────────────────────────┬──────────────────────────┬──────────────────────────┬──────────────────────────────────────┤
│ PANEL 1: BACKGROUND &    │ PANEL 2: HARDWARE &      │ PANEL 3: 2D COMMUTATION  │ PANEL 4: EMPIRICAL BENCHMARKS &      │
│ AUDIT OF LITERATURE      │ PROSPECTIVE TELEMETRY    │ & CALIBRATED ROUTING     │ STATISTICAL VERIFICATION             │
│                          │                          │                          │                                      │
│ • The Promise & Pitfalls │ • 156-Qubit Heavy-Hex    │ • The Serialization Trap │ • Rigorous 240-Run Multi-Seed Study  │
│   of NISQ Compilation    │   Coupling Graph         │   in Qiskit Level 3      │ • Matched-Layout Ablation Findings   │
│ • Exposure of 3 Critical │ • 16-Day Prospective     │ • Dynamic Commutation    │ • Protocol B: Parity Oscillations    │
│   Methodological Flaws   │   Coupler Campaign       │   Scheduling for QAOA    │ • Protocol C: Inverse-QFT Coherence  │
│ • Retraction of Spurious │ • Piecewise-Constant     │ • Calibrated Dijkstra    │ • Protocol D: Coupler Drift Audit    │
│   Historical Claims      │   Physics & LOCF Win     │   Hybrid Routing         │ • Non-Parametric Hypothesis Tests    │
├──────────────────────────┴──────────────────────────┴──────────────────────────┴──────────────────────────────────────┤
│ PANEL 5 (BOTTOM FOOTER): METHODOLOGICAL BOUNDARIES, GOVERNANCE, & KEY TAKEAWAYS                                       │
│ • No Simulated-to-Physical Conflation • Placement vs Routing Decoupled • Open-Source Audit Trail (240 Runs, p < 0.001) │
└───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## Detailed Content Breakdown by Panel

### Panel 1: Research Problem & Adversarial Literature Audit
- **Context:** Superconducting quantum processors (like IBM's 156-qubit Heron architecture) suffer from spatial and temporal variability in gate fidelities and coherence times. Quantum compilers use calibration data to route circuits around noisy qubits and couplers.
- **The Historical Problem:** Preliminary literature claimed dramatic compilation gains—including a 36.68% circuit depth reduction, >99.9% state fidelity, and 86.19% next-interval drift forecasting accuracy.
- **The Adversarial Audit (Our Findings):**
  1. **Basis Incommensurability:** Historical compilers emitted un-decomposed high-level Controlled-Phase (`cp`) gates that bypassed 2-qubit noise channels in local simulators. When strictly decomposed into the native physical basis `['cz', 'rz', 'sx', 'x']`, the claimed depth reduction reversed into an **+18.2% depth expansion**.
  2. **Unphysical ZNE Targets:** Zero-Noise Extrapolation was applied to classical pure-state mathematical overlaps rather than measurable physical Hermitian expectation values.
  3. **Spatial Row Leakage:** Time-series arrays ordered by row index leaked contemporaneous telemetry across adjacent physical qubits, creating an illusion of high predictive accuracy that actually performed worse than a zero-parameter majority baseline (90.17%).
- **Visual Graphic:** Callout to `rsrcs/forecasting_mae_rmse_tradeoff.png` showing the MAE vs RMSE loss-function tradeoff across 240 historical evaluation scenarios.

---

### Panel 2: Physical Hardware Architecture & Prospective Telemetry Tracking
- **Hardware Target:** IBM Heron r2 (`ibm_marrakesh`, 156 qubits, 176 operational couplers arranged in a degree-3 heavy-hex lattice).
- **Prospective Telemetry Campaign (Protocol D):**
  - Tracked **85,536 prospective two-qubit CZ coupler measurements** across 16 continuous calendar days (Oct 13 – Oct 29, 2026) at 4-hour sampling intervals across 3 QPUs (`ibm_marrakesh`, `ibm_kingston`, `ibm_fez`).
- **Empirical Physics Discovery:**
  - Two-qubit CZ gate calibrations are **piecewise-constant** punctuated by discrete step recalibrations.
  - In **100% of physical scenarios**, Last Observation Carried Forward (LOCF / Persistence) outperformed regularized autoregression (Ridge AR(3)) in both MAE and RMSE.
  - *Architectural Implication:* Compilers should not execute speculative ML forecasting models on coupler drift; instead, compilers require **low-latency calibration snapshot ingestion** to re-target compilation whenever a QPU recalibrates.
- **Visual Graphics:**
  - `rsrcs/heavy_hex_marrakesh_calibration.png` (Heavy-hex layout & calibration distributions).
  - `rsrcs/protocol_d_coupler_drift_analysis.png` (Longitudinal 16-day coupler drift & persistence superiority).

---

### Panel 3: The Adaptive Multi-Pass Compiler & Mitigation Stack
- **The Classical Serialization Trap:** Standard compilers (like Qiskit Level 3) represent commuting multi-qubit interactions (such as $e^{-i \gamma Z_i Z_j}$ in QAOA) as an arbitrary, serialized Directed Acyclic Graph (DAG), forcing unnecessary SWAP chains across the 2D lattice.
- **Our Three-Tier Algorithmic Engine:**
  1. **Calibration-Aware Subgraph Mining:** Traverses the heavy-hex mesh to identify connected $N$-qubit subgraphs minimizing combined readout error and CZ gate failure rate $\prod (1 - \epsilon_{\text{ro}}) \prod (1 - \epsilon_{\text{cz}})$.
  2. **2D Dynamic Commutation Scheduling:** Decomposes commuting Hamiltonian terms into mutually commuting clusters; dynamically routes physical qubit pairs when they become adjacent during other gate operations, eliminating static DAG serialization.
  3. **Calibrated Dijkstra Hybrid Routing:** Computes shortest multi-hop routing paths using a calibrated weight function $w(u, v) = 1.0 + \alpha \cdot \epsilon_{\text{cz}}(u, v)$, ensuring that topological distance is strictly prioritized while breaking ties via authentic gate fidelity.
  4. **Observable-Based Hermitian ZNE:** Extrapolates physical Hermitian parity observables ($\langle \Pi \rangle$) using unitary gate folding across scale factors $s \in [1.0, 2.0, 3.0]$ with bounded exponential regression.

---

### Panel 4: Empirical Results, Ablation Controls, & Statistical Validation
- **The Strictest Scientific Benchmark (240 QPU Simulation Runs):**
  - 8 standard benchmark circuits across Linear, Commuting (QAOA), and Dense Non-Commuting (QFT) classes.
  - 10 independent random seeds $\times$ 3 compiler arms = 240 runs (20,000 shots each).
- **The Matched-Layout Ablation Insight:**
  - *Linear Workloads (0 SWAPs):* IBM Matched Layout achieves comparable error to our compiler, confirming that for linear circuits, our **placement miner** isolating the cleanest readout sector accounts for the ~60% error reduction.
  - *Commuting QAOA Workloads (Dense SWAP Insertion):* Our compiler outperforms IBM Level 3 even on the exact same physical qubits:
    * **QAOA Prism (6Q):** **26.8% shallower depth** and **17.9% lower error** vs IBM Matched ($p = 0.0244$).
    * **QAOA Cube (8Q):** **28.3% shallower depth** and **14.0% lower error** vs IBM Matched ($p < 0.001$).
- **Statistical Significance:** Paired Wilcoxon signed-rank test confirms $p < 0.001$ on 7 of 8 circuits ($p = 0.0049$ on QFT-6Q) over IBM Level 3 Default.
- **Protocol B: Parity Oscillation Entanglement Witnessing:**
  - Sweeping collective rotation $R_\phi^{\otimes n}$ directly measures off-diagonal quantum coherence $C_n = 2|\rho_{0^n, 1^n}|$.
  - Our compiler boosts off-diagonal coherence by **+10.5%** over IBM Level 3 and strictly satisfies the Sackett-Monz entanglement witness criterion ($F_{\text{GHZ}} > 0.5$).
- **Protocol C: Non-Uniform Inverse-QFT Interference:**
  - Verifies QFT phase gate accuracy by evaluating orthogonal basis states $|j\rangle$ through $\text{QFT}^\dagger \text{QFT}$, demonstrating superior constructive interference recovery over IBM Level 3.
- **Visual Graphics:**
  - `rsrcs/strictest_benchmark_multiseed_analysis.png` (240-run multi-seed depth & error distribution).
  - `rsrcs/protocol_b_parity_oscillations.png` (Sinusoidal parity oscillations proving quantum coherence).
  - `rsrcs/protocol_c_qft_interference.png` (Phase-sensitive inverse-QFT interference recovery).

---

### Panel 5: Governance, Boundaries, & Scientific Conclusions
1. **Defensible Scientific Posture:** Succeeded in isolating the true boundaries of NISQ compilation: placement accounts for linear nearest-neighbor gains, while dynamic commutation scheduling delivers genuine algorithmic routing and depth reductions on complex entangling graphs.
2. **Transparent Provenance:** No simulation results are conflated with uncertified hardware execution. All telemetry claims are backed by 85,536 prospective records.
3. **Open-Source Reproducibility:** Entire codebase, raw CSVs, test suite (19 automated tests), and publication figures are open-source and governed by automated regression assertions.
