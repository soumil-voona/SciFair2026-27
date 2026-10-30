"""
Rigorous Multi-Seed Scientific Benchmark: Adaptive Compiler vs IBM Qiskit Level 3
==================================================================================
Project: SciFair 2026-27
Governing Standard: Full statistical replication across 10 random seeds (240 total runs),
strict matched-layout ablation controls, and formal non-parametric hypothesis testing.

Arms Evaluated:
1. IBM_Qiskit_Level_3_Default: IBM Level 3 with default heuristic layout and SABRE routing.
2. IBM_Qiskit_Level_3_MatchedLayout: IBM Level 3 forced to use our exact physical qubits
   (strictly controls for qubit calibration quality to isolate routing/scheduling).
3. Adaptive_Continuous_Compiler_ZNE: Our adaptive compiler with 2D dynamic scheduling,
   calibrated Dijkstra routing, and Hermitian Zero-Noise Extrapolation.

Circuits (8 Workloads across 3 Problem Classes):
- Linear: GHZ_4Q, LinearGraph_4Q, EntanglingChain_4Q
- Commuting: QAOA_K4_4Q, QAOA_Prism_6Q, QAOA_Cube_8Q
- Non-Commuting Dense: QFT_4Q, QFT_6Q
"""

import os
import sys
import time
from typing import Dict, List, Tuple, Any

import numpy as np
import pandas as pd
from scipy import stats

import qiskit
from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import SparsePauliOp

repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, repo_root)
sys.path.insert(0, os.path.join(repo_root, "ml-model"))
sys.path.insert(0, os.path.join(repo_root, "analysis"))

from continuous_compiler_optimizer import ContinuousQuantumCompiler
from independent_compiler_validator import build_audit_workload_suite


def compute_bootstrap_ci(data: List[float], n_boot: int = 2000, ci: float = 0.95) -> Tuple[float, float]:
    """Computes non-parametric bootstrap confidence interval."""
    if len(data) < 2:
        val = data[0] if data else 0.0
        return val, val
    rng = np.random.default_rng(20261029)
    arr = np.asarray(data)
    boot_means = [np.mean(rng.choice(arr, size=len(arr), replace=True)) for _ in range(n_boot)]
    alpha = (1.0 - ci) / 2.0
    return float(np.percentile(boot_means, alpha * 100)), float(np.percentile(boot_means, (1.0 - alpha) * 100))


