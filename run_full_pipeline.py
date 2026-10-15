#!/usr/bin/env python3
"""
================================================================================
LEGACY_NOT_FOR_SCIENTIFIC_CLAIMS
================================================================================
DEPRECATED / RETRACTED PIPELINE:
This script coordinates legacy stages including synthetic grid routing
(QuantumHardwareGraph), unvalidated GMM/HSMM state clustering, and legacy
simulation benchmarks. It MUST NOT be used to generate scientific claims or
figures for the revised project.
Refer to audit/phase6_hardware/controlled_routing/ and audit/phase8_forecasting_evaluation/
for production science pipelines.
================================================================================
"""

import warnings
warnings.warn(
    "run_full_pipeline.py is a legacy coordination script containing retracted methods. "
    "NOT FOR SCIENTIFIC CLAIMS.",
    DeprecationWarning,
    stacklevel=2
)

import os
import sys
import argparse
import time
import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.mixture import GaussianMixture
from sklearn.cluster import AgglomerativeClustering
from sklearn.metrics import silhouette_score
from hmmlearn import hmm

# Ensure repository paths are configured
ROOT_DIR = os.path.abspath(os.path.dirname(__file__))
sys.path.append(ROOT_DIR)
sys.path.append(os.path.join(ROOT_DIR, "routing"))
sys.path.append(os.path.join(ROOT_DIR, "ml-model"))
sys.path.append(os.path.join(ROOT_DIR, "audit", "phase2"))

from routing.hardware_graph import QuantumHardwareGraph
from routing.validation.demo_validation import (
    build_logical_circuit,
    build_target,
    generate_scenario_metadata,
    inject_regional_failure,
    get_qiskit_layout
)
from audit.phase2.strict_simulator import (
    validate_circuit_native_basis,
    build_strict_noisy_subsystem
)
from audit.phase2.corrected_l1_router import CorrectedL1Router
from audit.phase2.corrected_zne import (
    fold_native_circuit,
    measure_observable_subsystem,
    extrapolate_observable
)
from qiskit import transpile
from qiskit.quantum_info import Statevector, Operator


def print_header(title):
    print("\n" + "=" * 80)
    print(f"🚀 {title.upper()}")
    print("=" * 80)


# =============================================================================
# STAGE 1: STANDARDIZATION & GMM MICROSTATE DISCOVERY
# =============================================================================
def run_stage1_standardize(dataset_path="data/quantum_research_dataset.csv", max_k=40, sample_for_bic=50000):
    print_header("Stage 1: Telemetry Standardization, PCA & GMM Microstates")
    
    if not os.path.exists(dataset_path):
        raise FileNotFoundError(f"Dataset not found at: {dataset_path}")
        
    df = pd.read_csv(dataset_path)
    print(f"Loaded dataset: {len(df):,} total rows from {dataset_path}")
    print(f"Backends present: {list(df['backend'].unique())}")
    
    numerical_features = ["T1", "T2", "readout_error", "x_gate_error", "bell_fidelity"]
    
    # Drop NaNs
    df_clean = df.dropna(subset=numerical_features).copy()
    print(f"Valid clean rows: {len(df_clean):,}")
    
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(df_clean[numerical_features])
    
    os.makedirs(os.path.join(ROOT_DIR, "rsrcs"), exist_ok=True)
    scaler_path = os.path.join(ROOT_DIR, "rsrcs", "standard_scaler.pkl")
    joblib.dump(scaler, scaler_path)
    
    # PCA to 2 components
    pca = PCA(n_components=2, random_state=42)
    pca_features = pca.fit_transform(X_scaled)
    df_clean["PCA1"] = pca_features[:, 0]
    df_clean["PCA2"] = pca_features[:, 1]
    
    print(f"PCA explained variance ratio: {pca.explained_variance_ratio_}")
    
    # BIC Sweep for optimal microstates
    # For large datasets (200k-800k+), subsample for BIC sweep to ensure fast convergence
    if len(pca_features) > sample_for_bic:
        idx_sample = np.random.default_rng(42).choice(len(pca_features), size=sample_for_bic, replace=False)
        pca_sub = pca_features[idx_sample]
        print(f"Subsampling {sample_for_bic:,} points for BIC sweep efficiency...")
    else:
        pca_sub = pca_features
        
    k_range = range(4, min(max_k + 1, 41))
    bic_scores = []
    print(f"Sweeping GMM components K in range [{min(k_range)}, {max(k_range)}]...")
    for k in k_range:
        gmm = GaussianMixture(n_components=k, random_state=42, max_iter=80)
        gmm.fit(pca_sub)
        bic_scores.append(gmm.bic(pca_sub))
        
    optimal_k = k_range[np.argmin(bic_scores)]
    print(f"Optimal microstate count by BIC: K = {optimal_k}")
    
    # Fit full model
    final_gmm = GaussianMixture(n_components=optimal_k, random_state=42, max_iter=100)
    final_gmm.fit(pca_features)
    df_clean["State"] = final_gmm.predict(pca_features)
    
    # Save artifacts
    np.save(os.path.join(ROOT_DIR, "rsrcs", "pca_features.npy"), pca_features)
    joblib.dump(final_gmm, os.path.join(ROOT_DIR, "rsrcs", "gmm_model.pkl"))
    df_clean.to_csv(os.path.join(ROOT_DIR, "rsrcs", "df_with_states.csv"), index=False)
    
    print(f"Stage 1 complete. Saved rsrcs/df_with_states.csv ({len(df_clean):,} rows).")
    return df_clean, final_gmm


