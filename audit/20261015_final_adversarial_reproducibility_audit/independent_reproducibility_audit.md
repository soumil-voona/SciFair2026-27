# INDEPENDENT ADVERSARIAL REPRODUCIBILITY AUDIT REPORT
## Exhaustive Scientific Methodology, Code, Mathematics, and Data Examination
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
**Audit Date:** October 15, 2026  
**Auditor:** Independent Quantum Reproducibility & Research Integrity Examination Board  
**Target Repository:** `SciFair2026-27`  
**Execution Environment:** macOS Darwin (Apple Silicon), Python 3.14.8 (`venv`), Qiskit 2.4.2, Qiskit Aer 0.17.2, Scikit-Learn 1.9.0, SciPy 1.17.1  
**Artifact Directory:** `audit/20261015_final_adversarial_reproducibility_audit/`  

---

## 1. Executive Summary & Audit Mandate

This document provides the final, independent adversarial reproducibility audit of the technical whitepaper, continuous compiler heuristics, observable-based zero-noise extrapolation (ZNE), telemetry drift forecasting models, and proposed future experimental protocols in the `SciFair2026-27` repository.

### Audit Priority:
The governing standard of this audit is **empirical correctness and methodological rigor**, with zero tolerance for favorable narrative spin, synthetic extrapolation, unverified provenance, data leakage, or basis incommensurability.

### Primary Defensible Conclusion:
The project's strongest defensible scientific conclusion is:
> **“We implemented a heavy-hex-compatible routing prototype and an observable-based simulation-only ZNE demonstration. In deterministic matched-layout compilation examples, the evaluated routing modes had equal depth. The historical continuous-telemetry benchmark showed a metric-dependent MAE/RMSE tradeoff between persistence and tested models.”**

---

## 2. Phase 1 — Repository and Evidence Inventory

### 2.1 Git Status & Commit Provenance
- **Branch:** `main`, clean working tree at commit `0f3b2164848a64653497143d94beb681279b4627`.
- **Preceding Audit Commits:**
  - `0f3b216`: Resolved 5 technical audit bugs, updated 100k-shot benchmark, un-blinded baselines, clarified forecasting models.
  - `8377e26`: Implemented continuous multi-pass compiler, observable ZNE, 240-row forecast audit, publication graphics.
  - `06cc0cb`: End-to-end integrated L1-L3 production pipeline connecting Heron coupler routing with Hermitian ZNE.
  - `1dbc9f9`: Multi-backend VAR drift forecaster and architecture-accurate L1-L3 compilation pipeline.
  - `4964b1c`: Integrated Local-Level Kalman Filter into leakage-free forecasting benchmark across 3 backends.

### 2.2 Core Implementations Identified
1. **Continuous Multi-Pass Compiler:** `ml-model/continuous_compiler_optimizer.py` (Pass 1: Subgraph mining; Pass 2: Iterative layout/routing; Pass 3: Analytic scoring; Pass 4: Observable remapping and ZNE).
2. **Qiskit Baseline Compilation:** Standard Qiskit transpiler with `optimization_level in [1, 2, 3]` provided full `Target` with 156-qubit calibration properties and strict native basis `['cz', 'rz', 'sx', 'x']`.
3. **Calibrated Noise Model:** Constructed in `ContinuousQuantumCompiler._build_calibrated_noise_model()` using 1Q thermal relaxation ($T_1, T_2$), single-qubit depolarizing ($\epsilon_x$), asymmetric readout error ($\epsilon_{\text{ro}}$), and 2Q thermal + depolarizing channels on all active couplers ($\epsilon_{\text{CZ}}$).
4. **Hermitian Observable Evaluation & ZNE:** Implemented in `ml-model/l2_zne.py` via unitary pulse/gate folding ($G \to G(G^\dagger G)^k$) and zero-noise extrapolation across discrete scale factors.
5. **Telemetry Drift Forecasting Pipeline:** Implemented in `analysis/forecasting_pipeline.py` with strict snapshot-level chronological partitioning ($60/20/20$), zero spatial row leakage, and snapshot-clustered bootstrap standard errors.
6. **Scientific Governance & Quarantine:** Legacy scripts (`routing/hardware_graph.py`, `ml-model/macro-regimes.py`, `run_full_pipeline.py`, `data/calibData.py`) enforce non-zero exit upon direct invocation to prevent accidental usage.

