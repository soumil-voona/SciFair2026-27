import os
import sys
import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit.library import CXGate, XGate, SXGate, RZGate, HGate, SGate

def fold_circuit(circuit: QuantumCircuit, scale_factor: float, rng=None) -> QuantumCircuit:
    """
    Unitary folding for Zero-Noise Extrapolation (ZNE).
    Scales the effective noise by replacing two-qubit gates G with G (G^dag G)^k.
    For non-integer scale factor s, a subset of two-qubit gates are folded such that
    the average scale factor equals s.
    
    Parameters:
        circuit (QuantumCircuit): The input quantum circuit.
        scale_factor (float): Desired noise scale factor (s >= 1.0).
        rng (np.random.Generator, optional): Random number generator for deterministic gate selection.
        
    Returns:
        QuantumCircuit: The unitarily folded circuit.
    """
    if np.isclose(scale_factor, 1.0) or scale_factor < 1.0:
        return circuit.copy()
        
    if rng is None:
        rng = np.random.default_rng(42)
        
    folded = QuantumCircuit(*circuit.qregs, *circuit.cregs)
    
    # Identify indices of 2-qubit Clifford / multi-qubit entangling gates
    two_q_indices = []
    for idx, inst in enumerate(circuit.data):
        if len(inst.qubits) == 2 and inst.operation.name not in ['barrier', 'measure']:
            two_q_indices.append(idx)
            
    num_2q = len(two_q_indices)
    if num_2q == 0:
        # If circuit has no 2-qubit gates, return original
        return circuit.copy()
        
    # Scale factor relation: s = 1 + 2 * (total_folds / num_2q)
    # => total_folds = round((s - 1) / 2 * num_2q)
    target_folds = int(np.round((scale_factor - 1.0) / 2.0 * num_2q))
    
    fold_counts = {idx: 0 for idx in two_q_indices}
    base_fold = target_folds // num_2q
    rem = target_folds % num_2q
    for idx in two_q_indices:
        fold_counts[idx] = base_fold
    if rem > 0:
        chosen = rng.choice(two_q_indices, size=rem, replace=False)
        for idx in chosen:
            fold_counts[idx] += 1
            
    for idx, inst in enumerate(circuit.data):
        folded.append(inst.operation, inst.qubits, inst.clbits)
        k = fold_counts.get(idx, 0)
        for _ in range(k):
            # Append G^\dagger followed by G
            try:
                inv_op = inst.operation.inverse()
            except Exception:
                # If direct inverse method fails on custom instruction, fallback to self-inverse or dagger
                inv_op = inst.operation
            folded.append(inv_op, inst.qubits, inst.clbits)
            folded.append(inst.operation, inst.qubits, inst.clbits)
            
    return folded


def extrapolate_zero_noise(scale_factors, expectation_values, method='exponential', is_observable=False):
    """
    Extrapolates observed noisy values back to zero noise (scale factor s = 0).
    
    Parameters:
        scale_factors (list or np.ndarray): Noise scale factors (e.g. [1.0, 2.0, 3.0]).
        expectation_values (list or np.ndarray): Measured observable or fidelity at each scale.
        method (str): 'exponential', 'linear', or 'polynomial'.
        is_observable (bool): If True, clip to [-1.0, 1.0] (Pauli expectation value); if False, clip to [0.0, 1.0] (fidelity/probability).
        
    Returns:
        float: Zero-noise mitigated estimate clipped to valid physical bounds.
    """
    s = np.asarray(scale_factors, dtype=float)
    y = np.asarray(expectation_values, dtype=float)
    
    if len(s) != len(y) or len(s) < 2:
        return float(y[0]) if len(y) > 0 else 0.0
        
    if method == 'exponential':
        # If any expectation value is non-positive, log(y) is undefined for observables.
        # Gracefully fallback to linear extrapolation for sign-indefinite observables.
        if np.any(y <= 0):
            poly = np.polyfit(s, y, deg=1)
            mitigated = np.polyval(poly, 0.0)
        else:
            safe_y = np.maximum(y, 1e-7)
            poly = np.polyfit(s, np.log(safe_y), deg=1)
            mitigated = np.exp(poly[1])
    elif method == 'polynomial' or method == 'richardson':
        deg = min(2, len(s) - 1)
        poly = np.polyfit(s, y, deg=deg)
        mitigated = np.polyval(poly, 0.0)
    else:  # 'linear'
        poly = np.polyfit(s, y, deg=1)
        mitigated = np.polyval(poly, 0.0)
        
    min_bound = -1.0 if is_observable else 0.0
    return float(np.clip(mitigated, min_bound, 1.0))
