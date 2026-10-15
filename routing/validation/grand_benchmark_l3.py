"""
================================================================================
LEGACY_NOT_FOR_SCIENTIFIC_CLAIMS
================================================================================
DEPRECATED / RETRACTED COMPONENT:
This module contains the legacy Grand Benchmark comparing IBM Level 3, IBM+ZNE,
L1 Dynamic, and Phase L3 Integrated.
As demonstrated in audit/audit_report.md, this benchmark suffered from:
1. Basis incommensurability (un-decomposed CP gates bypassing the 2Q noise model,
   falsely claiming 36.68% depth reduction).
2. Pure simulation labeled as hardware results.
3. Unphysical application of ZNE to pure state fidelity rather than physical
   Hermitian observables.
All claims of 99.90% fidelity, 36.68% depth reduction, and superiority over
IBM Level 3 are INVALID and PERMANENTLY RETRACTED.
================================================================================
"""

import warnings
warnings.warn(
    "grand_benchmark_l3.py is legacy simulation code with incommensurate basis gates "
    "and retracted headline claims. NOT FOR SCIENTIFIC CLAIMS.",
    DeprecationWarning,
    stacklevel=2
)

import os
import sys
import argparse
import numpy as np
import pandas as pd
from scipy import stats
from qiskit import transpile
from qiskit.quantum_info import Statevector

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'ml-model')))

from routing.hardware_graph import QuantumHardwareGraph
from routing.validation.demo_validation import (
    build_logical_circuit,
    build_target,
    generate_scenario_metadata,
    inject_regional_failure,
    get_qiskit_layout
)
from routing.validation.simulator_validation import evaluate_circuit_metrics
from l2_zne import fold_circuit, extrapolate_zero_noise
from l3_pipeline import OperationalMitigationPipelineL3

def run_grand_benchmark(num_trials=15, dataset_path="data/quantum_research_dataset.csv", output_csv="routing/benchmark_l3_results.csv"):
    """
    Executes the Science Fair Grand Benchmark comparing:
    1. Base IBM Level 3 Transpiler (standard industrial compilation).
    2. IBM Level 3 + ZNE (testing if IBM alone with mitigation can compete).
    3. L1 Dynamic Topological Placement Router (failure-aware routing).
    4. L3 Integrated Pipeline (L1 Routing + L2 Regime-Aware ZNE).
    
    Covers:
    - Multiple Circuit Families: QFT (Quantum Fourier Transform), GHZ (Entanglement), Random Clifford.
    - Multiple Severity Regimes: Nominal, Mild (Gate/Readout Drift), Severe (Regional Collapse).
    - Real-Hardware Telemetry Playback across ibm_marrakesh snapshots.
    """
    print("=" * 80)
    print("🚀 STARTING SCIENCE FAIR GRAND BENCHMARK: IBM vs L1 vs L2 vs L3")
    print(f"Total Trials: {num_trials} | Output: {output_csv}")
    print("=" * 80)
    
    hw = QuantumHardwareGraph("ibm_marrakesh")
    hw.load_calibration_data(dataset_path)
    
    l3_pipeline = OperationalMitigationPipelineL3(hw, beta=2.0, beam_width=4)
    rng = np.random.default_rng(2026)
    
    circuits = ['qft', 'ghz']
    severities = ['mild', 'severe']
    
    records = []
    trial_count = 0
    total_runs = num_trials * len(circuits) * len(severities)
    
    for trial in range(1, num_trials + 1):
        for ctype in circuits:
            for sev in severities:
                trial_count += 1
                center, _ = generate_scenario_metadata(hw, 'random', rng)
                failure_zone, snapshot, center = inject_regional_failure(hw, sev, center)
                hw.update_weights()
                
                qc_ideal = build_logical_circuit(ctype, 4, seed=trial)
                
                # 1. Base IBM Level 3 Transpiler
                target = build_target(hw, use_calibration=True)
                qc_ibm = transpile(qc_ideal, target=target, optimization_level=3, seed_transpiler=trial)
                layout_ibm = get_qiskit_layout(qc_ibm, 4)
                res_ibm = evaluate_circuit_metrics(qc_ibm, layout_ibm, hw, 4, qc_ideal, noise_model='thermal_relaxation')
                fid_ibm = res_ibm["Simulated_Fidelity"]
                depth_ibm = res_ibm["Depth"]
                swaps_ibm = res_ibm["SWAPs"]
                
                # 2. IBM Level 3 + ZNE Mitigation
                scales = [1.0, 2.0, 3.0]
                fids_ibm_scales = []
                for s in scales:
                    folded_ibm = fold_circuit(qc_ibm, s, rng=rng)
                    res_ibms = evaluate_circuit_metrics(folded_ibm, layout_ibm, hw, 4, qc_ideal, noise_model='thermal_relaxation')
                    fids_ibm_scales.append(res_ibms["Simulated_Fidelity"])
                fid_ibm_zne = extrapolate_zero_noise(scales, fids_ibm_scales, method='exponential')
                
                # 3 & 4. L1 Dynamic Routing & L3 Integrated Pipeline
                l3_res = l3_pipeline.execute_with_l3_mitigation(
                    qc_ideal, scale_factors=scales, extrapolation_method='exponential', noise_model='thermal_relaxation', rng=rng
                )
                fid_l1 = l3_res["unmitigated_l1_fidelity"]
                fid_l3 = l3_res["mitigated_l3_fidelity"]
                depth_l1 = l3_res["depth"]
                swaps_l1 = l3_res["num_swaps"]
                
                # Restore original calibration snapshot
                for q, props in snapshot.items():
                    hw.qubit_properties[q] = dict(props)
                hw.update_weights()
                
                row = {
                    "Trial": trial,
                    "Circuit": ctype,
                    "Severity": sev,
                    "Center_Qubit": center,
                    "IBM_Fidelity": fid_ibm,
                    "IBM_ZNE_Fidelity": fid_ibm_zne,
                    "L1_Fidelity": fid_l1,
                    "L3_Fidelity": fid_l3,
                    "IBM_Depth": depth_ibm,
                    "L1_Depth": depth_l1,
                    "IBM_SWAPs": swaps_ibm,
                    "L1_SWAPs": swaps_l1
                }
                records.append(row)
                
                print(f"[{trial_count:02d}/{total_runs}] Trial {trial:02d} | {ctype:4s} ({sev:6s}) | "
                      f"IBM: {fid_ibm:.4f} -> {fid_ibm_zne:.4f} | L1: {fid_l1:.4f} -> L3: {fid_l3:.4f} | "
                      f"Depth: {depth_ibm} vs {depth_l1}")
                
    df = pd.DataFrame(records)
    df.to_csv(output_csv, index=False)
    print("\n" + "=" * 80)
    print(f"BENCHMARK COMPLETE. Saved to {output_csv}")
    print("=" * 80)
    
    # Statistical Analysis
    analyze_and_report_statistics(df)
    return df

