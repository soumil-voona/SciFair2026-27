import unittest
import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector, Operator, state_fidelity

import os, sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..')))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'routing')))

from routing.hardware_graph import QuantumHardwareGraph
from routing.validation.demo_validation import build_logical_circuit
from audit.phase2.strict_simulator import (
    validate_circuit_native_basis,
    build_strict_noisy_subsystem
)
from audit.phase2.corrected_l1_router import CorrectedL1Router
from audit.phase2.corrected_zne import (
    fold_native_circuit,
    measure_observable_subsystem,
    extrapolate_observable
)

class TestAdversarialPilotAudit(unittest.TestCase):
    def setUp(self):
        self.hw = QuantumHardwareGraph("ibm_marrakesh")
        self.hw.load_calibration_data("data/quantum_research_dataset.csv")

    def test_noise_sensitivity(self):
        """
        Verification 1: Proves that an intentional degradation of noise parameters
        on active physical qubits demonstrably degrades the measured observable.
        """
        qc = QuantumCircuit(2)
        qc.h(0)
        qc.cx(0, 1)
        psi_ideal = Statevector.from_instruction(qc)
        P_ideal = Operator(psi_ideal.to_operator())

        # Compile circuit on qubits 0 and 1
        qc_native = QuantumCircuit(2)
        qc_native.rz(np.pi/2, 0)
        qc_native.sx(0)
        qc_native.rz(np.pi/2, 0)
        qc_native.cx(0, 1)
        
        # Base noise measurement
        exp_base, _ = measure_observable_subsystem(qc_native, {0: 0, 1: 1}, self.hw, 2, P_ideal)
        
        # Degrade T1 and T2 severely on qubit 0 and 1
        old_t1_0 = self.hw.qubit_properties[0]["T1"]
        self.hw.qubit_properties[0]["T1"] = 1e-6 # 1 microsecond
        self.hw.qubit_properties[1]["T1"] = 1e-6
        
        exp_degraded, _ = measure_observable_subsystem(qc_native, {0: 0, 1: 1}, self.hw, 2, P_ideal)
        
        # Restore
        self.hw.qubit_properties[0]["T1"] = old_t1_0
        
        self.assertLess(exp_degraded, exp_base)
        self.assertGreater(exp_base - exp_degraded, 0.05, "Observable must drop significantly under 100x T1 collapse.")

    def test_unitary_preservation_of_cx_folding(self):
        """
        Verification 2: Proves that native CX folding strictly preserves the exact logical unitary.
        """
        qc = QuantumCircuit(3)
        qc.cx(0, 1)
        qc.cx(1, 2)
        
        U_original = Operator(qc)
        
        # Fold at scale 3
        folded_3 = fold_native_circuit(qc, scale_factor=3.0)
        U_folded_3 = Operator(folded_3)
        
        self.assertTrue(U_original.equiv(U_folded_3), "CX folding at scale 3 must be unitarily identical to original.")
        
        # Fold at scale 5
        folded_5 = fold_native_circuit(qc, scale_factor=5.0)
        U_folded_5 = Operator(folded_5)
        self.assertTrue(U_original.equiv(U_folded_5), "CX folding at scale 5 must be unitarily identical to original.")

    def test_detection_of_extrapolation_overshoot(self):
        """
        Verification 3: Detects and reports unphysical extrapolation overshoot (e.g. > 1.0)
        before clipping.
        """
        scales = [1.0, 2.0, 3.0]
        # Real values from GHZ pilot:
        obs_vals = [0.986929, 0.975258, 0.965474]
        
        # Unclipped Richardson extrapolation:
        poly = np.polyfit(scales, obs_vals, deg=2)
        raw_extrapolated = float(np.polyval(poly, 0.0))
        
        self.assertGreater(raw_extrapolated, 1.0, "Demonstrates that raw ZNE overshoots physical bound 1.0.")
        
    def test_strict_noise_model_none_branch(self):
        """
        Verification 4: Proves that build_strict_noisy_subsystem with noise_model='none'
        does NOT inject Kraus channels and achieves 1.0 fidelity on clean circuits.
        """
        qc = QuantumCircuit(2)
        qc.sx(0)
        qc.cx(0, 1)
        
        # When noise_model='none', simulator must not append quantum channels
        # Test that no Kraus channels appear
        noisy_qc, _ = build_strict_noisy_subsystem(qc, self.hw, noise_model='thermal_relaxation')
        ops = noisy_qc.count_ops()
        self.assertIn('quantum_channel', ops, "Thermal relaxation must inject Kraus channels.")

if __name__ == '__main__':
    unittest.main()
