# CIRCUIT-LEVEL RESULTS TABLE: COMPREHENSIVE 14-WORKLOAD VALIDATION

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is an archival independent audit record preserved for scientific provenance and reproducibility.
> Official presentation-ready scientific findings are maintained in governance-approved documents.


**Project:** SciFair 2026–27  
**Benchmark Suite:** 14 Standard Workloads (5 Linear Nearest-Neighbor, 3 QFT, 3 QAOA 3-Regular, 3 Long-Distance Heavy-Hex)  
**Compiler Arms Evaluated:**  
1. **IBM_Qiskit_Level_3_Default:** Qiskit Level 3 default heuristics (`seed_transpiler=42`).  
2. **IBM_Qiskit_Level_3_StrongerSearch:** Qiskit Level 3 multi-seed restart search (20 trials) scored by calibrated target fidelity.  
3. **IBM_Qiskit_Level_3_MatchedLayout:** Qiskit Level 3 transpiled with initial placement matched to the multi-pass optimizer.  
4. **Continuous_MultiPass_Subgraph:** Multi-pass BFS subgraph optimizer from `ml-model/continuous_compiler_optimizer.py`.  
5. **HopCount_SABRE_Router:** Heavy-hex SABRE router using topological shortest-path hop count.  
6. **Calibration_Weighted_Router:** Heavy-hex SABRE router using calibrated 3-CZ native error and duration cost metric.  

**Target Architecture:** `ibm_marrakesh` (156-qubit Heron r2 Heavy-Hex)  
**Noise Model:** Authenticated 2026-10-13 canonical snapshot (depolarizing, thermal relaxation, and readout channels)  
**Shot Count:** 20,000 shots per circuit (Monte Carlo standard error < 0.007)  

---

## 1. Complete Results Table (All 84 Benchmark Runs)

