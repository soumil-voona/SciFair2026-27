import unittest
import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit.library import PhaseGate

import os, sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'routing')))

from routing.hardware_graph import QuantumHardwareGraph
from audit.phase2.strict_simulator import (
    validate_circuit_native_basis,
    build_strict_noisy_subsystem,
    NATIVE_BASIS_GATES
)
from audit.phase2.corrected_l1_router import CorrectedL1Router
from audit.phase2.corrected_zne import fold_native_circuit

class TestStrictCompilationAndNoise(unittest.TestCase):
    def setUp(self):
        self.hw = QuantumHardwareGraph("ibm_marrakesh")
        self.hw.load_calibration_data("data/quantum_research_dataset.csv")

    def test_unsupported_gate_rejection(self):
        """Proof that un-decomposed gates (like CP) cannot silently pass as noiseless physical gates."""
        qc = QuantumCircuit(2)
        qc.cp(np.pi / 4, 0, 1) # Non-native gate
        
        with self.assertRaises(ValueError) as ctx:
            validate_circuit_native_basis(qc)
        self.assertIn("UNSUPPORTED OPERATION DETECTED", str(ctx.exception))
        
        with self.assertRaises(ValueError) as ctx:
            build_strict_noisy_subsystem(qc, self.hw)
        self.assertIn("UNSUPPORTED OPERATION DETECTED", str(ctx.exception))

    def test_corrected_l1_router_produces_only_native_gates(self):
        """Verify that CorrectedL1Router decomposes CP and SWAP gates into native basis."""
        qc = QuantumCircuit(3)
        qc.h(0)
        qc.cp(np.pi / 2, 0, 1)
        qc.cp(np.pi / 4, 1, 2)
        
        router = CorrectedL1Router(self.hw)
        result = router.compile(qc)
        compiled_qc = result["physical_circuit"]
        
        # Must pass native basis validator
        self.assertTrue(validate_circuit_native_basis(compiled_qc))
        
        # Verify no CP or SWAP gates remain
        op_names = set(compiled_qc.count_ops().keys())
        self.assertNotIn("cp", op_names)
        self.assertNotIn("swap", op_names)
        self.assertTrue(op_names.issubset(NATIVE_BASIS_GATES))

    def test_native_unitary_folding(self):
        """Verify that folding scale s=3 triples CX count and preserves native basis."""
        qc = QuantumCircuit(2)
        qc.cx(0, 1)
        
        folded = fold_native_circuit(qc, scale_factor=3.0)
        self.assertEqual(folded.count_ops().get("cx", 0), 3)
        self.assertTrue(validate_circuit_native_basis(folded))

if __name__ == '__main__':
    unittest.main()
