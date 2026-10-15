import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import DensityMatrix, Statevector, Kraus
from qiskit_aer.noise import thermal_relaxation_error, depolarizing_error, ReadoutError

def get_1q_depolarizing_channel(p):
    if p <= 0:
        return Kraus([np.eye(2)])
    return depolarizing_error(p, 1).to_instruction()

def get_2q_depolarizing_channel(p):
    if p <= 0:
        return Kraus([np.eye(4)])
    return depolarizing_error(p, 2).to_instruction()

def get_readout_channel(p):
    if p <= 0:
        return Kraus([np.eye(2)])
    return ReadoutError([[1 - p, p], [p, 1 - p]]).to_instruction()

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

def run_subsystem_simulation(physical_circuit, initial_layout, hw_graph, num_logical, noise_model='depolarizing', include_noise=True, include_readout=False):
    noisy_logical_qc = QuantumCircuit(num_logical)
    
    active_layout = initial_layout.copy()
    physical_to_logical = {p: None for p in range(hw_graph.num_qubits)}
    for l, p in active_layout.items():
        physical_to_logical[p] = l
        
    for instruction in physical_circuit.data:
        op = instruction.operation
        name = op.name
        qubits = instruction.qubits
        
        if name == 'measure' or name == 'barrier':
            continue
            
        if len(qubits) == 1:
            p = physical_circuit.find_bit(qubits[0]).index
            l = physical_to_logical[p]
            if l is None:
                continue
                
            noisy_logical_qc.append(op, [l])
            
            if include_noise and name != 'rz':
                props = hw_graph.get_qubit_properties(p)
                err = props.get("x_gate_error", 0.0003)
                
                if noise_model == 'thermal_relaxation':
                    t1 = props.get("T1", 50e-6)
                    t2 = props.get("T2", 50e-6)
                    gate_time = 35e-9
                    noisy_logical_qc.append(get_thermal_relaxation_1q(t1, t2, gate_time), [l])
                else:
                    noisy_logical_qc.append(get_1q_depolarizing_channel(err), [l])
                
        elif len(qubits) == 2:
            p0 = physical_circuit.find_bit(qubits[0]).index
            p1 = physical_circuit.find_bit(qubits[1]).index
            l0 = physical_to_logical[p0]
            l1 = physical_to_logical[p1]
            
            if name == 'swap':
                physical_to_logical[p0] = l1
                physical_to_logical[p1] = l0
                if l0 is not None: active_layout[l0] = p1
                if l1 is not None: active_layout[l1] = p0
                    
                if l0 is not None and l1 is not None:
                    if include_noise:
                        err_cx = hw_graph.graph.edges[p0, p1]["error"] if hw_graph.graph.has_edge(p0, p1) else 0.01
                        if noise_model == 'thermal_relaxation':
                            props0 = hw_graph.get_qubit_properties(p0)
                            props1 = hw_graph.get_qubit_properties(p1)
                            gate_time = 300e-9
                            err_op = get_thermal_relaxation_2q(props0.get("T1", 50e-6), props0.get("T2", 50e-6),
                                                               props1.get("T1", 50e-6), props1.get("T2", 50e-6), gate_time)
                            noisy_logical_qc.append(err_op, [l0, l1])
                            noisy_logical_qc.append(err_op, [l0, l1])
                            noisy_logical_qc.append(err_op, [l0, l1])
                        else:
                            err_op = get_2q_depolarizing_channel(err_cx)
                            noisy_logical_qc.append(err_op, [l0, l1])
                            noisy_logical_qc.append(err_op, [l0, l1])
                            noisy_logical_qc.append(err_op, [l0, l1])
                else:
                    active_l = l0 if l0 is not None else l1
                    if active_l is not None and include_noise:
                        err_cx = hw_graph.graph.edges[p0, p1]["error"] if hw_graph.graph.has_edge(p0, p1) else 0.01
                        if noise_model == 'thermal_relaxation':
                            props = hw_graph.get_qubit_properties(p0 if l0 is not None else p1)
                            err_op = get_thermal_relaxation_1q(props.get("T1", 50e-6), props.get("T2", 50e-6), 300e-9)
                            noisy_logical_qc.append(err_op, [active_l])
                            noisy_logical_qc.append(err_op, [active_l])
                            noisy_logical_qc.append(err_op, [active_l])
                        else:
                            err_op = get_1q_depolarizing_channel(1.0 - (1.0 - err_cx)**3)
                            noisy_logical_qc.append(err_op, [active_l])
            else:
                if l0 is not None and l1 is not None:
                    noisy_logical_qc.append(op, [l0, l1])
                    if include_noise:
                        err_2q = hw_graph.graph.edges[p0, p1]["error"] if hw_graph.graph.has_edge(p0, p1) else 0.01
                        if noise_model == 'thermal_relaxation':
                            props0 = hw_graph.get_qubit_properties(p0)
                            props1 = hw_graph.get_qubit_properties(p1)
                            gate_time = 300e-9
                            err_op = get_thermal_relaxation_2q(props0.get("T1", 50e-6), props0.get("T2", 50e-6),
                                                               props1.get("T1", 50e-6), props1.get("T2", 50e-6), gate_time)
                            noisy_logical_qc.append(err_op, [l0, l1])
                        else:
                            noisy_logical_qc.append(get_2q_depolarizing_channel(err_2q), [l0, l1])
                        
    if include_noise and include_readout:
        for l in range(num_logical):
            p = active_layout[l]
            err_readout = hw_graph.get_qubit_properties(p).get("readout_error", 0.01)
            noisy_logical_qc.append(get_readout_channel(err_readout), [l])
            
    return noisy_logical_qc