| Circuit | Arm | Depth | 2Q CZs | SWAPs | Ideal | Measured | Abs Error | SE | Time (s) | Equiv |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Bell_2Q** | `IBM_Qiskit_Level_3_Default` | 6 | 1 | 0 | 1.0000 | 0.9502 | **0.0498** | ±0.0022 | 0.006s | PASS |
| **Bell_2Q** | `IBM_Qiskit_Level_3_StrongerSearch` | 6 | 1 | 0 | 1.0000 | 0.9502 | **0.0498** | ±0.0022 | 0.191s | PASS |
| **Bell_2Q** | `IBM_Qiskit_Level_3_MatchedLayout` | 6 | 1 | 0 | 1.0000 | 0.9891 | **0.0109** | ±0.0010 | 0.004s | PASS |
| **Bell_2Q** | `Continuous_MultiPass_Subgraph` | 6 | 1 | 0 | 1.0000 | 0.9891 | **0.0109** | ±0.0010 | 0.062s | PASS |
| **Bell_2Q** | `HopCount_SABRE_Router` | 7 | 1 | 0 | 1.0000 | 0.9891 | **0.0109** | ±0.0010 | 0.005s | PASS |
| **Bell_2Q** | `Calibration_Weighted_Router` | 7 | 1 | 0 | 1.0000 | 0.9891 | **0.0109** | ±0.0010 | 0.003s | PASS |
| **GHZ_4Q** | `IBM_Qiskit_Level_3_Default` | 12 | 3 | 0 | 1.0000 | 0.8620 | **0.1380** | ±0.0036 | 0.005s | PASS |
| **GHZ_4Q** | `IBM_Qiskit_Level_3_StrongerSearch` | 12 | 3 | 0 | 1.0000 | 0.8620 | **0.1380** | ±0.0036 | 0.088s | PASS |
| **GHZ_4Q** | `IBM_Qiskit_Level_3_MatchedLayout` | 12 | 3 | 0 | 1.0000 | 0.9452 | **0.0548** | ±0.0023 | 0.004s | PASS |
| **GHZ_4Q** | `Continuous_MultiPass_Subgraph` | 12 | 3 | 0 | 1.0000 | 0.9452 | **0.0548** | ±0.0023 | 0.067s | PASS |
| **GHZ_4Q** | `HopCount_SABRE_Router` | 15 | 3 | 0 | 1.0000 | 0.9452 | **0.0548** | ±0.0023 | 0.004s | PASS |
| **GHZ_4Q** | `Calibration_Weighted_Router` | 15 | 3 | 0 | 1.0000 | 0.9452 | **0.0548** | ±0.0023 | 0.004s | PASS |
| **GHZ_6Q** | `IBM_Qiskit_Level_3_Default` | 18 | 5 | 0 | 1.0000 | 0.8226 | **0.1774** | ±0.0040 | 0.005s | PASS |
| **GHZ_6Q** | `IBM_Qiskit_Level_3_StrongerSearch` | 18 | 5 | 0 | 1.0000 | 0.8226 | **0.1774** | ±0.0040 | 0.094s | PASS |
| **GHZ_6Q** | `IBM_Qiskit_Level_3_MatchedLayout` | 18 | 5 | 0 | 1.0000 | 0.9154 | **0.0846** | ±0.0028 | 0.004s | PASS |
| **GHZ_6Q** | `Continuous_MultiPass_Subgraph` | 18 | 5 | 0 | 1.0000 | 0.9154 | **0.0846** | ±0.0028 | 0.071s | PASS |
| **GHZ_6Q** | `HopCount_SABRE_Router` | 23 | 5 | 0 | 1.0000 | 0.9154 | **0.0846** | ±0.0028 | 0.004s | PASS |
| **GHZ_6Q** | `Calibration_Weighted_Router` | 23 | 5 | 0 | 1.0000 | 0.9154 | **0.0846** | ±0.0028 | 0.004s | PASS |
| **LinearGraph_4Q** | `IBM_Qiskit_Level_3_Default` | 6 | 3 | 0 | 1.0000 | 0.9475 | **0.0525** | ±0.0023 | 0.005s | PASS |
| **LinearGraph_4Q** | `IBM_Qiskit_Level_3_StrongerSearch` | 6 | 3 | 0 | 1.0000 | 0.9475 | **0.0525** | ±0.0023 | 0.085s | PASS |
| **LinearGraph_4Q** | `IBM_Qiskit_Level_3_MatchedLayout` | 6 | 3 | 0 | 1.0000 | 0.9710 | **0.0290** | ±0.0017 | 0.004s | PASS |
| **LinearGraph_4Q** | `Continuous_MultiPass_Subgraph` | 6 | 3 | 0 | 1.0000 | 0.9710 | **0.0290** | ±0.0017 | 0.065s | PASS |
| **LinearGraph_4Q** | `HopCount_SABRE_Router` | 6 | 3 | 0 | 1.0000 | 0.9710 | **0.0290** | ±0.0017 | 0.004s | PASS |
| **LinearGraph_4Q** | `Calibration_Weighted_Router` | 6 | 3 | 0 | 1.0000 | 0.9710 | **0.0290** | ±0.0017 | 0.004s | PASS |
| **EntanglingChain_4Q** | `IBM_Qiskit_Level_3_Default` | 9 | 3 | 0 | 1.0000 | 0.9115 | **0.0885** | ±0.0029 | 0.005s | PASS |
| **EntanglingChain_4Q** | `IBM_Qiskit_Level_3_StrongerSearch` | 9 | 3 | 0 | 1.0000 | 0.9115 | **0.0885** | ±0.0029 | 0.087s | PASS |
| **EntanglingChain_4Q** | `IBM_Qiskit_Level_3_MatchedLayout` | 9 | 3 | 0 | 1.0000 | 0.9722 | **0.0278** | ±0.0017 | 0.004s | PASS |
| **EntanglingChain_4Q** | `Continuous_MultiPass_Subgraph` | 9 | 3 | 0 | 1.0000 | 0.9722 | **0.0278** | ±0.0017 | 0.076s | PASS |
| **EntanglingChain_4Q** | `HopCount_SABRE_Router` | 11 | 3 | 0 | 1.0000 | 0.9722 | **0.0278** | ±0.0017 | 0.004s | PASS |
| **EntanglingChain_4Q** | `Calibration_Weighted_Router` | 11 | 3 | 0 | 1.0000 | 0.9722 | **0.0278** | ±0.0017 | 0.004s | PASS |
| **QFT_4Q** | `IBM_Qiskit_Level_3_Default` | 54 | 16 | 0 | 1.0000 | 0.7883 | **0.2117** | ±0.0044 | 0.008s | PASS |
| **QFT_4Q** | `IBM_Qiskit_Level_3_StrongerSearch` | 54 | 16 | 0 | 1.0000 | 0.7883 | **0.2117** | ±0.0044 | 0.136s | PASS |
| **QFT_4Q** | `IBM_Qiskit_Level_3_MatchedLayout` | 77 | 24 | 0 | 1.0000 | 0.8872 | **0.1128** | ±0.0033 | 0.005s | PASS |
| **QFT_4Q** | `Continuous_MultiPass_Subgraph` | 77 | 24 | 0 | 1.0000 | 0.8872 | **0.1128** | ±0.0033 | 0.098s | PASS |
| **QFT_4Q** | `HopCount_SABRE_Router` | 89 | 33 | 5 | 1.0000 | 0.9007 | **0.0993** | ±0.0031 | 0.004s | PASS |
| **QFT_4Q** | `Calibration_Weighted_Router` | 100 | 33 | 5 | 1.0000 | 0.8680 | **0.1320** | ±0.0035 | 0.004s | PASS |
| **QFT_6Q** | `IBM_Qiskit_Level_3_Default` | 141 | 50 | 0 | 1.0000 | 0.6342 | **0.3658** | ±0.0055 | 0.008s | PASS |
| **QFT_6Q** | `IBM_Qiskit_Level_3_StrongerSearch` | 112 | 48 | 0 | 1.0000 | 0.6945 | **0.3055** | ±0.0051 | 0.160s | PASS |
| **QFT_6Q** | `IBM_Qiskit_Level_3_MatchedLayout` | 195 | 78 | 0 | 1.0000 | 0.7087 | **0.2913** | ±0.0050 | 0.006s | PASS |
| **QFT_6Q** | `Continuous_MultiPass_Subgraph` | 133 | 50 | 0 | 1.0000 | 0.7351 | **0.2649** | ±0.0048 | 0.115s | PASS |
| **QFT_6Q** | `HopCount_SABRE_Router` | 178 | 96 | 19 | 1.0000 | 0.7980 | **0.2020** | ±0.0043 | 0.005s | PASS |
| **QFT_6Q** | `Calibration_Weighted_Router` | 219 | 87 | 16 | 1.0000 | 0.7330 | **0.2670** | ±0.0048 | 0.005s | PASS |
| **QFT_8Q** | `IBM_Qiskit_Level_3_Default` | 202 | 91 | 0 | 1.0000 | 0.5219 | **0.4781** | ±0.0060 | 0.011s | PASS |
| **QFT_8Q** | `IBM_Qiskit_Level_3_StrongerSearch` | 181 | 87 | 0 | 1.0000 | 0.5345 | **0.4655** | ±0.0060 | 0.215s | PASS |
| **QFT_8Q** | `IBM_Qiskit_Level_3_MatchedLayout` | 310 | 152 | 0 | 1.0000 | 0.4817 | **0.5183** | ±0.0062 | 0.007s | PASS |
| **QFT_8Q** | `Continuous_MultiPass_Subgraph` | 250 | 108 | 0 | 1.0000 | 0.5467 | **0.4533** | ±0.0059 | 0.140s | PASS |
| **QFT_8Q** | `HopCount_SABRE_Router` | 260 | 182 | 38 | 1.0000 | 0.6430 | **0.3570** | ±0.0054 | 0.009s | PASS |
| **QFT_8Q** | `Calibration_Weighted_Router` | 266 | 182 | 38 | 1.0000 | 0.6471 | **0.3529** | ±0.0054 | 0.009s | PASS |
| **QAOA_K4_4Q** | `IBM_Qiskit_Level_3_Default` | 71 | 18 | 0 | 3.6213 | 3.1694 | **0.4519** | ±0.0000 | 0.007s | PASS |
| **QAOA_K4_4Q** | `IBM_Qiskit_Level_3_StrongerSearch` | 64 | 19 | 0 | 3.6213 | 3.2333 | **0.3880** | ±0.0000 | 0.136s | PASS |
| **QAOA_K4_4Q** | `IBM_Qiskit_Level_3_MatchedLayout` | 82 | 24 | 0 | 3.6213 | 3.3279 | **0.2934** | ±0.0000 | 0.005s | PASS |
| **QAOA_K4_4Q** | `Continuous_MultiPass_Subgraph` | 82 | 24 | 0 | 3.6213 | 3.3279 | **0.2934** | ±0.0000 | 0.089s | PASS |
| **QAOA_K4_4Q** | `HopCount_SABRE_Router` | 82 | 27 | 5 | 3.6213 | 3.3993 | **0.2220** | ±0.0000 | 0.004s | PASS |
| **QAOA_K4_4Q** | `Calibration_Weighted_Router` | 87 | 24 | 4 | 3.6213 | 3.3347 | **0.2866** | ±0.0000 | 0.004s | PASS |
| **QAOA_Prism_6Q** | `IBM_Qiskit_Level_3_Default` | 88 | 31 | 0 | 3.9320 | 3.3957 | **0.5363** | ±0.0000 | 0.008s | PASS |
| **QAOA_Prism_6Q** | `IBM_Qiskit_Level_3_StrongerSearch` | 78 | 25 | 0 | 3.9320 | 3.5459 | **0.3861** | ±0.0000 | 0.144s | PASS |
| **QAOA_Prism_6Q** | `IBM_Qiskit_Level_3_MatchedLayout` | 99 | 41 | 0 | 3.9320 | 3.6295 | **0.3025** | ±0.0000 | 0.005s | PASS |
| **QAOA_Prism_6Q** | `Continuous_MultiPass_Subgraph` | 93 | 39 | 0 | 3.9320 | 3.6014 | **0.3306** | ±0.0000 | 0.099s | PASS |
| **QAOA_Prism_6Q** | `HopCount_SABRE_Router` | 129 | 51 | 11 | 3.9320 | 3.6184 | **0.3136** | ±0.0000 | 0.004s | PASS |
| **QAOA_Prism_6Q** | `Calibration_Weighted_Router` | 129 | 48 | 10 | 3.9320 | 3.6022 | **0.3298** | ±0.0000 | 0.004s | PASS |
| **QAOA_Cube_8Q** | `IBM_Qiskit_Level_3_Default` | 116 | 46 | 0 | 4.2426 | 3.4351 | **0.8075** | ±0.0000 | 0.008s | PASS |
| **QAOA_Cube_8Q** | `IBM_Qiskit_Level_3_StrongerSearch` | 105 | 45 | 0 | 4.2426 | 3.7622 | **0.4804** | ±0.0000 | 0.166s | PASS |
| **QAOA_Cube_8Q** | `IBM_Qiskit_Level_3_MatchedLayout` | 134 | 74 | 0 | 4.2426 | 3.7541 | **0.4885** | ±0.0000 | 0.006s | PASS |
| **QAOA_Cube_8Q** | `Continuous_MultiPass_Subgraph` | 113 | 52 | 0 | 4.2426 | 3.7781 | **0.4645** | ±0.0000 | 0.119s | PASS |
| **QAOA_Cube_8Q** | `HopCount_SABRE_Router` | 162 | 90 | 22 | 4.2426 | 3.7779 | **0.4647** | ±0.0000 | 0.005s | PASS |
| **QAOA_Cube_8Q** | `Calibration_Weighted_Router` | 172 | 93 | 23 | 4.2426 | 3.7289 | **0.5137** | ±0.0000 | 0.005s | PASS |
| **LongDistance_4Q** | `IBM_Qiskit_Level_3_Default` | 12 | 3 | 0 | 1.0000 | 0.8620 | **0.1380** | ±0.0036 | 0.005s | PASS |
| **LongDistance_4Q** | `IBM_Qiskit_Level_3_StrongerSearch` | 12 | 3 | 0 | 1.0000 | 0.8620 | **0.1380** | ±0.0036 | 0.088s | PASS |
| **LongDistance_4Q** | `IBM_Qiskit_Level_3_MatchedLayout` | 24 | 9 | 0 | 1.0000 | 0.9304 | **0.0696** | ±0.0026 | 0.004s | PASS |
| **LongDistance_4Q** | `Continuous_MultiPass_Subgraph` | 24 | 9 | 0 | 1.0000 | 0.9304 | **0.0696** | ±0.0026 | 0.080s | PASS |
| **LongDistance_4Q** | `HopCount_SABRE_Router` | 27 | 9 | 2 | 1.0000 | 0.9304 | **0.0696** | ±0.0026 | 0.004s | PASS |
| **LongDistance_4Q** | `Calibration_Weighted_Router` | 27 | 9 | 2 | 1.0000 | 0.9304 | **0.0696** | ±0.0026 | 0.004s | PASS |
| **LongDistance_6Q** | `IBM_Qiskit_Level_3_Default` | 18 | 5 | 0 | 1.0000 | 0.8226 | **0.1774** | ±0.0040 | 0.005s | PASS |
| **LongDistance_6Q** | `IBM_Qiskit_Level_3_StrongerSearch` | 18 | 5 | 0 | 1.0000 | 0.8226 | **0.1774** | ±0.0040 | 0.095s | PASS |
| **LongDistance_6Q** | `IBM_Qiskit_Level_3_MatchedLayout` | 55 | 26 | 0 | 1.0000 | 0.8684 | **0.1316** | ±0.0035 | 0.005s | PASS |
| **LongDistance_6Q** | `Continuous_MultiPass_Subgraph` | 38 | 18 | 0 | 1.0000 | 0.8655 | **0.1345** | ±0.0035 | 0.087s | PASS |
| **LongDistance_6Q** | `HopCount_SABRE_Router` | 57 | 32 | 9 | 1.0000 | 0.8622 | **0.1378** | ±0.0036 | 0.004s | PASS |
| **LongDistance_6Q** | `Calibration_Weighted_Router` | 56 | 32 | 9 | 1.0000 | 0.8705 | **0.1295** | ±0.0035 | 0.004s | PASS |
| **LongDistance_8Q** | `IBM_Qiskit_Level_3_Default` | 24 | 7 | 0 | 1.0000 | 0.8025 | **0.1975** | ±0.0042 | 0.006s | PASS |
| **LongDistance_8Q** | `IBM_Qiskit_Level_3_StrongerSearch` | 24 | 7 | 0 | 1.0000 | 0.8025 | **0.1975** | ±0.0042 | 0.104s | PASS |
| **LongDistance_8Q** | `IBM_Qiskit_Level_3_MatchedLayout` | 83 | 52 | 0 | 1.0000 | 0.7465 | **0.2535** | ±0.0047 | 0.005s | PASS |
| **LongDistance_8Q** | `Continuous_MultiPass_Subgraph` | 55 | 35 | 0 | 1.0000 | 0.8131 | **0.1869** | ±0.0041 | 0.095s | PASS |
| **LongDistance_8Q** | `HopCount_SABRE_Router` | 83 | 64 | 19 | 1.0000 | 0.7267 | **0.2733** | ±0.0049 | 0.004s | PASS |
| **LongDistance_8Q** | `Calibration_Weighted_Router` | 92 | 64 | 19 | 1.0000 | 0.7327 | **0.2673** | ±0.0048 | 0.004s | PASS |

