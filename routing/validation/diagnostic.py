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
    """
    Computes diagnostic metrics for a transpiled physical circuit.
    """
    total_cx = 0
    total_swap = qc.count_ops().get('swap', 0)
    total_gates = sum(qc.count_ops().values())
    
    gates_on_failed = 0
    cx_crossing_failed = 0
    sum_gate_err = 0.0
    sum_t1t2_err = 0.0
    sum_readout_err = 0.0
    
    for inst in qc.data:
        op = inst.operation
        name = op.name
        qubits = inst.qubits
        
        if name in ['measure', 'barrier']:
            if name == 'measure':
                p = qc.find_bit(qubits[0]).index
                props = hw_graph.get_qubit_properties(p)
                err = props.get("readout_error", 0.01)
                t1, t2 = props.get("T1", 1e-4), props.get("T2", 1e-4)
                
                sum_readout_err += err
                sum_t1t2_err += (1.0 - np.exp(-300e-9 / min(t1, t2)))
                if p in failure_zone:
                    gates_on_failed += 1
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
                cx_crossing_failed += num_gates
                
    # Health of chosen qubits
    chosen_qubits = list(layout.values())
    mean_t1 = np.mean([hw_graph.get_qubit_properties(p).get("T1", 1e-4) for p in chosen_qubits])
    
    return {
        "Total_Gates": total_gates,
        "Total_CX": total_cx,
        "Total_SWAP": total_swap,
        "Sum_Gate_Err": sum_gate_err,
        "Sum_T1T2_Err": sum_t1t2_err,
        "Sum_Readout_Err": sum_readout_err,
        "Gates_On_Failed": gates_on_failed,
        "CX_Cross_Failed": cx_crossing_failed,
        "Mean_T1_Chosen": mean_t1,
        "Chosen_Qubits": chosen_qubits
    }

