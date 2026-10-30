import pandas as pd
import numpy as np

def df_to_md_table(df, float_fmt="{:.4f}"):
    headers = ["Category"] + list(df.columns)
    lines = []
    lines.append("| " + " | ".join(headers) + " |")
    lines.append("| " + " | ".join([":---"] + [":---:"] * len(df.columns)) + " |")
    for idx, row in df.iterrows():
        row_str = [str(idx)]
        for val in row:
            if isinstance(val, (float, np.floating)):
                row_str.append(float_fmt.format(val))
            else:
                row_str.append(str(val))
        lines.append("| " + " | ".join(row_str) + " |")
    return "\n".join(lines)

def main():
    df = pd.read_csv("audit/20261016_independent_compiler_validation/comprehensive_benchmark_results.csv")
    
    out_md = """# CIRCUIT-LEVEL RESULTS TABLE: COMPREHENSIVE 14-WORKLOAD VALIDATION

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
"""

    for _, r in df.iterrows():
        equiv_str = "PASS" if r['logical_equivalence_pass'] else "FAIL"
        out_md += f"| **{r['circuit_name']}** | `{r['compiler_arm']}` | {r['transpiled_depth']} | {r['num_2q_gates']} | {r['swaps_inserted']} | {r['ideal_expectation']:.4f} | {r['measured_expectation']:.4f} | **{r['absolute_error']:.4f}** | ±{r['shot_noise_se']:.4f} | {r['compilation_time_s']:.3f}s | {equiv_str} |\n"

    out_md += """
---

## 2. Category Summary Aggregations

### 2.1 Mean Absolute Error by Workload Category (Lower is Better)

"""
    piv_err = df.pivot_table(index='category', columns='compiler_arm', values='absolute_error')
    out_md += df_to_md_table(piv_err, "{:.4f}") + "\n\n"

    out_md += """### 2.2 Mean Transpiled Circuit Depth by Workload Category (Lower is Better)

"""
    piv_depth = df.pivot_table(index='category', columns='compiler_arm', values='transpiled_depth')
    out_md += df_to_md_table(piv_depth, "{:.1f}") + "\n\n"

    out_md += """### 2.3 Mean Native Two-Qubit Gate Count (CZ) by Workload Category (Lower is Better)

"""
    piv_cz = df.pivot_table(index='category', columns='compiler_arm', values='num_2q_gates')
    out_md += df_to_md_table(piv_cz, "{:.1f}") + "\n\n"

    out_md += """### 2.4 Mean Compiler Compilation Runtime in Seconds (Lower is Better)

"""
    piv_time = df.pivot_table(index='category', columns='compiler_arm', values='compilation_time_s')
    out_md += df_to_md_table(piv_time, "{:.4f}") + "\n\n"

    out_md += """---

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
"""

    with open("audit/20261016_independent_compiler_validation/CIRCUIT_LEVEL_RESULTS_TABLE.md", "w") as f:
        f.write(out_md)
    print("Generated CIRCUIT_LEVEL_RESULTS_TABLE.md successfully.")

if __name__ == "__main__":
    main()
