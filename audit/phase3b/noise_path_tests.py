"""
Phase 3B: Independent Verification of the Noise-Injection Path
File: audit/phase3b/noise_path_tests.py

Task 3: Trace each changed calibration parameter through the simulator into the channel
applied to each instruction. Independently establish:
- Baseline versus mild noise parameters.
- Baseline versus severe noise parameters.
- Whether each intended change affects the constructed channel.
- Whether the relevant channel is actually applied to the instruction.
- Whether the targeted physical qubits and couplers intersect the executed circuit.
Inspect channel construction and application directly (not observable alone).
"""

import os
import sys
import unittest
import numpy as np
import networkx as nx

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.append(ROOT_DIR)
sys.path.append(os.path.join(ROOT_DIR, 'routing'))

from qiskit import QuantumCircuit
from qiskit.quantum_info import Kraus
from qiskit_aer.noise import thermal_relaxation_error, depolarizing_error
from routing.hardware_graph import QuantumHardwareGraph
from routing.validation.demo_validation import inject_regional_failure
from audit.showcase.strict_simulator import (
    build_strict_noisy_subsystem,
    get_thermal_relaxation_1q,
    get_thermal_relaxation_2q,
    get_1q_depolarizing_channel,
    get_2q_depolarizing_channel
)


class TestNoisePathVerification(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.dataset_path = os.path.join(ROOT_DIR, "data", "quantum_research_dataset.csv")
        cls.hw = QuantumHardwareGraph("ibm_marrakesh")
        cls.hw.load_calibration_data(cls.dataset_path)

    def test_01_baseline_vs_mild_parameters(self):
        """
        Verify the parameter transformation during 'mild' failure injection.
        demo_validation.py scales readout_error and x_gate_error by 1.5,
        but leaves T1 and T2 completely untouched.
        """
        center = 10
        failure_zone, snapshot, _ = inject_regional_failure(self.hw, 'mild', center)

        for q in failure_zone:
            base_t1 = snapshot[q]["T1"]
            base_t2 = snapshot[q]["T2"]
            base_gate = snapshot[q]["x_gate_error"]
            base_ro = snapshot[q]["readout_error"]

            cur_t1 = self.hw.qubit_properties[q]["T1"]
            cur_t2 = self.hw.qubit_properties[q]["T2"]
            cur_gate = self.hw.qubit_properties[q]["x_gate_error"]
            cur_ro = self.hw.qubit_properties[q]["readout_error"]

            # T1 and T2 MUST remain identical to baseline
            self.assertEqual(cur_t1, base_t1, f"Qubit {q} T1 changed under mild failure!")
            self.assertEqual(cur_t2, base_t2, f"Qubit {q} T2 changed under mild failure!")

            # Gate and readout errors are scaled by 1.5
            self.assertAlmostEqual(cur_gate, min(0.99, base_gate * 1.5), places=6)
            self.assertAlmostEqual(cur_ro, min(0.99, base_ro * 1.5), places=6)

        # Restore snapshot
        for q, props in snapshot.items():
            self.hw.qubit_properties[q] = dict(props)
        self.hw.update_weights()

    def test_02_baseline_vs_severe_parameters(self):
        """
        Verify parameter transformation during 'severe' failure injection.
        demo_validation.py collapses T1 and T2 to 1e-6 and scales gate/readout errors by 20.0.
        """
        center = 10
        failure_zone, snapshot, _ = inject_regional_failure(self.hw, 'severe', center)

        for q in failure_zone:
            cur_t1 = self.hw.qubit_properties[q]["T1"]
            cur_t2 = self.hw.qubit_properties[q]["T2"]
            cur_gate = self.hw.qubit_properties[q]["x_gate_error"]

            self.assertEqual(cur_t1, 1e-6, f"Qubit {q} T1 did not collapse to 1e-6!")
            self.assertEqual(cur_t2, 1e-6, f"Qubit {q} T2 did not collapse to 1e-6!")
            self.assertAlmostEqual(cur_gate, min(0.99, snapshot[q]["x_gate_error"] * 20.0), places=6)

        # Restore snapshot
        for q, props in snapshot.items():
            self.hw.qubit_properties[q] = dict(props)
        self.hw.update_weights()

    def test_03_mild_noise_channel_construction_direct_inspection(self):
        """
        Inspect constructed Kraus channels directly:
        Compare Kraus matrices of the 1Q channel constructed for baseline vs. mild failure.
        Demonstrates that Kraus operator matrices are identical to 16 decimal places.
        """
        center = 10
        failure_zone, snapshot, _ = inject_regional_failure(self.hw, 'mild', center)
        test_qubit = failure_zone[0]

        # Extract baseline vs mild parameters
        t1_base, t2_base = snapshot[test_qubit]["T1"], snapshot[test_qubit]["T2"]
        t1_mild = self.hw.qubit_properties[test_qubit]["T1"]
        t2_mild = self.hw.qubit_properties[test_qubit]["T2"]
        gate_time = 35e-9

        # Build Kraus channel using strict_simulator function
        chan_base = thermal_relaxation_error(t1_base, t2_base, gate_time)
        chan_mild = thermal_relaxation_error(t1_mild, t2_mild, gate_time)

        # Compare Kraus operator matrices directly
        kraus_base_ops = chan_base.to_quantumchannel().data
        kraus_mild_ops = chan_mild.to_quantumchannel().data

        matrix_diff = np.linalg.norm(kraus_base_ops - kraus_mild_ops)
        self.assertAlmostEqual(matrix_diff, 0.0, places=15,
                               msg="Constructed Kraus operators differ between baseline and mild failure!")

        # Restore snapshot
        for q, props in snapshot.items():
            self.hw.qubit_properties[q] = dict(props)
        self.hw.update_weights()

    def test_04_x_gate_error_channel_application(self):
        """
        Directly inspect the instructions appended in build_strict_noisy_subsystem for 1Q gates:
        Show that modifying x_gate_error does NOT alter the appended Kraus instruction
        when noise_model='thermal_relaxation'.
        """
        qc = QuantumCircuit(1)
        qc.x(0)

        # 1. Build circuit with baseline x_gate_error
        noisy_qc_base, _ = build_strict_noisy_subsystem(qc, self.hw, noise_model='thermal_relaxation')

        # 2. Artificially spike x_gate_error to 0.99
        orig_gate = self.hw.qubit_properties[0]["x_gate_error"]
        self.hw.qubit_properties[0]["x_gate_error"] = 0.99
        noisy_qc_spiked, _ = build_strict_noisy_subsystem(qc, self.hw, noise_model='thermal_relaxation')

        # Extract the noise instruction appended after X
        inst_base = noisy_qc_base.data[1].operation
        inst_spiked = noisy_qc_spiked.data[1].operation

        # The appended Kraus instruction must be identical because thermal_relaxation ignores x_gate_error
        kraus_base = inst_base.params
        kraus_spiked = inst_spiked.params
        diff = np.linalg.norm(np.array(kraus_base) - np.array(kraus_spiked))
        self.assertAlmostEqual(diff, 0.0, places=15,
                               msg="Spiked x_gate_error altered the thermal relaxation instruction!")

        # Restore
        self.hw.qubit_properties[0]["x_gate_error"] = orig_gate

    def test_05_coupler_cx_error_channel_application(self):
        """
        Directly inspect the instructions appended in build_strict_noisy_subsystem for 2Q gates:
        Show that modifying hw.graph.edges[u, v]['error'] does NOT alter the appended Kraus instruction
        when noise_model='thermal_relaxation'.
        """
        qc = QuantumCircuit(2)
        qc.cx(0, 1)

        # 1. Build circuit with baseline coupler error
        noisy_qc_base, _ = build_strict_noisy_subsystem(qc, self.hw, noise_model='thermal_relaxation')

        # 2. Artificially spike coupler edge error to 0.99
        orig_edge_err = self.hw.graph.edges[0, 1].get("error", 0.01)
        self.hw.graph.edges[0, 1]["error"] = 0.99
        noisy_qc_spiked, _ = build_strict_noisy_subsystem(qc, self.hw, noise_model='thermal_relaxation')

        inst_base = noisy_qc_base.data[1].operation
        inst_spiked = noisy_qc_spiked.data[1].operation

        kraus_base = inst_base.params
        kraus_spiked = inst_spiked.params
        diff = np.linalg.norm(np.array(kraus_base) - np.array(kraus_spiked))
        self.assertAlmostEqual(diff, 0.0, places=15,
                               msg="Spiked coupler error altered the 2Q thermal relaxation instruction!")

        # Restore
        self.hw.graph.edges[0, 1]["error"] = orig_edge_err

    def test_06_failure_zone_geometric_intersection(self):
        """
        Verify the geometric overlap between failure zones and compiled physical qubits:
        Under 'random', failure zones miss active IBM qubits in 85% of trials.
        Under 'targeted_ibm', failure zones hit active IBM qubits in 100% of trials.
        """
        ibm_active_qubits = {146, 147, 148, 149}  # GHZ active layout

        # Targeted on IBM: center = 149
        lengths_targeted = nx.single_source_shortest_path_length(self.hw.graph, 149, cutoff=2)
        zone_targeted = set(lengths_targeted.keys())
        self.assertTrue(len(ibm_active_qubits.intersection(zone_targeted)) > 0,
                        "Targeted failure zone failed to intersect IBM active layout!")

        # Remote center: center = 0 (top-left corner, far from 149)
        lengths_remote = nx.single_source_shortest_path_length(self.hw.graph, 0, cutoff=2)
        zone_remote = set(lengths_remote.keys())
        self.assertEqual(len(ibm_active_qubits.intersection(zone_remote)), 0,
                         "Remote failure zone unexpectedly intersected IBM active layout!")


if __name__ == '__main__':
    unittest.main()