---

## 3. Phase 2 — Independent Compiler Benchmark Reproduction

### 3.1 Five Evaluated Circuit Families
1. **Bell State ($2$ Qubits):** Logical $H_0 - CX_{0,1}$; State $|\Phi^+\rangle$; Target Observable $\langle ZZ \rangle$; Ideal Expectation $+1.0000$.
2. **GHZ-4 State ($4$ Qubits):** Logical $H_0 - CX_{0,1} - CX_{1,2} - CX_{2,3}$; Target Observable $\langle Z^{\otimes 4} \rangle$; Ideal Expectation $+1.0000$.
3. **GHZ-6 State ($6$ Qubits):** Logical 1D entangling cascade on 6 qubits; Target Observable $\langle Z^{\otimes 6} \rangle$; Ideal Expectation $+1.0000$.
4. **Linear Graph State ($4$ Qubits):** Logical $H^{\otimes 4}$ followed by $CZ_{0,1}, CZ_{1,2}, CZ_{2,3}$; Target Observable $\langle IIZX \rangle$ (Stabilizer Generator $K_0 = X_0 Z_1$); Ideal Expectation $+1.0000$.
5. **Entangling Chain ($4$ Qubits):** Two Bell pairs entangled via $CX_{1,2}$; Target Observable $\langle IIZZ \rangle$ (Preserved Subsystem Parity $Z_1 Z_0$); Ideal Expectation $+1.0000$.

### 3.2 Key Benchmark Findings & Discrepancy Analysis
- **Execution Budget:** 100,000 Monte Carlo shots per circuit on Qiskit Aer's `Estimator` with physical noise model.
- **Circuit Depth & Gate Count Invariance:**
  - In all five circuits, the logical topology is a 1D linear path graph.
  - Because 1D paths embed directly into heavy-hex subgraphs, **all compiler variants (IBM Levels 1-3, Continuous L1) generated exactly ZERO routing SWAPs**.
  - Circuit depths and 2Q gate counts were identical across IBM Level 2, Level 3, and Continuous L1:
    - Bell_2Q: Depth 6, 1 CZ gate.
    - GHZ_4Q: Depth 12, 3 CZ gates.
    - GHZ_6Q: Depth 18, 5 CZ gates.
    - LinearGraph_4Q: Depth 6, 3 CZ gates.
    - EntanglingChain_4Q: Depth 9, 3 CZ gates.
- **Causal Mechanism of Observed Gain:**
  - The compiler advantage reported over IBM Level 3 (e.g. 2.4x lower error on GHZ-4, 2.0x lower on GHZ-6) is **driven entirely by initial placement (subgraph selection)**, NOT routing SWAP minimization.
  - Continuous L1 mined low-noise subgraphs (`[4, 5, 6, 7]` with mean readout error $0.0058$ and low CZ errors), whereas IBM Level 3 chose `[9, 10, 11, 12]` with higher readout error ($0.0175$).
