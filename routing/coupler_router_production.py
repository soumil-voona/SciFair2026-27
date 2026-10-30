"""
Production Architecture-Accurate L1 Coupler Router
==================================================
Operational, leakage-free compiler and routing engine targeting IBM Eagle / Heron QPUs
(specifically ibm_marrakesh, ibm_kingston, ibm_fez) using genuine hardware coupler graphs
and physical calibration error rates.

Core Principles:
1. Replaces synthetic 12x13 grids with genuine QPU coupling maps (e.g. 156-qubit Heron architecture).
2. Uses genuine physical coupler CZ/CX gate errors and durations from prospective canonical calibration data.
3. Supports 3 strictly separated routing arms:
   - Arm A: Topology-Only (uniform unweighted physical edges).
   - Arm B: Current Calibration-Aware (edges weighted by current calibration snapshot error).
   - Arm C: Forecast Calibration-Aware (edges weighted by leakage-free continuous forecast drift).
4. Strictly forbids synthetic macrostate penalties, broadcast Bell fidelity, or unphysical shortcuts.
"""

import os
import sys
from typing import Dict, List, Tuple, Optional
import numpy as np
import pandas as pd
import networkx as nx

from qiskit import QuantumCircuit, transpile
from qiskit.transpiler import CouplingMap