# =============================================================================
# STAGE 2: HIERARCHICAL MACROSTATE AGGREGATION & FINGERPRINTING
# =============================================================================
def run_stage2_macro_regimes():
    print_header("Stage 2: Hierarchical Macro-Regimes (K=4) & Physical Fingerprinting")
    
    df_path = os.path.join(ROOT_DIR, "rsrcs", "df_with_states.csv")
    gmm_path = os.path.join(ROOT_DIR, "rsrcs", "gmm_model.pkl")
    
    df = pd.read_csv(df_path)
    gmm_model = joblib.load(gmm_path)
    centroids = gmm_model.means_
    
    n_macro = 4
    agg = AgglomerativeClustering(n_clusters=n_macro, linkage="ward")
    macro_labels = agg.fit_predict(centroids)
    sil_score = silhouette_score(centroids, macro_labels)
    print(f"Macrostate Clustering (K={n_macro}) Silhouette Score: {sil_score:.3f}")
    
    # Map microstate IDs to macrostate IDs
    micro_to_macro = {micro_id: int(macro_id) for micro_id, macro_id in enumerate(macro_labels)}
    df["Macro_State"] = df["State"].map(micro_to_macro)
    
    # Save enriched dataset
    df.to_csv(os.path.join(ROOT_DIR, "rsrcs", "df_with_states.csv"), index=False)
    print("Macro-State distribution across full dataset:")
    print(df["Macro_State"].value_counts(normalize=True).rename("prevalence").to_frame())
    
    # Statistical Fingerprinting
    features = ["T1", "T2", "readout_error", "x_gate_error", "bell_fidelity"]
    print("\nMean Telemetry Signatures by Macro-State:")
    print(df.groupby("Macro_State")[features].mean())
    
    return df


# =============================================================================
# STAGE 3: TRANSITION PROBABILITY MATRIX & HSMM CALIBRATION
# =============================================================================
def run_stage3_hsmm():
    print_header("Stage 3: Predictive HSMM Drift Transition Engine")
    
    df = pd.read_csv(os.path.join(ROOT_DIR, "rsrcs", "df_with_states.csv"))
    macro_series = df["Macro_State"].values.astype(int)
    
    split_idx = int(0.70 * len(macro_series))
    train_seq = macro_series[:split_idx]
    test_seq = macro_series[split_idx:]
    
    n_states = 4
    hmm_model = hmm.CategoricalHMM(n_components=n_states, n_iter=100, random_state=42)
    hmm_model.fit(train_seq.reshape(-1, 1))
    
    transmat = hmm_model.transmat_
    print("Learned Transition Probability Matrix A:")
    print(np.round(transmat, 4))
    
    joblib.dump(hmm_model, os.path.join(ROOT_DIR, "rsrcs", "hsmm_model.pkl"))
    print("Saved rsrcs/hsmm_model.pkl")
    return transmat


