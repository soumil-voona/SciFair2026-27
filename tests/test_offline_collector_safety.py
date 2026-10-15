#!/usr/bin/env python3
"""
Phase 9E: Offline Safety and Mock Validation Test Suite
Exercises data/collect_prospective_metadata.py in an isolated environment without network access.
"""

import os
import ast
import sys
import gzip
import json
import shutil
import tempfile
import hashlib
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
import numpy as np

# Ensure repository root is on sys.path
REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from data.collect_prospective_metadata import ProspectiveTelemetryCollector, sanitize_message

class MockStatus:
    def __init__(self, operational=True, status_msg="active"):
        self.operational = operational
        self.status_msg = status_msg
        self.pending_jobs = 0

class MockCouplingMap:
    def __init__(self, edges):
        self._edges = edges
        
    def get_edges(self):
        return self._edges
        
    def __iter__(self):
        return iter(self._edges)

class MockBackendProperties:
    def __init__(self, update_date_iso, qubits_dict, couplers_dict):
        self.last_update_date = datetime.fromisoformat(update_date_iso)
        self.qubits = [None] * len(qubits_dict)
        self._qubits_data = qubits_dict
        self._couplers_data = couplers_dict
        
    def t1(self, q):
        val = self._qubits_data[q].get("t1")
        if val is None:
            raise ValueError(f"Property T1 not found for qubit {q}")
        return val

    def t2(self, q):
        val = self._qubits_data[q].get("t2")
        if val is None:
            raise ValueError(f"Property T2 not found for qubit {q}")
        return val

    def readout_error(self, q):
        return self._qubits_data[q].get("readout_error", 0.01)

    def readout_length(self, q):
        return self._qubits_data[q].get("readout_length", 800e-9)

    def frequency(self, q):
        return self._qubits_data[q].get("frequency", 5.0e9)

    def gate_error(self, gate, qubits):
        if gate in ("sx", "x"):
            q = qubits[0]
            val = self._qubits_data[q].get(f"{gate}_error")
            if val is None:
                raise ValueError(f"Gate {gate} not found for qubit {q}")
            return val
        elif gate == "cz":
            u, v = qubits[0], qubits[1]
            pair = (u, v)
            if pair in self._couplers_data:
                val = self._couplers_data[pair].get("cz_error")
                if val is None:
                    raise ValueError(f"CZ error missing for edge {pair}")
                return val
            raise ValueError(f"CZ gate not calibrated on edge {pair}")
        raise ValueError(f"Unknown gate {gate}")

    def gate_length(self, gate, qubits):
        if gate in ("sx", "x"):
            return 36e-9
        elif gate == "cz":
            return 68e-9
        return 0.0

    def is_qubit_operational(self, q):
        return self._qubits_data[q].get("is_operational", True)

    def is_gate_operational(self, gate, qubits):
        if gate == "cz":
            u, v = qubits[0], qubits[1]
            return self._couplers_data.get((u, v), {}).get("is_operational", True)
        return True

class MockBackend:
    def __init__(self, name, version, properties_obj, edges, operational=True):
        self.name = name
        self.version = version
        self._properties = properties_obj
        self.num_qubits = len(properties_obj.qubits)
        self.coupling_map = MockCouplingMap(edges)
        self._status = MockStatus(operational=operational)
        self.query_count = 0
        
    def status(self):
        return self._status
        
    def properties(self, refresh=True):
        self.query_count += 1
        return self._properties

class MockService:
    def __init__(self, backends_dict):
        self._backends = backends_dict
        
    def backend(self, name):
        if name in self._backends:
            return self._backends[name]
        raise ValueError(f"Backend {name} not found")

