import sys
import os
import numpy as np
sys.path.append(os.path.abspath('ml-model'))
from hardware_graph import QuantumHardwareGraph
from router import GraphPlacementRouter
from qiskit import QuantumCircuit, transpile
from demo import build_qft_circuit

hw = QuantumHardwareGraph(backend_name="ibm_marrakesh", num_qubits=156, width=12, height=13)
hw.load_calibration_data("../rsrcs/df_with_states.csv")
failure_zone = [29, 30, 31, 32, 41, 42, 43, 44, 53, 54, 55, 56]
for q in failure_zone:
    hw.qubit_properties[q]["Macro_State"] = 3
    hw.qubit_properties[q]["readout_error"] = 0.50
    hw.qubit_properties[q]["x_gate_error"] = 0.05
hw.update_weights()
logical_qc = build_qft_circuit(4)
logical_qc.remove_final_measurements()
logical_qc = transpile(logical_qc, basis_gates=['rz', 'sx', 'x', 'cx'], optimization_level=3)
router = GraphPlacementRouter(hw, beta=5.0)
dynamic_layout = router.find_optimal_mapping(logical_qc, use_calibration=True)
dynamic_physical_qc, _, _ = router.route_circuit(logical_qc, dynamic_layout, use_calibration=True)

t1s, t2s, readouts, x_gates = [], [], [], []
active_qubits = set(dynamic_layout.values())
for instruction in dynamic_physical_qc.data:
    for q in instruction.qubits:
        p = dynamic_physical_qc.find_bit(q).index
        active_qubits.add(p)
for q in active_qubits:
    props = hw.get_qubit_properties(q)
    t1s.append(props.get("T1", 1e-4))
    t2s.append(props.get("T2", 1e-4))
    readouts.append(props.get("readout_error", 0.01))
    x_gates.append(props.get("x_gate_error", 0.0003))

print(f"Features: T1={np.mean(t1s)}, T2={np.mean(t2s)}, Readout={np.mean(readouts)}, X_Gate={np.mean(x_gates)}")
