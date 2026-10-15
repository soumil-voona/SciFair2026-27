"""
================================================================================
LEGACY_NOT_FOR_SCIENTIFIC_CLAIMS
================================================================================
DEPRECATED / RETRACTED COMPONENT:
This module implements a synthetic 12x13 Cartesian grid emulator (156 qubits)
and synthetic 2Q error heuristics. It does NOT represent physical IBM Quantum
processor topologies (heavy-hex lattice) or physical native two-qubit couplers.
All claims of compiler superiority or fault-tolerant routing derived from this
synthetic grid are INVALID and PERMANENTLY RETRACTED.

For validated physical experiments, use the heavy-hex coupling map and direct
native edge calibrations (see audit/phase6_hardware/real_hardware_l1_router.py).
================================================================================
"""

import warnings
warnings.warn(
    "QuantumHardwareGraph is a legacy synthetic 12x13 grid model and MUST NOT be used "
    "for scientific claims or QPU benchmarks.",
    DeprecationWarning,
    stacklevel=2
)

import numpy as np
import pandas as pd
import networkx as nx

class QuantumHardwareGraph:
    """
    [LEGACY_NOT_FOR_SCIENTIFIC_CLAIMS]
    Represents a synthetic 12x13 grid emulator for historical testing only.
    """
    def __init__(self, backend_name="ibm_marrakesh", num_qubits=156, width=12, height=13):
        self.backend_name = backend_name
        self.num_qubits = num_qubits
        self.width = width
        self.height = height
        self.graph = nx.DiGraph()
        
        # Build 2D grid coupling map
        self._build_grid_topology()
        
        # Qubit properties dictionary
        self.qubit_properties = {}
        
    def _build_grid_topology(self):
        """Builds a grid topology mapping coordinates (x, y) to qubit indices."""
        for y in range(self.height):
            for x in range(self.width):
                qubit_id = y * self.width + x
                if qubit_id < self.num_qubits:
                    self.graph.add_node(qubit_id, x=x, y=y)
                    
        # Add edges between adjacent grid elements
        for y in range(self.height):
            for x in range(self.width):
                u = y * self.width + x
                if u >= self.num_qubits:
                    continue
                # Right neighbor
                if x + 1 < self.width:
                    v = y * self.width + (x + 1)
                    if v < self.num_qubits:
                        self.graph.add_edge(u, v)
                        self.graph.add_edge(v, u)
                # Down neighbor
                if y + 1 < self.height:
                    v = (y + 1) * self.width + x
                    if v < self.num_qubits:
                        self.graph.add_edge(u, v)
                        self.graph.add_edge(v, u)

    def load_calibration_data(self, dataset_path, timestamp=None):
        """
        Loads calibration telemetry and macrostate classifications for a specific timestamp.
        """
        df = pd.read_csv(dataset_path)
        df_backend = df[df["backend"] == self.backend_name]
        
        if len(df_backend) == 0:
            raise ValueError(f"No telemetry found for backend '{self.backend_name}' in dataset.")
            
        # Get unique timestamps for the backend
        timestamps = df_backend["timestamp"].unique()
        if timestamp is None:
            # Default to the latest timestamp
            timestamp = timestamps[-1]
            
        df_slice = df_backend[df_backend["timestamp"] == timestamp]
        print(f"Loaded calibration data for {self.backend_name} at {timestamp} ({len(df_slice)} qubits).")
        
        # Initialize qubit properties with default nominal values
        for q in range(self.num_qubits):
            self.qubit_properties[q] = {
                "T1": 1e-4,              # 100 microseconds default
                "T2": 1e-4,              # 100 microseconds default
                "readout_error": 0.01,   # 1% default
                "x_gate_error": 0.0003, # 0.03% default
                "Macro_State": 0         # Nominal default
            }
            
        # Populate with actual data
        for _, row in df_slice.iterrows():
            q = int(row["qubit"])
            if q < self.num_qubits:
                m_state = int(row["Macro_State"]) if ("Macro_State" in row and pd.notna(row["Macro_State"])) else 0
                self.qubit_properties[q] = {
                    "T1": float(row["T1"]) if pd.notna(row["T1"]) else 1e-4,
                    "T2": float(row["T2"]) if pd.notna(row["T2"]) else 1e-4,
                    "readout_error": float(row["readout_error"]) if pd.notna(row["readout_error"]) else 0.01,
                    "x_gate_error": float(row["x_gate_error"]) if pd.notna(row["x_gate_error"]) else 0.0003,
                    "Macro_State": m_state
                }
                
        # Compute graph node and edge weights based on calibration and macrostates
        self.update_weights()
        
    def update_weights(self):
        """
        Computes node scores and edge routing costs using state-specific cost functions.
        """
        # Node scoring weights (hand-tuned base parameters)
        w_t1 = 1e-6       # 1/T1 is around 1e4 to 1e5, so 1e-6 scaling makes it ~0.1
        w_t2 = 1e-6       # 1/T2 is around 1e4 to 1e5, so 1e-6 scaling makes it ~0.1
        w_readout = 20.0  # readout error 0.01 -> 0.2 cost
        w_gate = 1000.0   # gate error 0.0003 -> 0.3 cost
        
        # Step 3 & 4: Score every physical qubit and edge
        for q in self.graph.nodes:
            props = self.qubit_properties.get(q, {})
            t1 = props.get("T1", 1e-4)
            t2 = props.get("T2", 1e-4)
            readout = props.get("readout_error", 0.01)
            gate = props.get("x_gate_error", 0.0003)
            state = props.get("Macro_State", 0)
            
            # Apply state-specific multipliers
            state_multiplier_readout = 1.0
            state_multiplier_gate = 1.0
            state_penalty = 0.0
            
            if state == 1:   # Measurement Decay
                state_multiplier_readout = 8.0
                state_penalty = 1.5
            elif state == 2: # Coherent Gate Noise
                state_multiplier_gate = 6.0
                state_penalty = 1.5
            elif state == 3: # Catastrophic Collapse
                state_penalty = 50.0  # Huge penalty to steer routing completely away
                
            # Score formula (lower is better)
            score = (
                w_t1 * (1.0 / max(t1, 1e-8)) +
                w_t2 * (1.0 / max(t2, 1e-8)) +
                w_readout * readout * state_multiplier_readout +
                w_gate * gate * state_multiplier_gate +
                state_penalty
            )
            
            self.graph.nodes[q]["score"] = score
            self.graph.nodes[q]["Macro_State"] = state
            
        # Edge weights (CNOT gate errors + path routing communication cost)
        for u, v in self.graph.edges:
            props_u = self.qubit_properties.get(u, {})
            props_v = self.qubit_properties.get(v, {})
            
            gate_u = props_u.get("x_gate_error", 0.0003)
            gate_v = props_v.get("x_gate_error", 0.0003)
            state_u = props_u.get("Macro_State", 0)
            state_v = props_v.get("Macro_State", 0)
            
            # Estimate 2-qubit (CX) error as 10x single-qubit error of the target + 2x control
            cx_error = 10.0 * gate_v + 2.0 * gate_u
            
            # Apply gate noise multipliers
            state_mult = 1.0
            if state_u == 2 or state_v == 2:
                state_mult = 5.0
                
            edge_penalty = 0.0
            # If either qubit is collapsed, the link is practically unusable
            if state_u == 3 or state_v == 3:
                edge_penalty = 100.0
                # explicitly remove the edge in DiGraph if severe? 
                # Better to just give it huge penalty so routing avoids it.
                
            # Edge weight represents the routing cost (lower is better)
            weight = cx_error * state_mult + edge_penalty + 0.01  # 0.01 base hop cost
            
            self.graph.edges[u, v]["weight"] = weight
            self.graph.edges[u, v]["error"] = min(0.99, cx_error)

    def get_qubit_properties(self, q):
        return self.qubit_properties.get(q, {})
        
    def get_node_score(self, q):
        return self.graph.nodes[q]["score"]
        
    def get_edge_weight(self, u, v):
        return self.graph.edges[u, v]["weight"]

if __name__ == "__main__":
    import os
    import sys
    if os.environ.get("ALLOW_LEGACY_REPRODUCTION") != "1":
        print("ERROR: routing/hardware_graph.py is quarantined legacy code.", file=sys.stderr)
        print("Direct execution refused without explicit environment override: ALLOW_LEGACY_REPRODUCTION=1", file=sys.stderr)
        sys.exit(1)
    print("Legacy QuantumHardwareGraph initialized.")
