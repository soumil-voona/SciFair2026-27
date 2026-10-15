import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import DensityMatrix, Statevector, Kraus, partial_trace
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

def run_subsystem_simulation(physical_circuit, hw_graph, noise_model='depolarizing', include_noise=True):
    """
    Simulates the physical circuit exactly as provided.
    Maps active physical qubits to simulator wires [0...N-1].
    Returns the simulated circuit and the mapping from physical qubit to simulator wire.
    """
    active_physical_qubits = set()
    for instruction in physical_circuit.data:
        for q in instruction.qubits:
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
            
            if include_noise and name != 'rz':
                props = hw_graph.get_qubit_properties(p)
                err = props.get("x_gate_error", 0.0003)
                
                if noise_model == 'thermal_relaxation':
                    t1 = props.get("T1", 50e-6)
                    t2 = props.get("T2", 50e-6)
                    noisy_physical_qc.append(get_thermal_relaxation_1q(t1, t2, 35e-9), [wire])
                else:
                    noisy_physical_qc.append(get_1q_depolarizing_channel(err), [wire])
                    
        elif len(qubits) == 2:
            p0 = physical_circuit.find_bit(qubits[0]).index
            p1 = physical_circuit.find_bit(qubits[1]).index
            w0 = p_to_wire[p0]
            w1 = p_to_wire[p1]
            
            noisy_physical_qc.append(op, [w0, w1])
            
            if include_noise:
                err_2q = hw_graph.graph.edges[p0, p1]["error"] if hw_graph.graph.has_edge(p0, p1) else 0.01
                if noise_model == 'thermal_relaxation':
                    props0 = hw_graph.get_qubit_properties(p0)
                    props1 = hw_graph.get_qubit_properties(p1)
                    err_op = get_thermal_relaxation_2q(
                        props0.get("T1", 50e-6), props0.get("T2", 50e-6),
                        props1.get("T1", 50e-6), props1.get("T2", 50e-6), 300e-9
                    )
                    num_errors = 3 if name == 'swap' else 1
                    for _ in range(num_errors):
                        noisy_physical_qc.append(err_op, [w0, w1])
                else:
                    num_errors = 3 if name == 'swap' else 1
                    for _ in range(num_errors):
                        noisy_physical_qc.append(get_2q_depolarizing_channel(err_2q), [w0, w1])
                        
    return noisy_physical_qc, p_to_wire


def evaluate_circuit_metrics(physical_circuit, initial_layout, hw_graph, num_logical, qc_ideal, l2_model=None, l2_scaler=None, noise_model='thermal_relaxation'):
    qc_ideal_clean = qc_ideal.remove_final_measurements(inplace=False)
    psi_ideal = Statevector.from_instruction(qc_ideal_clean)
    
    include_noise = (noise_model != 'none')
    qc_noisy, p_to_wire = run_subsystem_simulation(physical_circuit, hw_graph, noise_model=noise_model, include_noise=include_noise)
    num_sim_qubits = qc_noisy.num_qubits
    
    final_logical_to_physical = {}
    for inst in physical_circuit.data:
        if inst.operation.name == 'measure':
            p = physical_circuit.find_bit(inst.qubits[0]).index
            c = physical_circuit.find_bit(inst.clbits[0]).index
            if c < num_logical:
                final_logical_to_physical[c] = p
                
    if not final_logical_to_physical:
        final_logical_to_physical = initial_layout

    wire_locations = list(range(num_sim_qubits)) 
    
    for c in range(num_logical):
        target_physical = final_logical_to_physical[c]
        if target_physical not in p_to_wire:
            raise ValueError(f"Target physical {target_physical} not in simulated wires.")
            
        target_wire = p_to_wire[target_physical]
        current_loc = wire_locations.index(target_wire)
        
        if current_loc != c:
            qc_noisy.swap(current_loc, c)
            wire_locations[current_loc], wire_locations[c] = wire_locations[c], wire_locations[current_loc]
            
    try:
        from qiskit_aer import AerSimulator
        sim = AerSimulator(method='density_matrix')
        qc_sim = qc_noisy.copy()
        qc_sim.save_density_matrix()
        result = sim.run(qc_sim).result()
        rho_full = DensityMatrix(result.data()['density_matrix'])
    except ImportError:
        rho_full = DensityMatrix.from_instruction(qc_noisy)
        
    ancillas = list(range(num_logical, num_sim_qubits))
    if ancillas:
        rho_noisy = partial_trace(rho_full, ancillas)
    else:
        rho_noisy = rho_full
        
    fidelity = np.real(rho_noisy.expectation_value(psi_ideal.to_operator()))
    
    p_success = 1.0
    for instruction in physical_circuit.data:
        op = instruction.operation
        qubits = instruction.qubits
        name = op.name
        
        if len(qubits) == 1 and name != 'rz' and name != 'measure' and name != 'barrier':
            p = physical_circuit.find_bit(qubits[0]).index
            props = hw_graph.get_qubit_properties(p)
            err = props.get("x_gate_error", 0.0003)
            t1, t2 = props.get("T1", 50e-6), props.get("T2", 50e-6)
            eff_err = 1.0 - (1.0 - err) * np.exp(-35e-9 / min(t1, t2)) if noise_model == 'thermal_relaxation' else err
            p_success *= (1.0 - eff_err)
            
        elif len(qubits) == 2:
            p0 = physical_circuit.find_bit(qubits[0]).index
            p1 = physical_circuit.find_bit(qubits[1]).index
            err_cx = hw_graph.graph.edges[p0, p1]["error"] if hw_graph.graph.has_edge(p0, p1) else 0.01
            
            props0, props1 = hw_graph.get_qubit_properties(p0), hw_graph.get_qubit_properties(p1)
            t1_0, t2_0 = props0.get("T1", 50e-6), props0.get("T2", 50e-6)
            t1_1, t2_1 = props1.get("T1", 50e-6), props1.get("T2", 50e-6)
            eff_cx = 1.0 - (1.0 - err_cx) * np.exp(-300e-9 / min(t1_0, t2_0, t1_1, t2_1)) if noise_model == 'thermal_relaxation' else err_cx
            
            if name == 'swap':
                p_success *= (1.0 - eff_cx)**3
            else:
                p_success *= (1.0 - eff_cx)
                
    for c in range(num_logical):
        p = final_logical_to_physical[c]
        err_readout = hw_graph.get_qubit_properties(p).get("readout_error", 0.01)
        p_success *= (1.0 - err_readout)
        
    depth = physical_circuit.depth()
    num_swaps = physical_circuit.count_ops().get('swap', 0)
    
    return {
        "Simulated_Fidelity": fidelity,
        "L2_Predicted_Fidelity": None,
        "Depth": depth,
        "SWAPs": num_swaps,
        "Analytical_Success_Prob": p_success
    }
