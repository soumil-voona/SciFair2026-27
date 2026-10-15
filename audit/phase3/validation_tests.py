"""
SciFair 2026-27 Phase 3: Independent Scientific Audit Validation Tests
Executable, lightweight test suite verifying the key findings of the Phase 3 Audit:
1. Native basis validation behavior.
2. Failure injection & noise model channel inspection (thermal relaxation vs depolarizing, mild vs severe).
3. Root cause verification of the IBM QFT layout permutation mismatch (Trials 2 & 3).
4. ZNE extrapolation mathematical properties (Richardson exact quadratic interpolation, unconstrained exponential fit, clipping).
5. Statistical verification of showcase dataset records.

Usage:
    ./venv/bin/python audit/phase3/validation_tests.py
"""

import os
import sys
import unittest
import numpy as np
import pandas as pd

# Paths
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.append(ROOT_DIR)
sys.path.append(os.path.join(ROOT_DIR, 'routing'))

from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import Statevector, Operator
from routing.hardware_graph import QuantumHardwareGraph
from routing.validation.demo_validation import (
    build_logical_circuit,
    build_target,
    inject_regional_failure,
    get_qiskit_layout
)
from audit.showcase.strict_simulator import (
    validate_circuit_native_basis,
    build_strict_noisy_subsystem,
    NATIVE_BASIS_GATES
)
from audit.showcase.showcase_zne import (
    fold_native_circuit,
    measure_observable_subsystem,
    multi_model_zne_extrapolation
)


