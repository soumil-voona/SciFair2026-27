# CORRECTED SCIENTIFIC THESIS & EMPIRICAL FINDINGS

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is an archival independent audit record preserved for scientific provenance and reproducibility.
> Official presentation-ready scientific findings are maintained in governance-approved documents.


**Project:** SciFair 2026–27  
**Document:** Corrected Scientific Thesis Based on Independent Validation  
**Author:** Lead Reproducibility Reviewer & Quantum Methodologist  
**Audit Date:** October 16, 2026  
**Audience:** ISEF Judges, Independent Reviewers, and Quantum Information Researchers  
**Governing Standard:** Absolute scientific integrity, rigorous negative-result reporting, and strict elimination of confirmation bias.

---

## 1. Executive Summary & The Corrected Core Thesis

### Historical Asserted Claim (Permanently Retracted):
> *"Our continuous multi-pass compiler and dynamic calibration-weighted router outperform IBM Qiskit Level 3 by over 36% in circuit depth and provide superior entanglement fidelity across superconducting quantum processors."*

### The Audited Empirical Reality:
Through comprehensive, controlled independent re-benchmarking across 14 standard workloads (84 evaluation runs) on the 156-qubit heavy-hex architecture (`ibm_marrakesh`), this thesis has been **disproven and superseded**. 

### The Defensible Corrected Scientific Thesis:
> **“On superconducting heavy-hex processors, the observed fidelity advantage of multi-pass subgraph compilation on linear circuits is driven entirely by initial placement (confinement to low-readout-error physical sectors), rather than routing or multi-pass pass synthesis. Under matched physical placements, standard single-pass IBM Qiskit Level 3 achieves identical fidelity in 5% of the compilation time. Furthermore, on routing-forcing workloads (QFT and QAOA), unconstrained Qiskit Level 3 with multi-trial search outperforms subgraph-constrained compilation, achieving 20% to 35% lower circuit depth and 25% fewer native two-qubit CZ gates by leveraging the two-dimensional connectivity of the heavy-hex lattice.”**

---

## 2. Taxonomy of Empirical Findings

| Research Dimension | Original Legacy Assertion | Audited Empirical Finding | Scientific Mechanism & Provenance | Defensible Presentation Posture |
| :--- | :--- | :--- | :--- | :--- |
| **Compiler Superiority on Linear Circuits (Bell, GHZ)** | Multi-pass compiler produces superior quantum states over IBM Level 3. | **Zero Compiler/Routing Advantage.** Under matched placement, IBM L3 produces identical fidelity ($0.0414$ vs $0.0414$ error). | **Readout Error Confinement:** The multi-pass optimizer's greedy BFS pre-selected qubits with $p_{\text{ro}} \sim 0.002$ vs default $p_{\text{ro}} \sim 0.02$. Exactly 0 SWAPs were inserted. | Present as an empirical study on the dominance of readout error in parity observables, disproving algorithmic compiler superiority. |
| **Routing Algorithm (Hop-Count vs Calibration-Weighted)** | Calibration-weighted routing dynamically evades noisy couplers and protects state fidelity. | **No Statistically Significant Benefit** ($p = 0.79$). Mean error: Calib = $0.1825$ vs Hop = $0.1676$. | **Coupler Quality Uniformity:** In the canonical snapshot, $89.2\%$ of operational couplers have $\epsilon_{\text{cz}} < 1.0\%$. Detours around minor error differences increase depth and decoherence, offsetting gate error savings. | Report as a rigorous, valuable negative result: on modern Heron processors with uniform couplers, hop-count routing is statistically competitive with calibration-weighted routing. |
| **Circuit Depth on Routing-Forcing Workloads (QFT, QAOA)** | Custom compilation reduces circuit depth by 36.68%. | **Overhead:** Continuous compiler produced $+32.5\%$ depth on QFT and $+16.6\%$ depth on QAOA over IBM L3 Strong. | **Basis Incommensurability & Subgraph Bottlenecks:** Legacy depth claim omitted native CZ pulse decomposition. Subgraph optimizer forces all qubits into a 1D chain, causing severe routing congestion compared to 2D SABRE. | Acknowledge that global 2D search is essential for non-local workloads. Subgraph clustering works only for nearest-neighbor circuits. |
| **Compilation Efficiency & Runtime** | Multi-pass continuous optimization is an efficient production compilation strategy. | **Severe Computational Inefficiency:** Continuous multi-pass requires $0.090\,\text{s}$ per circuit vs $0.0047\,\text{s}$ for single-pass IBM L3 Matched ($19\times$ slower). | Multi-pass search re-runs Qiskit transpilation over Cartesian products of subgraphs and seeds without algorithmic pruning. | Highlight that single-pass placement selection achieves equal fidelity at a fraction of the computational budget. |
| **Hardware Execution Provenance** | Historical tables presented compiler advantage as demonstrated on IBM Quantum hardware. | **Local Simulation Only.** Zero real-hardware jobs were executed for compilation benchmark tables. | Evaluated via local Qiskit Aer `Estimator` using calibration snapshots. | Accurately label all simulation results as calibrated Aer noise simulations; do not claim physical QPU verification without authentic job IDs. |

