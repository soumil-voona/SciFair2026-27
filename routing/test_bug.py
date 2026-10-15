import sys
import os
import random
import numpy as np

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'ml-model')))

from hardware_graph import QuantumHardwareGraph
from router import GraphPlacementRouter
from simulator import evaluate_circuit_metrics
from demo import build_logical_circuit, build_target, get_qiskit_layout, inject_regional_failure
from qiskit import transpile

random.seed(42)
np.random.seed(42)

hw = QuantumHardwareGraph(backend_name="ibm_marrakesh", num_qubits=156, width=12, height=13)
dataset_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'rsrcs', 'df_with_states.csv'))
hw.load_calibration_data(dataset_path)

logical_qc = build_logical_circuit('random', 6, seed=42)
logical_qc = transpile(logical_qc, basis_gates=['rz', 'sx', 'x', 'cx'], optimization_level=1)

center, failure_zone, _ = inject_regional_failure(hw, 'severe', 50)

# Qiskit Baseline
target_calib = build_target(hw, use_calibration=True)
qc_calib = transpile(logical_qc, target=target_calib, optimization_level=1)
layout_calib = get_qiskit_layout(qc_calib, 6)

# L1
router = GraphPlacementRouter(hw, beta=5.0)
l1_layout = router.find_optimal_mapping(logical_qc, use_calibration=True)
qc_l1, l1_swaps, _, _ = router.route_circuit(logical_qc, l1_layout, use_calibration=True)

print("Qiskit Ops:", qc_calib.count_ops())
print("L1 Ops:", qc_l1.count_ops())

met_calib = evaluate_circuit_metrics(qc_calib, layout_calib, hw, 6, logical_qc)
met_l1 = evaluate_circuit_metrics(qc_l1, l1_layout, hw, 6, logical_qc)

print("Calib Fidelity:", met_calib['Simulated_Fidelity'])
print("L1 Fidelity:", met_l1['Simulated_Fidelity'])