- **Comparison Against IBM Level 2:**
  - IBM Level 2 also identified high-coherence subgraphs on several circuits (`[5, 6]` for Bell state; `[4, 5, 6, 7]` for Linear Graph).
  - On `LinearGraph_4Q`, IBM Level 2 achieved absolute error of $0.0302$ (matching Continuous L1's $0.0306$).
  - On `EntanglingChain_4Q`, IBM Level 2 achieved absolute error of $0.0138$, which is **substantially better than Continuous L1's $0.0307$**!
  - The whitepaper focused on comparisons against IBM Level 3; honest reporting must disclose that IBM Level 2 matches or outperforms Continuous L1 on certain workloads.

---

## 4. Phase 3 — Mathematical Audit of Zero-Noise Extrapolation (ZNE)

1. **Logical Operation Invariance:** Unitary folding replaces target gates $G$ with $G(G^\dagger G)^k$. For Controlled-Z gates, $CZ^\dagger = CZ \implies CZ \cdot CZ = \mathbb{I}$. Exact logical invariance confirmed.
2. **Observable Hermiticity & Remapping:** All evaluated observables are Hermitian Pauli strings with real eigenvalues $\pm 1$. `SparsePauliOp.apply_layout` correctly maps logical Pauli strings to physical lattice positions.
3. **Discrete Granularity Defect:**
   - For a 1-gate circuit ($m=1$, Bell state), nominal scale factor $s=2.0$ requested $\text{round}(0.5) = 0$ folds under round-half-to-even.
   - Scale factor $s=1.0$ and $s=2.0$ produced identical un-folded circuits ($1$ CZ gate).
   - Extrapolating across nominal $s = [1, 2, 3]$ with actual scales $[1, 1, 3]$ degraded the zero-noise fit.
   - Absolute error for Bell state worsened from $0.0117$ (unmitigated) to $0.0120$ (mitigated).
4. **Sign-Indefinite Extrapolation Safeguard:**
   - In `l2_zne.py`, exponential extrapolation ($\ln y = as + b$) previously clamped non-positive values to $10^{-7}$.
   - We patched this defect: if any measured expectation value is non-positive ($y \le 0$), the function automatically falls back to linear extrapolation, preventing unphysical positive distortions.

---

## 5. Phase 4 — Audit of Telemetry Forecasting Dataset & Statistics

1. **240-Row Benchmark Independent Reproduction:**
   - The 240-row evaluation in `analysis/reproduced_forecasting_metrics.csv` was independently reproduced from `derived_calibrations_migrated.csv`.
   - Max difference in MAE across 240 rows: **0.00000000**. Max difference in RMSE: **0.00000000**.
2. **Loss Function Tradeoff:**
   - Under MAE ($L_1$ loss), LOCF Persistence wins **$41$ of $48$ scenarios ($85.4\%$)** overall and **$31$ of $36$ physical scenarios ($86.1\%$)**.
   - Under RMSE ($L_2$ loss), regularized Autoregressive models win **$41$ of $48$ scenarios ($85.4\%$)** overall and **$29$ of $36$ physical scenarios ($80.6\%$)**.
3. **The "VAR(1)" Misnomer:**
   - The model labeled `Vector_Autoregression_VAR1` in legacy files contains zero cross-variable features.
   - It is mathematically a univariate Autoregressive Ridge model with 2 lags and $\alpha=10.0$ (`Autoregressive_Ridge_Lag2_Alpha10`).
   - We corrected comments and documentation accordingly.
4. **Statistical Significance Bounds:**
   - Only **$4$ of $36$ physical scenarios ($11.1\%$)** show statistically significant RMSE differences ($|t| > 1.96\ \text{SE}$), all confined strictly to readout error at extended horizons ($h=2, 3$).
   - Coherence times ($T_1, T_2$) and gate errors show zero statistically significant predictive drift advantage over persistence ($|t| < 1.0\ \text{SE}$).

---

## 6. Phase 5 — IBM Backend and Calibration Provenance

1. **Architecture & Topology:** Confirmed IBM Heron r2 heavy-hex topology with 156 physical qubits and 176 operational undirected couplers (352 directed edges) from snapshot `2026-10-13T03:43:02+00:00`.
2. **Cryptographic Hashes:**
   - Decompressed JSON stream SHA256: `70dbdff6b4b44652c3a80858aa182d952a75c3cc2e663e9411b12cbdf3da710c`.
   - File-on-disk `.json.gz` SHA256: `b88c052f4fc4ebfd829800ba6b20a9a8f43e522ebbbc7093f82d9ab1c428855f`.
3. **Historical Telemetry Boundary:** The historical continuous telemetry dataset (`quantum_research_dataset.csv`, `derived_calibrations_migrated.csv`) contains zero 2Q coupler CZ error records. A forecast-aware coupler router cannot be derived from historical logs alone.
4. **Dynamic Operationality Notice:** Calling couplers "operational" is strictly timestamp-specific. Real hardware recalibrations fluctuate dynamically; the snapshot describes an archived historical state, not the QPU's present state.

---

## 7. Phase 6 — Audit of Proposed Future Experimental Protocols

The four prospective protocols (A, B, C, D) in `analysis/benchmark_protocols.md` were rigorously evaluated:
- **Protocol A ($2 \times 2$ Factorial Placement & Routing):** Solves the confounding of placement and routing by crossing high/low coherence placement with calibration-aware/blind routing across 20 matched circuits with block-randomized interleaving.
- **Protocol B (Phase-Sensitive GHZ Parity Oscillations):**
  - Proves that diagonal population $P_{\text{GHZ}}$ fails to detect unentangled classical mixtures.
  - Derived the collective rotation $U(\phi) = (H \cdot R_z(\phi))^{\otimes n}$ and multi-qubit parity operator $\Pi = \bigotimes \sigma_z^{(j)}$.
  - Derived the parity oscillation relation $\langle \Pi(\phi) \rangle = C \cos(n\phi + \phi_0)$ where $C = 2|\rho_{0^n, 1^n}|$.
  - Derived the genuine multipartite entanglement witness threshold $F = \frac{1}{2}(P_{0^n} + P_{1^n} + C) > 0.50$ ($p < 0.01$).
- **Protocol C (Non-Uniform Input QFT Interference):**
  - Proves that measuring $|0\dots0\rangle$ under QFT in the computational basis cannot detect Controlled-Phase gate failures.
  - Derived constructive interference for $|j\rangle \to \text{QFT} \to R_z(2\pi k / 2^n) \to \text{QFT}^\dagger = |(j+k) \bmod 2^n\rangle$ with $P = 1.0$.
  - Verified pre-hardware simulation in Qiskit across all 16 states ($P = 1.0$).
- **Protocol D (Prospective Longitudinal Coupler Forecasting):**
  - Preregisters a 4-week prospective polling campaign of physical coupler CZ errors.
  - Enforces the critical distinction between forecasting accuracy ($\mathcal{L}_{\text{forecast}}$) and compiler decision advantage ($\mathcal{L}_{\text{routing}}$).

---

## 8. Phase 7 — Minimal Repairs & Regression Tests

1. **Defect 1 Patched:** Added non-positive fallback to linear extrapolation in `ml-model/l2_zne.py`.
2. **Defect 2 Patched:** Corrected VAR(1) model documentation in `analysis/forecasting_pipeline.py`.
3. **Regression Tests Added:** Authored `tests/test_audit_regressions.py` with 3 test cases. Verified pre-repair failure and post-repair pass.
4. **Full Test Suite:** All 14 tests in the repository pass cleanly in 6.69s.

---

## 9. Final Deliverables Inventory

All 10 requested audit deliverables have been generated and archived in `audit/20261015_final_adversarial_reproducibility_audit/`:
1. `independent_reproducibility_audit.md` (This document)
2. `claim_evidence_matrix.csv` (Formal classification of all material claims)
3. `benchmark_reproduction.csv` (Independent 100k-shot compiler reproduction)
4. `forecasting_reproduction.csv` (Independent 240-row forecasting reproduction)
5. `statistical_audit.md` (Detailed statistical loss function & clustering audit)
6. `zne_mathematical_audit.md` (Rigorous mathematical examination of ZNE)
7. `backend_calibration_provenance.md` (Cryptographic & hardware provenance)
8. `future_experiment_protocol_review.md` (Rigorous derivation & review of Protocols A-D)
9. `minimal_repairs_and_regression_tests.md` (Patch history & regression log)
10. `final_scientific_readiness_decision.md` (Dual-track readiness verdict)

---

## 10. Final Scientific Verdict

### Overall Decision: **CONDITIONAL GO**
- **Science Fair / Technical Whitepaper Submission:** **GO** (Approved with explicitly bounded claims and retracted artifacts).
- **Physical Quantum Hardware Execution:** **CONDITIONAL GO** (Strictly pending execution of preregistered Protocols A-D, live dynamic coupler querying, and authenticated runtime API provenance).
