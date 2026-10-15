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

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from hardware_graph import QuantumHardwareGraph
from router import GraphPlacementRouter
from router_v2 import GraphPlacementRouterV2
from validation.simulator_validation import evaluate_circuit_metrics, run_subsystem_simulation

# Import helpers from demo_validation.py to avoid redefining
from validation.demo_validation import (
    build_logical_circuit,
    build_target,
    generate_scenario_metadata,
    inject_regional_failure,
    get_qiskit_layout
)

def compute_decoherence_exposure(qc, layout, hw_graph, failure_zone):
    total_cx = 0
    total_swap = qc.count_ops().get('swap', 0)
    total_gates = sum(qc.count_ops().values())
    gates_on_failed = 0
    sum_gate_err = 0.0
    sum_t1t2_err = 0.0
    
    for inst in qc.data:
        op = inst.operation
        name = op.name
        qubits = inst.qubits
        
        if name in ['measure', 'barrier']:
            continue
            
        if len(qubits) == 1 and name != 'rz':
            p = qc.find_bit(qubits[0]).index
            props = hw_graph.get_qubit_properties(p)
            err = props.get("x_gate_error", 0.0003)
            t1, t2 = props.get("T1", 1e-4), props.get("T2", 1e-4)
            
            sum_gate_err += err
            sum_t1t2_err += (1.0 - np.exp(-35e-9 / min(t1, t2)))
            if p in failure_zone:
                gates_on_failed += 1
                
        elif len(qubits) == 2:
            p0 = qc.find_bit(qubits[0]).index
            p1 = qc.find_bit(qubits[1]).index
            if name == 'cx':
                total_cx += 1
            num_gates = 3 if name == 'swap' else 1
            
            err_cx = hw_graph.graph.edges[p0, p1]["error"] if hw_graph.graph.has_edge(p0, p1) else hw_graph.graph.edges[p1, p0]["error"] if hw_graph.graph.has_edge(p1, p0) else 0.01
            props0, props1 = hw_graph.get_qubit_properties(p0), hw_graph.get_qubit_properties(p1)
            t1_0, t2_0 = props0.get("T1", 1e-4), props0.get("T2", 1e-4)
            t1_1, t2_1 = props1.get("T1", 1e-4), props1.get("T2", 1e-4)
            
            sum_gate_err += err_cx * num_gates
            sum_t1t2_err += (1.0 - np.exp(-300e-9 / min(t1_0, t2_0, t1_1, t2_1))) * num_gates
            
            if p0 in failure_zone or p1 in failure_zone:
                gates_on_failed += num_gates
                
    return {
        "Total_Gates": total_gates,
        "Total_CX": total_cx,
        "Total_SWAP": total_swap,
        "Sum_Gate_Err": sum_gate_err,
        "Sum_T1T2_Err": sum_t1t2_err,
        "Gates_On_Failed": gates_on_failed,
    }

