import os
import sys
import unittest
import json
import re
import subprocess
import numpy as np
import pandas as pd

from analysis.forecasting_schema import (
    validate_and_deduplicate_dataset,
    TelemetrySchemaError,
    REQUIRED_METRICS
)
from analysis.forecasting_pipeline import ForecastingPipeline

class TestScientificGovernance(unittest.TestCase):
    """
    Automated Governance Test Suite for SciFair 2026-27.
    Strictly verifies:
    1. Direct execution refusal of all 7 legacy scripts without ALLOW_LEGACY_REPRODUCTION=1.
    2. Silent import of legacy modules with zero side-effects.
    3. Rejection of duplicate keys, cross-qubit predictions, split leakage, and Bell fidelity in forecasting pipeline.
    4. Circuit native basis gate enforcement (rejecting un-decomposed CP gates in hardware claims).
    5. Rejection of unscientific overreaching claims in reports ('proven no benefit', 'placement drove', etc.).
    6. Distinction between local count integrity and independent QPU provenance.
    """

    def setUp(self):
        self.repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
        self.raw_counts_path = os.path.join(
            self.repo_root,
            'audit', 'phase6_hardware', 'controlled_routing', 'raw_hardware_counts_controlled.json'
        )
        self.hardware_results_path = os.path.join(
            self.repo_root,
            'audit', 'phase6_hardware', 'controlled_routing', 'hardware_results_controlled.csv'
        )
        self.legacy_scripts = [
            'routing/hardware_graph.py',
            'ml-model/macro-regimes.py',
            'ml-model/statistical_validation.py',
            'routing/validation/grand_benchmark_l3.py',
            'routing/demo.py',
            'run_full_pipeline.py',
            'data/calibData.py'
        ]

    def test_legacy_scripts_exit_nonzero_without_override(self):
        """Proves that direct execution of every legacy script exits nonzero before processing begins."""
        env = os.environ.copy()
        env.pop("ALLOW_LEGACY_REPRODUCTION", None)
        env.pop("ALLOW_LEGACY_COLLECTION", None)

        for rel_path in self.legacy_scripts:
            abs_path = os.path.join(self.repo_root, rel_path)
            res = subprocess.run(
                [sys.executable, abs_path],
                cwd=self.repo_root,
                env=env,
                capture_output=True,
                text=True
            )
            self.assertNotEqual(
                res.returncode, 0,
                f"Quarantine breach: {rel_path} exited with code 0 instead of refusing execution!"
            )
            self.assertTrue(
                "quarantined legacy code" in res.stderr.lower() or "quarantined legacy code" in res.stdout.lower() or "deprecated" in res.stderr.lower(),
                f"Legacy refusal message missing in stderr for {rel_path}: {res.stderr}"
            )

    def test_legacy_modules_import_silently_without_execution(self):
        """Proves that importing legacy modules does not run pipelines or execute side effects."""
        sys_path_orig = list(sys.path)
        try:
            sys.path.insert(0, os.path.join(self.repo_root, 'routing'))
            sys.path.insert(0, os.path.join(self.repo_root, 'ml-model'))
            
            # Importing hardware_graph should succeed and not run pipelines
            import hardware_graph
            self.assertTrue(hasattr(hardware_graph, 'QuantumHardwareGraph'))
            
            # Importing statistical_validation should define main without running
            import statistical_validation
            self.assertTrue(hasattr(statistical_validation, 'main'))
        finally:
            sys.path = sys_path_orig

    def test_forecasting_pipeline_rejects_schema_violations(self):
        """Proves that the forecasting schema strictly rejects duplicate keys, Bell fidelity, and synthetic states."""
        # 1. Reject Bell fidelity
        df_bell = pd.DataFrame({
            "backend": ["ibm_test"], "timestamp": ["2026-10-12T00:00:00"], "qubit": [0],
            "T1": [100.0], "T2": [80.0], "readout_error": [0.01], "x_gate_error": [0.0003],
            "bell_fidelity": [0.95]
        })
        with self.assertRaises(TelemetrySchemaError):
            validate_and_deduplicate_dataset(df_bell)

        # 2. Reject synthetic Macro_State
        df_macro = pd.DataFrame({
            "backend": ["ibm_test"], "timestamp": ["2026-10-12T00:00:00"], "qubit": [0],
            "T1": [100.0], "T2": [80.0], "readout_error": [0.01], "x_gate_error": [0.0003],
            "Macro_State": [0]
        })
        with self.assertRaises(TelemetrySchemaError):
            validate_and_deduplicate_dataset(df_macro)

        # 3. Reject conflicting duplicates
        df_conflict = pd.DataFrame({
            "backend": ["ibm_test", "ibm_test"],
            "timestamp": ["2026-10-12T00:00:00", "2026-10-12T00:00:00"],
            "qubit": [0, 0],
            "T1": [100.0, 200.0],  # Conflicting physical values!
            "T2": [80.0, 80.0],
            "readout_error": [0.01, 0.01],
            "x_gate_error": [0.0003, 0.0003]
        })
        with self.assertRaises(TelemetrySchemaError):
            validate_and_deduplicate_dataset(df_conflict)

    def test_forecasting_split_and_target_leakage_safeguards(self):
        """Proves that forecasting pipeline strictly prevents lookahead, cross-qubit, and cross-backend contamination."""
        pipeline = ForecastingPipeline()
        
        # Test target generation: same-time target or cross-qubit must never happen
        test_df = pd.DataFrame({
            "backend": ["ibm_test"] * 4,
            "qubit": [0, 0, 1, 1],
            "timestamp": pd.to_datetime(["2026-10-12 01:00", "2026-10-12 02:00", "2026-10-12 01:00", "2026-10-12 02:00"]),
            "T1": [100.0, 105.0, 90.0, 92.0]
        })
        pairs = pipeline.create_longitudinal_targets(test_df, target_metric="T1", horizon=1)
        self.assertEqual(len(pairs), 2)
        for _, row in pairs.iterrows():
            self.assertGreater(row["target_timestamp"], row["current_timestamp"])
            self.assertEqual(row["backend"], "ibm_test")

    def test_prohibit_unsupported_language_in_scientific_documents(self):
        """Scans documentation and ensures overreaching causal and certainty claims are banned."""
        banned_phrases = [
            "proven no benefit",
            "placement drove the advantage",
            "causally isolated",
            "confirmed physical qpu evidence"
        ]
        
        doc_files = [
            os.path.join(self.repo_root, "SCIENTIFIC_STATUS.md"),
            os.path.join(self.repo_root, "METHODS_LIMITATIONS.md"),
            os.path.join(self.repo_root, "JUDGE_REPORT.md"),
        ]
        
        for doc in doc_files:
            self.assertTrue(os.path.exists(doc), f"Missing document: {doc}")
            with open(doc, 'r') as f:
                lines = f.readlines()
            for line_no, line in enumerate(lines, 1):
                line_lower = line.lower()
                for bp in banned_phrases:
                    # Allow only if explicitly framed as retracted or prohibited
                    if bp in line_lower and "not" not in line_lower and "retracted" not in line_lower and "banned" not in line_lower:
                        self.fail(f"Prohibited overreaching phrase '{bp}' found in {doc}:{line_no}")

    def test_circuit_basis_consistency(self):
        """Verifies that compiled QASM circuits in hardware benchmarks contain NO un-decomposed CP gates."""
        circuits_dir = os.path.join(self.repo_root, 'audit', 'phase6_hardware', 'circuits')
        if os.path.exists(circuits_dir):
            for fname in os.listdir(circuits_dir):
                if fname.endswith('.qasm'):
                    p = os.path.join(circuits_dir, fname)
                    with open(p, 'r') as f:
                        qasm = f.read()
                    self.assertNotIn("cp(", qasm, f"Un-decomposed CP gate found in hardware circuit {fname}")

    def test_distinguish_count_integrity_from_qpu_provenance(self):
        """Verifies local counts have valid shot totals but are explicitly labeled as unverified local artifacts."""
        self.assertTrue(os.path.exists(self.raw_counts_path))
        with open(self.raw_counts_path) as f:
            counts = json.load(f)
        self.assertEqual(len(counts), 36)
        for cid, bitstrings in counts.items():
            self.assertEqual(sum(bitstrings.values()), 1024)

        # Verify documentation labels it unverified local artifact
        with open(os.path.join(self.repo_root, "SCIENTIFIC_STATUS.md")) as f:
            status_text = f.read()
        self.assertIn("unverified local artifact", status_text.lower())

    def test_forecasting_pipeline_refuses_raw_dataset_with_forbidden_columns(self):
        """Proves that running analysis/forecasting_pipeline.py on raw dataset exits nonzero with schema rejection."""
        raw_csv = os.path.join(self.repo_root, "data", "quantum_research_dataset.csv")
        self.assertTrue(os.path.exists(raw_csv), "Raw dataset must exist")
        res = subprocess.run(
            [sys.executable, os.path.join(self.repo_root, "analysis", "forecasting_pipeline.py"), "--input", raw_csv],
            cwd=self.repo_root,
            capture_output=True,
            text=True
        )
        self.assertNotEqual(res.returncode, 0, "Pipeline must refuse dataset containing bell_fidelity or Macro_State")
        self.assertIn("FATAL DATA INTEGRITY ERROR", res.stderr)
        self.assertIn("migrate_legacy_telemetry.py", res.stderr)

    def test_migration_manifest_and_derived_dataset_integrity(self):
        """Verifies that the migration manifest and derived dataset exist, have valid hashes, and contain no prohibited columns."""
        manifest_path = os.path.join(self.repo_root, "data", "derived_calibrations_manifest.json")
        migrated_path = os.path.join(self.repo_root, "data", "derived_calibrations_migrated.csv")
        self.assertTrue(os.path.exists(manifest_path), "Migration manifest must exist")
        self.assertTrue(os.path.exists(migrated_path), "Migrated dataset must exist")

        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = json.load(f)

        self.assertIn("input_sha256", manifest)
        self.assertIn("output_sha256", manifest)
        self.assertEqual(manifest["dropped_columns"], ["bell_fidelity"])
        self.assertIn("scientific_disclaimer", manifest)
        self.assertIn("does not validate bell fidelity", manifest["scientific_disclaimer"].lower())
        self.assertIn("intended only", manifest["scientific_disclaimer"].lower())

        # Check migrated CSV columns
        header = pd.read_csv(migrated_path, nrows=5)
        self.assertNotIn("bell_fidelity", header.columns)
        self.assertNotIn("Macro_State", header.columns)

    def test_comprehensive_documentation_phrase_scan(self):
        """Exhaustively scans all project-facing markdown documents to ban overreaching and ungrounded certainty claims."""
        banned_phrases = [
            r"\bproven\b",
            r"\bproved\b",
            r"\bdominance proven\b",
            r"\bphysical shots\b",
            r"\breal QPU\b",
            r"confirmed status:\s*DONE",
            r"\bdriven almost entirely\b",
            r"\bplacement drove\b",
            r"\bcausally isolated\b",
            r"\bcausal evidence\b",
            r"\bno advantage\b"
        ]
        compiled = [re.compile(p, re.IGNORECASE) for p in banned_phrases]

        doc_files = [
            "README.md",
            "JUDGE_REPORT.md",
            "METHODS_LIMITATIONS.md",
            "REPRODUCTION.md",
            "lab_notebook.md",
            "SCIENTIFIC_STATUS.md",
            "POSTER_LAYOUT_ISEF.md",
            "JUDGE_DEFENSE_FAQ.md",
            "analysis/README.md",
            "analysis/benchmark_protocols.md"
        ]

        for rel_doc in doc_files:
            abs_doc = os.path.join(self.repo_root, rel_doc)
            if not os.path.exists(abs_doc):
                continue
            with open(abs_doc, "r", encoding="utf-8") as handle:
                lines = handle.readlines()
            for line_no, line in enumerate(lines, 1):
                # allow disproven or retracted contexts
                line_lower = line.lower()
                for pat in compiled:
                    if pat.search(line):
                        self.fail(f"Prohibited phrase pattern matching '{pat.pattern}' found in {rel_doc}:{line_no} -> {line.strip()}")

    def test_archival_audit_documents_are_marked(self):
        """Verifies that all internal historical audit markdown documents are explicitly labeled as archival records."""
        audit_dir = os.path.join(self.repo_root, "audit")
        self.assertTrue(os.path.exists(audit_dir))
        for root, dirs, files in os.walk(audit_dir):
            for f in files:
                if f.endswith(".md"):
                    p = os.path.join(root, f)
                    with open(p, "r", encoding="utf-8") as handle:
                        text = handle.read()
                    self.assertIn(
                        "ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS",
                        text,
                        f"Archival audit document missing mandatory provenance notice: {os.path.relpath(p, self.repo_root)}"
                    )

if __name__ == '__main__':
    unittest.main()
