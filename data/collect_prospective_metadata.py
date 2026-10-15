#!/usr/bin/env python3
"""
Phase 9 / 9E: Prospective Quantum Calibration Telemetry Collector
Single-Cycle Read-Only Metadata Ingestion Daemon

Strict Architectural Bounds:
- Read-only metadata extraction via backend.properties()
- Zero quantum circuit execution, zero Sampler invocation, zero QPU jobs
- Isolated output: writes ONLY to data/prospective_raw and data/prospective_canonical
- Zero interaction with legacy historical research datasets
- Automatic deduplication, atomic writes, and token redaction
"""

import os
import os
import sys
import gzip
import json
import uuid
import time
import fcntl
import hashlib
import argparse
import shutil
import csv
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
import numpy as np

# Default Target Backends
DEFAULT_BACKENDS = ["ibm_marrakesh", "ibm_kingston", "ibm_fez"]

def sanitize_message(msg: str, secret: str = None) -> str:
    """Masks secrets and tokens from error messages and logs."""
    if not msg:
        return ""
    clean = str(msg)
    # Check explicitly passed secret
    if secret and secret in clean:
        clean = clean.replace(secret, "***REDACTED_SECRET***")
    # Check env token
    env_token = os.getenv("IBM_TOKEN")
    if env_token and len(env_token) > 6 and env_token in clean:
        clean = clean.replace(env_token, "***REDACTED_SECRET***")
    return clean

