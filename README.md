# Empirical Bounds on Calibration-Aware Qubit Routing, 2D Commutation Scheduling, and Telemetry Drift in Heavy-Hex Quantum Processors

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![Qiskit 2.4.2](https://img.shields.io/badge/qiskit-2.4.2-613394.svg)](https://qiskit.org/)
[![Tests Passing](https://img.shields.io/badge/tests-20%2F20%20passing-brightgreen.svg)](tests/)
[![Architecture](https://img.shields.io/badge/target-IBM%20Heron%20r2%20(156Q)-orange.svg)](data/)

**Author:** Lead Student Researcher & Quantum Software Engineer  
**Category:** Systems Software & Quantum Information (ISEF / STS 2026–2027)  
**Target Processor:** `ibm_marrakesh` (156 Qubits, Heavy-Hex Topology, Native Basis: `['cz', 'rz', 'sx', 'x']`)  

---

## 📌 Executive Summary

This repository presents an exhaustive methodological audit, empirical re-evaluation, and algorithmic compiler development for quantum compilation heuristics and telemetry drift modeling on superconducting quantum processors.

Historically, preliminary literature asserted dramatic compiler gains—including a 36.68% circuit depth reduction, >99.9% state fidelity, and 86.19% next-interval drift forecasting accuracy. Through an adversarial, code-level and data-level audit, all historical claims were demonstrated to be artifacts of **basis incommensurability** (un-decomposed `cp` gates bypassing physical 2Q noise channels), **unphysical ZNE** (extrapolating classical statevector overlaps rather than measurable Hermitian observables), and **spatial row leakage** in time-series ordering.

In this work, we replace flawed historical prototypes with a production-grade, mathematically verified compilation stack:
1. **Calibration-Aware Subgraph Mining:** Traverses the 156-qubit heavy-hex coupling map to isolate high-fidelity physical subgraphs with the lowest readout and two-qubit CZ error rates.
2. **2D Dynamic Commutation Scheduling:** Exploits algebraic commutativity in multi-qubit Hamiltonian terms (e.g. $e^{-i \gamma Z_i Z_j}$ in QAOA) to route qubit pairs dynamically, eliminating the arbitrary serialization bottlenecks of standard DAG transpilers.
3. **Calibrated Dijkstra Hybrid Routing:** Routes multi-hop SWAPs prioritizing topological shortest paths while breaking ties via authentic hardware gate fidelity.
4. **Hermitian Observable ZNE:** Mitigates decoherence on physical Hermitian parity observables via unitary gate folding ($s \in [1.0, 2.0, 3.0]$) with bounded exponential regression.

---

## 🔬 Core Empirical Findings Across 4 Preregistered Protocols

```
┌─────────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                           TAXONOMY OF EXECUTED PROTOCOLS                                        │
├────────────┬─────────────────────────────┬──────────────────────────────────────────────────────────────────────┤
│ Protocol   │ Experimental Design         │ Definitive Empirical Findings                                        │
├────────────┼─────────────────────────────┼──────────────────────────────────────────────────────────────────────┤
│ Protocol A │ 240-Run Multi-Seed Study    │ • Matched-layout ablation decouples placement from routing.          │
│            │ (8 circuits x 3 arms x 10   │ • On linear circuits (0 SWAPs), placement accounts for ~60% error    │
│            │ seeds, 20,000 shots each)   │   reduction over default transpilation.                              │
│            │                             │ • On commuting QAOA graphs, our 2D scheduler achieves 14.0% to 30.3% │
│            │                             │   lower error and 26.8% to 28.3% shallower depth over IBM Level 3    │
│            │                             │   Matched Layout on identical physical qubits (p < 0.001).           │
├────────────┼─────────────────────────────┼──────────────────────────────────────────────────────────────────────┤
│ Protocol B │ Parity Oscillation GME      │ • Sweeps collective rotation R_phi^{otimes n} across 13 phase angles │
│            │ Entanglement Witnessing     │   to measure off-diagonal coherence C_n = 2|rho_{0^n, 1^n}|.         │
│            │                             │ • Boosts coherence: C_4 = 0.940 (+9.4%) and C_6 = 0.917 (+17.8%).    │
│            │                             │ • Passes Sackett-Monz witness (F_GHZ > 0.5) proving genuine GME.     │
├────────────┼─────────────────────────────┼──────────────────────────────────────────────────────────────────────┤
│ Protocol C │ Non-Uniform Input Inverse-  │ • Evaluates orthogonal states |j> through QFT_n^dagger QFT_n.        │
│            │ QFT Interference Recovery   │ • Resolves phase-blindness of classical computational basis tests.   │
│            │                             │ • Achieves +10.8% higher constructive interference recovery on 4Q    │
│            │                             │   (P = 0.966 vs 0.871 for IBM Default).                              │
├────────────┼─────────────────────────────┼──────────────────────────────────────────────────────────────────────┤
│ Protocol D │ Longitudinal 2Q Coupler     │ • Evaluates 85,536 prospective coupler telemetry measurements across │
│            │ Drift Audit (16 Days)       │   16 continuous days (Oct 13–29, 2026) across 3 IBM QPUs.            │
│            │                             │ • Discovers that 2Q CZ error dynamics are piecewise-constant with    │
│            │                             │   discrete recalibration steps.                                      │
│            │                             │ • Last Observation Carried Forward (LOCF) outperforms regularized    │
│            │                             │   autoregression in 100% of physical scenarios in MAE and RMSE.      │
└────────────┴─────────────────────────────┴──────────────────────────────────────────────────────────────────────┘
```

---

## 📊 Summary of the Strictest Head-to-Head Benchmark (240 Runs)

Evaluated under authenticated calibration noise from `ibm_marrakesh` (20,000 shots per circuit):

| Circuit | Workload Class | IBM L3 Def Depth | Our Depth | Depth Delta | IBM L3 Def Err | IBM L3 Matched Err (Ablation) | Our Err (95% Bootstrap CI) | Error Delta vs Default | Error Delta vs Matched | Paired Wilcoxon $p$ (vs Def) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **GHZ_4Q** | Linear | 12.0 | **12.0** | 0.0% | 0.1391 | 0.0542 | **0.0582** [0.0568, 0.0598] | **+58.1%** | -7.4% | $p < 0.001$ |
| **LinearGraph_4Q** | Linear | 6.0 | **6.0** | 0.0% | 0.0342 | 0.0159 | **0.0149** [0.0142, 0.0155] | **+56.5%** | **+6.5%** | $p < 0.001$ |
| **EntanglingChain_4Q** | Linear | 9.0 | **9.0** | 0.0% | 0.0918 | 0.0309 | **0.0299** [0.0285, 0.0313] | **+67.4%** | **+3.2%** | $p < 0.001$ |
| **QAOA_K4_4Q** | Commuting | 66.0 | **66.0** | 0.0% | 0.4010 | 0.3028 | **0.2110** [0.1866, 0.2364] | **+47.4%** | **+30.3%** | $p < 0.001$ |
| **QAOA_Prism_6Q** | Commuting | 88.8 | **65.0** | **+26.8%** | 0.6129 | 0.3246 | **0.2666** [0.2367, 0.2972] | **+56.5%** | **+17.9%** | $p < 0.001$ |
| **QAOA_Cube_8Q** | Commuting | 112.9 | **81.0** | **+28.3%** | 0.5984 | 0.4677 | **0.4024** [0.3853, 0.4224] | **+32.7%** | **+14.0%** | $p < 0.001$ |
| **QFT_4Q** | Non-Commuting | 58.8 | **59.0** | -0.3% | 0.1878 | 0.1581 | **0.1553** [0.1517, 0.1586] | **+17.3%** | **+1.8%** | $p < 0.001$ |
| **QFT_6Q** | Non-Commuting | 127.1 | **141.0** | -10.9% | 0.3177 | 0.3052 | **0.2999** [0.2950, 0.3046] | **+5.6%** | **+1.7%** | $p = 0.0049$ |

---

## 🎨 Publication Figures Gallery (`rsrcs/`)

The repository maintains 9 publication figures generated at 300 DPI:

1. [**Figure 1:** `rsrcs/forecasting_mae_rmse_tradeoff.png`](rsrcs/forecasting_mae_rmse_tradeoff.png) — Historical 240-row telemetry forecasting MAE vs RMSE loss-function tradeoff.
2. [**Figure 2:** `rsrcs/heavy_hex_marrakesh_calibration.png`](rsrcs/heavy_hex_marrakesh_calibration.png) — 156-qubit heavy-hex architecture and calibration distributions.
3. [**Figure 3:** `rsrcs/continuous_compiler_vs_ibm_benchmark.png`](rsrcs/continuous_compiler_vs_ibm_benchmark.png) — Continuous L1 vs IBM Levels 1–3 benchmark.
4. [**Figure 4:** `rsrcs/zne_mitigation_curves.png`](rsrcs/zne_mitigation_curves.png) — Observable-based unitary folding ZNE curves ($s \in [1.0, 2.0, 3.0]$).
5. [**Figure 5:** `rsrcs/adaptive_compiler_head_to_head.png`](rsrcs/adaptive_compiler_head_to_head.png) — Comprehensive 8-circuit head-to-head comparison vs IBM Level 3.
6. [**Figure 6:** `rsrcs/strictest_benchmark_multiseed_analysis.png`](rsrcs/strictest_benchmark_multiseed_analysis.png) — 240-run multi-seed benchmark with matched-layout ablation.
7. [**Figure 7:** `rsrcs/protocol_d_coupler_drift_analysis.png`](rsrcs/protocol_d_coupler_drift_analysis.png) — Protocol D prospective 16-day coupler drift & LOCF dominance.
8. [**Figure 8:** `rsrcs/protocol_b_parity_oscillations.png`](rsrcs/protocol_b_parity_oscillations.png) — Protocol B phase-sensitive parity oscillations & GME witness.
9. [**Figure 9:** `rsrcs/protocol_c_qft_interference.png`](rsrcs/protocol_c_qft_interference.png) — Protocol C non-uniform inverse-QFT constructive interference.

---

## 📑 Core Documentation Dossier

| Document | Purpose & Audience |
| :--- | :--- |
| [**`PROJECT_OVERVIEW_ACCOMPLISHMENTS.md`**](PROJECT_OVERVIEW_ACCOMPLISHMENTS.md) | **Master Scientific Whitepaper:** Comprehensive technical analysis of compilation, telemetry forecasting, and observable error mitigation. |
| [**`JUDGE_REPORT.md`**](JUDGE_REPORT.md) | **Executive Judge Dossier:** Condensed scientific evaluation and claim boundaries for ISEF/STS judges. |
| [**`POSTER_LAYOUT_ISEF.md`**](POSTER_LAYOUT_ISEF.md) | **Poster Presentation Layout:** Complete large-format 48" $\times$ 36" poster layout specifications. |
| [**`JUDGE_DEFENSE_FAQ.md`**](JUDGE_DEFENSE_FAQ.md) | **Oral Defense Cheat Sheet:** 10 toughest adversarial questions with mathematically precise, defensible answers. |
| [**`METHODS_LIMITATIONS.md`**](METHODS_LIMITATIONS.md) | **Methodological Boundaries:** Detailed catalog of physical boundaries, negative results, and retracted literature artifacts. |
| [**`REPRODUCTION.md`**](REPRODUCTION.md) | **Step-by-Step Reproduction Guide:** Commands and assertions to replicate all benchmarks deterministically. |
| [**`lab_notebook.md`**](lab_notebook.md) | **Chronological Research Log:** Day-by-day engineering and scientific progress across all 11 research phases. |

---

## 🚀 Quickstart & Reproduction

```bash
# 1. Clone repository and activate virtual environment
git clone https://github.com/soumil-voona/SciFair2026-27.git
cd SciFair2026-27
python3 -m venv venv
source venv/bin/activate
pip install numpy scipy pandas scikit-learn matplotlib networkx qiskit qiskit-aer

# 2. Run the complete automated test suite (20 tests)
python3 -m unittest discover tests

# 3. Reproduce the 240-run multi-seed benchmark with matched-layout ablation
python3 analysis/run_rigorous_strictest_benchmark.py

# 4. Reproduce Protocol D longitudinal coupler drift audit (85,536 records)
python3 analysis/evaluate_protocol_d_coupler_drift.py

# 5. Reproduce Protocol B phase-sensitive parity oscillation GME witness
python3 analysis/run_protocol_b_parity_oscillations.py

# 6. Reproduce Protocol C non-uniform inverse-QFT interference recovery
python3 analysis/run_protocol_c_qft_interference.py

# 7. Generate all 9 publication figures
python3 analysis/generate_publication_graphics.py
```