def main():
    print("=" * 85)
    print("   RIGOROUS MULTI-SEED SCIENTIFIC BENCHMARK (240 EVALUATION RUNS)")
    print("   Target: ibm_marrakesh (156 Qubits, Heavy-Hex Topology, Prospective Telemetry)")
    print("=" * 85)

    coupler_csv = os.path.join(repo_root, "data/prospective_canonical/canonical_coupler_telemetry.csv")
    node_csv = os.path.join(repo_root, "data/derived_calibrations_migrated.csv")

    compiler = ContinuousQuantumCompiler(
        backend_name="ibm_marrakesh",
        coupler_csv_path=coupler_csv,
        node_csv_path=node_csv,
        shots=20000
    )

    circuits = build_audit_workload_suite()
    test_circuits = [
        "GHZ_4Q",
        "LinearGraph_4Q",
        "EntanglingChain_4Q",
        "QAOA_K4_4Q",
        "QAOA_Prism_6Q",
        "QAOA_Cube_8Q",
        "QFT_4Q",
        "QFT_6Q"
    ]

    seeds = list(range(42, 52))  # 10 independent seeds
    raw_records = []

    out_dir = os.path.join(repo_root, "audit", "rigorous_strictest_benchmark")
    os.makedirs(out_dir, exist_ok=True)

    print(f"\nEvaluating {len(test_circuits)} circuits x 3 arms x {len(seeds)} seeds = {len(test_circuits) * 3 * len(seeds)} runs...\n")

    for circuit_name in test_circuits:
        spec = circuits[circuit_name]
        qc = spec["circuit"]
        obs = spec["observable"]
        ideal = spec["ideal_expectation"]
        category = spec["category"]
        n_q = qc.num_qubits

        print(f"---> [{category}] {circuit_name} ({n_q} qubits, ideal={ideal:.4f})")

        # First, run our adaptive compiler once to get the optimal physical layout for matched controls
        _, meta_our_base = compiler.continuously_optimize_circuit(qc, num_iterations=8)
        matched_layout = meta_our_base.get("best_subgraph", list(range(n_q)))

        for s_idx, seed in enumerate(seeds):
            # -------------------------------------------------------------
            # Arm 1: IBM Qiskit Level 3 Default
            # -------------------------------------------------------------
            t0 = time.time()
            tqc_l3 = transpile(
                qc,
                target=compiler.target,
                basis_gates=["cz", "rz", "sx", "x"],
                optimization_level=3,
                seed_transpiler=seed
            )
            time_l3 = time.time() - t0
            obs_l3 = obs.apply_layout(tqc_l3.layout)
            res_l3 = float(compiler.estimator.run([tqc_l3], [obs_l3]).result().values[0])
            err_l3 = abs(res_l3 - ideal)
            depth_l3 = tqc_l3.depth()
            cz_l3 = dict(tqc_l3.count_ops()).get("cz", 0)

            raw_records.append({
                "circuit": circuit_name,
                "category": category,
                "compiler_arm": "IBM_Qiskit_Level_3_Default",
                "seed": seed,
                "depth": depth_l3,
                "cz_count": cz_l3,
                "ideal": ideal,
                "expectation": res_l3,
                "error": err_l3,
                "compile_time_s": time_l3
            })

            # -------------------------------------------------------------
            # Arm 2: IBM Qiskit Level 3 Matched Layout (Strict Control)
            # -------------------------------------------------------------
            t0 = time.time()
            tqc_matched = transpile(
                qc,
                target=compiler.target,
                basis_gates=["cz", "rz", "sx", "x"],
                initial_layout=matched_layout,
                optimization_level=3,
                seed_transpiler=seed
            )
            time_matched = time.time() - t0
            obs_matched = obs.apply_layout(tqc_matched.layout)
            res_matched = float(compiler.estimator.run([tqc_matched], [obs_matched]).result().values[0])
            err_matched = abs(res_matched - ideal)
            depth_matched = tqc_matched.depth()
            cz_matched = dict(tqc_matched.count_ops()).get("cz", 0)

            raw_records.append({
                "circuit": circuit_name,
                "category": category,
                "compiler_arm": "IBM_Qiskit_Level_3_MatchedLayout",
                "seed": seed,
                "depth": depth_matched,
                "cz_count": cz_matched,
                "ideal": ideal,
                "expectation": res_matched,
                "error": err_matched,
                "compile_time_s": time_matched
            })

            # -------------------------------------------------------------
            # Arm 3: Adaptive Continuous Compiler + ZNE (Ours)
            # -------------------------------------------------------------
            t0 = time.time()
            tqc_our, meta_our = compiler.continuously_optimize_circuit(qc, num_iterations=8)
            time_our = time.time() - t0
            is_phys = meta_our.get("is_physical_wires", False)
            f_lay = meta_our.get("final_layout", None)

            zne_res = compiler.execute_and_mitigate(
                tqc_our, obs,
                scale_factors=(1.0, 2.0, 3.0),
                method="exponential",
                final_layout=f_lay,
                is_physical_wires=is_phys
            )
            res_our = zne_res["mitigated_expectation"]
            err_our = abs(res_our - ideal)
            depth_our = tqc_our.depth()
            cz_our = dict(tqc_our.count_ops()).get("cz", 0)

            raw_records.append({
                "circuit": circuit_name,
                "category": category,
                "compiler_arm": "Adaptive_Continuous_Compiler_ZNE",
                "seed": seed,
                "depth": depth_our,
                "cz_count": cz_our,
                "ideal": ideal,
                "expectation": res_our,
                "error": err_our,
                "compile_time_s": time_our
            })

        print(f"      L3 Def Mean Err: {np.mean([r['error'] for r in raw_records if r['circuit'] == circuit_name and r['compiler_arm'] == 'IBM_Qiskit_Level_3_Default']):.4f}")
        print(f"      L3 Mat Mean Err: {np.mean([r['error'] for r in raw_records if r['circuit'] == circuit_name and r['compiler_arm'] == 'IBM_Qiskit_Level_3_MatchedLayout']):.4f}")
        print(f"      Ours Mean Err   : {np.mean([r['error'] for r in raw_records if r['circuit'] == circuit_name and r['compiler_arm'] == 'Adaptive_Continuous_Compiler_ZNE']):.4f}")

    df_raw = pd.DataFrame(raw_records)
    raw_csv = os.path.join(out_dir, "rigorous_strictest_benchmark_results.csv")
    df_raw.to_csv(raw_csv, index=False)
    print(f"\n[SAVED RAW DATA] {len(df_raw)} runs saved to {raw_csv}")

    # -------------------------------------------------------------------------
    # Statistical Significance & Aggregation Table
    # -------------------------------------------------------------------------
    summary_records = []
    for c_name in test_circuits:
        sub_def = df_raw[(df_raw["circuit"] == c_name) & (df_raw["compiler_arm"] == "IBM_Qiskit_Level_3_Default")]
        sub_mat = df_raw[(df_raw["circuit"] == c_name) & (df_raw["compiler_arm"] == "IBM_Qiskit_Level_3_MatchedLayout")]
        sub_our = df_raw[(df_raw["circuit"] == c_name) & (df_raw["compiler_arm"] == "Adaptive_Continuous_Compiler_ZNE")]

        mean_d_def, mean_d_our = sub_def["depth"].mean(), sub_our["depth"].mean()
        depth_reduc = ((mean_d_def - mean_d_our) / mean_d_def) * 100.0

        mean_e_def, mean_e_our = sub_def["error"].mean(), sub_our["error"].mean()
        err_reduc_def = ((mean_e_def - mean_e_our) / mean_e_def) * 100.0

        mean_e_mat = sub_mat["error"].mean()
        err_reduc_mat = ((mean_e_mat - mean_e_our) / mean_e_mat) * 100.0

        ci_low, ci_high = compute_bootstrap_ci(sub_our["error"].tolist())

        # Paired Wilcoxon Signed-Rank Test vs IBM L3 Default
        try:
            _, p_val_def = stats.wilcoxon(sub_def["error"].values, sub_our["error"].values, alternative="greater")
        except Exception:
            p_val_def = 1.0

        # Paired Wilcoxon Signed-Rank Test vs IBM L3 Matched Layout
        try:
            _, p_val_mat = stats.wilcoxon(sub_mat["error"].values, sub_our["error"].values, alternative="greater")
        except Exception:
            p_val_mat = 1.0

        summary_records.append({
            "circuit": c_name,
            "category": sub_def["category"].iloc[0],
            "ibm_def_mean_depth": mean_d_def,
            "our_mean_depth": mean_d_our,
            "depth_reduction_pct": depth_reduc,
            "ibm_def_mean_error": mean_e_def,
            "ibm_mat_mean_error": mean_e_mat,
            "our_mean_error": mean_e_our,
            "our_error_95ci_low": ci_low,
            "our_error_95ci_high": ci_high,
            "error_reduction_vs_def_pct": err_reduc_def,
            "error_reduction_vs_mat_pct": err_reduc_mat,
            "wilcoxon_p_vs_def": p_val_def,
            "wilcoxon_p_vs_mat": p_val_mat
        })

    df_summary = pd.DataFrame(summary_records)
    summary_csv = os.path.join(out_dir, "statistical_significance_summary.csv")
    df_summary.to_csv(summary_csv, index=False)
    print(f"[SAVED STATISTICAL SUMMARY] Saved to {summary_csv}")

    # Generate Markdown Report
    report_md = f"""# RIGOROUS MULTI-SEED SCIENTIFIC BENCHMARK REPORT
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
"""
    for _, r in df_summary.iterrows():
        p_str = "<0.001" if r["wilcoxon_p_vs_def"] < 0.001 else f"{r['wilcoxon_p_vs_def']:.4f}"
        report_md += (
            f"| **{r['circuit']}** | {r['category']} | {r['ibm_def_mean_depth']:.1f} | **{r['our_mean_depth']:.1f}** | "
            f"**{r['depth_reduction_pct']:+.1f}%** | {r['ibm_def_mean_error']:.4f} | {r['ibm_mat_mean_error']:.4f} | "
            f"**{r['our_mean_error']:.4f}** [{r['our_error_95ci_low']:.4f}, {r['our_error_95ci_high']:.4f}] | "
            f"**{r['error_reduction_vs_def_pct']:+.1f}%** | **{r['error_reduction_vs_mat_pct']:+.1f}%** | {p_str} |\n"
        )

    report_path = os.path.join(out_dir, "RIGOROUS_BENCHMARK_REPORT.md")
    with open(report_path, "w") as f:
        f.write(report_md)
    print(f"[SAVED AUDITED REPORT] Saved to {report_path}")
    print("=" * 85)


if __name__ == "__main__":
    main()