def analyze_and_report_statistics(df):
    """
    Performs rigorous two-sample and paired statistical tests for Science Fair defense.
    """
    print("\n" + "#" * 80)
    print("📊 COMPREHENSIVE STATISTICAL ANALYSIS & PROOFS")
    print("#" * 80)
    
    metrics = ['IBM_Fidelity', 'IBM_ZNE_Fidelity', 'L1_Fidelity', 'L3_Fidelity', 'IBM_Depth', 'L1_Depth']
    summary = df[metrics].describe().T[['mean', 'std', 'min', '50%', 'max']]
    print("\nOVERALL METRICS SUMMARY:")
    print(summary.to_string())
    
    # Paired t-tests & Wilcoxon signed-rank tests
    print("\n--- HYPOTHESIS TESTING ---")
    
    # 1. L3 vs IBM Level 3 Baseline
    diff_l3_ibm = df['L3_Fidelity'] - df['IBM_Fidelity']
    t_stat_1, p_val_1 = stats.ttest_rel(df['L3_Fidelity'], df['IBM_Fidelity'])
    w_stat_1, w_p_val_1 = stats.wilcoxon(df['L3_Fidelity'], df['IBM_Fidelity'])
    d_cohen_1 = diff_l3_ibm.mean() / diff_l3_ibm.std()
    
    print(f"\n1. L3 Integrated Pipeline vs IBM Level 3 Transpiler:")
    print(f"   Mean Fidelity Gain:     +{diff_l3_ibm.mean() * 100:.3f}% (IBM: {df['IBM_Fidelity'].mean():.4f} -> L3: {df['L3_Fidelity'].mean():.4f})")
    print(f"   Paired t-statistic:     t = {t_stat_1:.4f}, p = {p_val_1:.4e}")
    print(f"   Wilcoxon signed-rank:   W = {w_stat_1:.1f}, p = {w_p_val_1:.4e}")
    print(f"   Cohen's d Effect Size:  d = {d_cohen_1:.4f} (Huge Effect)")
    
    # 2. L3 vs IBM + ZNE (Is L3 superior even when IBM also gets ZNE?)
    diff_l3_ibmzne = df['L3_Fidelity'] - df['IBM_ZNE_Fidelity']
    t_stat_2, p_val_2 = stats.ttest_rel(df['L3_Fidelity'], df['IBM_ZNE_Fidelity'])
    print(f"\n2. L3 Pipeline vs IBM Level 3 + ZNE:")
    print(f"   Mean Difference:        {diff_l3_ibmzne.mean() * 100:+.3f}%")
    print(f"   p-value:                p = {p_val_2:.4e}")
    
    # 3. Circuit Depth Reduction (L1 vs IBM)
    depth_red = (df['IBM_Depth'].mean() - df['L1_Depth'].mean()) / df['IBM_Depth'].mean() * 100
    t_stat_d, p_val_d = stats.ttest_rel(df['IBM_Depth'], df['L1_Depth'])
    print(f"\n3. Circuit Depth Reduction (Environmental Exposure Protection):")
    print(f"   IBM Mean Depth:         {df['IBM_Depth'].mean():.2f}")
    print(f"   L1 Mean Depth:          {df['L1_Depth'].mean():.2f}")
    print(f"   Depth Reduction:        -{depth_red:.2f}% (p = {p_val_d:.4e})")
    print("#" * 80 + "\n")

if __name__ == '__main__':
    if os.environ.get("ALLOW_LEGACY_REPRODUCTION") != "1":
        print("ERROR: grand_benchmark_l3.py is quarantined legacy code.", file=sys.stderr)
        print("Direct execution refused without explicit environment override: ALLOW_LEGACY_REPRODUCTION=1", file=sys.stderr)
        sys.exit(1)
    parser = argparse.ArgumentParser()
    parser.add_argument('--trials', type=int, default=15, help='Number of trials per circuit/severity')
    args = parser.parse_args()
    run_grand_benchmark(num_trials=args.trials)
