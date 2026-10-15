"""
================================================================================
LEGACY_NOT_FOR_SCIENTIFIC_CLAIMS
================================================================================
DEPRECATED / RETRACTED SIMULATION HARNESS:
This module runs a legacy synthetic simulation harness using QuantumHardwareGraph
(the synthetic 12x13 grid) and synthetic noise injection.
It is preserved strictly for historical code archiving.
It MUST NOT be used for scientific claims, figures, or benchmark results.
For validated physical benchmarks on IBM Quantum hardware, refer to
audit/phase6_hardware/controlled_routing/.
================================================================================
"""

import warnings
warnings.warn(
    "routing/demo.py is a legacy simulation script based on synthetic grid models. "
    "NOT FOR SCIENTIFIC CLAIMS.",
    DeprecationWarning,
    stacklevel=2
)

import os
import sys
import numpy as np
import pandas as pd
import random
import networkx as nx
import argparse
import itertools
from scipy.stats import ttest_rel, wilcoxon
import scipy.stats as st
import warnings
warnings.filterwarnings('ignore')

from qiskit import QuantumCircuit, transpile
from qiskit.transpiler import Target, InstructionProperties
from qiskit.circuit.library import IGate, RZGate, SXGate, XGate, CXGate, Measure
from qiskit.circuit.random import random_circuit
from qiskit.circuit import Parameter

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'ml-model')))
try:
    from l2_weighted_mitigation import train_mitigation_model  # type: ignore
except ImportError as e:
    print("Failed to import from ml-model: " + str(e))

from hardware_graph import QuantumHardwareGraph
from router_v2 import GraphPlacementRouterV2 as GraphPlacementRouter
from simulator import evaluate_circuit_metrics

def build_logical_circuit(ctype, num_qubits, seed):
    if ctype == 'qft':
        qc = QuantumCircuit(num_qubits)
        for i in range(num_qubits):
            qc.h(i)
            for j in range(i + 1, num_qubits):
                qc.cp(np.pi / (2 ** (j - i)), i, j)
        qc.barrier()
        qc.measure_all()
        return qc
    elif ctype == 'ghz':
        qc = QuantumCircuit(num_qubits)
        qc.h(0)
        for i in range(num_qubits - 1):
            qc.cx(i, i+1)
        qc.barrier()
        qc.measure_all()
        return qc
    elif ctype == 'random':
        qc = random_circuit(num_qubits, depth=num_qubits, measure=True, seed=seed)
        return qc
    return None

def build_target(hw_graph, use_calibration=True):
    target = Target(num_qubits=hw_graph.num_qubits)
    
    i_props, rz_props, sx_props, x_props, measure_props = {}, {}, {}, {}, {}
    
    for q in range(hw_graph.num_qubits):
        props = hw_graph.get_qubit_properties(q) if use_calibration else {}
        err_x = props.get("x_gate_error", 0.0003) if use_calibration else 0.0003
        err_readout = props.get("readout_error", 0.01) if use_calibration else 0.01
        
        i_props[(q,)] = InstructionProperties(error=0.0)
        rz_props[(q,)] = InstructionProperties(error=0.0)
        sx_props[(q,)] = InstructionProperties(error=err_x)
        x_props[(q,)] = InstructionProperties(error=err_x)
        measure_props[(q,)] = InstructionProperties(error=err_readout)
        
    target.add_instruction(IGate(), i_props)
    target.add_instruction(RZGate(Parameter('theta')), rz_props)
    target.add_instruction(SXGate(), sx_props)
    target.add_instruction(XGate(), x_props)
    target.add_instruction(Measure(), measure_props)
        
    cx_errors = {}
    for u, v in hw_graph.graph.edges:
        if use_calibration:
            cx_err = hw_graph.graph.edges[u, v].get("error", 0.01)
        else:
            cx_err = 0.01
        cx_errors[(u, v)] = InstructionProperties(error=cx_err)
        
    target.add_instruction(CXGate(), cx_errors)
    return target

def generate_scenario_metadata(hw, location, rng):
    nodes = list(hw.graph.nodes())
    degrees = dict(hw.graph.degree())
    
    if location == 'high_degree':
        center = max(nodes, key=lambda n: degrees[n])
    elif location == 'edge':
        edge_nodes = [n for n, d in degrees.items() if d <= 2]
        center = rng.choice(edge_nodes) if edge_nodes else rng.choice(nodes)
    else:
        center = rng.choice(nodes)
        
    lengths = nx.single_source_shortest_path_length(hw.graph, center, cutoff=2)
    failure_zone = list(lengths.keys())
    return center, failure_zone

