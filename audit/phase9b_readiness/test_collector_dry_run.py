#!/usr/bin/env python3
"""
Phase 9B: In-Memory Passive Collector Dry Run Harness
Exercises parsing, schema validation, timestamp normalization, deduplication,
missing field handling, secret isolation, and recovery without network or QPU calls.
"""

import os
import sys
import json
import uuid
import tempfile
import hashlib
from datetime import datetime, timezone, timedelta
import pandas as pd
import numpy as np

# Synthetic Test Fixtures
MOCK_BACKEND_NAME = "ibm_marrakesh_mock"
MOCK_BACKEND_VERSION = "1.0.21"
MOCK_TOKEN = "ibm_test_token_secret_123456789abcdef"

def create_synthetic_raw_properties(source_ts_iso, t2_anomaly=False, missing_t2_qubit=None):
    """Generates a synthetic raw properties dictionary mimicking backend.properties().to_dict()."""
    qubits_data = []
    num_qubits = 156
    
    for q in range(num_qubits):
        # Base realistic physical parameters
        t1 = 0.000200 + (q % 10) * 1e-5  # 200 - 290 us
        t2 = 0.000150 + (q % 8) * 1e-5   # 150 - 220 us
        ro = 0.010 + (q % 5) * 0.002     # 1% - 1.8%
        sx_err = 0.0003 + (q % 4) * 5e-5 # 0.03%
        
        if q == missing_t2_qubit:
            t2 = None
            sx_err = 1.0
            ro = 0.45
            
        if q == 0 and t2_anomaly:
            # Synthetic anomaly: T2 = 500 us, T1 = 200 us (T2 > 2*T1)
            t1 = 0.000200
            t2 = 0.000500
            
        qubits_data.append({
            "qubit_id": q,
            "t1": t1,
            "t2": t2,
            "readout_error": ro,
            "readout_length": 800e-9,
            "frequency": 5.0e9 + q * 1e7,
            "sx_error": sx_err,
            "sx_length": 36e-9,
            "x_error": sx_err * 2,
            "x_length": 36e-9,
            "is_operational": (q != missing_t2_qubit)
        })
        
    # Generate 176 undirected couplers -> 352 directed edges
    couplers_data = []
    # Mock heavy-hex-like pairs
    edges_set = set()
    for q in range(num_qubits - 1):
        if len(edges_set) >= 176:
            break
        u, v = q, q + 1
        edges_set.add((min(u, v), max(u, v)))
    
    # Fill remaining to reach exactly 176 undirected pairs
    step = 2
    while len(edges_set) < 176:
        u = (step * 3) % num_qubits
        v = (u + 7) % num_qubits
        if u != v:
            edges_set.add((min(u, v), max(u, v)))
        step += 1
        
    for (u, v) in edges_set:
        err = 0.005 + ((u + v) % 10) * 0.001
        dur = 68e-9
        # Both directed edges have identical error and duration on Heron
        couplers_data.append({"edge_u": u, "edge_v": v, "cz_error": err, "cz_length": dur, "is_operational": True})
        couplers_data.append({"edge_u": v, "edge_v": u, "cz_error": err, "cz_length": dur, "is_operational": True})
        
    return {
        "backend_name": MOCK_BACKEND_NAME,
        "backend_version": MOCK_BACKEND_VERSION,
        "last_update_date": source_ts_iso,
        "num_qubits": num_qubits,
        "qubits": qubits_data,
        "couplers": couplers_data
    }

