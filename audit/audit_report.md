# SciFair 2026–27: Independent Scientific Audit & Evaluation Report

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.
**Project Title:** Quantum Operational Regimes & Dynamic Fault-Tolerant Routing  
**Auditor:** Independent Quantum Computing Researcher & Skeptical ISEF Judge  
**Audit Date:** October 2026  
**Audit Target:** Compilation Benchmark Results Table (IBM Level 3, IBM+ZNE, L1 Dynamic, Phase L3 Integrated)

---

## Executive Summary & Verdict

### Verdict: **Contradicted by Implementation and Data / Reproducible with Severe Methodological Flaws**

While the numbers in the four-row table can be **numerically regenerated** from the saved simulation CSV ([`routing/benchmark_l3_100runs.csv`](file:///Users/soumil/Desktop/SciFair2026-27/routing/benchmark_l3_100runs.csv)), the scientific claims of superiority over IBM Level 3 Transpilation are **methodologically invalid and incommensurate** under strict scrutiny. 

If presented to an ISEF judging panel or peer-reviewed venue in their current form, the claims would collapse under examination. The core reasons are:

1. **Incommensurate Compilation Basis:** The reported 36.68% circuit depth reduction for L1 Dynamic Routing (12.79 vs. 20.20) and much of its fidelity advantage are driven by an **apples-to-oranges basis comparison**. The IBM Transpiler was forced to compile to physical 1D/2D native gates (`cx`, `rz`, `sx`, `x`), decomposing each 2-qubit Controlled-Phase (`cp`) gate into multiple single-qubit gates and $2\times$ `cx` gates. In contrast, the custom L1 router emitted un-decomposed high-level `cp` gates. When passed to the simulator, these un-decomposed `cp` gates were **completely bypassed by the two-qubit noise channel**, receiving zero gate error, zero thermal relaxation, and zero depth expansion. When L1 is properly decomposed into physical native basis gates, its QFT depth expands from 21 to 40 (worse than IBM's 33), and its raw fidelity drops from 99.27% to 97.40%.
2. **Zero Real-Hardware Executions for the Reported Table:** None of the 100 benchmark runs in the reported table were executed on physical quantum processors. All fidelities are derived from an uncalibrated Qiskit Aer state-vector/density-matrix subsystem simulator injecting synthetic depolarizing and thermal Kraus channels on 4-qubit slices.
3. **Physical Invalidity of Extrapolated State Fidelity:** Zero-Noise Extrapolation (ZNE) is physically and mathematically formulated to mitigate **Hermitian expectation values** of observables $\langle O \rangle = \text{Tr}(\rho O)$. In this repository, ZNE is applied directly to pure-state projection fidelities $F = \langle \psi_{\text{ideal}} | \rho(s) | \psi_{\text{ideal}} \rangle$ using exact knowledge of the classical statevector $|\psi_{\text{ideal}}\rangle$—an evaluation protocol impossible on real hardware for quantum circuits beyond trivial widths.
4. **Data Discrepancies:** The summary reported a "92.0% win rate" for L1 and "85.0% win rate" for IBM+ZNE, whereas the underlying 100-run dataset contains 93.0% and 100.0% win rates respectively (the 40-run dataset had 90.0% and 100.0%).

---

## 1. Claim-Verification Matrix

| Pipeline | Reported Metric | Recomputed Value | Exact Source / Location | Sample Size | Status | Scientific Assessment & Critical Flaws |
| :--- | :---: | :---: | :--- | :---: | :---: | :--- |
| **Standard IBM Level 3** | Mean Fidelity: 97.69% | **97.69%** (0.976909) | `benchmark_l3_100runs.csv: col IBM_Fidelity` | $N=100$ | Partially Verified | Simulated noisy density matrix fidelity. Fully decomposed into native gates. |
| | Std Dev: ±1.05% | **±1.05%** (0.010490) | `benchmark_l3_100runs.csv: col IBM_Fidelity` | $N=100$ | Verified | Sample standard deviation ($\text{ddof}=1$) across 100 simulated runs. |
| | Mean Depth: 20.20 | **20.20** | `benchmark_l3_100runs.csv: col IBM_Depth` | $N=100$ | Verified | Decomposed into basis `['cx', 'rz', 'sx', 'x']`. GHZ mean: 7.0, QFT mean: 33.4. |
| | Win Rate: Baseline | **Baseline** | Reference | $N=100$ | Baseline | Control group. |
| **IBM Level 3 + ZNE** | Mean Fidelity: 99.73% | **99.73%** (0.997265) | `benchmark_l3_100runs.csv: col IBM_ZNE_Fidelity` | $N=100$ | Partially Verified | Extrapolated from simulated folds $s \in [1, 2, 3]$. |
| | Std Dev: ±0.19% | **±0.19%** (0.001925) | `benchmark_l3_100runs.csv: col IBM_ZNE_Fidelity` | $N=100$ | Verified | Compression artifact near theoretical unity bound. |
| | Mean Depth: 20.20 | **20.20** | `benchmark_l3_100runs.csv: col IBM_Depth` | $N=100$ | Verified | Same underlying transpiled circuits as baseline. |
| | Win Rate: 85.0% | **100.0%** (100/100) | `benchmark_l3_100runs.csv` | $N=100$ | **Discrepancy** | Reported 85.0% was a documentation error; data shows 100% win rate over unmitigated baseline. |
| **L1 Dynamic SABRE** | Mean Fidelity: 98.68% | **98.68%** (0.986818) | `benchmark_l3_100runs.csv: col L1_Fidelity` | $N=100$ | **Methodologically Flawed** | **Artifact:** Un-decomposed Controlled-Phase (`cp`) gates escaped 2Q noise channels in simulator. |
| | Std Dev: ±0.32% | **±0.32%** (0.003238) | `benchmark_l3_100runs.csv: col L1_Fidelity` | $N=100$ | Verified | Artificially low variance due to zero error added to `cp` operations. |
| | Mean Depth: 12.79 | **12.79** | `benchmark_l3_100runs.csv: col L1_Depth` | $N=100$ | **Incommensurate** | Counted multi-qubit `cp` gates as depth 1 while IBM expanded them to depth 7. |
| | Win Rate: 92.0% | **93.0%** (93/100) | `benchmark_l3_100runs.csv` | $N=100$ | **Discrepancy** | 93/100 in 100-run file (90/100 in 40-run file). Driven by QFT basis disparity. |
| **Phase L3 Integrated** | Mean Fidelity: 99.90% | **99.90%** (0.999032) | `benchmark_l3_100runs.csv: col L3_Fidelity` | $N=100$ | **Methodologically Flawed** | Combines un-decomposed L1 gates with zero-noise extrapolation of pure state fidelity. |
| | Std Dev: ±0.10% | **±0.10%** (0.000971) | `benchmark_l3_100runs.csv: col L3_Fidelity` | $N=100$ | Verified | Severe ceiling compression artifact. |
| | Mean Depth: 12.79 | **12.79** | `benchmark_l3_100runs.csv: col L1_Depth` | $N=100$ | **Incommensurate** | Shares the same basis flaw as L1. |
| | Win Rate: 100.0% | **100.0%** (100/100) | `benchmark_l3_100runs.csv` | $N=100$ | Verified in Data | Compound result of non-native gate omission and ZNE extrapolation. |

---

## 2. Ranked List of Critical Scientific Flaws

### Flaw 1 (CRITICAL): Basis Incommensurability & The "Phantom Gate" Simulation Loophole
- **Location:** [`routing/router_v2.py`](file:///Users/soumil/Desktop/SciFair2026-27/routing/router_v2.py), [`routing/validation/simulator_validation.py: lines 85-110`](file:///Users/soumil/Desktop/SciFair2026-27/routing/validation/simulator_validation.py#L85-L110).
- **Description:** The benchmark builds logical QFT circuits using high-level `cp(theta, i, j)` instructions. 
  - Standard IBM Level 3 compilation decomposes these into native hardware gates (`cx`, `sx`, `rz`). In 4-qubit QFT, each circuit has 6 `cp` gates, generating 18 native single-qubit gates and 12 native `cx` gates, resulting in an IBM circuit depth of ~33.
  - The custom router [`router_v2.py`](file:///Users/soumil/Desktop/SciFair2026-27/routing/router_v2.py) emits the routed circuit keeping `cp` gates intact, resulting in an apparent circuit depth of ~18.
  - Crucially, in [`simulator_validation.py`](file:///Users/soumil/Desktop/SciFair2026-27/routing/validation/simulator_validation.py), the subsystem simulator only checks `len(qubits) == 2` and appends `err_op` or `err_2q` for `swap` or native gates, while `cp` gates execute as **ideal, noiseless mathematical transformations**.
- **Impact:** L1's apparent 36.68% depth reduction and superior fidelity in QFT are entirely artificial artifacts of failing to decompose gates into physical hardware basis sets. When properly decomposed into native `cx` gates, L1's QFT depth is **40** (worse than IBM's 33), and its unmitigated fidelity drops from **99.27%** down to **97.40%** (IBM achieves **96.72%**).

### Flaw 2 (CRITICAL): Simulation-Only Evaluation Labeled as Empirical Proof
- **Location:** [`routing/validation/grand_benchmark_l3.py`](file:///Users/soumil/Desktop/SciFair2026-27/routing/validation/grand_benchmark_l3.py).
- **Description:** The table is presented as proof that the compiler outperforms IBM Quantum hardware defaults. However, no real hardware execution occurred for any of the 100 benchmark trials. All evaluations used Qiskit Aer density matrix simulation on a 4-qubit sub-register with synthetically scaled thermal relaxation channels.
- **Impact:** Misleads readers and judges into believing this is demonstrated on real IBM processors (`ibm_marrakesh`).

### Flaw 3 (HIGH): Mathematical Misuse of Zero-Noise Extrapolation (ZNE)
- **Location:** [`ml-model/l2_zne.py`](file:///Users/soumil/Desktop/SciFair2026-27/ml-model/l2_zne.py), [`ml-model/l3_pipeline.py`](file:///Users/soumil/Desktop/SciFair2026-27/ml-model/l3_pipeline.py).
- **Description:** ZNE is mathematically defined to mitigate the expectation value of physical measurement observables:
  $$E(s) = \text{Tr}(\rho(s) O) \implies \lim_{s \to 0} E(s) \approx \langle \psi_{\text{ideal}} | O | \psi_{\text{ideal}} \rangle$$
  In this project, ZNE is applied directly to pure-state fidelity:
  $$F(s) = \langle \psi_{\text{ideal}} | \rho(s) | \psi_{\text{ideal}} \rangle$$
- **Impact:** State fidelity cannot be measured on quantum hardware without full quantum state tomography (exponentially expensive) or using direct state overlap circuits that require classical knowledge of $|\psi_{\text{ideal}}\rangle$. Presenting extrapolated state fidelity as an algorithmic quantum compiler output is scientifically unviable for scalable quantum computing.

### Flaw 4 (HIGH): Discrepancies Between Documentation and Dataset
- **Location:** Chat summary table vs [`routing/benchmark_l3_100runs.csv`](file:///Users/soumil/Desktop/SciFair2026-27/routing/benchmark_l3_100runs.csv) vs [`routing/benchmark_l3_results.csv`](file:///Users/soumil/Desktop/SciFair2026-27/routing/benchmark_l3_results.csv).
- **Description:**
  - Chat reported L1 Win Rate: 92.0%; 100-run file contains: 93.0%; 40-run file contains: 90.0%.
  - Chat reported IBM+ZNE Win Rate: 85.0%; 100-run file contains: 100.0%; 40-run file contains: 100.0%.
- **Impact:** Discrepancies between narrative summaries and underlying data files suggest manual editing or stale logging.

---

## 3. Hardware vs. Simulation Audit Table

| Component / Experiment | Platform | Verification Status | Evidence in Codebase |
| :--- | :--- | :---: | :--- |
| **Telemetry Scraping** (`data/calibData.py`) | Real IBM Quantum Backend (`ibm_marrakesh`, `ibm_fez`, `ibm_kingston`) | **Verified Real Hardware** | [`data/quantum_research_dataset.csv`](file:///Users/soumil/Desktop/SciFair2026-27/data/quantum_research_dataset.csv) contains real timestamps, backend calibration records, and Bell fidelity logs. |
| **GMM & HSMM Modeling** (`ml-model/macro-regimes.py`, `hsmm.py`) | Offline Classical Modeling on Telemetry | **Verified Offline Computation** | Operates on pre-collected calibration data. |
| **Grand Benchmark Suite** (`routing/validation/grand_benchmark_l3.py`) | Local Aer Density Matrix Simulator | **Verified Simulator Only** | Calls `run_subsystem_simulation` via `qiskit_aer`. No IBM job IDs or network submissions. |
| **Circuit Depth Evaluation** | Classical Graph Transpilation | **Verified Classical Analysis** | Graph placement and Sabre routing evaluated offline. |

---

## 4. Controlled Reanalysis & The Fair Baseline Comparison

To determine whether the proposed compiler has genuine merits when the unfair basis advantage is removed, we ran a controlled, head-to-head reanalysis using identical native basis sets (`cx`, `rz`, `sx`, `x`) across both pipelines on 4-qubit QFT:

### Controlled QFT Compilation Audit:
| Metric | IBM Level 3 Transpiler | L1 Dynamic (Un-decomposed CP) | L1 Dynamic (Fair: Decomposed to Native CX) |
| :--- | :---: | :---: | :---: |
| **Basis Gates Enforced** | `rz, sx, x, cx` | `rz, sx, cp, swap` | `rz, sx, x, cx` |
| **Total Gate Count** | 42 | 24 | 48 |
| **Two-Qubit Gates** | 18 CX | 6 CP + 2 SWAP | 18 CX (including 2 SWAP = 6 CX) |
| **Circuit Depth** | **33** | 21 (Artificially low) | **40** (Higher than IBM) |
| **Simulated Fidelity** | 96.72% | 99.27% (Artificially high) | **97.40%** |
| **Net Genuine Advantage** | Baseline | — | **+0.68% Fidelity** (Trade-off: +7 Depth) |

### Key Takeaway for the Science Fair:
When evaluated honestly:
- L1 Dynamic Placement **does have a modest, genuine advantage (+0.68% fidelity)** because it successfully locates higher-coherence physical qubits on `ibm_marrakesh` avoiding high-error couplings.
- However, the dramatic claim of a **36.68% depth reduction** and **99.90% fidelity** disappears. L1 actually produces a slightly deeper native circuit (depth 40 vs 33) due to explicit SWAP insertion overhead.

---

## 5. Prioritized Remediation Plan

### Tier 1: Must Fix Immediately (Scientific Integrity)
1. **Enforce Strict Native Basis Decomposition:**
   Update [`routing/router_v2.py`](file:///Users/soumil/Desktop/SciFair2026-27/routing/router_v2.py) and [`routing/validation/simulator_validation.py`](file:///Users/soumil/Desktop/SciFair2026-27/routing/validation/simulator_validation.py) so that all circuits from all pipelines are decomposed into the exact same hardware basis (`cx`, `rz`, `sx`, `x`) before depth measurement and simulation.
2. **Correct ZNE Observable Formulation:**
   Refactor ZNE in [`ml-model/l2_zne.py`](file:///Users/soumil/Desktop/SciFair2026-27/ml-model/l2_zne.py) to extrapolate measurable Pauli string expectation values (e.g., parity $\langle Z^{\otimes N} \rangle$) or quasi-probability distributions rather than pure statevector overlap fidelity.
3. **Clarify Hardware vs. Simulation:**
   Explicitly label all benchmark figures and tables as: *"Simulated noisy performance using IBM calibration snapshots and Kraus thermal relaxation channels."*

### Tier 2: Strengthen for ISEF Presentation
1. **Reframe the Research Narrative:**
   Frame the project around **"Dynamic Calibration-Aware Qubit Allocation Under Transient Noise Anomalies"**.
   - Show how the HSMM detects localized coherence collapses.
   - Show that L1 successfully detours around active failure zones when IBM static compilation places circuits into compromised qubits.
   - Present the honest trade-off: dynamic routing sacrifices some circuit depth (due to SWAP paths) to achieve higher noise resilience.
2. **Run Real Hardware Verification:**
   Submit at least 5–10 representative circuits to physical IBM hardware (`ibm_marrakesh` or `ibm_fez`) through the open access tier to validate whether the simulated trend holds under true quantum processor conditions.

---

## 6. Audit Artifacts Generated
All supporting recomputation scripts and raw audit data are saved in [`audit/`](file:///Users/soumil/Desktop/SciFair2026-27/audit/):
- [`audit/claim_verification.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/claim_verification.csv): Line-by-line verification matrix of all 12 reported metrics.
- [`audit/statistical_results.json`](file:///Users/soumil/Desktop/SciFair2026-27/audit/statistical_results.json): Recomputed machine-readable summary statistics.
- [`audit/per_circuit_reanalysis.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/per_circuit_reanalysis.csv): Per-circuit breakdown showing the divergence between QFT and GHZ.
- [`audit/reproduction_commands.md`](file:///Users/soumil/Desktop/SciFair2026-27/audit/reproduction_commands.md): Step-by-step commands to reproduce all recomputed metrics.
