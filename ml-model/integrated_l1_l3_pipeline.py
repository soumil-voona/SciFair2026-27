"""
End-to-End Integrated L1-L3 Compilation and Mitigation Pipeline
==============================================================
Fully integrates:
  - L1: Physical Heron architecture-accurate Coupler Router (ibm_marrakesh)
  - Next-State Model: Calibration-aware and drift-aware edge cost evaluations
  - L2/L3: Hermitian observable Zero-Noise Extrapolation (ZNE) with pulse/gate folding
"""

import os
import sys
from typing import Dict, List, Tuple, Optional
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'routing')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'ml-model')))

from qiskit import QuantumCircuit
from qiskit.quantum_info import SparsePauliOp
from qiskit_aer.noise import NoiseModel

from routing.coupler_router_production import ProductionCouplerRouter
try:
    from ml_model.production_l3_pipeline import HermitianZNEPipeline
except ImportError:
    from production_l3_pipeline import HermitianZNEPipeline

class IntegratedL1L3ProductionPipeline:
    """
    Production-grade end-to-end quantum compiler and error mitigation stack.
    """
    def __init__(
        self,
        backend_name: str = "ibm_marrakesh",
        noise_model: Optional[NoiseModel] = None,
        scale_factors: Tuple[float, ...] = (1.0, 2.0, 3.0),
        extrapolation_method: str = "polynomial"
    ):
        self.backend_name = backend_name
        self.router = ProductionCouplerRouter(backend_name=backend_name)
        self.zne = HermitianZNEPipeline(
            noise_model=noise_model,
            scale_factors=scale_factors,
            extrapolation_method=extrapolation_method
        )

    def execute_pipeline(
        self,
        circuit: QuantumCircuit,
        observable: SparsePauliOp,
        routing_mode: str = "calibration_aware",
        initial_layout: Optional[List[int]] = None,
        seed: int = 42
    ) -> Dict[str, any]:
        """
        Executes end-to-end compilation and mitigation:
        1. Routes logical circuit onto real 156-qubit heavy-hex architecture.
        2. Applies L2 unitary folding at discrete noise scales.
        3. Measures Hermitian parity expectation value.
        4. Extrapolates to the zero-noise limit s -> 0.
        """
        # Step 1: L1 Routing
        routed_circuit, meta = self.router.route_circuit(
            circuit,
            mode=routing_mode,
            initial_layout=initial_layout,
            seed=seed
        )

        # Step 2: L2/L3 Mitigation on physical circuit
        zne_res = self.zne.evaluate_observable_zne(routed_circuit, observable)

        return {
            "backend": self.backend_name,
            "routing_mode": routing_mode,
            "transpiled_depth": meta["depth"],
            "num_2q_gates": meta["num_2q_gates"],
            "ops": meta["ops"],
            "unmitigated_expectation": zne_res["unmitigated_expectation"],
            "mitigated_expectation": zne_res["mitigated_expectation"],
            "scale_factors": zne_res["scale_factors"],
            "measured_expectations": zne_res["measured_expectations"],
            "extrapolation_method": zne_res["extrapolation_method"]
        }