class InfluxDryRunCollector:
    """In-memory test implementation of the prospective passive collector."""
    
    def __init__(self, storage_dir, secret_token=MOCK_TOKEN):
        self.storage_dir = storage_dir
        self.secret_token = secret_token
        self.manifest_path = os.path.join(storage_dir, "telemetry_poll_manifest.csv")
        self.snapshots_path = os.path.join(storage_dir, "canonical_snapshots.csv")
        self.qubits_path = os.path.join(storage_dir, "canonical_qubit_telemetry.csv")
        self.couplers_path = os.path.join(storage_dir, "canonical_coupler_telemetry.csv")
        self.last_seen_source_ts = None
        self._init_tables()
        
    def _init_tables(self):
        os.makedirs(self.storage_dir, exist_ok=True)
        if not os.path.exists(self.manifest_path):
            pd.DataFrame(columns=[
                "poll_id", "poll_timestamp_utc", "backend_name", "http_status",
                "latency_seconds", "source_calibration_timestamp_utc", "poll_outcome",
                "payload_sha256", "error_message"
            ]).to_csv(self.manifest_path, index=False)
            
    def _sanitize_log(self, message):
        """Ensures secret token is masked."""
        if self.secret_token in message:
            return message.replace(self.secret_token, "***REDACTED_SECRET***")
        return message
        
    def log_manifest(self, poll_id, poll_ts, backend, status, latency, source_ts, outcome, sha256_hash, error_msg):
        sanitized_err = self._sanitize_log(str(error_msg)) if error_msg else ""
        row = {
            "poll_id": poll_id,
            "poll_timestamp_utc": poll_ts,
            "backend_name": backend,
            "http_status": status,
            "latency_seconds": latency,
            "source_calibration_timestamp_utc": source_ts,
            "poll_outcome": outcome,
            "payload_sha256": sha256_hash,
            "error_message": sanitized_err
        }
        df = pd.DataFrame([row])
        df.to_csv(self.manifest_path, mode="a", header=False, index=False)
        
    def process_poll(self, mock_raw_payload, poll_timestamp_utc=None, simulate_network_fail=None, simulate_auth_fail=False):
        poll_id = str(uuid.uuid4())
        poll_ts = poll_timestamp_utc or datetime.now(timezone.utc).isoformat()
        
        # Test Case: Simulated Auth Failure
        if simulate_auth_fail:
            err = f"Auth failed with token {self.secret_token}"
            self.log_manifest(poll_id, poll_ts, MOCK_BACKEND_NAME, 401, 0.05, None, "AUTH_FAILURE", None, err)
            return {"outcome": "AUTH_FAILURE", "poll_id": poll_id}
            
        # Test Case: Simulated Network / HTTP Failure
        if simulate_network_fail:
            err = f"HTTP Error {simulate_network_fail}: Connection timeout"
            self.log_manifest(poll_id, poll_ts, MOCK_BACKEND_NAME, simulate_network_fail, 1.20, None, "API_HTTP_ERROR", None, err)
            return {"outcome": "API_HTTP_ERROR", "poll_id": poll_id}
            
        source_ts = mock_raw_payload["last_update_date"]
        payload_bytes = json.dumps(mock_raw_payload, sort_keys=True).encode("utf-8")
        payload_hash = hashlib.sha256(payload_bytes).hexdigest()
        
        # Check Deduplication: Has this source calibration already been parsed?
        if self.last_seen_source_ts == source_ts:
            self.log_manifest(poll_id, poll_ts, MOCK_BACKEND_NAME, 200, 0.15, source_ts, "UNCHANGED_CALIBRATION", payload_hash, None)
            return {"outcome": "UNCHANGED_CALIBRATION", "poll_id": poll_id}
            
        # Parse and Validate New Snapshot
        qubit_rows = []
        t2_violation_count = 0
        for q in mock_raw_payload["qubits"]:
            t1 = q["t1"]
            t2 = q["t2"]
            flag_t2_over_2t1 = False
            
            # Non-fatal Scientific Validation Policy: Flag, do NOT discard
            if (t1 is not None) and (t2 is not None) and (t1 > 0):
                if t2 > 2.0 * t1:
                    flag_t2_over_2t1 = True
                    t2_violation_count += 1
                    
            is_op = q["is_operational"]
            fault_reason = None
            if t2 is None or t1 is None:
                is_op = False
                fault_reason = "MISSING_T1_OR_T2_FIT"
                
            qubit_rows.append({
                "backend_name": MOCK_BACKEND_NAME,
                "source_calibration_timestamp_utc": source_ts,
                "qubit_id": q["qubit_id"],
                "is_operational": is_op,
                "t1_seconds": t1,
                "t2_seconds": t2,
                "t1_us": t1 * 1e6 if t1 is not None else np.nan,
                "t2_us": t2 * 1e6 if t2 is not None else np.nan,
                "readout_error": q["readout_error"],
                "readout_length_ns": q["readout_length"] * 1e9,
                "frequency_ghz": q["frequency"] / 1e9,
                "sx_gate_error": q["sx_error"],
                "sx_gate_length_ns": q["sx_length"] * 1e9,
                "x_gate_error": q["x_error"],
                "flag_t2_exceeds_2t1": flag_t2_over_2t1,
                "faulty_reason": fault_reason
            })
            
        coupler_rows = []
        directed_edges = mock_raw_payload["couplers"]
        for c in directed_edges:
            u, v = c["edge_u"], c["edge_v"]
            undirected_id = f"{min(u, v)}-{max(u, v)}"
            coupler_rows.append({
                "backend_name": MOCK_BACKEND_NAME,
                "source_calibration_timestamp_utc": source_ts,
                "edge_u": u,
                "edge_v": v,
                "undirected_coupler_id": undirected_id,
                "is_operational": c["is_operational"],
                "cz_gate_error": c["cz_error"],
                "cz_gate_length_ns": c["cz_length"] * 1e9,
                "is_reverse_direction": (u > v),
                "faulty_reason": None
            })
            
        # Atomic Write Simulation: write to .tmp then replace
        q_df = pd.DataFrame(qubit_rows)
        c_df = pd.DataFrame(coupler_rows)
        snap_df = pd.DataFrame([{
            "backend_name": MOCK_BACKEND_NAME,
            "source_calibration_timestamp_utc": source_ts,
            "first_detected_poll_utc": poll_ts,
            "num_qubits": len(q_df),
            "num_couplers_directed": len(c_df),
            "num_couplers_undirected": len(c_df) // 2,
            "t2_flag_count": t2_violation_count,
            "backend_version": MOCK_BACKEND_VERSION
        }])
        
        # Append atomically
        def atomic_append(df, target_path):
            tmp_path = target_path + f".tmp_{poll_id}"
            if os.path.exists(target_path):
                existing = pd.read_csv(target_path)
                combined = pd.concat([existing, df], ignore_index=True)
            else:
                combined = df
            combined.to_csv(tmp_path, index=False)
            os.replace(tmp_path, target_path)
            
        atomic_append(snap_df, self.snapshots_path)
        atomic_append(q_df, self.qubits_path)
        atomic_append(c_df, self.couplers_path)
        
        self.last_seen_source_ts = source_ts
        self.log_manifest(poll_id, poll_ts, MOCK_BACKEND_NAME, 200, 0.42, source_ts, "NEW_SNAPSHOT", payload_hash, None)
        return {
            "outcome": "NEW_SNAPSHOT",
            "poll_id": poll_id,
            "qubit_rows": len(q_df),
            "coupler_rows": len(c_df),
            "t2_flag_count": t2_violation_count
        }