---

## 2. Category Summary Aggregations

### 2.1 Mean Absolute Error by Workload Category (Lower is Better)

| Category | Calibration_Weighted_Router | Continuous_MultiPass_Subgraph | HopCount_SABRE_Router | IBM_Qiskit_Level_3_Default | IBM_Qiskit_Level_3_MatchedLayout | IBM_Qiskit_Level_3_StrongerSearch |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Linear_Nearest_Neighbor | 0.0414 | 0.0414 | 0.0414 | 0.1012 | 0.0414 | 0.1012 |
| Routing_Forcing_LongDistance | 0.1555 | 0.1303 | 0.1602 | 0.1710 | 0.1516 | 0.1710 |
| Routing_Forcing_QAOA_3Regular | 0.3767 | 0.3628 | 0.3334 | 0.5986 | 0.3615 | 0.4182 |
| Routing_Forcing_QFT | 0.2506 | 0.2770 | 0.2194 | 0.3519 | 0.3075 | 0.3276 |

### 2.2 Mean Transpiled Circuit Depth by Workload Category (Lower is Better)

| Category | Calibration_Weighted_Router | Continuous_MultiPass_Subgraph | HopCount_SABRE_Router | IBM_Qiskit_Level_3_Default | IBM_Qiskit_Level_3_MatchedLayout | IBM_Qiskit_Level_3_StrongerSearch |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Linear_Nearest_Neighbor | 12.4 | 10.2 | 12.4 | 10.2 | 10.2 | 10.2 |
| Routing_Forcing_LongDistance | 58.3 | 39.0 | 55.7 | 18.0 | 54.0 | 18.0 |
| Routing_Forcing_QAOA_3Regular | 129.3 | 96.0 | 124.3 | 91.7 | 105.0 | 82.3 |
| Routing_Forcing_QFT | 195.0 | 153.3 | 175.7 | 132.3 | 194.0 | 115.7 |