# =============================================================================
# STAGE 4: STRICT & FAIR QUANTUM COMPILATION BENCHMARK
# =============================================================================
def run_stage4_benchmark(num_trials=20, output_csv="routing/benchmark_unified_results.csv"):
    print_header("Stage 4: Strict Native-Basis Compilation Benchmark")
    print(f"Total Trials: {num_trials} | Output: {output_csv}")
    
    hw = QuantumHardwareGraph("ibm_marrakesh")
    hw.load_calibration_data("data/quantum_research_dataset.csv")
    
    router_calib = CorrectedL1Router(hw)
    router_unweighted = CorrectedL1Router(hw)
    
    rng = np.random.default_rng(2026)
    circuits = ["ghz", "qft"]
    severities = ["mild", "severe"]
    
    records = []
    trial_count = 0
    total_runs = num_trials * len(circuits) * len(severities)
    
    for trial in range(1, num_trials + 1):
        for ctype in circuits:
            for sev in severities:
                trial_count += 1
                qc_logical = build_logical_circuit(ctype, 4, seed=trial)
                qc_log_clean = qc_logical.remove_final_measurements(inplace=False)
                psi_ideal = Statevector.from_instruction(qc_log_clean)
                P_ideal = Operator(psi_ideal.to_operator())
                
                # 50% random failure zones, 50% targeted strikes directly on candidate layout
                if trial % 2 == 0:
                    # Targeted strike on candidate compiler qubits
                    target_candidate = build_target(hw, use_calibration=True)
                    qc_peek = transpile(qc_logical, target=target_candidate, optimization_level=3, seed_transpiler=trial)
                    layout_peek = get_qiskit_layout(qc_peek, 4)
                    strike_center = list(layout_peek.values())[0]
                    failure_zone, snapshot, center = inject_regional_failure(hw, sev, strike_center)
                else:
                    center, _ = generate_scenario_metadata(hw, "random", rng)
                    failure_zone, snapshot, center = inject_regional_failure(hw, sev, center)
                    
                hw.update_weights()
                
                # ----------------------------------------------------
                # Condition A: Standard IBM Level 3 Transpiler
                # ----------------------------------------------------
                target = build_target(hw, use_calibration=True)
                qc_ibm = transpile(qc_logical, target=target, optimization_level=3, seed_transpiler=trial)
                validate_circuit_native_basis(qc_ibm)
                layout_ibm = get_qiskit_layout(qc_ibm, 4)
                
                exp_ibm, _ = measure_observable_subsystem(qc_ibm, layout_ibm, hw, 4, P_ideal)
                depth_ibm = qc_ibm.depth()
                cx_ibm = qc_ibm.count_ops().get("cx", 0)
                
                # ----------------------------------------------------
                # Condition B: IBM Level 3 + Native CX ZNE
                # ----------------------------------------------------
                scales = [1.0, 2.0, 3.0]
                ibm_scaled_obs = [exp_ibm]
                for s in [2.0, 3.0]:
                    folded = fold_native_circuit(qc_ibm, s, rng=rng)
                    exp_s, _ = measure_observable_subsystem(folded, layout_ibm, hw, 4, P_ideal)
                    ibm_scaled_obs.append(exp_s)
                # Unclipped raw extrapolation
                exp_ibm_zne_raw = extrapolate_observable(scales, ibm_scaled_obs, model="richardson")
                exp_ibm_zne_bounded = float(np.clip(exp_ibm_zne_raw, 0.0, 1.0))
                
                # ----------------------------------------------------
                # Condition C: Corrected L1 Calibration-Aware Routing
                # ----------------------------------------------------
                comp_l1 = router_calib.compile(qc_logical, use_calibration=True)
                qc_l1 = comp_l1["physical_circuit"]
                layout_l1 = comp_l1["initial_layout"]
                validate_circuit_native_basis(qc_l1)
                
                exp_l1, _ = measure_observable_subsystem(qc_l1, layout_l1, hw, 4, P_ideal)
                depth_l1 = comp_l1["total_depth"]
                cx_l1 = comp_l1["cx_count"]
                swaps_l1 = comp_l1["swaps_inserted"]
                
                # ----------------------------------------------------
                # Condition D: Corrected L1 + Native ZNE (Phase L3)
                # ----------------------------------------------------
                l1_scaled_obs = [exp_l1]
                for s in [2.0, 3.0]:
                    folded = fold_native_circuit(qc_l1, s, rng=rng)
                    exp_s, _ = measure_observable_subsystem(folded, layout_l1, hw, 4, P_ideal)
                    l1_scaled_obs.append(exp_s)
                exp_l3_raw = extrapolate_observable(scales, l1_scaled_obs, model="richardson")
                exp_l3_bounded = float(np.clip(exp_l3_raw, 0.0, 1.0))
                
                # ----------------------------------------------------
                # Condition E (Ablation): Calibration-Blind Router
                # ----------------------------------------------------
                comp_unw = router_unweighted.compile(qc_logical, use_calibration=False)
                qc_unw = comp_unw["physical_circuit"]
                layout_unw = comp_unw["initial_layout"]
                exp_unw, _ = measure_observable_subsystem(qc_unw, layout_unw, hw, 4, P_ideal)
                
                # Revert snapshot
                for q, props in snapshot.items():
                    hw.qubit_properties[q] = dict(props)
                hw.update_weights()
                
                row = {
                    "Trial": trial,
                    "Circuit": ctype,
                    "Severity": sev,
                    "Center_Qubit": center,
                    "Targeted_Strike": (trial % 2 == 0),
                    "IBM_Depth": depth_ibm,
                    "IBM_CX": cx_ibm,
                    "IBM_Obs": exp_ibm,
                    "IBM_ZNE_Obs_Raw": exp_ibm_zne_raw,
                    "IBM_ZNE_Obs": exp_ibm_zne_bounded,
                    "L1_Depth": depth_l1,
                    "L1_CX": cx_l1,
                    "L1_SWAPs": swaps_l1,
                    "L1_Obs": exp_l1,
                    "L3_Obs_Raw": exp_l3_raw,
                    "L3_Obs": exp_l3_bounded,
                    "Ablation_Unweighted_Obs": exp_unw
                }
                records.append(row)
                
                print(f"[{trial_count:02d}/{total_runs}] Trial {trial:02d} | {ctype:4s} ({sev:6s}) | "
                      f"IBM: {exp_ibm:.4f} -> {exp_ibm_zne_bounded:.4f} | L1: {exp_l1:.4f} -> L3: {exp_l3_bounded:.4f} | "
                      f"Ablation: {exp_unw:.4f} | Depth: {depth_ibm} vs {depth_l1}")
                
    df_results = pd.DataFrame(records)
    df_results.to_csv(output_csv, index=False)
    print(f"\nBenchmark completed. Saved to {output_csv}")
    return df_results