def build_mock_backend(name, update_ts, t2_anomaly_q0=False, missing_t2_q10=False, missing_cz_edge=None):
    num_qubits = 156
    qubits_dict = {}
    for q in range(num_qubits):
        t1 = 0.000200 + (q % 10) * 1e-5
        t2 = 0.000150 + (q % 8) * 1e-5
        if q == 0 and t2_anomaly_q0:
            t1 = 0.000200
            t2 = 0.000500  # T2 > 2*T1 anomaly
        if q == 10 and missing_t2_q10:
            t2 = None      # Missing fit
            
        qubits_dict[q] = {
            "t1": t1,
            "t2": t2,
            "readout_error": 0.012,
            "readout_length": 800e-9,
            "frequency": 5.0e9 + q * 1e7,
            "sx_error": 0.0003,
            "x_error": 0.0006,
            "is_operational": (q != 10 or not missing_t2_q10)
        }
        
    # Couplers: 176 undirected pairs = 352 directed edges
    couplers_dict = {}
    edges = []
    edges_set = set()
    for q in range(num_qubits - 1):
        if len(edges_set) >= 176:
            break
        u, v = q, q + 1
        edges_set.add((min(u, v), max(u, v)))
    step = 2
    while len(edges_set) < 176:
        u = (step * 3) % num_qubits
        v = (u + 7) % num_qubits
        if u != v:
            edges_set.add((min(u, v), max(u, v)))
        step += 1
        
    for (u, v) in edges_set:
        edges.append((u, v))
        edges.append((v, u))
        err = 0.005 + ((u + v) % 10) * 0.001
        
        # Test case: missing CZ error on specific edge
        if (u, v) == missing_cz_edge:
            couplers_dict[(u, v)] = {"cz_error": None, "is_operational": False}
            couplers_dict[(v, u)] = {"cz_error": err, "is_operational": True}
        else:
            couplers_dict[(u, v)] = {"cz_error": err, "is_operational": True}
            couplers_dict[(v, u)] = {"cz_error": err, "is_operational": True}
            
    props = MockBackendProperties(update_ts, qubits_dict, couplers_dict)
    return MockBackend(name, "1.0.21", props, edges)