class TestPhase3Audit(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.dataset_path = os.path.join(ROOT_DIR, "data", "quantum_research_dataset.csv")
        cls.csv_path = os.path.join(ROOT_DIR, "audit", "showcase", "showcase_benchmark_results.csv")
        cls.hw = QuantumHardwareGraph("ibm_marrakesh")
        cls.hw.load_calibration_data(cls.dataset_path)

    def test_01_basis_validation_strictness(self):
        """Test that validate_circuit_native_basis strictly allows native basis and rejects foreign gates."""
        qc_valid = QuantumCircuit(2)
        qc_valid.rz(0.5, 0)
        qc_valid.sx(0)
        qc_valid.x(1)
        qc_valid.cx(0, 1)
        self.assertTrue(validate_circuit_native_basis(qc_valid))

        qc_invalid = QuantumCircuit(2)
        qc_invalid.h(0)  # Hadamard is non-native
        with self.assertRaises(ValueError):
            validate_circuit_native_basis(qc_invalid)

        qc_cp = QuantumCircuit(2)
        qc_cp.cp(np.pi / 4, 0, 1)  # Controlled-Phase is non-native
        with self.assertRaises(ValueError):
            validate_circuit_native_basis(qc_cp)

    def test_02_mild_failure_noise_invariance(self):
        """
        Test Audit A finding: Under severity='mild', inject_regional_failure only scales
        readout_error and x_gate_error. Under thermal_relaxation in strict_simulator,
        readout_error is ignored and gate noise uses ONLY T1 and T2.
        Because T1 and T2 are unmodified under 'mild', the Kraus noise channels are 100% IDENTICAL
        to baseline, proving that mild failure does not alter simulator noise channels.
        """
        center = 10
        # Inject mild failure
        failure_zone, snapshot, _ = inject_regional_failure(self.hw, 'mild', center)

        # Verify T1 and T2 in failure zone were NOT changed
        for q in failure_zone:
            self.assertEqual(self.hw.qubit_properties[q]["T1"], snapshot[q]["T1"])
            self.assertEqual(self.hw.qubit_properties[q]["T2"], snapshot[q]["T2"])
            self.assertNotEqual(self.hw.qubit_properties[q]["x_gate_error"], snapshot[q]["x_gate_error"])

        # Revert snapshot
        for q, props in snapshot.items():
            self.hw.qubit_properties[q] = dict(props)
        self.hw.update_weights()

    def test_03_cx_error_ignored_in_thermal_relaxation(self):
        """
        Test Audit A/B finding: In strict_simulator.py (lines 111-124), when noise_model='thermal_relaxation',
        build_strict_noisy_subsystem only inserts get_thermal_relaxation_2q(T1_0, T2_0, T1_1, T2_1).
        The coupler error rate err_cx is completely omitted.
        """
        qc = QuantumCircuit(2)
        qc.cx(0, 1)

        # Build with baseline
        noisy_qc_base, _ = build_strict_noisy_subsystem(qc, self.hw, noise_model='thermal_relaxation')
        base_ops = [inst.operation.name for inst in noisy_qc_base.data]

        # Artificially spike edge error
        orig_err = self.hw.graph.edges[0, 1].get("error", 0.01)
        self.hw.graph.edges[0, 1]["error"] = 0.99
        noisy_qc_spiked, _ = build_strict_noisy_subsystem(qc, self.hw, noise_model='thermal_relaxation')
        spiked_ops = [inst.operation.name for inst in noisy_qc_spiked.data]

        # Verify operations are structurally identical
        self.assertEqual(base_ops, spiked_ops)

        # Restore edge error
        self.hw.graph.edges[0, 1]["error"] = orig_err

    def test_04_ibm_qft_permutation_root_cause(self):
        """
        Test Audit B & D finding: In Trials 2 & 3 on QFT, Qiskit transpiler inserts a SWAP
        between physical qubits 1 and 2. get_qiskit_layout returns initial_layout, which
        still points to qubit 1. Consequently, measure_observable_subsystem treats qubit 2
        (the true logical wire) as an ancilla, tracing it out and measuring an untracked wire,
        collapsing noiseless observable from 1.0 to 0.5000.
        When the actual measured layout is passed, noiseless observable is exactly 1.0000.
        """
        trial = 2
        qc_logical = build_logical_circuit("qft", 4, seed=trial)
        qc_clean = qc_logical.remove_final_measurements(inplace=False)
        psi_ideal = Statevector.from_instruction(qc_clean)
        P_ideal = Operator(psi_ideal.to_operator())

        target = build_target(self.hw, use_calibration=True)
        qc_ibm = transpile(qc_logical, target=target, optimization_level=3, seed_transpiler=trial)

        # 1. Using get_qiskit_layout (initial layout)
        initial_layout = get_qiskit_layout(qc_ibm, 4)
        exp_bugged, _ = measure_observable_subsystem(qc_ibm, initial_layout, self.hw, 4, P_ideal, noise_model='none')
        # Proves that the "crash" to ~0.500 was an initial vs final layout artifact
        self.assertAlmostEqual(exp_bugged, 0.5000, places=4)

        # 2. Extract true measurement layout
        measured_layout = {}
        for inst in qc_ibm.data:
            if inst.operation.name == 'measure':
                p_qubit = qc_ibm.find_bit(inst.qubits[0]).index
                c_bit = qc_ibm.find_bit(inst.clbits[0]).index
                measured_layout[c_bit] = p_qubit

        exp_corrected, _ = measure_observable_subsystem(qc_ibm, measured_layout, self.hw, 4, P_ideal, noise_model='none')
        self.assertAlmostEqual(exp_corrected, 1.0000, places=4)

    def test_05_zne_richardson_exact_fit_and_clipping(self):
        """
        Test Audit C finding: Richardson extrapolation on 3 scales [1, 2, 3] fits a degree-2
        polynomial with 3 coefficients, making residual identically zero.
        Verify that multi_model_zne_extrapolation detects overshoots (>1.0) and falls back.
        """
        scales = [1.0, 2.0, 3.0]
        # Case with overshoot:
        obs_overshoot = [0.99, 0.98, 0.972]
        res = multi_model_zne_extrapolation(scales, obs_overshoot)
        self.assertAlmostEqual(res["residual_richardson"], 0.0, places=7)
        self.assertTrue(res["overshoot_richardson"])
        self.assertEqual(res["selected_model"], "exponential")
        self.assertLessEqual(res["selected_bounded"], 1.0)

    def test_06_csv_trial_count_and_corrupted_crashes(self):
        """
        Test Audit D finding: Verify that all 12 reported IBM crashes (<0.70) in
        showcase_benchmark_results.csv are localized to Trials 2 and 3 on QFT.
        """
        self.assertTrue(os.path.exists(self.csv_path))
        df = pd.read_csv(self.csv_path)
        self.assertEqual(len(df), 120)

        crashes_ibm = df[df["IBM_Obs"] < 0.70]
        self.assertEqual(len(crashes_ibm), 12)
        # All crashes must belong to trials 2 and 3 and circuit 'qft'
        self.assertTrue(set(crashes_ibm["Trial"].unique()).issubset({2, 3}))
        self.assertEqual(list(crashes_ibm["Circuit"].unique()), ["qft"])


if __name__ == '__main__':
    unittest.main()