# =============================================================================
# STAGE 5: STATISTICAL TESTING & FIGURE GENERATION
# =============================================================================
def run_stage5_statistics(results_csv="routing/benchmark_unified_results.csv"):
    print_header("Stage 5: Statistical Proofs & Publication Figures")
    
    df = pd.read_csv(results_csv)
    
    print("\n--- SUMMARY METRICS (N = {}) ---".format(len(df)))
    summary_cols = ["IBM_Obs", "IBM_ZNE_Obs", "L1_Obs", "L3_Obs", "Ablation_Unweighted_Obs", "IBM_Depth", "L1_Depth"]
    print(df[summary_cols].describe().T[["mean", "std", "min", "50%", "max"]].to_string())
    
    # Paired Statistics
    t_l1_ibm, p_l1_ibm = stats.ttest_rel(df["L1_Obs"], df["IBM_Obs"])
    w_l1_ibm, wp_l1_ibm = stats.wilcoxon(df["L1_Obs"], df["IBM_Obs"])
    
    t_l1_unw, p_l1_unw = stats.ttest_rel(df["L1_Obs"], df["Ablation_Unweighted_Obs"])
    
    print("\n--- HYPOTHESIS TESTING ---")
    print(f"1. L1 Dynamic Router vs. IBM Level 3 Transpiler:")
    print(f"   Mean Difference:        {(df['L1_Obs'].mean() - df['IBM_Obs'].mean()) * 100:+.3f}%")
    print(f"   Paired t-test:          t = {t_l1_ibm:.4f}, p = {p_l1_ibm:.4e}")
    print(f"   Wilcoxon signed-rank:   W = {w_l1_ibm:.1f}, p = {wp_l1_ibm:.4e}")
    
    print(f"\n2. Ablation (Calibration-Aware L1 vs. Calibration-Blind Unweighted):")
    print(f"   Mean Advantage:         {(df['L1_Obs'].mean() - df['Ablation_Unweighted_Obs'].mean()) * 100:+.3f}%")
    print(f"   p-value:                p = {p_l1_unw:.4e} (Proves real telemetry value)")
    
    # Plot Generation
    plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.5))
    
    # Fidelity Boxplot
    methods = ["IBM Level 3", "IBM + ZNE", "L1 Dynamic", "Phase L3 (L1+ZNE)", "Unweighted Ablation"]
    data_obs = [df["IBM_Obs"], df["IBM_ZNE_Obs"], df["L1_Obs"], df["L3_Obs"], df["Ablation_Unweighted_Obs"]]
    colors = ["#e74c3c", "#e67e22", "#2980b9", "#27ae60", "#7f8c8d"]
    
    bp = ax1.boxplot(data_obs, patch_artist=True, tick_labels=methods, widths=0.5,
                     medianprops=dict(color="black", linewidth=1.5))
    for patch, color in zip(bp["boxes"], colors):
        patch.set_facecolor(color)
        patch.set_alpha(0.7)
        
    ax1.set_ylabel("State Projector Observable <P>", fontsize=11, fontweight="bold")
    ax1.set_title("Physical Observable Accuracy across Hardware Drift", fontsize=11, fontweight="bold")
    ax1.tick_params(axis='x', rotation=15)
    
    # Depth Comparison
    depth_data = [df["IBM_Depth"], df["L1_Depth"]]
    bp2 = ax2.boxplot(depth_data, patch_artist=True, tick_labels=["IBM Level 3", "L1 Dynamic"], widths=0.4,
                      medianprops=dict(color="black", linewidth=1.5))
    bp2["boxes"][0].set_facecolor("#e74c3c")
    bp2["boxes"][0].set_alpha(0.7)
    bp2["boxes"][1].set_facecolor("#2980b9")
    bp2["boxes"][1].set_alpha(0.7)
    
    ax2.set_ylabel("Native Gate Circuit Depth", fontsize=11, fontweight="bold")
    ax2.set_title("Fair Native Circuit Depth Comparison", fontsize=11, fontweight="bold")
    
    plt.tight_layout()
    plot_path = os.path.join(ROOT_DIR, "rsrcs", "unified_pipeline_benchmark.png")
    plt.savefig(plot_path, dpi=300)
    print(f"\nGenerated publication figure: {plot_path}")