def evaluate_circuit_metrics(physical_circuit, initial_layout, hw_graph, num_logical, qc_ideal, l2_model=None, l2_scaler=None, noise_model='depolarizing'):
    qc_ideal_clean = qc_ideal.remove_final_measurements(inplace=False)
    psi_ideal = Statevector.from_instruction(qc_ideal_clean)
    
    qc_noisy = run_subsystem_simulation(physical_circuit, initial_layout, hw_graph, num_logical, noise_model=noise_model, include_noise=True, include_readout=False)
    
    try:
        from qiskit_aer import AerSimulator
        sim = AerSimulator(method='density_matrix')
        qc_sim = qc_noisy.copy()
        qc_sim.save_density_matrix()
        result = sim.run(qc_sim).result()
        rho_noisy = DensityMatrix(result.data()['density_matrix'])
    except ImportError:
        rho_noisy = DensityMatrix.from_instruction(qc_noisy)
        
    fidelity = np.real(rho_noisy.expectation_value(psi_ideal.to_operator()))
    
    l2_predicted_fidelity = None
    if l2_model is not None and l2_scaler is not None:
        t1s, t2s, readouts, x_gates = [], [], [], []
        active_qubits = set(initial_layout.values())
        for instruction in physical_circuit.data:
            for q in instruction.qubits:
                p = physical_circuit.find_bit(q).index
                active_qubits.add(p)
                
        for q in active_qubits:
            props = hw_graph.get_qubit_properties(q)
            t1s.append(props.get("T1", 1e-4))
            t2s.append(props.get("T2", 1e-4))
            readouts.append(props.get("readout_error", 0.01))
            x_gates.append(props.get("x_gate_error", 0.0003))
            
        base_success_prob = 1.0
        for instruction in physical_circuit.data:
            op = instruction.operation
            qubits = instruction.qubits
            name = op.name
            if len(qubits) == 1 and name != 'rz':
                p = physical_circuit.find_bit(qubits[0]).index
                err = hw_graph.get_qubit_properties(p).get("x_gate_error", 0.0003)
                base_success_prob *= (1.0 - err)
            elif len(qubits) == 2:
                p0 = physical_circuit.find_bit(qubits[0]).index
                p1 = physical_circuit.find_bit(qubits[1]).index
                if name == 'swap':
                    err_cx = hw_graph.graph.edges[p0, p1]["error"] if hw_graph.graph.has_edge(p0, p1) else 0.01
                    base_success_prob *= (1.0 - err_cx)**3
                else:
                    err = hw_graph.graph.edges[p0, p1]["error"] if hw_graph.graph.has_edge(p0, p1) else 0.01
                    base_success_prob *= (1.0 - err)
        for p in initial_layout.values():
            err_readout = hw_graph.get_qubit_properties(p).get("readout_error", 0.01)
            base_success_prob *= (1.0 - err_readout)

        from l2_weighted_mitigation import predict_l2_mitigated_fidelity
        # using max instead of mean to avoid hiding catastrophic failures
        l2_predicted_fidelity = predict_l2_mitigated_fidelity(
            l2_model, l2_scaler, 
            np.max(t1s), np.max(t2s), np.max(readouts), np.max(x_gates),
            base_success_prob=base_success_prob, num_qubits=num_logical
        )
    
    depth = physical_circuit.depth()
    num_swaps = physical_circuit.count_ops().get('swap', 0)
    
    p_success = 1.0
    for instruction in physical_circuit.data:
        op = instruction.operation
        qubits = instruction.qubits
        name = op.name
        
        if len(qubits) == 1:
            if name != 'rz':
                p = physical_circuit.find_bit(qubits[0]).index
                err = hw_graph.get_qubit_properties(p).get("x_gate_error", 0.0003)
                p_success *= (1.0 - err)
        elif len(qubits) == 2:
            p0 = physical_circuit.find_bit(qubits[0]).index
            p1 = physical_circuit.find_bit(qubits[1]).index
            err_cx = hw_graph.graph.edges[p0, p1]["error"] if hw_graph.graph.has_edge(p0, p1) else 0.01
            if name == 'swap':
                p_success *= (1.0 - err_cx)**3
            else:
                p_success *= (1.0 - err_cx)
                
    active_layout = initial_layout.copy()
    physical_to_logical = {p: None for p in range(hw_graph.num_qubits)}
    for l, p in active_layout.items():
        physical_to_logical[p] = l
        
    for instruction in physical_circuit.data:
        op = instruction.operation
        qubits = instruction.qubits
        if op.name == 'swap':
            p0 = physical_circuit.find_bit(qubits[0]).index
            p1 = physical_circuit.find_bit(qubits[1]).index
            l0 = physical_to_logical[p0]
            l1 = physical_to_logical[p1]
            physical_to_logical[p0] = l1
            physical_to_logical[p1] = l0
            if l0 is not None: active_layout[l0] = p1
            if l1 is not None: active_layout[l1] = p0
            
    for l in range(num_logical):
        p = active_layout[l]
        err_readout = hw_graph.get_qubit_properties(p).get("readout_error", 0.01)
        p_success *= (1.0 - err_readout)
        
    return {
        "Simulated_Fidelity": fidelity,
        "L2_Predicted_Fidelity": l2_predicted_fidelity,
        "Depth": depth,
        "SWAPs": num_swaps,
        "Analytical_Success_Prob": p_success
    }
