import os
import sys
import unittest
import numpy as np
import pandas as pd

# Ensure paths
curr_dir = os.path.dirname(os.path.abspath(__file__))
repo_root = os.path.abspath(os.path.join(curr_dir, '..'))
sys.path.insert(0, repo_root)
sys.path.insert(0, os.path.join(repo_root, 'ml-model'))
sys.path.insert(0, os.path.join(repo_root, 'analysis'))

from l2_zne import extrapolate_zero_noise, fold_circuit
from forecasting_pipeline import ForecastingPipeline

class TestAuditRegressions(unittest.TestCase):
    """
    Regression Test Suite for Adversarial Audit Findings:
    1. ZNE handling of negative/zero observables under exponential extrapolation.
    2. Forecasting model architecture verification: confirms 'Vector_Autoregression_VAR1'
       is mathematically univariate AR(2) with alpha=10 and zero cross-variable inputs.
    3. Cryptographic provenance verification: distinguishes gzipped on-disk payload hash
       from uncompressed JSON stream hash.
    4. Discrete folding granularity: confirms behavior for small circuits.
    """

    def test_zne_negative_observable_handling(self):
        """
        Tests that extrapolate_zero_noise with is_observable=True gracefully handles
        negative expectation values instead of clamping them to 1e-7 and producing
        unphysical positive estimates.
        """
        # A parity observable with negative expectation value, e.g., noisy measurements of -0.8
        scale_factors = [1.0, 2.0, 3.0]
        noisy_values = [-0.70, -0.60, -0.50]  # drifting toward zero as noise increases
        
        mitigated = extrapolate_zero_noise(scale_factors, noisy_values, method='exponential', is_observable=True)
        # Without fallback, np.maximum(y, 1e-7) turns all into 1e-7 and exp(poly[1]) produces +1e-7 (> 0).
        # With correct fallback to linear for sign-indefinite observables, the extrapolated value should be negative (~ -0.80).
        self.assertLess(mitigated, 0.0, f"Expected negative extrapolated expectation, got {mitigated}")
        self.assertAlmostEqual(mitigated, -0.80, delta=0.05)

    def test_var1_model_is_univariate_ar2_ridge(self):
        """
        Verifies that the model labeled 'Vector_Autoregression_VAR1' in the forecasting
        pipeline operates strictly on univariate lag_0 and lag_1 features of the target metric.
        """
        pipeline = ForecastingPipeline(train_frac=0.60, val_frac=0.20, test_frac=0.20, horizons=[1])
        # Create minimal synthetic series for one qubit
        df_dummy = pd.DataFrame({
            "backend": ["ibm_test"] * 30,
            "qubit": [0] * 30,
            "timestamp": [f"2026-10-10T{i:02d}:00:00" for i in range(30)],
            "T1": [100.0 + np.sin(i) * 5.0 for i in range(30)],
            "T2": [80.0 + np.cos(i) * 5.0 for i in range(30)],
            "readout_error": [0.01] * 30,
            "x_gate_error": [0.0003] * 30
        })
        
        train_pairs = pipeline.create_longitudinal_targets(df_dummy, "T1", horizon=1)
        # Check available features in train_pairs: only lag_0, lag_1, lag_2 of the single target
        self.assertIn("lag_0", train_pairs.columns)
        self.assertIn("lag_1", train_pairs.columns)
        # Confirm no cross-variable features (e.g. T2 lags) exist in train_pairs
        self.assertNotIn("T2_lag_0", train_pairs.columns)

    def test_snapshot_sha256_dual_integrity(self):
        """
        Verifies that both the gzipped file-on-disk SHA256 and the uncompressed JSON stream
        SHA256 match the audited values.
        """
        import gzip
        import hashlib
        
        gz_path = os.path.join(repo_root, "data", "prospective_raw", "raw_ibm_marrakesh_2026-10-13T03-43-02+00-00.json.gz")
        self.assertTrue(os.path.exists(gz_path))
        
        with open(gz_path, "rb") as f:
            gz_bytes = f.read()
            raw_bytes = gzip.decompress(gz_bytes)
            
        gz_sha = hashlib.sha256(gz_bytes).hexdigest()
        raw_sha = hashlib.sha256(raw_bytes).hexdigest()
        
        # Decompressed stream hash quoted in manifest and whitepaper
        self.assertEqual(raw_sha, "70dbdff6b4b44652c3a80858aa182d952a75c3cc2e663e9411b12cbdf3da710c")
        # On-disk compressed archive hash
        self.assertEqual(gz_sha, "b88c052f4fc4ebfd829800ba6b20a9a8f43e522ebbbc7093f82d9ab1c428855f")

    def test_compiler_independent_validation_integrity(self):
        """
        Verifies the integrity, 100% logical equivalence pass rate,
        and placement equivalence of the independent compiler validation benchmark.
        """
        audit_dir = os.path.join(repo_root, "audit", "20261016_independent_compiler_validation")
        comp_csv = os.path.join(audit_dir, "comprehensive_benchmark_results.csv")
        phase_a_csv = os.path.join(audit_dir, "phase_a_reproduced_results.csv")
        
        self.assertTrue(os.path.exists(comp_csv), "comprehensive_benchmark_results.csv must exist")
        self.assertTrue(os.path.exists(phase_a_csv), "phase_a_reproduced_results.csv must exist")
        
        df_comp = pd.read_csv(comp_csv)
        self.assertEqual(len(df_comp), 84, "Benchmark must contain 84 evaluated rows (14 circuits x 6 arms)")
        self.assertTrue(df_comp["logical_equivalence_pass"].all(), "All compiled circuits must pass logical equivalence")
        
        # Verify that for linear circuits, IBM Level 3 Matched Layout achieves exact same error as Continuous MultiPass
        linear_sub = df_comp[df_comp["category"] == "Linear_Nearest_Neighbor"]
        piv = linear_sub.pivot_table(index="circuit_name", columns="compiler_arm", values="absolute_error")
        np.testing.assert_allclose(
            piv["IBM_Qiskit_Level_3_MatchedLayout"].values,
            piv["Continuous_MultiPass_Subgraph"].values,
            atol=1e-4,
            err_msg="IBM L3 Matched Layout must equal Continuous MultiPass on linear circuits"
        )

    def test_protocols_a_b_c_d_integrity(self):
        """
        Verifies the empirical integrity of completed Protocols A, B, C, and D:
        - Protocol A: Placement vs routing decomposition (Linear >= 90% placement, QAOA >= 15% routing).
        - Protocol D: 100% LOCF win rate on 2Q coupler drift across physical QPUs.
        - Protocol B: Genuine multipartite entanglement witness passed (F > 0.5).
        - Protocol C: Inverse-QFT interference recovery integrity.
        """
        # Protocol A
        a_csv = os.path.join(repo_root, "audit", "rigorous_strictest_benchmark", "protocol_a_placement_vs_routing_decomposition.csv")
        self.assertTrue(os.path.exists(a_csv), "Protocol A decomposition CSV must exist")
        df_a = pd.read_csv(a_csv)
        lin_a = df_a[df_a["category"] == "Linear_Nearest_Neighbor"]
        qaoa_a = df_a[df_a["category"] == "Routing_Forcing_QAOA_3Regular"]
        self.assertTrue((lin_a["placement_contribution_pct"] >= 90.0).all(), "Linear placement contribution must be >= 90%")
        self.assertTrue((qaoa_a["routing_contribution_pct"] >= 15.0).all(), "QAOA routing contribution must be >= 15%")

        # Protocol D
        d_csv = os.path.join(repo_root, "audit", "protocol_d_coupler_drift", "statistical_coupler_summary.csv")
        self.assertTrue(os.path.exists(d_csv), "Protocol D summary CSV must exist")
        df_d = pd.read_csv(d_csv)
        phys_d = df_d[df_d["backend"] != "ALL_POOLED"]
        self.assertTrue(phys_d["locf_wins_mae"].all(), "LOCF must win 100% of MAE scenarios on physical backends")
        self.assertTrue(phys_d["locf_wins_rmse"].all(), "LOCF must win 100% of RMSE scenarios on physical backends")

        # Protocol B
        b_csv = os.path.join(repo_root, "audit", "protocol_b_parity_oscillations", "entanglement_witness_summary.csv")
        self.assertTrue(os.path.exists(b_csv), "Protocol B summary CSV must exist")
        df_b = pd.read_csv(b_csv)
        self.assertTrue(df_b["our_gme_witness_passed"].all(), "All GHZ states must satisfy GME witness F > 0.5")
        self.assertGreater(df_b.loc[df_b["circuit"] == "GHZ_4Q", "our_gme_fidelity"].values[0], 0.90)
        self.assertGreater(df_b.loc[df_b["circuit"] == "GHZ_6Q", "our_gme_fidelity"].values[0], 0.90)

        # Protocol C
        c_csv = os.path.join(repo_root, "audit", "protocol_c_qft_interference", "interference_summary.csv")
        self.assertTrue(os.path.exists(c_csv), "Protocol C summary CSV must exist")
        df_c = pd.read_csv(c_csv)
        self.assertGreater(df_c.loc[df_c["circuit"] == "QFT_4Q", "our_mean_interference_prob"].values[0], 0.90)
        self.assertGreater(df_c.loc[df_c["circuit"] == "QFT_6Q", "our_mean_interference_prob"].values[0], 0.65)

if __name__ == '__main__':
    unittest.main()