def run_diagnostic_benchmarks(num_trials=50):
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
    
    for ctype, num_qubits, severity, location in combinations:
        for rep in range(reps):
            rng = random.Random(42 + trial_idx)
            center, failure_zone = generate_scenario_metadata(hw, location, rng)
            
            logical_qc = build_logical_circuit(ctype, num_qubits, seed=42 + trial_idx)
            logical_qc = transpile(logical_qc, basis_gates=['rz', 'sx', 'x', 'cx'], optimization_level=1)
            logical_depth = logical_qc.depth()
            
            # Baseline (Unaware)
            target_unaware = build_target(hw, use_calibration=False)
            qc_unaware = transpile(logical_qc, target=target_unaware, optimization_level=1)
            layout_unaware = get_qiskit_layout(qc_unaware, num_qubits)
            
            # StaticCalib (Pre-failure aware)
            target_calib = build_target(hw, use_calibration=True)
            qc_calib = transpile(logical_qc, target=target_calib, optimization_level=1)
            layout_calib = get_qiskit_layout(qc_calib, num_qubits)
            
            # Inject Failure
            _, snapshot, _ = inject_regional_failure(hw, severity, center)
            
            # L1 (Fault-Adaptive)
            router = GraphPlacementRouter(hw, beta=5.0)
            l1_layout = router.find_optimal_mapping(logical_qc, use_calibration=True)
            qc_l1, l1_swaps, _, _ = router.route_circuit(logical_qc, l1_layout, use_calibration=True)
            
            # Oracle (Post-failure aware)
            target_post = build_target(hw, use_calibration=True)
            qc_post = transpile(logical_qc, target=target_post, optimization_level=1)
            layout_post = get_qiskit_layout(qc_post, num_qubits)
            
            # Evaluate fidelities
            met_unaware = evaluate_circuit_metrics(qc_unaware, layout_unaware, hw, num_qubits, logical_qc, noise_model='thermal_relaxation')
            met_calib = evaluate_circuit_metrics(qc_calib, layout_calib, hw, num_qubits, logical_qc, noise_model='thermal_relaxation')
            met_l1 = evaluate_circuit_metrics(qc_l1, l1_layout, hw, num_qubits, logical_qc, noise_model='thermal_relaxation')
            met_post = evaluate_circuit_metrics(qc_post, layout_post, hw, num_qubits, logical_qc, noise_model='thermal_relaxation')
            
            # Get Diagnostics
            diag_calib = compute_decoherence_exposure(qc_calib, layout_calib, hw, failure_zone)
            diag_l1 = compute_decoherence_exposure(qc_l1, l1_layout, hw, failure_zone)
            diag_post = compute_decoherence_exposure(qc_post, layout_post, hw, failure_zone)
            
            results.append({
                'Trial': trial_idx,
                'Circuit': ctype,
                'Severity': severity,
                'Logical_Depth': logical_depth,
                
                'StaticCalib_Fidelity': met_calib['Simulated_Fidelity'],
                'L1_Fidelity': met_l1['Simulated_Fidelity'],
                'Oracle_Fidelity': met_post['Simulated_Fidelity'],
                'Base_Fidelity': met_unaware['Simulated_Fidelity'],
                
                'StaticCalib_Depth': qc_calib.depth(),
                'L1_Depth': qc_l1.depth(),
                'Oracle_Depth': qc_post.depth(),
                
                'StaticCalib_Gates': diag_calib['Total_Gates'],
                'L1_Gates': diag_l1['Total_Gates'],
                'Oracle_Gates': diag_post['Total_Gates'],
                
                'StaticCalib_CX': diag_calib['Total_CX'],
                'L1_CX': diag_l1['Total_CX'],
                'Oracle_CX': diag_post['Total_CX'],
                
                'StaticCalib_SWAP': diag_calib['Total_SWAP'],
                'L1_SWAP': diag_l1['Total_SWAP'],
                'Oracle_SWAP': diag_post['Total_SWAP'],
                
                'StaticCalib_Sum_T1T2': diag_calib['Sum_T1T2_Err'],
                'L1_Sum_T1T2': diag_l1['Sum_T1T2_Err'],
                'Oracle_Sum_T1T2': diag_post['Sum_T1T2_Err'],
                
                'StaticCalib_Gates_Failed': diag_calib['Gates_On_Failed'],
                'L1_Gates_Failed': diag_l1['Gates_On_Failed'],
                'Oracle_Gates_Failed': diag_post['Gates_On_Failed'],
                
                'StaticCalib_Mean_T1': diag_calib['Mean_T1_Chosen'],
                'L1_Mean_T1': diag_l1['Mean_T1_Chosen'],
                'Oracle_Mean_T1': diag_post['Mean_T1_Chosen'],
            })
            
            # Restore hw
            for q, props in snapshot.items():
                hw.qubit_properties[q] = dict(props)
            hw.update_weights()
            
            trial_idx += 1
            
    df = pd.DataFrame(results)
    df.to_csv("diagnostic_results.csv", index=False)
    
    # Run stats
    def print_stats(a_name, b_name, subset=None):
        if subset is not None:
            data = df[df['Severity'] == subset]
            print(f"\nStats for {a_name} vs {b_name} [{subset}]")
        else:
            data = df
            print(f"\nStats for {a_name} vs {b_name} [ALL]")
            
        a = data[f"{a_name}_Fidelity"].values
        b = data[f"{b_name}_Fidelity"].values
        diff = a - b
        mean_diff = np.mean(diff)
        std_diff = np.std(diff, ddof=1)
        dz = mean_diff / std_diff if std_diff > 0 else 0
        
        t_stat, p_val_t = ttest_rel(a, b)
        w_stat, p_val_w = wilcoxon(a, b)
        
        res = st.bootstrap((diff,), np.mean, confidence_level=0.95, method='BCa')
        ci_l, ci_u = res.confidence_interval.low, res.confidence_interval.high
        
        print(f"Mean Delta ({a_name}-{b_name}): {mean_diff:.4f}")
        print(f"95% CI: [{ci_l:.4f}, {ci_u:.4f}]")
        print(f"Cohen's dz: {dz:.4f}")
        print(f"Paired t-test p: {p_val_t:.2e}")
        print(f"Wilcoxon p: {p_val_w:.2e}")

    print_stats("L1", "StaticCalib")
    print_stats("L1", "Oracle")
    print_stats("L1", "Base")
    
    print_stats("L1", "StaticCalib", "severe")
    print_stats("L1", "StaticCalib", "collapse")
    
if __name__ == '__main__':
    run_diagnostic_benchmarks(50)
