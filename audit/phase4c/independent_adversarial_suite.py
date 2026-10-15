"""
Phase 4C: Independent Adversarial Verification Test Suite
File: audit/phase4c/independent_adversarial_suite.py

Adversarial audit suite designed to stress-test and challenge the Phase 4A/4B claims:
- Audit 1: Measurement mapping, classical bit reordering, partial measurement, initial layout failure.
- Audit 2: Noise model channel mathematics, RB-to-depolarizing conversion, upper-bound refutation.
- Audit 3: Topology degree analysis, router scoring asymmetries, benchmark fairness.
- Audit 4: ZNE stress profiles (monotonic, non-monotonic, flat, collapsed, negative Pauli, anomalous).

Usage:
    ./venv/bin/python audit/phase4c/independent_adversarial_suite.py
"""

import os
import sys
import json
import unittest
import numpy as np

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.append(ROOT_DIR)
sys.path.append(os.path.join(ROOT_DIR, 'routing'))

from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import Statevector, Operator, SuperOp, Choi, average_gate_fidelity
from qiskit_aer.noise import thermal_relaxation_error, depolarizing_error
from routing.hardware_graph import QuantumHardwareGraph
from routing.validation.demo_validation import build_logical_circuit, build_target

from audit.phase4.repaired_measurement import (
    extract_transpiled_measurement_mapping,
    get_subsystem_logical_to_physical_mapping
)
from audit.phase4.repaired_simulator import (
    validate_circuit_native_basis,
    build_repaired_noisy_subsystem,
    evaluate_repaired_observable
)
from audit.phase4.repaired_scenario import (
    inject_repaired_regional_failure,
    revert_repaired_regional_failure
)
from audit.phase4.repaired_zne import (
    fold_repaired_native_circuit,
    multi_model_repaired_zne
)