def run_benchmark_v2(num_trials=100):
    random.seed(42)
    np.random.seed(42)
    
    hw = QuantumHardwareGraph(backend_name="ibm_marrakesh", num_qubits=156, width=12, height=13)
    dataset_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'rsrcs', 'df_with_states.csv'))
    hw.load_calibration_data(dataset_path)
    
    circuits = ['qft', 'random']
    sizes = [6]
    severities = ['severe', 'collapse']
    locations = ['random']
    reps = num_trials // 4
    
    combinations = list(itertools.product(circuits, sizes, severities, locations))
    results = []
    trial_idx = 1
    
    print(f"Running {len(combinations) * reps} paired trials...")
    
    for ctype, num_qubits, severity, location in combinations:
        for rep in range(reps):
            rng = random.Random(42 + trial_idx)
            center, failure_zone = generate_scenario_metadata(hw, location, rng)
            
            logical_qc = build_logical_circuit(ctype, num_qubits, seed=42 + trial_idx)
            logical_qc = transpile(logical_qc, basis_gates=['rz', 'sx', 'x', 'cx'], optimization_level=1, seed_transpiler=42)
            logical_depth = logical_qc.depth()
            
            # Baseline (Unaware)
            target_unaware = build_target(hw, use_calibration=False)
            qc_base = transpile(logical_qc, target=target_unaware, optimization_level=1, seed_transpiler=42)
            layout_base = get_qiskit_layout(qc_base, num_qubits)
            
            # StaticCalib (Pre-failure aware)
            target_calib = build_target(hw, use_calibration=True)
            qc_calib = transpile(logical_qc, target=target_calib, optimization_level=1, seed_transpiler=42)
            layout_calib = get_qiskit_layout(qc_calib, num_qubits)
            
            # Inject Failure
            _, snapshot, _ = inject_regional_failure(hw, severity, center)
            
            # L1_v1 (Original Fault-Adaptive)
            router_v1 = GraphPlacementRouter(hw, beta=5.0)
            l1_v1_layout = router_v1.find_optimal_mapping(logical_qc, use_calibration=True)
            qc_l1_v1, _, _, _ = router_v1.route_circuit(logical_qc, l1_v1_layout, use_calibration=True)
            
            # L1_v2 (Principled SABRE)
            router_v2 = GraphPlacementRouterV2(hw, beta=1.0)
            l1_v2_layout = router_v2.find_optimal_mapping(logical_qc, use_calibration=True)
            qc_l1_v2, _, _, _ = router_v2.route_circuit(logical_qc, l1_v2_layout, use_calibration=True)
            
            # Oracle (Post-failure aware)
            target_post = build_target(hw, use_calibration=True)
            qc_oracle = transpile(logical_qc, target=target_post, optimization_level=1, seed_transpiler=42)
            layout_oracle = get_qiskit_layout(qc_oracle, num_qubits)
            
            # Evaluate fidelities
            met_base = evaluate_circuit_metrics(qc_base, layout_base, hw, num_qubits, logical_qc, noise_model='thermal_relaxation')
            met_calib = evaluate_circuit_metrics(qc_calib, layout_calib, hw, num_qubits, logical_qc, noise_model='thermal_relaxation')
            met_l1_v1 = evaluate_circuit_metrics(qc_l1_v1, l1_v1_layout, hw, num_qubits, logical_qc, noise_model='thermal_relaxation')
            met_l1_v2 = evaluate_circuit_metrics(qc_l1_v2, l1_v2_layout, hw, num_qubits, logical_qc, noise_model='thermal_relaxation')
            met_oracle = evaluate_circuit_metrics(qc_oracle, layout_oracle, hw, num_qubits, logical_qc, noise_model='thermal_relaxation')
            
            # Diagnostics
            diag_base = compute_decoherence_exposure(qc_base, layout_base, hw, failure_zone)
            diag_calib = compute_decoherence_exposure(qc_calib, layout_calib, hw, failure_zone)
            diag_l1_v1 = compute_decoherence_exposure(qc_l1_v1, l1_v1_layout, hw, failure_zone)
            diag_l1_v2 = compute_decoherence_exposure(qc_l1_v2, l1_v2_layout, hw, failure_zone)
            diag_oracle = compute_decoherence_exposure(qc_oracle, layout_oracle, hw, failure_zone)
            
            results.append({
                'Trial': trial_idx,
                'Circuit': ctype,
                'Severity': severity,
                
                'Base_Fidelity': met_base['Simulated_Fidelity'],
                'StaticCalib_Fidelity': met_calib['Simulated_Fidelity'],
                'L1_v1_Fidelity': met_l1_v1['Simulated_Fidelity'],
                'L1_v2_Fidelity': met_l1_v2['Simulated_Fidelity'],
                'Oracle_Fidelity': met_oracle['Simulated_Fidelity'],
                
                'Base_Gates_Failed': diag_base['Gates_On_Failed'],
                'StaticCalib_Gates_Failed': diag_calib['Gates_On_Failed'],
                'L1_v1_Gates_Failed': diag_l1_v1['Gates_On_Failed'],
                'L1_v2_Gates_Failed': diag_l1_v2['Gates_On_Failed'],
                'Oracle_Gates_Failed': diag_oracle['Gates_On_Failed'],
                
                'Base_CX': diag_base['Total_CX'],
                'StaticCalib_CX': diag_calib['Total_CX'],
                'L1_v1_CX': diag_l1_v1['Total_CX'],
                'L1_v2_CX': diag_l1_v2['Total_CX'],
                'Oracle_CX': diag_oracle['Total_CX'],
                
                'Base_SWAP': diag_base['Total_SWAP'],
                'StaticCalib_SWAP': diag_calib['Total_SWAP'],
                'L1_v1_SWAP': diag_l1_v1['Total_SWAP'],
                'L1_v2_SWAP': diag_l1_v2['Total_SWAP'],
                'Oracle_SWAP': diag_oracle['Total_SWAP'],
                
                'Base_Sum_T1T2': diag_base['Sum_T1T2_Err'],
                'StaticCalib_Sum_T1T2': diag_calib['Sum_T1T2_Err'],
                'L1_v1_Sum_T1T2': diag_l1_v1['Sum_T1T2_Err'],
                'L1_v2_Sum_T1T2': diag_l1_v2['Sum_T1T2_Err'],
                'Oracle_Sum_T1T2': diag_oracle['Sum_T1T2_Err'],
            })
            
            # Restore hw
            for q, props in snapshot.items():
                hw.qubit_properties[q] = dict(props)
            hw.update_weights()
            
            trial_idx += 1
            if trial_idx % 10 == 0:
                print(f"Completed {trial_idx} trials...")
                
    df = pd.DataFrame(results)
    df.to_csv("benchmark_v2_results.csv", index=False)
    
    # Run stats
    print("\n" + "="*60)
    print("DEVELOPMENT BENCHMARK SUMMARY (100 TRIALS)")
    print("="*60)
    
    metrics = ['Fidelity', 'CX', 'SWAP', 'Sum_T1T2', 'Gates_Failed']
    strats = ['Base', 'StaticCalib', 'L1_v1', 'L1_v2', 'Oracle']
    
    for m in metrics:
        print(f"\n--- Mean {m} ---")
        for s in strats:
            print(f"{s}: {df[f'{s}_{m}'].mean():.4f}")
            
    def print_stats(a_name, b_name):
        a = df[f"{a_name}_Fidelity"].values
        b = df[f"{b_name}_Fidelity"].values
        diff = a - b
        mean_diff = np.mean(diff)
        std_diff = np.std(diff, ddof=1)
        dz = mean_diff / std_diff if std_diff > 0 else 0
        t_stat, p_val_t = ttest_rel(a, b)
        w_stat, p_val_w = wilcoxon(a, b)
        res = st.bootstrap((diff,), np.mean, confidence_level=0.95, method='BCa')
        ci_l, ci_u = res.confidence_interval.low, res.confidence_interval.high
        
        print(f"\nStats for {a_name} vs {b_name}:")
        print(f"Mean Delta: {mean_diff:.4f}  95% CI: [{ci_l:.4f}, {ci_u:.4f}]")
        print(f"Paired t-test p: {p_val_t:.2e}, Wilcoxon p: {p_val_w:.2e}")

    print_stats("L1_v2", "StaticCalib")
    print_stats("L1_v2", "L1_v1")
    print_stats("L1_v2", "Oracle")
    
if __name__ == '__main__':
    run_benchmark_v2(100)
