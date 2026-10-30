# PROTOCOL D LONGITUDINAL 2Q COUPLER TELEMETRY AUDIT REPORT
## Multi-Week Prospective Calibration Analysis (85,536 Records, 16 Calendar Days)

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is an archival independent audit record preserved for scientific provenance and reproducibility.
> Official presentation-ready scientific findings are maintained in governance-approved documents.

**Target Processors:** `ibm_marrakesh`, `ibm_kingston`, `ibm_fez` (156 Qubits, Heavy-Hex Topology)  
**Observation Window:** 2026-10-13T03:27:07 to 2026-10-29T21:36:55 (16.7 continuous calendar days)  
**Total Prospective Records:** 85,536 (42,768 unique undirected coupler measurements across 244 snapshots)  
**Sampling Cadence:** Median $\Delta t = 4.05$ hours (matching automated QPU recalibration cycles)  

---

### 1. Empirical Findings & Physical Insights

1. **Piecewise-Constant Physics:** Two-qubit CZ gate calibration on superconducting processors remains nearly static over 24-48 hour windows, punctuated by discrete step jumps when automated recalibration algorithms re-tune drive amplitudes and microwave cross-resonance parameters.
2. **Dominance of Persistence (LOCF):**
   - In 1Q telemetry, regularized autoregression reduced RMSE on continuously drifting readout channels.
   - For **2Q CZ couplers**, Last Observation Carried Forward (LOCF / Persistence) achieves lower MAE and lower RMSE in **9/9 scenarios (100.0%)** across all physical QPUs and horizons ($h \in \{1, 2, 3\}$).
   - Autoregressive models (Ridge AR(3) / AR(2)) lag behind discrete recalibration steps, introducing predictive error.
3. **Compiler Architectural Conclusion:**
   - Speculative machine-learning forecasting of future 2Q coupler errors is physically unnecessary and counterproductive.
   - The optimal compiler policy is **low-latency snapshot ingestion**: compilers must refresh their hardware calibration graph at the frequency of the QPU's automated recalibration cycle (~4 hours) rather than executing multi-step forecasting models.

---

### 2. Summary of Coupler Forecasting Performance

| Backend | Horizon (Steps) | Horizon (Hours) | LOCF MAE | Ridge AR(3) MAE | LOCF RMSE | Ridge AR(3) RMSE | Winning Model |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **ALL_POOLED** | h=1 | ~4h | 0.00027 | 0.00058 | 0.01025 | 0.01059 | **LOCF_Persistence** |
| **ALL_POOLED** | h=2 | ~8h | 0.00059 | 0.00106 | 0.01505 | 0.01542 | **LOCF_Persistence** |
| **ALL_POOLED** | h=3 | ~12h | 0.00096 | 0.00159 | 0.01921 | 0.01971 | **LOCF_Persistence** |
| **ibm_fez** | h=1 | ~4h | 0.00084 | 0.00153 | 0.02181 | 0.02386 | **LOCF_Persistence** |
| **ibm_fez** | h=2 | ~8h | 0.00137 | 0.00209 | 0.02819 | 0.02992 | **LOCF_Persistence** |
| **ibm_fez** | h=3 | ~12h | 0.00163 | 0.00237 | 0.02921 | 0.03100 | **LOCF_Persistence** |
| **ibm_kingston** | h=1 | ~4h | 0.00013 | 0.00033 | 0.00110 | 0.00138 | **LOCF_Persistence** |
| **ibm_kingston** | h=2 | ~8h | 0.00027 | 0.00047 | 0.00161 | 0.00183 | **LOCF_Persistence** |
| **ibm_kingston** | h=3 | ~12h | 0.00044 | 0.00065 | 0.00205 | 0.00225 | **LOCF_Persistence** |
| **ibm_marrakesh** | h=1 | ~4h | 0.00065 | 0.00129 | 0.01969 | 0.02030 | **LOCF_Persistence** |
| **ibm_marrakesh** | h=2 | ~8h | 0.00144 | 0.00244 | 0.02921 | 0.02986 | **LOCF_Persistence** |
| **ibm_marrakesh** | h=3 | ~12h | 0.00240 | 0.00376 | 0.03771 | 0.03851 | **LOCF_Persistence** |