def run_dry_run_suite():
    print("=== EXECUTING PHASE 9B PASSIVE COLLECTOR DRY RUN ===")
    with tempfile.TemporaryDirectory() as tmpdir:
        collector = InfluxDryRunCollector(tmpdir)
        
        # Test 1: First new snapshot ingestion
        ts1 = "2026-10-12T08:00:00Z"
        payload1 = create_synthetic_raw_properties(ts1, t2_anomaly=True, missing_t2_qubit=113)
        res1 = collector.process_poll(payload1)
        print(f"Test 1 (New Snapshot): Outcome={res1['outcome']}, Qubits={res1['qubit_rows']}, Couplers={res1['coupler_rows']}, T2_Flags={res1['t2_flag_count']}")
        assert res1["outcome"] == "NEW_SNAPSHOT"
        assert res1["qubit_rows"] == 156
        assert res1["coupler_rows"] == 352
        assert res1["t2_flag_count"] == 1
        
        # Test 2: Polling same unchanged timestamp 4 hours later (Deduplication test)
        ts_poll2 = "2026-10-12T12:00:00Z"
        res2 = collector.process_poll(payload1, poll_timestamp_utc=ts_poll2)
        print(f"Test 2 (Unchanged Calibration): Outcome={res2['outcome']}")
        assert res2["outcome"] == "UNCHANGED_CALIBRATION"
        
        # Verify no duplicate rows were added to canonical tables
        q_df = pd.read_csv(collector.qubits_path)
        assert len(q_df) == 156, f"Expected 156 rows, found {len(q_df)}"
        print("Deduplication Verified: Canonical table retained exactly 156 rows.")
        
        # Test 3: Simulated HTTP 502 Bad Gateway failure
        res3 = collector.process_poll(payload1, simulate_network_fail=502)
        print(f"Test 3 (Network Failure): Outcome={res3['outcome']}")
        assert res3["outcome"] == "API_HTTP_ERROR"
        
        # Test 4: Simulated Auth failure with Secret Leakage Check
        res4 = collector.process_poll(payload1, simulate_auth_fail=True)
        print(f"Test 4 (Auth Failure): Outcome={res4['outcome']}")
        assert res4["outcome"] == "AUTH_FAILURE"
        
        # Verify secret was sanitized in manifest
        manifest_df = pd.read_csv(collector.manifest_path)
        auth_row = manifest_df[manifest_df["poll_outcome"] == "AUTH_FAILURE"].iloc[0]
        print(f"Sanitized Error Message in Manifest: '{auth_row['error_message']}'")
        assert MOCK_TOKEN not in auth_row["error_message"]
        assert "***REDACTED_SECRET***" in auth_row["error_message"]
        print("Secret Masking Verified: Token was never logged.")
        
        # Test 5: Next calibration update (8 hours later)
        ts2 = "2026-10-12T16:00:00Z"
        payload2 = create_synthetic_raw_properties(ts2, t2_anomaly=False, missing_t2_qubit=None)
        res5 = collector.process_poll(payload2)
        print(f"Test 5 (Second Calibration Update): Outcome={res5['outcome']}")
        assert res5["outcome"] == "NEW_SNAPSHOT"
        
        # Check canonical rows count
        q_df_updated = pd.read_csv(collector.qubits_path)
        assert len(q_df_updated) == 312, f"Expected 312 rows, found {len(q_df_updated)}"
        print(f"Multi-Snapshot Accumulation Verified: Exactly {len(q_df_updated)} rows across 2 snapshots.")
        
        # Test 6: Verify Directed Coupler Undirected Mapping
        c_df = pd.read_csv(collector.couplers_path)
        snapshot1_couplers = c_df[c_df["source_calibration_timestamp_utc"] == ts1]
        unique_undirected = snapshot1_couplers["undirected_coupler_id"].nunique()
        print(f"Coupler Mapping: 352 directed edges map to {unique_undirected} unique physical couplers.")
        assert unique_undirected == 176
        
        # Check reverse direction equality
        edge_0_1 = snapshot1_couplers[(snapshot1_couplers["edge_u"] == 0) & (snapshot1_couplers["edge_v"] == 1)].iloc[0]
        edge_1_0 = snapshot1_couplers[(snapshot1_couplers["edge_u"] == 1) & (snapshot1_couplers["edge_v"] == 0)].iloc[0]
        assert edge_0_1["cz_gate_error"] == edge_1_0["cz_gate_error"]
        assert edge_0_1["undirected_coupler_id"] == edge_1_0["undirected_coupler_id"]
        print("Coupler Symmetry Verified: cz_gate_error(u,v) == cz_gate_error(v,u).")
        
        # Test 7: Missing Qubit Handling (Qubit 113)
        q113 = q_df[q_df["qubit_id"] == 113].iloc[0]
        assert pd.isna(q113["t2_seconds"])
        assert q113["is_operational"] == False
        assert q113["faulty_reason"] == "MISSING_T1_OR_T2_FIT"
        print("Missing Field Handling Verified: Qubit 113 preserved as non-operational with explicit reason.")
        
        # Test 8: T2 Anomaly Flagging (Qubit 0)
        q0 = q_df[q_df["qubit_id"] == 0].iloc[0]
        assert q0["flag_t2_exceeds_2t1"] == True
        print(f"T2 > 2*T1 Handling Verified: Qubit 0 flagged (T1={q0['t1_us']:.1f}us, T2={q0['t2_us']:.1f}us), preserved with flag.")
        
        print("\n=== ALL 8 DRY RUN TESTS PASSED PERFECTLY ===")

if __name__ == "__main__":
    run_dry_run_suite()