def inject_regional_failure(hw, severity, center):
    lengths = nx.single_source_shortest_path_length(hw.graph, center, cutoff=2)
    failure_zone = list(lengths.keys())
    
    snapshot = {}
    for q in failure_zone:
        snapshot[q] = dict(hw.qubit_properties[q])
        
        mult = 1.0
        state = 0
        if severity == 'mild':
            mult = 1.5
            state = 1
        elif severity == 'moderate':
            mult = 5.0
            state = 2
        elif severity == 'severe':
            mult = 20.0
            state = 3
        elif severity == 'collapse':
            mult = 100.0
            state = 3
            
        hw.qubit_properties[q]["readout_error"] = min(0.99, hw.qubit_properties[q]["readout_error"] * mult)
        hw.qubit_properties[q]["x_gate_error"] = min(0.99, hw.qubit_properties[q]["x_gate_error"] * mult)
        if state == 3:
            hw.qubit_properties[q]["T1"] = 1e-6
            hw.qubit_properties[q]["T2"] = 1e-6
        hw.qubit_properties[q]["Macro_State"] = state
            
    hw.update_weights()
    return failure_zone, snapshot, center

def calculate_cohens_dz(x, y):
    diff = x - y
    return np.mean(diff) / (np.std(diff, ddof=1) + 1e-9)

def bootstrap_ci(data, n_bootstraps=1000, ci=0.95):
    bootstrapped_means = [np.mean(np.random.choice(data, size=len(data), replace=True)) for _ in range(n_bootstraps)]
    lower = np.percentile(bootstrapped_means, (1 - ci) / 2 * 100)
    upper = np.percentile(bootstrapped_means, (1 + ci) / 2 * 100)
    return lower, upper

def get_qiskit_layout(qc, num_logical):
    try:
        virtual_bits_dict = qc._layout.initial_layout.get_virtual_bits()
        layout = {}
        for k, v in virtual_bits_dict.items():
            if getattr(k, 'register', None) and k.register.name == 'q' and k.index < num_logical:
                layout[k.index] = v
        if not layout or len(layout) < num_logical:
            virtual_bits = list(virtual_bits_dict.keys())
            layout = {i: virtual_bits_dict[virtual_bits[i]] for i in range(num_logical)}
        return layout
    except Exception:
        return {i: i for i in range(num_logical)}

def count_failed_qubits_used(layout, failure_zone):
    return sum(1 for q in layout.values() if q in failure_zone)

def get_edge_stats(qc, hw, use_calibration=True):
    errors = []
    for inst in qc.data:
        op_name = inst.operation.name
        if op_name in ['cx', 'swap']:
            qargs = inst.qubits
            u = qc.find_bit(qargs[0]).index
            v = qc.find_bit(qargs[1]).index
            if use_calibration:
                err = hw.graph.edges[u, v].get("error", 0.01) if hw.graph.has_edge(u, v) else 0.01
            else:
                err = 0.01
            num_cxs = 3 if op_name == 'swap' else 1
            for _ in range(num_cxs):
                errors.append(err)
    if not errors:
        return 0.0, 0.0
    return np.mean(errors), np.max(errors)