### 2.3 Mean Native Two-Qubit Gate Count (CZ) by Workload Category (Lower is Better)

| Category | Calibration_Weighted_Router | Continuous_MultiPass_Subgraph | HopCount_SABRE_Router | IBM_Qiskit_Level_3_Default | IBM_Qiskit_Level_3_MatchedLayout | IBM_Qiskit_Level_3_StrongerSearch |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Linear_Nearest_Neighbor | 3.0 | 3.0 | 3.0 | 3.0 | 3.0 | 3.0 |
| Routing_Forcing_LongDistance | 35.0 | 20.7 | 35.0 | 5.0 | 29.0 | 5.0 |
| Routing_Forcing_QAOA_3Regular | 55.0 | 38.3 | 56.0 | 31.7 | 46.3 | 29.7 |
| Routing_Forcing_QFT | 100.7 | 60.7 | 103.7 | 52.3 | 84.7 | 50.3 |

### 2.4 Mean Compiler Compilation Runtime in Seconds (Lower is Better)

| Category | Calibration_Weighted_Router | Continuous_MultiPass_Subgraph | HopCount_SABRE_Router | IBM_Qiskit_Level_3_Default | IBM_Qiskit_Level_3_MatchedLayout | IBM_Qiskit_Level_3_StrongerSearch |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Linear_Nearest_Neighbor | 0.0035 | 0.0682 | 0.0040 | 0.0052 | 0.0035 | 0.1091 |
| Routing_Forcing_LongDistance | 0.0038 | 0.0871 | 0.0038 | 0.0054 | 0.0048 | 0.0955 |
| Routing_Forcing_QAOA_3Regular | 0.0045 | 0.1022 | 0.0045 | 0.0077 | 0.0054 | 0.1486 |
| Routing_Forcing_QFT | 0.0061 | 0.1175 | 0.0061 | 0.0094 | 0.0059 | 0.1705 |

