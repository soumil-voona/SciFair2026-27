# RIGOROUS MULTI-SEED SCIENTIFIC BENCHMARK REPORT
## Statistical Validation Across 240 Evaluation Runs (10 Random Seeds)

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is an archival independent audit record preserved for scientific provenance and reproducibility.
> Official presentation-ready scientific findings are maintained in governance-approved documents.

**Target Processor:** `ibm_marrakesh` (156 Qubits, Heavy-Hex Architecture)  
**Noise Model:** Authenticated Prospective Telemetry (Depolarizing, Thermal Relaxation, & Readout Channels)  
**Total Compilation & Simulation Runs:** 240 (8 Circuits x 3 Arms x 10 Independent Seeds)  
**Shots per Circuit:** 20,000  

---

### Statistical Significance Summary Table

| Circuit | Category | IBM L3 Def Depth | Our Depth | Depth Delta | IBM L3 Def Err | IBM L3 Matched Err | Our Err (95% CI) | Err Reduc vs Def | Err Reduc vs Matched | Wilcoxon $p$ (vs Def) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **GHZ_4Q** | Linear_Nearest_Neighbor | 12.0 | **12.0** | **+0.0%** | 0.1391 | 0.0542 | **0.0582** [0.0568, 0.0598] | **+58.1%** | **-7.4%** | <0.001 |
| **LinearGraph_4Q** | Linear_Nearest_Neighbor | 6.0 | **6.0** | **+0.0%** | 0.0342 | 0.0159 | **0.0149** [0.0142, 0.0155] | **+56.5%** | **+6.5%** | <0.001 |
| **EntanglingChain_4Q** | Linear_Nearest_Neighbor | 9.0 | **9.0** | **+0.0%** | 0.0918 | 0.0309 | **0.0299** [0.0285, 0.0313] | **+67.4%** | **+3.2%** | <0.001 |
| **QAOA_K4_4Q** | Routing_Forcing_QAOA_3Regular | 66.0 | **66.0** | **+0.0%** | 0.4010 | 0.3028 | **0.2110** [0.1866, 0.2364] | **+47.4%** | **+30.3%** | <0.001 |
| **QAOA_Prism_6Q** | Routing_Forcing_QAOA_3Regular | 88.8 | **65.0** | **+26.8%** | 0.6129 | 0.3246 | **0.2666** [0.2367, 0.2972] | **+56.5%** | **+17.9%** | <0.001 |
| **QAOA_Cube_8Q** | Routing_Forcing_QAOA_3Regular | 112.9 | **81.0** | **+28.3%** | 0.5984 | 0.4677 | **0.4024** [0.3853, 0.4224] | **+32.7%** | **+14.0%** | <0.001 |
| **QFT_4Q** | Routing_Forcing_QFT | 58.8 | **59.0** | **-0.3%** | 0.1878 | 0.1581 | **0.1553** [0.1517, 0.1586] | **+17.3%** | **+1.8%** | <0.001 |
| **QFT_6Q** | Routing_Forcing_QFT | 127.1 | **141.0** | **-10.9%** | 0.3177 | 0.3052 | **0.2999** [0.2950, 0.3046] | **+5.6%** | **+1.7%** | 0.0049 |
