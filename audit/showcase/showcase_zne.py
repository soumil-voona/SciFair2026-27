import os
import sys
import numpy as np
from scipy.optimize import curve_fit
from qiskit import QuantumCircuit
from qiskit.quantum_info import DensityMatrix, Statevector, Operator, partial_trace
from qiskit_aer import AerSimulator

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from audit.showcase.strict_simulator import build_strict_noisy_subsystem, validate_circuit_native_basis

def _exp_decay(s, A, alpha):
    return A * np.exp(-alpha * s)

def fold_native_circuit(circuit: QuantumCircuit, scale_factor: float, rng=None, return_scale_proxy: bool = False):
    """
    Unitary folding for native hardware circuits consisting strictly of 1Q gates and native CX gates.
    For CX gates: CX is self-inverse (CX^\dagger = CX), so CX (CX^\dagger CX)^k = (CX)^{2k+1}.
    Preserves logical unitary equivalence: U_folded == U.
    Returns:
      folded QuantumCircuit, or (folded, realized_scale_proxy) if return_scale_proxy=True.
    """
    validate_circuit_native_basis(circuit)
    
    # Identify indices of native 2Q gates (CX)
    cx_indices = []
    for idx, inst in enumerate(circuit.data):
        if len(inst.qubits) == 2 and inst.operation.name == 'cx':
            cx_indices.append(idx)
            
    num_cx = len(cx_indices)
    if num_cx == 0 or np.isclose(scale_factor, 1.0) or scale_factor < 1.0:
        folded = circuit.copy()
        return (folded, 1.0) if return_scale_proxy else folded
        
    if rng is None:
        rng = np.random.default_rng(42)
        
    folded = QuantumCircuit(*circuit.qregs, *circuit.cregs)
    target_folds = int(np.round((scale_factor - 1.0) / 2.0 * num_cx))
    if scale_factor >= 1.5 and target_folds == 0 and num_cx > 0:
        target_folds = 1
    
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
    
    # Compute realized noise scale proxy based on actual CX count ratio
    actual_cx = num_cx + 2 * target_folds
    realized_scale = float(actual_cx / num_cx) if num_cx > 0 else 1.0
    
    return (folded, realized_scale) if return_scale_proxy else folded


def measure_observable_subsystem(
    physical_circuit: QuantumCircuit,
    layout: dict,
    hw_graph,
    num_logical: int,
    observable_operator: Operator,
    noise_model='composite'
):
    """
    Simulates noisy density matrix and calculates physical expectation value <O> = Tr(rho O)
    for a specified logical observable (e.g., target projector or parity).
    Properly permutes wires to match logical qubit ordering [0...num_logical-1].
    Fails visibly on simulator errors rather than silently substituting noiseless states.
    """
    qc_noisy, p_to_wire = build_strict_noisy_subsystem(physical_circuit, hw_graph, layout=layout, noise_model=noise_model)
    num_sim = qc_noisy.num_qubits
    
    # Wire locations tracking
    wire_locations = list(range(num_sim))
    for logical_idx in range(num_logical):
        target_p = layout[logical_idx]
        target_wire = p_to_wire[target_p]
        curr_loc = wire_locations.index(target_wire)
        if curr_loc != logical_idx:
            qc_noisy.swap(curr_loc, logical_idx)
            wire_locations[curr_loc], wire_locations[logical_idx] = wire_locations[logical_idx], wire_locations[curr_loc]
            
    sim = AerSimulator(method='density_matrix')
    qc_sim = qc_noisy.copy()
    qc_sim.save_density_matrix()
    res = sim.run(qc_sim).result()
    if not res.success:
        raise RuntimeError(f"AerSimulator density matrix simulation failed: {res.status}")
    rho_full = DensityMatrix(res.data()['density_matrix'])
        
    ancillas = list(range(num_logical, num_sim))
    if ancillas:
        rho_logical = partial_trace(rho_full, ancillas)
    else:
        rho_logical = rho_full
        
    exp_val = float(np.real(rho_logical.expectation_value(observable_operator)))
    return exp_val, rho_logical


def multi_model_zne_extrapolation(scale_factors, observed_values):
    """
    Implements Phase 4B Prespecified Zero-Noise Extrapolation:
      1. Primary Estimator: Constrained Monotonic Exponential E(s) = A * exp(-alpha * s)
         strictly bounded to 0.0 <= A <= 1.0 and alpha >= 0.0 via scipy.optimize.curve_fit.
      2. No hybrid model switching based on overshoot.
      3. No silent clipping (all raw outputs preserved).
      4. Tracks fit convergence, parameters, MSE residuals, and unconstrained comparator models.
    """
    s = np.asarray(scale_factors, dtype=float)
    y = np.asarray(observed_values, dtype=float)
    
    # Model 1: Unconstrained Linear Extrapolation (deg=1)
    p_lin = np.polyfit(s, y, deg=1)
    y_lin_raw = float(np.polyval(p_lin, 0.0))
    res_lin = float(np.mean((np.polyval(p_lin, s) - y)**2))
    overshoot_lin = (y_lin_raw > 1.0 or y_lin_raw < 0.0)
    
    # Model 2: Unconstrained Richardson Extrapolation (deg=2)
    p_rich = np.polyfit(s, y, deg=min(2, len(s)-1))
    y_rich_raw = float(np.polyval(p_rich, 0.0))
    res_rich = float(np.mean((np.polyval(p_rich, s) - y)**2))
    overshoot_rich = (y_rich_raw > 1.0 or y_rich_raw < 0.0)
    
    # Model 3: Prespecified Primary Estimator: Constrained Monotonic Exponential Fit
    # E(s) = A * exp(-alpha * s), with 0.0 <= A <= 1.0 and alpha >= 0.0
    fit_converged = False
    try:
        p0 = [min(1.0, max(0.01, float(y[0]))), 0.1]
        bounds = ([0.0, 0.0], [1.0, 50.0])
        popt, _ = curve_fit(_exp_decay, s, y, p0=p0, bounds=bounds, maxfev=2000)
        A_fit = float(popt[0])
        alpha_fit = float(popt[1])
        res_exp = float(np.mean((_exp_decay(s, *popt) - y)**2))
        fit_converged = True
        fit_status = "CONVERGED"
        primary_estimate = A_fit
    except Exception as e:
        A_fit = None
        alpha_fit = None
        res_exp = None
        fit_converged = False
        fit_status = f"FAILED: {str(e)}"
        # Under prespecified protocol, do not substitute another estimator on fit failure
        primary_estimate = None
        
    return {
        "scale_factors": list(s),
        "observed_values": list(y),
        "primary_model": "constrained_exponential",
        "primary_estimate": primary_estimate,
        "primary_alpha": alpha_fit,
        "primary_residual": res_exp,
        "fit_converged": fit_converged,
        "fit_status": fit_status,
        "raw_richardson": y_rich_raw,
        "residual_richardson": res_rich,
        "overshoot_richardson": overshoot_rich,
        "raw_linear": y_lin_raw,
        "residual_linear": res_lin,
        "overshoot_linear": overshoot_lin,
        # Backward compatibility aliases for existing consumers
        "selected_model": "constrained_exponential" if fit_converged else "fit_failed",
        "selected_bounded": primary_estimate,
        "raw_exponential": A_fit
    }