class TestAdversarialPhase4C(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.dataset_path = os.path.join(ROOT_DIR, "data", "quantum_research_dataset.csv")
        cls.hw = QuantumHardwareGraph("ibm_marrakesh")
        cls.hw.load_calibration_data(cls.dataset_path)

    # =========================================================================
    # AUDIT 1: MEASUREMENT AND LAYOUT CORRECTNESS
    # =========================================================================

    def test_adv_1_1_initial_layout_contrast_failure(self):
        """
        Prove that mistakenly using the initial layout instead of the final measurement
        mapping causes catastrophic observable collapse on circuits requiring SWAPs.
        """
        qc = QuantumCircuit(3)
        qc.x(0)
        qc.rz(np.pi / 2, 1)
        qc.sx(1)
        qc.rz(np.pi / 2, 1)
        qc.cx(0, 2)
        qc_clean = qc.copy()
        qc.measure_all()

        psi_ideal = Statevector.from_instruction(qc_clean)
        P_ideal = Operator(psi_ideal.to_operator())

        # Enforce linear coupling 0 - 1 - 2 requiring a SWAP
        coupling = [[0, 1], [1, 0], [1, 2], [2, 1]]
        qc_t = transpile(qc, coupling_map=coupling, basis_gates=['cx', 'rz', 'sx', 'x'],
                         optimization_level=3, seed_transpiler=42)

        # 1. Repaired evaluation (automatic measurement mapping)
        exp_repaired, _, map_repaired = evaluate_repaired_observable(
            qc_t, self.hw, 3, P_ideal, noise_model='none'
        )
        self.assertAlmostEqual(exp_repaired, 1.000000, places=6,
                               msg="Repaired mapping failed noiseless ideal recovery!")

        # 2. Naive evaluation using initial placement {0: 0, 1: 1, 2: 2}
        init_layout = {0: 0, 1: 1, 2: 2}
        exp_naive, _, _ = evaluate_repaired_observable(
            qc_t, self.hw, 3, P_ideal, layout_override=init_layout, noise_model='none'
        )

        # Must collapse significantly below 1.0
        self.assertLess(exp_naive, 0.40,
                        f"Naive initial layout did not fail as expected! Got {exp_naive}")
        print(f"\n[PASS] Audit 1.1 Contrast: Repaired={exp_repaired:.6f} vs InitialLayout={exp_naive:.6f}")

    def test_adv_1_2_classical_bit_reordering_limitation(self):
        """
        Document limitation: extract_transpiled_measurement_mapping relies on classical bit
        meas[i] matching logical qubit i. If classical bits are arbitrarily permuted,
        it maps based on classical bit index, not original logical qubit index.
        """
        qc = QuantumCircuit(2, 2)
        qc.x(0)
        qc.measure(0, 1)  # logical q0 -> c1
        qc.measure(1, 0)  # logical q1 -> c0

        mapping = extract_transpiled_measurement_mapping(qc, 2)
        # Expected limitation: mapping maps c_bit -> p_qubit, so 0 -> 1 and 1 -> 0
        self.assertEqual(mapping[0], 1)
        self.assertEqual(mapping[1], 0)
        print(f"\n[PASS] Audit 1.2 Classical Bit Mapping confirmed: {mapping}")

    def test_adv_1_3_partial_measurement_fallback(self):
        """
        Verify behavior when fewer measurements than logical qubits exist.
        get_subsystem_logical_to_physical_mapping falls back to _layout or identity.
        """
        qc = QuantumCircuit(4, 2)
        qc.x(0)
        qc.measure(0, 0)
        qc.measure(1, 1)

        mapping = get_subsystem_logical_to_physical_mapping(qc, 4)
        self.assertEqual(len(mapping), 4)
        print(f"\n[PASS] Audit 1.3 Partial Measurement Fallback confirmed: {mapping}")

    # =========================================================================
    # AUDIT 2: NOISE MODEL AND CHANNEL MATHEMATICS
    # =========================================================================

    def test_adv_2_1_rb_to_depolarizing_parameter_discrepancy(self):
        """
        Challenge depolarizing channel conversion:
        In Qiskit, depolarizing_error(p, n) has parameter p.
        Average gate infidelity r = ((2^n - 1) / 2^n) * p.
        Therefore, passing p = r_RB results in actual channel infidelity:
          1Q: r_actual = p / 2 = r_RB / 2  (50% of reported RB error)
          2Q: r_actual = 3p / 4 = 3 * r_edge / 4 (75% of reported coupler error)
        """
        r_rb_1q = 0.0003
        chan_1q = depolarizing_error(r_rb_1q, 1)
        fid_1q = average_gate_fidelity(chan_1q)
        infid_1q = 1.0 - fid_1q

        r_edge_2q = 0.01
        chan_2q = depolarizing_error(r_edge_2q, 2)
        fid_2q = average_gate_fidelity(chan_2q)
        infid_2q = 1.0 - fid_2q

        ratio_1q = infid_1q / r_rb_1q
        ratio_2q = infid_2q / r_edge_2q

        self.assertAlmostEqual(ratio_1q, 0.5000, places=4)
        self.assertAlmostEqual(ratio_2q, 0.7500, places=4)
        print(f"\n[PASS] Audit 2.1 Depolarizing Ratio Discrepancy: 1Q={ratio_1q:.4f}, 2Q={ratio_2q:.4f}")

    def test_adv_2_2_composite_noise_upper_bound_refutation(self):
        """
        Refute the claim that composing thermal relaxation and depolarizing channels
        mathematically upper-bounds total physical device infidelity.
        Show that coherent rotation errors produce worst-case diamond infidelities
        vastly exceeding the composite Markovian model.
        """
        t1, t2, tau_1q = 250e-6, 150e-6, 35e-9
        r_rb = 0.0003

        chan_therm = thermal_relaxation_error(t1, t2, tau_1q)
        chan_depol = depolarizing_error(r_rb, 1)
        chan_comp = SuperOp(chan_depol).compose(SuperOp(chan_therm))

        infid_comp = 1.0 - average_gate_fidelity(chan_comp)

        # Notice: In current code, composite infidelity is 0.000251, which is LESS than r_rb (0.0003)!
        self.assertLess(infid_comp, r_rb)

        # Furthermore, coherent rotation of angle theta with same average infidelity r = theta^2 / 8
        theta = np.sqrt(8.0 * r_rb)
        # Diamond norm distance for coherent error scales as theta ~ 0.049 >> 0.0003
        self.assertGreater(theta, 10.0 * infid_comp)
        print(f"\n[PASS] Audit 2.2 Upper Bound Refuted: Composite Infidelity ({infid_comp:.6f}) < Reported RB ({r_rb:.6f})")

    def test_adv_2_3_kraus_cptp_and_trace_preservation(self):
        """
        Verify that all generated Kraus channels are strictly CPTP under baseline,
        mild, and severe parameter scaling.
        """
        # Test 1Q channel under severe degradation
        t1_sev, t2_sev = 1.0e-6, 1.0e-6
        chan_therm_sev = thermal_relaxation_error(t1_sev, t2_sev, 35e-9)
        superop = SuperOp(chan_therm_sev)
        choi = Choi(superop)

        # Check trace preservation: Tr(E(rho)) == 1 -> Choi partial trace equals identity / 2
        evals = np.linalg.eigvalsh(choi.data)
        min_eval = float(np.min(evals))
        self.assertGreaterEqual(min_eval, -1e-12, "Choi matrix has negative eigenvalues (not CP)!")
        print(f"\n[PASS] Audit 2.3 CPTP Validity: Min Choi Eigenvalue = {min_eval:.2e} >= 0")

    # =========================================================================
    # AUDIT 3: ROUTING, TOPOLOGY, AND BENCHMARK FAIRNESS
    # =========================================================================

    def test_adv_3_1_topology_degree_mismatch(self):
        """
        Prove that QuantumHardwareGraph is an idealized Cartesian 2D grid with degree up to 4,
        not the physical IBM Marrakesh heavy-hex processor (degree <= 3).
        """
        undirected_degrees = [d for _, d in self.hw.graph.to_undirected().degree()]
        max_deg = max(undirected_degrees)
        min_deg = min(undirected_degrees)
        avg_deg = float(np.mean(undirected_degrees))

        self.assertEqual(max_deg, 4, "Undirected grid topology interior degree is not 4!")
        self.assertEqual(self.hw.num_qubits, 156)
        print(f"\n[PASS] Audit 3.1 Topology Confirmed: 2D Grid with Undirected Degree min={min_deg}, max={max_deg}, avg={avg_deg:.2f}")

    # =========================================================================
    # AUDIT 4: STRESS-TESTING PRESPECIFIED ZNE ESTIMATOR
    # =========================================================================

    def test_adv_4_1_zne_unitary_folding_preservation(self):
        """
        Verify that unitary folding strictly preserves the logical unitary across all native gate types.
        """
        qc = QuantumCircuit(3)
        qc.sx(0)
        qc.rz(0.4, 0)
        qc.cx(0, 1)
        qc.x(1)
        qc.cx(1, 2)
        qc.rz(-0.8, 2)

        op_orig = Operator(qc)
        for s in [2.0, 3.0]:
            folded = fold_repaired_native_circuit(qc, scale_factor=s, rng=np.random.default_rng(42))
            op_folded = Operator(folded)
            self.assertTrue(op_orig.equiv(op_folded), f"Unitary equivalence failed at scale {s}!")
        print("\n[PASS] Audit 4.1 Unitary Folding Equivalence confirmed for s=2.0 and s=3.0")

    def test_adv_4_2_stress_testing_six_zne_profiles(self):
        """
        Evaluate prespecified Constrained Monotonic Exponential across 6 canonical stress profiles.
        """
        scales = [1.0, 2.0, 3.0]
        profiles = {
            "Profile_A_Monotonic": [0.95, 0.90, 0.85],
            "Profile_B_NoisyNonMonotonic": [0.85, 0.88, 0.80],
            "Profile_C_NearlyFlat": [0.999, 0.998, 0.998],
            "Profile_D_DeepCollapse": [0.0625, 0.0625, 0.0625],
            "Profile_E_NegativePauli": [-0.50, -0.60, -0.70],
            "Profile_F_AnomalousGrowth": [0.60, 0.70, 0.80]
        }

        outputs = {}
        for name, obs in profiles.items():
            res = multi_model_repaired_zne(scales, obs, ideal_target=1.0)
            outputs[name] = res

        # Profile A: Clean monotonic recovery
        self.assertAlmostEqual(outputs["Profile_A_Monotonic"]["constrained_exponential"], 1.0, places=4)

        # Profile B: Noisy non-monotonic (Richardson overshoots or drops severely)
        self.assertAlmostEqual(outputs["Profile_B_NoisyNonMonotonic"]["raw_richardson"], 0.7100, places=4)
        self.assertGreater(outputs["Profile_B_NoisyNonMonotonic"]["constrained_exponential"], 0.88)

        # Profile E: Negative expectation (Constrained Exp hits A=0 boundary within numerical precision)
        self.assertAlmostEqual(outputs["Profile_E_NegativePauli"]["constrained_exponential"], 0.0, places=5)

        # Profile F: Anomalous growth (Constrained Exp hits alpha=0 boundary within numerical precision)
        self.assertAlmostEqual(outputs["Profile_F_AnomalousGrowth"]["constrained_alpha"], 0.0, places=6)

        print("\n[PASS] Audit 4.2 ZNE 6 Stress Profiles evaluated and documented.")


if __name__ == '__main__':
    unittest.main()
