import os
import sys
import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator, Kraus
from qiskit_aer.noise import thermal_relaxation_error, depolarizing_error, ReadoutError

NATIVE_BASIS_GATES = {'cx', 'rz', 'sx', 'x', 'measure', 'barrier'}

def validate_circuit_native_basis(qc: QuantumCircuit):
    """
    Validates that every operation in the physical circuit belongs to the supported native target basis.
    Raises ValueError immediately if any high-level or un-decomposed gate is present.
    """
    for inst in qc.data:
        op_name = inst.operation.name
        if op_name not in NATIVE_BASIS_GATES:
            raise ValueError(
                f"UNSUPPORTED OPERATION DETECTED: Gate '{op_name}' is not in the native physical basis "
                f"{NATIVE_BASIS_GATES}. Circuits must be fully decomposed to prevent unmodeled noiseless gates."
            )
    return True

def get_1q_depolarizing_channel(p):
    if p <= 0:
        return Kraus([np.eye(2)])
    return depolarizing_error(p, 1).to_instruction()

def get_2q_depolarizing_channel(p):
    if p <= 0:
        return Kraus([np.eye(4)])
    return depolarizing_error(p, 2).to_instruction()

def get_thermal_relaxation_1q(t1, t2, gate_time):
    if t1 <= 0 or t2 <= 0:
        return Kraus([np.eye(2)])
    try:
        return thermal_relaxation_error(t1, t2, gate_time).to_instruction()
    except Exception:
        t2 = min(t2, 2 * t1)
        return thermal_relaxation_error(t1, t2, gate_time).to_instruction()

def get_thermal_relaxation_2q(t1_a, t2_a, t1_b, t2_b, gate_time):
    if t1_a <= 0 or t2_a <= 0 or t1_b <= 0 or t2_b <= 0:
        return Kraus([np.eye(4)])
    try:
        err_a = thermal_relaxation_error(t1_a, t2_a, gate_time)
        err_b = thermal_relaxation_error(t1_b, t2_b, gate_time)
        return err_a.tensor(err_b).to_instruction()
    except Exception:
        t2_a = min(t2_a, 2 * t1_a)
        t2_b = min(t2_b, 2 * t1_b)
        err_a = thermal_relaxation_error(t1_a, t2_a, gate_time)
        err_b = thermal_relaxation_error(t1_b, t2_b, gate_time)
        return err_a.tensor(err_b).to_instruction()

def build_strict_noisy_subsystem(physical_circuit: QuantumCircuit, hw_graph, layout=None, noise_model='composite'):
    """
    Constructs a noisy subsystem simulation circuit where EVERY operation receives rigorous noise channels.
    Strictly enforces native basis gates and fails visibly on any unsupported instruction.
    Supported noise models:
      - 'composite' (default): Composes physical thermal relaxation (T1, T2) and gate/edge depolarization.
      - 'thermal_relaxation': Thermal relaxation channels only.
      - 'depolarizing': Depolarizing channels only.
      - 'none': Clean noiseless circuit without Kraus channels.
      
    Note on Readout Error:
      Measurement operations are skipped during density matrix simulation because the simulator
      evaluates exact state projector expectation values Tr(rho P_ideal) directly on the quantum
      state. Readout POVM error applies to classical shot sampling, not direct density matrix tracing.
    """
    validate_circuit_native_basis(physical_circuit)
    
    active_physical_qubits = set()
    if layout is not None:
        active_physical_qubits.update(layout.values())
        
    for inst in physical_circuit.data:
        for q in inst.qubits:
            active_physical_qubits.add(physical_circuit.find_bit(q).index)
            
    active_list = sorted(list(active_physical_qubits))
    p_to_wire = {p: i for i, p in enumerate(active_list)}
    num_sim_qubits = len(active_list)
    
    noisy_physical_qc = QuantumCircuit(num_sim_qubits)
    
    for instruction in physical_circuit.data:
        op = instruction.operation
        name = op.name
        qubits = instruction.qubits
        
        if name in ['measure', 'barrier']:
            continue
            
        if len(qubits) == 1:
            p = physical_circuit.find_bit(qubits[0]).index
            wire = p_to_wire[p]
            noisy_physical_qc.append(op, [wire])
            
            # rz is considered virtual Z (duration 0, error 0) on standard transmon systems
            if noise_model != 'none' and name != 'rz':
                props = hw_graph.get_qubit_properties(p)
                err = props.get("x_gate_error", 0.0003)
                t1 = props.get("T1", 50e-6)
                t2 = props.get("T2", 50e-6)
                gate_time = 35e-9
                
                if noise_model in ['thermal_relaxation', 'composite']:
                    noisy_physical_qc.append(get_thermal_relaxation_1q(t1, t2, gate_time), [wire])
                if noise_model in ['depolarizing', 'composite']:
                    noisy_physical_qc.append(get_1q_depolarizing_channel(err), [wire])
                    
        elif len(qubits) == 2:
            p0 = physical_circuit.find_bit(qubits[0]).index
            p1 = physical_circuit.find_bit(qubits[1]).index
            w0 = p_to_wire[p0]
            w1 = p_to_wire[p1]
            
            noisy_physical_qc.append(op, [w0, w1])
            
            if noise_model != 'none':
                if name == 'cx':
                    err_cx = hw_graph.graph.edges[p0, p1]["error"] if hw_graph.graph.has_edge(p0, p1) else hw_graph.graph.edges[p1, p0]["error"] if hw_graph.graph.has_edge(p1, p0) else 0.01
                    props0 = hw_graph.get_qubit_properties(p0)
                    props1 = hw_graph.get_qubit_properties(p1)
                    gate_time = 300e-9
                    
                    if noise_model in ['thermal_relaxation', 'composite']:
                        err_op = get_thermal_relaxation_2q(
                            props0.get("T1", 50e-6), props0.get("T2", 50e-6),
                            props1.get("T1", 50e-6), props1.get("T2", 50e-6), gate_time
                        )
                        noisy_physical_qc.append(err_op, [w0, w1])
                    if noise_model in ['depolarizing', 'composite']:
                        noisy_physical_qc.append(get_2q_depolarizing_channel(err_cx), [w0, w1])
                else:
                    raise ValueError(f"CRITICAL: Non-native two-qubit gate '{name}' encountered in 2-qubit noise mapping.")
                    
    return noisy_physical_qc, p_to_wire