def run_benchmarks(args):
    print("=== ISEF FAULT-ADAPTIVE ROUTING BENCHMARK ===")
    print(f"Mode: {'FAST' if args.fast else 'FULL'} | Seed: {args.seed}")
    
    random.seed(args.seed)
    np.random.seed(args.seed)
    
    try:
        print("\nTraining Hardware-Aware Fidelity Predictor...")
        l2_model, l2_scaler = train_mitigation_model()
    except Exception as e:
        print(f"L2 Module failed: {e}. Running without prediction.")
        l2_model, l2_scaler = None, None
        
    hw = QuantumHardwareGraph(backend_name="ibm_marrakesh", num_qubits=156, width=12, height=13)
    dataset_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'rsrcs', 'df_with_states.csv'))
    hw.load_calibration_data(dataset_path)
    
    if args.fast:
        circuits = ['qft', 'ghz']
        sizes = [4, 6]
        severities = ['moderate', 'collapse']
        locations = ['random']
        reps = 2
    else:
        circuits = ['qft', 'ghz', 'random']
        sizes = [4, 6, 8, 10, 12]
        severities = ['mild', 'moderate', 'severe', 'collapse']
        locations = ['high_degree', 'edge', 'random']
        reps = 5
        
    combinations = list(itertools.product(circuits, sizes, severities, locations))
    total_trials = len(combinations) * reps
    
    print("\nPhase 1: Generating Scenarios...")
    scenarios = []
    trial_idx = 1
    for ctype, num_qubits, severity, location in combinations:
        for rep in range(reps):
            trial_seed = args.seed + trial_idx
            scenario_seed = args.seed + trial_idx
            circuit_seed = args.seed + 100000 + trial_idx
            rng = random.Random(scenario_seed)
            center, failure_zone = generate_scenario_metadata(hw, location, rng)
            
            scenarios.append({
                'Trial_ID': trial_idx,
                'Seed': trial_seed,
                'Circuit_Seed': circuit_seed,
                'Scenario_Seed': scenario_seed,
                'Circuit': ctype,
                'Qubits': num_qubits,
                'Severity': severity,
                'Location': location,
                'Failure_Center': center,
                'Failure_Zone': failure_zone,
                'Failure_Zone_Size': len(failure_zone)
            })
            trial_idx += 1
            
    print("Phase 2: Saving Manifest...")
    manifest_df = pd.DataFrame([{k: v for k, v in s.items() if k != 'Failure_Zone'} for s in scenarios])
    manifest_path = os.path.abspath(os.path.join(os.path.dirname(__file__), f"benchmark_manifest_{'fast' if args.fast else 'full'}.csv"))
    manifest_df.to_csv(manifest_path, index=False)
    print(f"Manifest saved to {manifest_path}")

    print("\nPhase 3: Evaluating Routing Strategies...")
    results_path = os.path.abspath(os.path.join(os.path.dirname(__file__), f"benchmark_results_{'fast' if args.fast else 'full'}.csv"))
    
    completed_trials = set()
    if os.path.exists(results_path):
        try:
            existing_df = pd.read_csv(results_path)
            if 'Trial_ID' in existing_df.columns:
                completed_trials = set(existing_df['Trial_ID'].tolist())
                print(f"Found existing results for {len(completed_trials)} trials. Resuming...")
        except Exception:
            pass
            
    for i, s in enumerate(scenarios):
        trial_idx = s['Trial_ID']
        if trial_idx in completed_trials:
            continue
        circuit_seed = s['Circuit_Seed']
        ctype = s['Circuit']
        num_qubits = s['Qubits']
        severity = s['Severity']
        center = s['Failure_Center']
        failure_zone = s['Failure_Zone']
        
        logical_qc = build_logical_circuit(ctype, num_qubits, seed=circuit_seed)
        logical_qc = transpile(logical_qc, basis_gates=['rz', 'sx', 'x', 'cx'], optimization_level=1)
        
        target_unaware = build_target(hw, use_calibration=False)
        qc_unaware = transpile(logical_qc, target=target_unaware, optimization_level=1)
        layout_unaware = get_qiskit_layout(qc_unaware, num_qubits)
        
        target_calib = build_target(hw, use_calibration=True)
        qc_calib = transpile(logical_qc, target=target_calib, optimization_level=1)
        layout_calib = get_qiskit_layout(qc_calib, num_qubits)
        

        
        _, snapshot, _ = inject_regional_failure(hw, severity, center)
        
        try:
            router = GraphPlacementRouter(hw, beta=5.0)
            l1_layout = router.find_optimal_mapping(logical_qc, use_calibration=True)
            qc_l1, l1_swaps, _, routing_history = router.route_circuit(logical_qc, l1_layout, use_calibration=True)
            
            avg_cx_err_l1, max_cx_err_l1 = get_edge_stats(qc_l1, hw, use_calibration=True)
            met_l1 = evaluate_circuit_metrics(qc_l1, l1_layout, hw, num_qubits, logical_qc, l2_model, l2_scaler, noise_model='thermal_relaxation')
            
            l1_fid = met_l1['Simulated_Fidelity']
            failed_l1 = count_failed_qubits_used(l1_layout, failure_zone)
            l1_depth = qc_l1.depth()
            
            l1_ops = qc_l1.count_ops()
            l1_cx = l1_ops.get('cx', 0)
            l1_swap = l1_ops.get('swap', 0)
            l1_equivalent_cx = l1_cx + 3 * l1_swap
            
        except TimeoutError as e:
            print(f"Warning: {e}")
            l1_fid = float('nan')
            failed_l1 = float('nan')
            l1_depth = float('nan')
            l1_cx = float('nan')
            l1_swap = float('nan')
            l1_equivalent_cx = float('nan')
            avg_cx_err_l1 = float('nan')
            max_cx_err_l1 = float('nan')
        
        target_post = build_target(hw, use_calibration=True)
        qc_post = transpile(logical_qc, target=target_post, optimization_level=1)
        layout_post = get_qiskit_layout(qc_post, num_qubits)
        
        # get_edge_stats reads physical hardware indices directly from transpiled circuit qubits
        avg_cx_err_base, max_cx_err_base = get_edge_stats(qc_unaware, hw, use_calibration=False)
        avg_cx_err_calib, max_cx_err_calib = get_edge_stats(qc_calib, hw, use_calibration=True)
        avg_cx_err_post, max_cx_err_post = get_edge_stats(qc_post, hw, use_calibration=True)

        met_unaware = evaluate_circuit_metrics(qc_unaware, layout_unaware, hw, num_qubits, logical_qc, l2_model, l2_scaler, noise_model='thermal_relaxation')
        met_calib = evaluate_circuit_metrics(qc_calib, layout_calib, hw, num_qubits, logical_qc, l2_model, l2_scaler, noise_model='thermal_relaxation')
        met_post = evaluate_circuit_metrics(qc_post, layout_post, hw, num_qubits, logical_qc, l2_model, l2_scaler, noise_model='thermal_relaxation')
        
        f_post = met_post['Simulated_Fidelity']
        
        s.update({
            'Base_Fidelity': met_unaware['Simulated_Fidelity'],
            'StaticCalib_Fidelity': met_calib['Simulated_Fidelity'],
            'L1_Fidelity': l1_fid,
            'PostFailureCalib_Fidelity': f_post,
            
            'Delta_L1_StaticCalib': l1_fid - met_calib['Simulated_Fidelity'],
            
            'Failed_Qubits_Base': count_failed_qubits_used(layout_unaware, failure_zone),
            'Failed_Qubits_StaticCalib': count_failed_qubits_used(layout_calib, failure_zone),
            'Failed_Qubits_L1': failed_l1,
            'Failed_Qubits_PostFailureCalib': count_failed_qubits_used(layout_post, failure_zone),
            
            'Base_Depth': qc_unaware.depth(),
            'StaticCalib_Depth': qc_calib.depth(),
            'L1_Depth': l1_depth,
            'PostFailureCalib_Depth': qc_post.depth(),
            
            'Base_CX': qc_unaware.count_ops().get('cx', 0),
            'StaticCalib_CX': qc_calib.count_ops().get('cx', 0),
            'L1_CX': l1_cx,
            'L1_SWAPs': l1_swap,
            'L1_Equivalent_CX': l1_equivalent_cx,
            'PostFailureCalib_CX': qc_post.count_ops().get('cx', 0),
            
            'Avg_CX_Err_Base': avg_cx_err_base,
            'Avg_CX_Err_StaticCalib': avg_cx_err_calib,
            'Avg_CX_Err_L1': avg_cx_err_l1,
            'Avg_CX_Err_PostFailureCalib': avg_cx_err_post,
            
            'Max_CX_Err_Base': max_cx_err_base,
            'Max_CX_Err_StaticCalib': max_cx_err_calib,
            'Max_CX_Err_L1': max_cx_err_l1,
            'Max_CX_Err_PostFailureCalib': max_cx_err_post,
            
            'Failure_Zone_Size': len(failure_zone),
            'Failure_Zone_Ratio': len(failure_zone) / hw.num_qubits,
            'Failure_Zone': ','.join(map(str, failure_zone))
        })

        s_df = pd.DataFrame([s])
        s_df.to_csv(results_path, mode='a', header=not os.path.exists(results_path), index=False)
        
        for q, props in snapshot.items():
            hw.qubit_properties[q] = dict(props)
        hw.update_weights()
        
        print(f"Trial {trial_idx}/{total_trials} | {ctype.upper()} {num_qubits}Q | Sev: {severity} | Calib: {met_calib['Simulated_Fidelity']:.3f} -> L1: {l1_fid:.3f}")

    print("\nPhase 4: Statistical Analysis...")
    metrics_df = pd.read_csv(results_path)
    print(f"Saved results to {results_path}")
    
    print("\n--- OVERALL STATISTICAL RESULTS ---")
    means = metrics_df[['Base_Fidelity', 'StaticCalib_Fidelity', 'L1_Fidelity', 'PostFailureCalib_Fidelity']].mean()
    print(means)
    
    print("\n--- PAIRED EFFECT (L1 vs StaticCalib) ---")
    diff = metrics_df['L1_Fidelity'] - metrics_df['StaticCalib_Fidelity']
    mean_delta = diff.mean()
    median_delta = diff.median()
    win_rate = (diff > 0).mean() * 100
    dz = calculate_cohens_dz(metrics_df['L1_Fidelity'], metrics_df['StaticCalib_Fidelity'])
    
    ci = st.t.interval(0.95, len(diff)-1, loc=np.mean(diff), scale=st.sem(diff))
    boot_ci = bootstrap_ci(diff.values)
    
    print(f"Mean Delta: {mean_delta:+.3f}")
    print(f"Median Delta: {median_delta:+.3f}")
    print(f"95% CI: [{ci[0]:+.3f}, {ci[1]:+.3f}]")
    print(f"Bootstrap 95% CI: [{boot_ci[0]:+.3f}, {boot_ci[1]:+.3f}]")
    print(f"L1 Win Rate: {win_rate:.1f}%")
    print(f"Cohen's dz: {dz:.3f}")
    
    post_diff = metrics_df['PostFailureCalib_Fidelity'] - metrics_df['L1_Fidelity']
    post_gap_mean = post_diff.mean()
    post_gap_median = post_diff.median()
    post_gap_ci = st.t.interval(0.95, len(post_diff)-1, loc=np.mean(post_diff), scale=st.sem(post_diff))
    
    # Normalized regret
    post_base_diff = metrics_df['PostFailureCalib_Fidelity'] - metrics_df['StaticCalib_Fidelity']
    # Avoid division by zero
    valid_mask = post_base_diff > 1e-6
    if valid_mask.any():
        normalized_regret = (post_diff[valid_mask] / post_base_diff[valid_mask]).mean()
    else:
        normalized_regret = float('nan')
        
    print(f"\n--- POST-FAILURE CALIBRATION EVALUATION ---")
    print(f"Mean PostFailureCalib Gap: {post_gap_mean:.4f}")
    print(f"Median PostFailureCalib Gap: {post_gap_median:.4f}")
    print(f"95% CI Gap: [{post_gap_ci[0]:.4f}, {post_gap_ci[1]:.4f}]")
    print(f"Normalized Regret: {normalized_regret:.4f}")
    
    if len(metrics_df) > 1:
        t_stat, p_val_t = ttest_rel(metrics_df['StaticCalib_Fidelity'], metrics_df['L1_Fidelity'])
        if len(diff[diff != 0]) > 0:
            w_stat, p_val_w = wilcoxon(metrics_df['StaticCalib_Fidelity'], metrics_df['L1_Fidelity'])
        else:
            w_stat, p_val_w = float('nan'), float('nan')
            
        print(f"\nPaired T-test p-value: {p_val_t:.4e}")
        print(f"Wilcoxon Signed-Rank p-value: {p_val_w:.4e}")
        
    print("\n--- CONDITION-LEVEL ANALYSIS ---")
    grouped = metrics_df.groupby(['Circuit', 'Qubits', 'Severity', 'Location'])
    summary = grouped['Delta_L1_StaticCalib'].agg(['mean', 'median', 'std', 'count'])
    print(summary.to_string())
    
    try:
        import statsmodels.formula.api as smf
        print("\n--- FACTORIAL OLS MODEL (Delta_L1_StaticCalib) ---")
        model = smf.ols('Delta_L1_StaticCalib ~ C(Severity) * C(Circuit) + C(Severity) * Qubits + C(Severity) * C(Location) + C(Circuit) * Qubits', data=metrics_df).fit()
        print(model.summary().tables[1])
    except ImportError:
        print("\n[statsmodels not installed, skipping factorial OLS model]")

if __name__ == '__main__':
    if os.environ.get("ALLOW_LEGACY_REPRODUCTION") != "1":
        print("ERROR: routing/demo.py is quarantined legacy code.", file=sys.stderr)
        print("Direct execution refused without explicit environment override: ALLOW_LEGACY_REPRODUCTION=1", file=sys.stderr)
        sys.exit(1)
    parser = argparse.ArgumentParser(description="ISEF Fault-Adaptive Routing Benchmark")
    parser.add_argument('--fast', action='store_true', help="Run reduced factorial benchmark for fast iteration")
    parser.add_argument('--full', action='store_true', help="Run the complete factorial benchmark")
    parser.add_argument('--seed', type=int, default=20260829, help="Random seed for deterministic runs")
    args = parser.parse_args()
    
    if args.fast and args.full:
        parser.error("--fast and --full cannot be used together")
    if not args.fast and not args.full:
        args.full = True
        
    run_benchmarks(args)