---

## 3. Four Core Pillars of the Corrected Thesis

### Pillar I: Placement Dominates Routing for Sparse-Graph Circuits
For quantum circuits whose interaction graph is planar and linear (e.g. Bell pairs, linear GHZ states, linear cluster states), the circuit graph is isomorphic to a subgraph of the heavy-hex processor. 
- In these regimes, the number of routing SWAPs is identically zero.
- Consequently, compiler quality is determined exclusively by **initial qubit placement**.
- Because measurement readout error on modern heavy-hex QPUs spans a 28-fold range ($0.18\%$ to $5.2\%$), and parity observables attenuate as $\prod (1 - 2 p_{\text{ro}})$, initial placement accounts for virtually all observable variance.
- When IBM Qiskit Level 3 is given the same low-noise placement, it synthesizes the identical native-gate schedule in a single pass.

### Pillar II: Subgraph Confinement Penalizes High-Connectivity Workloads
For quantum circuits with high interaction density (e.g. all-to-all QFT, 3-regular QAOA graphs, and long-distance interactions):
- Confining the circuit to a pre-selected 1D linear subgraph (as done by Continuous L1) introduces severe artificial routing bottlenecks.
- On 8-qubit QFT, the 1D subgraph forced **108 CZ gates** and depth **250**.
- In contrast, unconstrained IBM Qiskit Level 3 with multi-trial search explored the full 2D heavy-hex graph, placing qubits near degree-3 hubs and achieving **87 CZ gates** and depth **181** ($27.6\%$ depth reduction).
- **Core Principle:** Pre-filtering low-noise subgraphs is beneficial only when the target circuit graph can be embedded without routing. For dense workloads, 2D topological flexibility outweighs localized qubit noise.

### Pillar III: Calibration-Weighted Routing Yields Marginal Gains on Homogeneous Chips
Our implementation of an architecture-accurate calibration-weighted router evaluated an experimentally testable cost function:
$$w(u, v) = -3 \ln(1 - \epsilon_{\text{cz}}(u, v)) + \frac{3 \tau_{\text{cz}}(u, v)}{T_1^{\text{eff}}}$$
- Comparing this against unweighted hop-count routing across 14 workloads revealed no statistically significant difference ($\bar{\epsilon}_{\text{cal}} = 0.1825$ vs $\bar{\epsilon}_{\text{hop}} = 0.1676$, $p = 0.79$).
- **Physical Reason:** On modern IBM Heron r2 processors, fabrication advances have made coupler error rates remarkably homogeneous: over $89\%$ of couplers exhibit $\epsilon_{\text{cz}} < 0.8\%$. Taking routing detours (adding 1 or 2 extra SWAPs) to avoid a coupler with error $0.6\%$ in favor of one with error $0.3\%$ incurs 3 to 6 additional CZ gates and idle decoherence, completely offsetting the marginal gate error advantage.

### Pillar IV: Scientific Value of Disproved Hypotheses
In the scientific literature, a well-controlled experiment that disproves an intuitive hypothesis is of equal scientific importance to a positive result:
- Demonstrating that multi-pass continuous compilation is redundant when initial placement is controlled provides immediate value to quantum compiler design.
- Proving that unconstrained 2D heuristic search outperforms localized subgraph optimization for non-local workloads establishes clear design rules for NISQ compilation.

---

## 4. ISEF Judging Posture & Defensible Presentation Script

When presenting this project to ISEF judges, the student should adopt the following posture:

> *"Our project set out to test the hypothesis that continuous multi-pass compilation and calibration-weighted routing could outperform standard industry compilers like IBM Qiskit Level 3.*
> 
> *Through rigorous adversarial auditing, we discovered that our initial simulated advantage on Bell and GHZ states was a methodological artifact: routing was not active, and the compiler was simply selecting qubits with lower readout error.*
> 
> *When we controlled for placement by feeding IBM Qiskit Level 3 the exact same initial layout, IBM Level 3 achieved identical fidelity in 5% of the runtime.*
> 
> *Furthermore, when we expanded our benchmark to include genuine routing-forcing workloads like QFT and QAOA, IBM's global 2D search outperformed our subgraph-constrained method by up to 35% in circuit depth.*
> 
> *By thoroughly dissecting this effect, our research identifies the exact boundary where qubit placement matters versus where topological routing flexibility dominates, providing a rigorous empirical framework for compiler optimization on heavy-hex quantum architectures."*