class ProspectiveTelemetryCollector:
    """Standalone, single-cycle prospective telemetry collector."""
    
    def __init__(self, base_dir: Path = None, backends: list = None,
                 min_free_bytes: int = 1024 * 1024 * 1024, mock_free_bytes: int = None):
        self.base_dir = base_dir or Path(__file__).resolve().parent.parent
        self.raw_dir = self.base_dir / "data" / "prospective_raw"
        self.canonical_dir = self.base_dir / "data" / "prospective_canonical"
        self.lock_path = self.raw_dir / ".collector.lock"
        
        self.manifest_path = self.raw_dir / "telemetry_poll_manifest.csv"
        self.snapshots_path = self.canonical_dir / "canonical_snapshots.csv"
        self.qubits_path = self.canonical_dir / "canonical_qubit_telemetry.csv"
        self.couplers_path = self.canonical_dir / "canonical_coupler_telemetry.csv"
        
        self.target_backends = backends or DEFAULT_BACKENDS
        self.min_free_bytes = min_free_bytes
        self.mock_free_bytes = mock_free_bytes
        self._ensure_directories()
        
    def _ensure_directories(self):
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.canonical_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize manifest if missing
        if not self.manifest_path.exists():
            manifest_df = pd.DataFrame(columns=[
                "poll_id", "poll_timestamp_utc", "backend_name", "http_status",
                "latency_seconds", "source_calibration_timestamp_utc", "poll_outcome",
                "payload_sha256", "error_message"
            ])
            manifest_df.to_csv(self.manifest_path, index=False)

    def check_storage_gate(self) -> tuple[bool, int]:
        """
        Verifies that the target filesystem has at least min_free_bytes (default 1 GiB) available.
        Must be executed prior to any network activity.
        Returns (is_allowed: bool, free_bytes: int).
        """
        if self.mock_free_bytes is not None:
            free_bytes = int(self.mock_free_bytes)
        else:
            total, used, free = shutil.disk_usage(self.raw_dir)
            free_bytes = int(free)
        is_allowed = (free_bytes >= self.min_free_bytes)
        return is_allowed, free_bytes

    def _verify_and_repair_manifest_integrity(self):
        """
        Audits telemetry_poll_manifest.csv for truncated or corrupted final records.
        If a partial/truncated record is found (e.g. from an abrupt power outage):
        - Saves an immutable backup of the corrupted file in audit/manifest_backups/
        - Strips the torn final record while preserving all prior valid records
        - Replaces the manifest atomically via POSIX rename
        - Appends a MANIFEST_RECOVERED_AFTER_TRUNCATION recovery record
        """
        if not self.manifest_path.exists():
            self._ensure_directories()
            return

        expected_cols = [
            "poll_id", "poll_timestamp_utc", "backend_name", "http_status",
            "latency_seconds", "source_calibration_timestamp_utc", "poll_outcome",
            "payload_sha256", "error_message"
        ]

        with open(self.manifest_path, "r", encoding="utf-8", errors="replace") as f:
            raw_lines = f.readlines()

        if not raw_lines:
            manifest_df = pd.DataFrame(columns=expected_cols)
            manifest_df.to_csv(self.manifest_path, index=False)
            return

        header_line = [c.strip() for c in raw_lines[0].strip().split(",")]
        has_corruption = False
        if header_line != expected_cols:
            has_corruption = True

        from io import StringIO
        parsed_rows = []
        for line_idx, line in enumerate(raw_lines):
            if line_idx == 0:
                continue
            stripped = line.strip()
            if not stripped:
                continue
            try:
                row_iter = list(csv.reader(StringIO(line)))
                if not row_iter or len(row_iter[0]) != len(expected_cols):
                    has_corruption = True
                    break
                parsed_rows.append(row_iter[0])
            except Exception:
                has_corruption = True
                break

        if has_corruption:
            backup_dir = self.base_dir / "audit" / "manifest_backups"
            backup_dir.mkdir(parents=True, exist_ok=True)
            ts_str = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            corrupt_backup = backup_dir / f"manifest_corrupt_{ts_str}.csv"
            with open(corrupt_backup, "w", encoding="utf-8") as bf:
                bf.writelines(raw_lines)
            os.chmod(corrupt_backup, 0o600)

            tmp_rebuilt = self.manifest_path.with_name(f"{self.manifest_path.name}.tmp_{uuid.uuid4().hex}")
            with open(tmp_rebuilt, "w", newline="", encoding="utf-8") as rf:
                writer = csv.writer(rf)
                writer.writerow(expected_cols)
                for v_row in parsed_rows:
                    writer.writerow(v_row)
                rf.flush()
                os.fsync(rf.fileno())

            os.replace(tmp_rebuilt, self.manifest_path)

            rec_id = str(uuid.uuid4())
            rec_ts = datetime.now(timezone.utc).isoformat()
            self.log_manifest(
                poll_id=rec_id,
                poll_ts=rec_ts,
                backend="SYSTEM",
                http_status=None,
                latency=0.0,
                source_ts=None,
                outcome="MANIFEST_RECOVERED_AFTER_TRUNCATION",
                sha256_hash=None,
                error_msg=f"Recovered manifest after detecting truncated/corrupt trailing record. Preserved {len(parsed_rows)} valid records. Corrupt backup: {corrupt_backup.name}"
            )

    def _is_snapshot_logged(self, backend_name: str, source_timestamp_utc: str) -> bool:
        """Checks whether this exact calibration snapshot has already been recorded in canonical tables."""
        if not self.snapshots_path.exists():
            return False
        try:
            df = pd.read_csv(self.snapshots_path, usecols=["backend_name", "source_calibration_timestamp_utc"])
            matches = df[(df["backend_name"] == backend_name) & (df["source_calibration_timestamp_utc"] == source_timestamp_utc)]
            return len(matches) > 0
        except Exception:
            return False

    def log_manifest(self, poll_id: str, poll_ts: str, backend: str, http_status: int,
                     latency: float, source_ts: str, outcome: str, sha256_hash: str, error_msg: str):
        """Atomically appends one record to telemetry_poll_manifest.csv with explicit flush and fsync."""
        sanitized_err = sanitize_message(error_msg)
        row = [
            str(poll_id),
            str(poll_ts),
            str(backend),
            str(http_status) if http_status is not None else "",
            f"{latency:.4f}" if latency is not None and not np.isnan(latency) else "",
            str(source_ts or ""),
            str(outcome),
            str(sha256_hash or ""),
            str(sanitized_err or "")
        ]
        with open(self.manifest_path, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(row)
            f.flush()
            os.fsync(f.fileno())

    def _atomic_append_df(self, df: pd.DataFrame, target_path: Path):
        """Appends dataframe to target_path using atomic POSIX rename with flush and fsync."""
        tmp_path = target_path.with_name(f"{target_path.name}.tmp_{uuid.uuid4().hex}")
        if target_path.exists():
            existing = pd.read_csv(target_path)
            combined = pd.concat([existing, df], ignore_index=True)
        else:
            combined = df
        with open(tmp_path, "w", encoding="utf-8") as f:
            combined.to_csv(f, index=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, target_path)

    def parse_and_store_properties(self, backend_name: str, backend_version: str,
                                   props_dict: dict, poll_id: str, poll_ts: str) -> dict:
        """
        Parses raw properties dictionary, validates physical fields,
        archives immutable compressed raw payload, and atomically appends to canonical tables.
        """
        raw_source_ts = props_dict.get("last_update_date")
        if not raw_source_ts:
            raise ValueError("Payload missing last_update_date")
            
        # Standardize source timestamp to ISO 8601 UTC
        if isinstance(raw_source_ts, str):
            dt = datetime.fromisoformat(raw_source_ts)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            source_ts = dt.astimezone(timezone.utc).isoformat()
        elif hasattr(raw_source_ts, "isoformat"):
            dt = raw_source_ts if raw_source_ts.tzinfo else raw_source_ts.replace(tzinfo=timezone.utc)
            source_ts = dt.astimezone(timezone.utc).isoformat()
        else:
            source_ts = str(raw_source_ts)
            
        # Serialize and archive immutable raw JSON
        payload_bytes = json.dumps(props_dict, sort_keys=True, default=str).encode("utf-8")
        payload_hash = hashlib.sha256(payload_bytes).hexdigest()
        
        # Check deduplication
        if self._is_snapshot_logged(backend_name, source_ts):
            return {
                "outcome": "UNCHANGED_CALIBRATION",
                "source_ts": source_ts,
                "payload_hash": payload_hash,
                "error": None
            }
            
        # Save raw compressed archive
        safe_ts = source_ts.replace(":", "-")
        raw_archive_path = self.raw_dir / f"raw_{backend_name}_{safe_ts}.json.gz"
        with gzip.open(raw_archive_path, "wb") as f_out:
            f_out.write(payload_bytes)
            
        # Parse Qubits
        qubit_rows = []
        raw_qubits = props_dict.get("qubits", [])
        num_qubits = len(raw_qubits)
        t2_flag_count = 0
        
        for q_idx, q_data in enumerate(raw_qubits):
            # Extract T1, T2, readout, gate errors from dict structures
            t1 = q_data.get("t1")
            t2 = q_data.get("t2")
            ro = q_data.get("readout_error")
            ro_len = q_data.get("readout_length")
            freq = q_data.get("frequency")
            sx_err = q_data.get("sx_error")
            sx_len = q_data.get("sx_length")
            x_err = q_data.get("x_error")
            x_len = q_data.get("x_length")
            is_op = q_data.get("is_operational", True)
            
            # Missing property handling
            fault_reason = None
            if t1 is None or t2 is None or (isinstance(t1, float) and np.isnan(t1)) or (isinstance(t2, float) and np.isnan(t2)):
                is_op = False
                fault_reason = "MISSING_T1_OR_T2_FIT"
                
            flag_t2_over_2t1 = False
            if (t1 is not None) and (t2 is not None) and not np.isnan(t1) and not np.isnan(t2) and t1 > 0:
                if t2 > 2.0 * t1:
                    flag_t2_over_2t1 = True
                    t2_flag_count += 1
                    
            qubit_rows.append({
                "backend_name": backend_name,
                "source_calibration_timestamp_utc": source_ts,
                "qubit_id": q_idx,
                "is_operational": bool(is_op),
                "t1_seconds": t1,
                "t2_seconds": t2,
                "t1_us": t1 * 1e6 if t1 is not None and not np.isnan(t1) else np.nan,
                "t2_us": t2 * 1e6 if t2 is not None and not np.isnan(t2) else np.nan,
                "readout_error": ro,
                "readout_length_ns": ro_len * 1e9 if ro_len is not None and not np.isnan(ro_len) else np.nan,
                "frequency_ghz": freq / 1e9 if freq is not None and not np.isnan(freq) else np.nan,
                "sx_gate_error": sx_err,
                "sx_gate_length_ns": sx_len * 1e9 if sx_len is not None and not np.isnan(sx_len) else np.nan,
                "x_gate_error": x_err,
                "flag_t2_exceeds_2t1": flag_t2_over_2t1,
                "faulty_reason": fault_reason
            })
            
        # Parse Couplers
        coupler_rows = []
        raw_couplers = props_dict.get("couplers", [])
        
        for c_data in raw_couplers:
            u = c_data.get("edge_u")
            v = c_data.get("edge_v")
            if u is None or v is None:
                continue
            cz_err = c_data.get("cz_error")
            cz_len = c_data.get("cz_length")
            c_op = c_data.get("is_operational", True)
            c_fault = c_data.get("faulty_reason")
            
            if cz_err is None or (isinstance(cz_err, float) and np.isnan(cz_err)):
                c_op = False
                c_fault = c_fault or "MISSING_CZ_ERROR"
                
            undirected_id = f"{min(u, v)}-{max(u, v)}"
            coupler_rows.append({
                "backend_name": backend_name,
                "source_calibration_timestamp_utc": source_ts,
                "edge_u": int(u),
                "edge_v": int(v),
                "undirected_coupler_id": undirected_id,
                "is_operational": bool(c_op),
                "cz_gate_error": cz_err,
                "cz_gate_length_ns": cz_len * 1e9 if cz_len is not None and not np.isnan(cz_len) else np.nan,
                "is_reverse_direction": bool(u > v),
                "faulty_reason": c_fault
            })
            
        # Stale detection (flag if older than 48 hours relative to poll)
        dt_poll = datetime.fromisoformat(poll_ts)
        dt_src = datetime.fromisoformat(source_ts)
        stale_flag = (dt_poll - dt_src).total_seconds() > (48 * 3600)
        
        # Build snapshot summary row
        snap_row = {
            "backend_name": backend_name,
            "source_calibration_timestamp_utc": source_ts,
            "first_detected_poll_utc": poll_ts,
            "num_qubits": num_qubits,
            "num_couplers_directed": len(coupler_rows),
            "num_couplers_undirected": len({c["undirected_coupler_id"] for c in coupler_rows}),
            "t2_flag_count": t2_flag_count,
            "backend_version": backend_version or "",
            "raw_payload_path": str(raw_archive_path.relative_to(self.base_dir)),
            "stale_flag": stale_flag
        }
        
        # Atomic file commits
        self._atomic_append_df(pd.DataFrame([snap_row]), self.snapshots_path)
        self._atomic_append_df(pd.DataFrame(qubit_rows), self.qubits_path)
        self._atomic_append_df(pd.DataFrame(coupler_rows), self.couplers_path)
        
        return {
            "outcome": "NEW_SNAPSHOT",
            "source_ts": source_ts,
            "payload_hash": payload_hash,
            "num_qubits": num_qubits,
            "num_couplers": len(coupler_rows),
            "error": None
        }

    def execute_single_cycle(self, mock_service=None) -> list:
        """
        Executes exactly ONE polling cycle across target backends.
        Strictly zero retries, zero loops.
        """
        poll_ts = datetime.now(timezone.utc).isoformat()
        results = []
        
        # Acquire exclusive file lock
        lock_file = open(self.lock_path, "w")
        try:
            fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("[COLLECTOR] Another instance is currently executing. Exiting cleanly.")
            return []
            
        try:
            # Step 1: Check and repair manifest integrity from any prior interrupted write
            self._verify_and_repair_manifest_integrity()
            
            # Step 2: Storage Preflight Gate (must check before any network operations)
            is_allowed, free_bytes = self.check_storage_gate()
            if not is_allowed:
                err_msg = f"Storage gate triggered: {free_bytes} bytes free is less than 1 GiB ({self.min_free_bytes} bytes) threshold"
                print(f"[COLLECTOR] {err_msg}")
                for b in self.target_backends:
                    poll_id = str(uuid.uuid4())
                    try:
                        self.log_manifest(
                            poll_id=poll_id,
                            poll_ts=poll_ts,
                            backend=b,
                            http_status=None,
                            latency=0.0,
                            source_ts=None,
                            outcome="STORAGE_GATE_TRIGGERED",
                            sha256_hash=None,
                            error_msg=err_msg
                        )
                    except Exception as e:
                        print(f"[COLLECTOR] Warning: Could not log storage gate to manifest: {e}")
                    results.append({"backend": b, "outcome": "STORAGE_GATE_TRIGGERED"})
                return results

            # Step 3: Network Operations (only reached if storage gate passed)
            # If mock_service is provided, use it (for offline testing)
            service = mock_service
            if service is None:
                from qiskit_ibm_runtime import QiskitRuntimeService
                service = QiskitRuntimeService()
                
            for backend_name in self.target_backends:
                poll_id = str(uuid.uuid4())
                t_start = time.perf_counter()
                
                try:
                    backend = service.backend(backend_name)
                    status = backend.status()
                    
                    if not status.operational:
                        latency = time.perf_counter() - t_start
                        self.log_manifest(poll_id, poll_ts, backend_name, 200, latency, None,
                                          "BACKEND_OFFLINE", None, f"Backend status: {status.status_msg}")
                        results.append({"backend": backend_name, "outcome": "BACKEND_OFFLINE"})
                        continue
                        
                    # Pure REST query for properties
                    props = backend.properties(refresh=True)
                    latency = time.perf_counter() - t_start
                    
                    if props is None:
                        self.log_manifest(poll_id, poll_ts, backend_name, 200, latency, None,
                                          "API_HTTP_ERROR", None, "backend.properties() returned None")
                        results.append({"backend": backend_name, "outcome": "API_HTTP_ERROR"})
                        continue
                        
                    # Extract standard dictionary from BackendProperties
                    props_dict = self._extract_props_to_dict(backend, props)
                    backend_version = getattr(backend, "version", "")
                    
                    parse_res = self.parse_and_store_properties(
                        backend_name=backend_name,
                        backend_version=backend_version,
                        props_dict=props_dict,
                        poll_id=poll_id,
                        poll_ts=poll_ts
                    )
                    
                    self.log_manifest(
                        poll_id=poll_id,
                        poll_ts=poll_ts,
                        backend=backend_name,
                        http_status=200,
                        latency=latency,
                        source_ts=parse_res["source_ts"],
                        outcome=parse_res["outcome"],
                        sha256_hash=parse_res["payload_hash"],
                        error_msg=parse_res["error"]
                    )
                    results.append({"backend": backend_name, "outcome": parse_res["outcome"]})
                    
                except Exception as e:
                    latency = time.perf_counter() - t_start
                    sanitized_err = sanitize_message(str(e))
                    outcome = "AUTH_FAILURE" if "InvalidAccountError" in type(e).__name__ or "auth" in sanitized_err.lower() else "API_HTTP_ERROR"
                    self.log_manifest(
                        poll_id=poll_id,
                        poll_ts=poll_ts,
                        backend=backend_name,
                        http_status=500,
                        latency=latency,
                        source_ts=None,
                        outcome=outcome,
                        sha256_hash=None,
                        error_msg=sanitized_err
                    )
                    results.append({"backend": backend_name, "outcome": outcome, "error": sanitized_err})
                    
        finally:
            fcntl.flock(lock_file, fcntl.LOCK_UN)
            lock_file.close()
            
        return results

    def _extract_props_to_dict(self, backend, props) -> dict:
        """Helper to extract normalized properties dictionary from live BackendProperties object."""
        # Check if to_dict exists
        source_ts = props.last_update_date.isoformat() if props.last_update_date else datetime.now(timezone.utc).isoformat()
        
        qubits_data = []
        num_qubits = getattr(backend, "num_qubits", len(props.qubits))
        
        for q in range(num_qubits):
            def safe_get(fn, *args):
                try:
                    return fn(*args)
                except Exception:
                    return None
                    
            t1 = safe_get(props.t1, q)
            t2 = safe_get(props.t2, q)
            ro = safe_get(props.readout_error, q)
            ro_len = safe_get(props.readout_length, q)
            freq = safe_get(props.frequency, q)
            sx_err = safe_get(props.gate_error, "sx", [q])
            sx_len = safe_get(props.gate_length, "sx", [q])
            x_err = safe_get(props.gate_error, "x", [q])
            x_len = safe_get(props.gate_length, "x", [q])
            is_op = safe_get(props.is_qubit_operational, q)
            if is_op is None:
                is_op = True
                
            qubits_data.append({
                "qubit_id": q,
                "t1": t1,
                "t2": t2,
                "readout_error": ro,
                "readout_length": ro_len,
                "frequency": freq,
                "sx_error": sx_err,
                "sx_length": sx_len,
                "x_error": x_err,
                "x_length": x_len,
                "is_operational": is_op
            })
            
        # Extract coupling map directed edges
        couplers_data = []
        cm = getattr(backend, "coupling_map", None)
        if cm:
            edges = cm.get_edges() if hasattr(cm, "get_edges") else list(cm)
            for u, v in edges:
                cz_err = safe_get(props.gate_error, "cz", [u, v])
                cz_len = safe_get(props.gate_length, "cz", [u, v])
                c_op = safe_get(props.is_gate_operational, "cz", [u, v])
                if c_op is None:
                    c_op = (cz_err is not None)
                couplers_data.append({
                    "edge_u": u,
                    "edge_v": v,
                    "cz_error": cz_err,
                    "cz_length": cz_len,
                    "is_operational": c_op,
                    "faulty_reason": None if c_op else "FAULTY_OR_MISSING_GATE"
                })
                
        return {
            "backend_name": backend.name,
            "backend_version": getattr(backend, "version", "1.0.0"),
            "last_update_date": source_ts,
            "qubits": qubits_data,
            "couplers": couplers_data
        }

def main():
    parser = argparse.ArgumentParser(description="Prospective Calibration Telemetry Collector")
    parser.add_argument("--backends", nargs="+", default=DEFAULT_BACKENDS, help="Target backends")
    args = parser.parse_args()
    
    collector = ProspectiveTelemetryCollector(backends=args.backends)
    results = collector.execute_single_cycle()
    print(f"[COLLECTOR] Single cycle completed: {results}")

if __name__ == "__main__":
    main()