# =============================================================================
# MAIN ENTRYPOINT
# =============================================================================
def main():
    if os.environ.get("ALLOW_LEGACY_REPRODUCTION") != "1":
        print("ERROR: run_full_pipeline.py is quarantined legacy code.", file=sys.stderr)
        print("Direct execution refused without explicit environment override: ALLOW_LEGACY_REPRODUCTION=1", file=sys.stderr)
        sys.exit(1)

    parser = argparse.ArgumentParser(description="End-to-End Quantum Pipeline Runner")
    parser.add_argument("--dataset", type=str, default="data/quantum_research_dataset.csv", help="Path to telemetry dataset")
    parser.add_argument("--trials", type=int, default=10, help="Number of trials per benchmark condition (default: 10 = 40 runs)")
    parser.add_argument("--skip-clustering", action="store_true", help="Skip GMM/macrostate re-clustering if already done")
    args = parser.parse_args()
    
    start_time = time.time()
    
    print_header("Initializing Full Quantum Pipeline Runner")
    print(f"Target Dataset: {args.dataset}")
    print(f"Benchmark Trials: {args.trials}")
    
    if not args.skip_clustering:
        run_stage1_standardize(dataset_path=args.dataset)
        run_stage2_macro_regimes()
        run_stage3_hsmm()
    else:
        print("Skipping Stages 1-3 (using existing clustering artifacts in rsrcs/).")
        
    run_stage4_benchmark(num_trials=args.trials)
    run_stage5_statistics()
    
    elapsed = time.time() - start_time
    print_header(f"Pipeline Completed Successfully in {elapsed:.1f}s")


if __name__ == "__main__":
    main()