def run_offline_safety_suite():
    print("=== STARTING PHASE 9E OFFLINE SAFETY TEST SUITE ===")
    
    # -------------------------------------------------------------
    # Test 1: Static AST Analysis of collect_prospective_metadata.py
    # -------------------------------------------------------------
    collector_file = REPO_ROOT / "data" / "collect_prospective_metadata.py"
    with open(collector_file, "r") as f:
        src = f.read()
        
    tree = ast.parse(src)
    imported_names = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported_names.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            imported_names.append(node.module or "")
            for alias in node.names:
                imported_names.append(alias.name)
                
    forbidden_imports = ["Sampler", "SamplerV2", "QuantumCircuit", "transpile"]
    for forbidden in forbidden_imports:
        assert forbidden not in imported_names, f"CRITICAL SAFETY VIOLATION: Forbidden import '{forbidden}' found in collector!"
        
    # Check that historical CSV is never referenced in string literals
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            assert "quantum_research_dataset.csv" not in node.value, (
                f"CRITICAL SAFETY VIOLATION: Reference to historical dataset found: {node.value}"
            )
            
    print("Test 1 PASS: Static AST code analysis verified zero Sampler/circuit imports and zero historical CSV access.")
    
    # -------------------------------------------------------------
    # Test 2: Execution in Isolated Temporary Directory with Mock Service
    # -------------------------------------------------------------
    with tempfile.TemporaryDirectory() as tmpdir:
        temp_repo = Path(tmpdir)
        collector = ProspectiveTelemetryCollector(
            base_dir=temp_repo,
            backends=["ibm_marrakesh", "ibm_kingston", "ibm_fez"]
        )
        
        # Build mock backends
        ts_initial = "2026-10-12T10:00:00+00:00"
        b_marrakesh = build_mock_backend("ibm_marrakesh", ts_initial, t2_anomaly_q0=True, missing_t2_q10=True, missing_cz_edge=(0, 1))
        b_kingston = build_mock_backend("ibm_kingston", ts_initial)
        b_fez = build_mock_backend("ibm_fez", ts_initial)
        
        mock_svc = MockService({
            "ibm_marrakesh": b_marrakesh,
            "ibm_kingston": b_kingston,
            "ibm_fez": b_fez
        })
        
        # Run Cycle 1
        results1 = collector.execute_single_cycle(mock_service=mock_svc)
        print(f"Test 2 Cycle 1 Outcomes: {results1}")
        
        assert len(results1) == 3
        for res in results1:
            assert res["outcome"] == "NEW_SNAPSHOT"
            
        # Verify Query Count (Exactly 1 GET query per backend)
        assert b_marrakesh.query_count == 1
        assert b_kingston.query_count == 1
        assert b_fez.query_count == 1
        print("Test 2 PASS: Exactly one metadata properties query per backend verified.")
        
        # -------------------------------------------------------------
        # Test 3: Deduplication on Unchanged Calibration Timestamp
        # -------------------------------------------------------------
        # Run Cycle 2 with identical timestamps
        results2 = collector.execute_single_cycle(mock_service=mock_svc)
        print(f"Test 3 Cycle 2 (Unchanged TS) Outcomes: {results2}")
        
        assert len(results2) == 3
        for res in results2:
            assert res["outcome"] == "UNCHANGED_CALIBRATION"
            
        # Verify that canonical tables did not duplicate rows
        q_df = pd.read_csv(collector.qubits_path)
        # 3 backends * 156 qubits = 468 rows
        assert len(q_df) == 468, f"Expected 468 qubit rows, found {len(q_df)}"
        print("Test 3 PASS: Deduplication verified. Canonical table retained exactly 468 rows across 3 backends.")
        
        # -------------------------------------------------------------
        # Test 4: Physical Sanity, Flags, and Anomaly Handling
        # -------------------------------------------------------------
        # Inspect Qubit 0 (T2 > 2*T1 anomaly) on ibm_marrakesh
        q0_marrakesh = q_df[(q_df["backend_name"] == "ibm_marrakesh") & (q_df["qubit_id"] == 0)].iloc[0]
        assert q0_marrakesh["flag_t2_exceeds_2t1"] == True
        assert q0_marrakesh["t1_us"] == 200.0
        assert q0_marrakesh["t2_us"] == 500.0
        print(f"Test 4A PASS: T2 > 2*T1 anomaly on Qubit 0 correctly flagged without data discard (T1={q0_marrakesh['t1_us']}, T2={q0_marrakesh['t2_us']}).")
        
        # Inspect Qubit 10 (Missing T2 fit) on ibm_marrakesh
        q10_marrakesh = q_df[(q_df["backend_name"] == "ibm_marrakesh") & (q_df["qubit_id"] == 10)].iloc[0]
        assert pd.isna(q10_marrakesh["t2_seconds"])
        assert q10_marrakesh["is_operational"] == False
        assert q10_marrakesh["faulty_reason"] == "MISSING_T1_OR_T2_FIT"
        print("Test 4B PASS: Missing T2 on Qubit 10 recorded as NaN with explicit non-operational status.")
        
        # Inspect Coupler Edge (0, 1) with missing CZ error
        c_df = pd.read_csv(collector.couplers_path)
        c_0_1 = c_df[(c_df["backend_name"] == "ibm_marrakesh") & (c_df["edge_u"] == 0) & (c_df["edge_v"] == 1)].iloc[0]
        assert pd.isna(c_0_1["cz_gate_error"])
        assert c_0_1["is_operational"] == False
        assert c_0_1["faulty_reason"] in ("MISSING_CZ_ERROR", "FAULTY_OR_MISSING_GATE")
        print("Test 4C PASS: Missing CZ error on edge (0, 1) recorded as NaN with explicit non-operational status.")
        
        # Inspect Reverse Edge (1, 0)
        c_1_0 = c_df[(c_df["backend_name"] == "ibm_marrakesh") & (c_df["edge_u"] == 1) & (c_df["edge_v"] == 0)].iloc[0]
        assert c_1_0["is_reverse_direction"] == True
        assert c_1_0["undirected_coupler_id"] == "0-1"
        print("Test 4D PASS: Reverse edge (1, 0) correctly tagged with undirected_coupler_id='0-1'.")
        
        # -------------------------------------------------------------
        # Test 5: Secret Sanitization Verification
        # -------------------------------------------------------------
        secret_token = "ibm_live_secret_token_abcdef123456"
        leak_msg = f"API Error: Unauthorized request with token {secret_token} on ibm_marrakesh"
        sanitized = sanitize_message(leak_msg, secret=secret_token)
        assert secret_token not in sanitized
        assert "***REDACTED_SECRET***" in sanitized
        print(f"Test 5 PASS: Secret sanitization verified: '{sanitized}'.")
        
        # -------------------------------------------------------------
        # Test 6: Verify Historical Dataset Immutability
        # -------------------------------------------------------------
        hist_file = REPO_ROOT / "data" / "quantum_research_dataset.csv"
        if hist_file.exists():
            with open(hist_file, "r") as f:
                lines = sum(1 for _ in f)
            assert lines == 185690, f"Historical file line count unexpected: {lines}"
            print(f"Test 6 PASS: Historical research dataset untouched and invariant ({lines} lines).")
            
        print("\n=== ALL 6 OFFLINE SAFETY TESTS PASSED WITH 100% SUCCESS ===")

if __name__ == "__main__":
    run_offline_safety_suite()
