import os
import sys
import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import Statevector

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'routing')))

from routing.hardware_graph import QuantumHardwareGraph
from routing.router_v2 import GraphPlacementRouterV2
try:
    from l2_zne import fold_circuit, extrapolate_zero_noise
except ImportError:
    from .l2_zne import fold_circuit, extrapolate_zero_noise
from routing.validation.simulator_validation import evaluate_circuit_metrics

class OperationalMitigationPipelineL3:
    """
    Phase L3 Integrated Mitigation Framework:
    Dynamically couples hardware-calibrated L1 topological graph placement & routing 
    with regime-aware L2 Zero-Noise Extrapolation (ZNE).
    """
    def __init__(self, hardware_graph: QuantumHardwareGraph, beta: float = 2.0, beam_width: int = 4):
        self.hw = hardware_graph
        self.beta = beta
        self.beam_width = beam_width
        self.router = GraphPlacementRouterV2(self.hw, beta=self.beta, beam_width=self.beam_width)
        
    def compile_and_route(self, logical_circuit: QuantumCircuit, use_calibration: bool = True):
        """
        Executes L1 dynamic topological routing avoiding degraded macrostate regions.
        """
        router = GraphPlacementRouterV2(self.hw, beta=self.beta, beam_width=self.beam_width)
        init_mapping = router.find_optimal_mapping(logical_circuit, use_calibration=use_calibration)
        physical_circuit, num_swaps, final_layout, history = router.route_circuit(
            logical_circuit, init_mapping, use_calibration=use_calibration
        )
        return physical_circuit, init_mapping, final_layout, num_swaps
        
    def execute_with_l3_mitigation(
        self,
        logical_circuit: QuantumCircuit,
        scale_factors=(1.0, 2.0, 3.0),
        extrapolation_method='exponential',
        noise_model='thermal_relaxation',
        use_calibration=True,
        rng=None
    ):
        """
        Runs the complete L3 end-to-end stack:
        1. Routes logical circuit with L1 Dynamic Placement Router.
        2. Applies L2 Unitary Folding at scale factors s.
        3. Simulates/measures noisy fidelity or expectation value across folded instances.
        4. Extrapolates to the zero-noise limit s -> 0.
        """
        if rng is None:
            rng = np.random.default_rng(42)
            
        physical_circuit, init_mapping, final_layout, num_swaps = self.compile_and_route(
            logical_circuit, use_calibration=use_calibration
        )
        
        # Evaluate at base scale factor s = 1.0 (unmitigated L1)
        res_base = evaluate_circuit_metrics(
            physical_circuit, init_mapping, self.hw, logical_circuit.num_qubits, logical_circuit, noise_model=noise_model
        )
        unmitigated_fidelity = res_base["Simulated_Fidelity"]
        
        # Collect values at all scale factors
        measured_fidelities = []
        for s in scale_factors:
            if np.isclose(s, 1.0):
                measured_fidelities.append(unmitigated_fidelity)
            else:
                folded_qc = fold_circuit(physical_circuit, s, rng=rng)
                res_s = evaluate_circuit_metrics(
                    folded_qc, init_mapping, self.hw, logical_circuit.num_qubits, logical_circuit, noise_model=noise_model
                )
                measured_fidelities.append(res_s["Simulated_Fidelity"])
                
        # Perform Zero-Noise Extrapolation
        mitigated_fidelity = extrapolate_zero_noise(
            scale_factors, measured_fidelities, method=extrapolation_method
        )
        
        return {
            "physical_circuit": physical_circuit,
            "initial_layout": init_mapping,
            "final_layout": final_layout,
            "num_swaps": num_swaps,
            "depth": physical_circuit.depth(),
            "unmitigated_l1_fidelity": unmitigated_fidelity,
            "mitigated_l3_fidelity": mitigated_fidelity,
            "scale_factors": list(scale_factors),
            "measured_fidelities": [float(f) for f in measured_fidelities]
        }