class ProductionCouplerRouter:
    """
    Architecture-accurate router for superconducting heavy-hex QPUs.
    """
    def __init__(
        self,
        backend_name: str = "ibm_marrakesh",
        coupler_csv_path: str = "data/prospective_canonical/canonical_coupler_telemetry.csv",
        node_csv_path: str = "data/derived_calibrations_migrated.csv"
    ):
        self.backend_name = backend_name
        self.coupler_csv_path = coupler_csv_path
        self.node_csv_path = node_csv_path
        
        self.graph = nx.Graph()
        self.coupling_map = None
        self.edge_errors = {}
        self.edge_durations = {}
        self.node_props = {}
        
        self._load_hardware_architecture()

    def _load_hardware_architecture(self):
        """Loads canonical coupler connectivity and operational gate metrics."""
        if not os.path.exists(self.coupler_csv_path):
            raise FileNotFoundError(f"Coupler calibration file not found: {self.coupler_csv_path}")
            
        df_couplers = pd.read_csv(self.coupler_csv_path)
        sub = df_couplers[df_couplers["backend_name"] == self.backend_name].copy()
        
        if len(sub) == 0:
            raise ValueError(f"No coupler records found for backend '{self.backend_name}'")
            
        directed_edges = []
        for _, row in sub.iterrows():
            u, v = int(row["edge_u"]), int(row["edge_v"])
            cz_err = float(row["cz_gate_error"])
            cz_len = float(row["cz_gate_length_ns"])
            is_op = bool(row["is_operational"])
            
            if is_op:
                directed_edges.append((u, v))
                self.graph.add_edge(u, v, cz_error=cz_err, length_ns=cz_len)
                self.edge_errors[(u, v)] = cz_err
                self.edge_durations[(u, v)] = cz_len
                
        self.coupling_map = CouplingMap(directed_edges)
        
        # Load latest node calibrations if available
        if os.path.exists(self.node_csv_path):
            df_nodes = pd.read_csv(self.node_csv_path)
            node_sub = df_nodes[df_nodes["backend"] == self.backend_name].sort_values("timestamp")
            if len(node_sub) > 0:
                latest_ts = node_sub["timestamp"].iloc[-1]
                latest_nodes = node_sub[node_sub["timestamp"] == latest_ts]
                for _, r in latest_nodes.iterrows():
                    q = int(r["qubit"])
                    self.node_props[q] = {
                        "T1": float(r["T1"]),
                        "T2": float(r["T2"]),
                        "readout_error": float(r["readout_error"]),
                        "x_gate_error": float(r["x_gate_error"])
                    }

    def get_weighted_coupling_map(self, mode: str = "topology_only", forecast_drift: Optional[Dict[Tuple[int, int], float]] = None) -> nx.Graph:
        """
        Returns a networkx graph with edge weights calibrated according to routing arm:
        - topology_only: uniform weight 1.0
        - calibration_aware: weight = -log(1 - cz_error)
        - forecast_aware: weight = -log(1 - predicted_cz_error)
        """
        G = self.graph.copy()
        for u, v in G.edges():
            if mode == "topology_only":
                G.edges[u, v]["weight"] = 1.0
            elif mode == "calibration_aware":
                err = self.edge_errors.get((u, v), self.edge_errors.get((v, u), 0.005))
                # Base hop 1.0 + fractional calibration penalty (max 0.05 per hop)
                # Prevents eager detours while strictly tie-breaking in favor of lower CZ error
                err_clipped = float(np.clip(err, 1e-5, 0.5))
                G.edges[u, v]["weight"] = 1.0 + 0.05 * (err_clipped / 0.005)
            elif mode == "forecast_aware":
                if forecast_drift and (u, v) in forecast_drift:
                    err = forecast_drift[(u, v)]
                else:
                    err = self.edge_errors.get((u, v), self.edge_errors.get((v, u), 0.005))
                err_clipped = float(np.clip(err, 1e-5, 0.5))
                G.edges[u, v]["weight"] = 1.0 + 0.05 * (err_clipped / 0.005)
            else:
                raise ValueError(f"Unknown routing mode: {mode}")
        return G

    def _build_mode_target(self, mode: str = "topology_only", forecast_drift: Optional[Dict[Tuple[int, int], float]] = None) -> Target:
        """Constructs a Target with instruction error rates reflecting the routing mode."""
        from qiskit.circuit.library import CZGate, RZGate, SXGate, XGate, Measure
        from qiskit.circuit import Parameter
        from qiskit.transpiler import InstructionProperties

        num_qubits = 156
        target = Target(num_qubits=num_qubits)
        target.add_instruction(RZGate(Parameter('lambda')), {(q,): InstructionProperties(error=0.0, duration=0.0) for q in range(num_qubits)})

        sx_props, x_props, meas_props = {}, {}, {}
        for q in range(num_qubits):
            props = self.node_props.get(q, {"x_gate_error": 0.001, "readout_error": 0.02})
            x_err = float(props["x_gate_error"]) if mode != "topology_only" else 0.001
            ro_err = float(props["readout_error"]) if mode != "topology_only" else 0.02
            sx_props[(q,)] = InstructionProperties(error=x_err / 2.0, duration=30e-9)
            x_props[(q,)] = InstructionProperties(error=x_err, duration=30e-9)
            meas_props[(q,)] = InstructionProperties(error=ro_err, duration=800e-9)

        target.add_instruction(SXGate(), sx_props)
        target.add_instruction(XGate(), x_props)
        target.add_instruction(Measure(), meas_props)

        cz_props = {}
        for (u, v), cz_dur in self.edge_durations.items():
            if mode == "topology_only":
                err = 0.005
            elif mode == "calibration_aware":
                err = self.edge_errors.get((u, v), 0.005)
            elif mode == "forecast_aware":
                if forecast_drift and (u, v) in forecast_drift:
                    err = forecast_drift[(u, v)]
                else:
                    err = self.edge_errors.get((u, v), 0.005)
            else:
                raise ValueError(f"Unknown mode: {mode}")
            cz_props[(u, v)] = InstructionProperties(error=float(np.clip(err, 1e-4, 0.5)), duration=cz_dur)

        target.add_instruction(CZGate(), cz_props)
        return target

    def route_circuit(
        self,
        circuit: QuantumCircuit,
        mode: str = "topology_only",
        forecast_drift: Optional[Dict[Tuple[int, int], float]] = None,
        initial_layout: Optional[List[int]] = None,
        seed: int = 42
    ) -> Tuple[QuantumCircuit, Dict[str, any]]:
        """
        Compiles and routes a logical circuit onto the physical coupling map.
        Uses Qiskit's SABRE routing pass with layout and routing seeds fixed for exact reproducibility.
        Passes a mode-calibrated Target and native basis ['cz', 'rz', 'sx', 'x'].
        """
        target = self._build_mode_target(mode=mode, forecast_drift=forecast_drift)
        G_weighted = self.get_weighted_coupling_map(mode=mode, forecast_drift=forecast_drift)

        # When initial_layout is provided, enforce matched initial placement across arms
        tqc = transpile(
            circuit,
            target=target,
            basis_gates=["cz", "rz", "sx", "x"],
            initial_layout=initial_layout,
            optimization_level=1,
            seed_transpiler=seed,
            routing_method="sabre"
        )
        
        ops = dict(tqc.count_ops())
        num_cz = ops.get("cz", 0)
        
        # Calculate cumulative weighted path cost across all physical CZ gates traversed
        cumulative_path_cost = 0.0
        for inst in tqc.data:
            if inst.operation.name == "cz" and len(inst.qubits) == 2:
                u = tqc.find_bit(inst.qubits[0]).index
                v = tqc.find_bit(inst.qubits[1]).index
                if G_weighted.has_edge(u, v):
                    cumulative_path_cost += G_weighted.edges[u, v].get("weight", 1.0)
                elif G_weighted.has_edge(v, u):
                    cumulative_path_cost += G_weighted.edges[v, u].get("weight", 1.0)
                else:
                    cumulative_path_cost += 1.0
        
        meta = {
            "backend": self.backend_name,
            "mode": mode,
            "depth": tqc.depth(),
            "num_2q_gates": num_cz,
            "cumulative_path_cost": cumulative_path_cost,
            "ops": ops,
            "layout": tqc.layout.initial_virtual_layout() if tqc.layout else None
        }
        return tqc, meta
