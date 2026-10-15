import os
import sys
import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import DensityMatrix, Statevector, Operator, partial_trace
from qiskit_aer import AerSimulator

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from audit.phase2.strict_simulator import build_strict_noisy_subsystem, validate_circuit_native_basis

def fold_native_circuit(circuit: QuantumCircuit, scale_factor: float, rng=None) -> QuantumCircuit:
    """
    Unitary folding for native hardware circuits consisting strictly of 1Q gates and native CX gates.
    For CX gates: CX is Hermitian and unitary (CX^\dagger = CX), so CX (CX^\dagger CX)^k = CX (CX CX)^k = (CX)^{2k+1}.
    """
    validate_circuit_native_basis(circuit)
    
    if np.isclose(scale_factor, 1.0) or scale_factor < 1.0:
        return circuit.copy()
        
    if rng is None:
        rng = np.random.default_rng(42)
        
    folded = QuantumCircuit(*circuit.qregs, *circuit.cregs)
    
    # Identify indices of native 2Q gates (CX)
    cx_indices = []
    for idx, inst in enumerate(circuit.data):
        if len(inst.qubits) == 2 and inst.operation.name == 'cx':
            cx_indices.append(idx)
            
    num_cx = len(cx_indices)
    if num_cx == 0:
        return circuit.copy()
        
    target_folds = int(np.round((scale_factor - 1.0) / 2.0 * num_cx))
    
    fold_counts = {idx: 0 for idx in cx_indices}
    base_fold = target_folds // num_cx
    rem = target_folds % num_cx
    for idx in cx_indices:
        fold_counts[idx] = base_fold
    if rem > 0:
        chosen = rng.choice(cx_indices, size=rem, replace=False)
        for idx in chosen:
            fold_counts[idx] += 1
            
    for idx, inst in enumerate(circuit.data):
        folded.append(inst.operation, inst.qubits, inst.clbits)
        k = fold_counts.get(idx, 0)
        for _ in range(k):
            # For CX, inverse is CX itself
            folded.append(inst.operation, inst.qubits, inst.clbits)
            folded.append(inst.operation, inst.qubits, inst.clbits)
            
    validate_circuit_native_basis(folded)
    return folded


def measure_observable_subsystem(
    physical_circuit: QuantumCircuit,
    initial_layout: dict,
    hw_graph,
    num_logical: int,
    observable_operator: Operator,
    noise_model='thermal_relaxation'
):
    """
    Simulates noisy density matrix and calculates physical expectation value <O> = Tr(\rho O)
    for a specified logical observable (e.g., Z-parity or ground-state projector).
    """
    qc_noisy, p_to_wire = build_strict_noisy_subsystem(physical_circuit, hw_graph, noise_model=noise_model)
    num_sim = qc_noisy.num_qubits
    
    # Permute final active logical qubits to wires 0...num_logical-1
    final_logical_to_physical = {}
    for inst in physical_circuit.data:
        if inst.operation.name == 'measure':
            p = physical_circuit.find_bit(inst.qubits[0]).index
            c = physical_circuit.find_bit(inst.clbits[0]).index
            if c < num_logical:
                final_logical_to_physical[c] = p
                
    if not final_logical_to_physical:
        final_logical_to_physical = initial_layout
        
    wire_locations = list(range(num_sim))
    for c in range(num_logical):
        target_p = final_logical_to_physical[c]
        target_wire = p_to_wire[target_p]
        current_loc = wire_locations.index(target_wire)
        if current_loc != c:
            qc_noisy.swap(current_loc, c)
            wire_locations[current_loc], wire_locations[c] = wire_locations[c], wire_locations[current_loc]
            
    try:
        sim = AerSimulator(method='density_matrix')
        qc_sim = qc_noisy.copy()
        qc_sim.save_density_matrix()
        res = sim.run(qc_sim).result()
        rho_full = DensityMatrix(res.data()['density_matrix'])
    except Exception:
        rho_full = DensityMatrix.from_instruction(qc_noisy)
        
    ancillas = list(range(num_logical, num_sim))
    if ancillas:
        rho_logical = partial_trace(rho_full, ancillas)
    else:
        rho_logical = rho_full
        
    exp_val = float(np.real(rho_logical.expectation_value(observable_operator)))
    return exp_val, rho_logical


def extrapolate_observable(scale_factors, observed_values, model='richardson'):
    """
    Extrapolates noisy expectation values back to zero noise scale s=0.
    """
    s = np.asarray(scale_factors, dtype=float)
    y = np.asarray(observed_values, dtype=float)
    
    if model == 'richardson':
        # Polynomial fit for scales [1, 2, 3]
        poly = np.polyfit(s, y, deg=min(2, len(s)-1))
        extrapolated = np.polyval(poly, 0.0)
    elif model == 'exponential':
        # For expectation values positive, fit log; otherwise fallback to linear
        if np.all(y > 0):
            poly = np.polyfit(s, np.log(y), deg=1)
            extrapolated = np.exp(poly[1])
        else:
            poly = np.polyfit(s, y, deg=1)
            extrapolated = np.polyval(poly, 0.0)
    else: # linear
        poly = np.polyfit(s, y, deg=1)
        extrapolated = np.polyval(poly, 0.0)
        
    return float(extrapolated)