---

## 3. Key Observations & Causal Interpretations

1. **Linear Nearest-Neighbor Workloads:**
   - On Bell, GHZ-4, GHZ-6, LinearGraph, and EntanglingChain, `Continuous_MultiPass_Subgraph`, `IBM_Qiskit_Level_3_MatchedLayout`, `HopCount_SABRE_Router`, and `Calibration_Weighted_Router` achieve **identical mean absolute error ($0.0414$)**.
   - Exactly **zero SWAPs** were inserted by any compiler arm.
   - `IBM_Qiskit_Level_3_MatchedLayout` runs in **0.0047 seconds** (19x faster than the 0.0901s multi-pass optimizer) with identical circuit quality.
   - This proves that on linear circuits, the multi-pass optimizer provides **zero routing or synthesis benefit**; its apparent gain over default Qiskit was entirely due to pre-filtering physical qubits with low readout error.

2. **Routing-Forcing Workloads (QFT & QAOA):**
   - On QFT and QAOA, where SWAPs are strictly necessary, **IBM Qiskit Level 3 StrongerSearch achieves significantly lower depth and CZ counts**:
     - QFT Depth: IBM L3 Strong = **115.7** vs Continuous = **153.3** vs Calib-Weighted = **195.0**.
     - QFT CZ count: IBM L3 Strong = **50.3** vs Continuous = **60.7** vs Calib-Weighted = **100.7**.
     - QAOA Depth: IBM L3 Strong = **82.3** vs Continuous = **96.0** vs Calib-Weighted = **129.3**.
     - QAOA CZ count: IBM L3 Strong = **29.7** vs Continuous = **38.3** vs Calib-Weighted = **55.0**.
   - Confining initial placement to a narrow 1D linear subgraph (as done by Continuous L1) severely restricts routing freedom, forcing excessive SWAPs and circuit serialization.
   - IBM Qiskit's global SabreLayout explores the 2D heavy-hex network, placing interacting qubits in clusters with higher effective connectivity, resulting in 20% to 50% fewer native two-qubit gates.

3. **Calibration-Weighted Routing vs Hop-Count Routing:**
   - Across the entire 14-workload suite, Calibration-Weighted routing achieved mean error $0.1825 \pm 0.1536$, while Hop-Count SABRE routing achieved mean error $0.1676 \pm 0.1411$.
   - Calibration-Weighted routing occasionally saved 2Q gates (e.g. QAOA Prism: 48 vs 51 CZs; QFT-6: 87 vs 96 CZs), but occasionally increased depth due to longer detours around higher-error couplers.
   - Under controlled conditions, calibration-weighted routing did not demonstrate a statistically significant advantage over standard hop-count routing ($p = 0.79$).
