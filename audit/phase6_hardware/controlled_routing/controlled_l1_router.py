import os
import sys
import numpy as np
import networkx as nx
from qiskit import QuantumCircuit, transpile

# Local imports
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..')))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'routing')))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from real_hardware_l1_router import RealHardwareGraph
from routing.router_v2 import GraphPlacementRouterV2


class ControlledHardwareL1Router:
    """
    Controlled L1 SABRE Router for Phase 6B Causal Ablation:
    1. Enforces an explicit, pre-fixed initial physical placement layout.
       Decouples qubit placement from routing decisions.
    2. Allows strict switching between:
       - Calibration-Aware Routing (use_calibration=True): Shortest paths and SWAP
         heuristics evaluated via decoherence-weighted cost models.
       - Calibration-Blind Routing (use_calibration=False): Pure topological hop-count
         costs (unit weights on all edges and uniform node scores).
    3. Guarantees 100% downstream pipeline parity:
       - Identical basis decomposition into native Heron basis (rz, sx, x, cz, measure).
       - Zero secondary rerouting passes (identity layout passed to decomposer).
       - Consistent classical bit mapping preserving logical measurement semantics.
    """
    def __init__(self, hardware_graph: RealHardwareGraph, beta: float = 2.0, beam_width: int = 4):
        self.hw = hardware_graph
        self.backend = hardware_graph.backend
        self.beta = beta
        self.beam_width = beam_width
        self.raw_router = GraphPlacementRouterV2(self.hw, beta=self.beta, beam_width=self.beam_width)

    def compile(self, logical_circuit: QuantumCircuit, initial_layout: dict, use_calibration: bool = True):
        """
        Routes the logical circuit using the fixed initial layout.
        
        Args:
            logical_circuit: Logical QuantumCircuit with measurements.
            initial_layout: Dict mapping logical qubit index (int) -> physical qubit index (int).
            use_calibration: Boolean indicating whether to use calibration telemetry or topology-only.
        
        Returns:
            Dictionary with compiled physical circuit and detailed compiler metrics.
        """
        if use_calibration:
            self.raw_router.refresh_costs()

        routed_circuit, num_swaps, final_layout, history = self.raw_router.route_circuit(
            logical_circuit, initial_layout, use_calibration=use_calibration
        )

        # Decompose directly onto backend target basis with identity initial_layout
        # to ensure Qiskit transpiler decomposes gates into native CZ basis without altering routing.
        decomposed_circuit = transpile(
            routed_circuit,
            target=self.backend.target,
            initial_layout=list(range(self.backend.num_qubits)),
            optimization_level=1
        )

        ops = decomposed_circuit.count_ops()
        cz_count = ops.get('cz', 0)
        total_depth = decomposed_circuit.depth()

        # Compute 2-qubit depth
        two_q_circuit = QuantumCircuit(*decomposed_circuit.qregs)
        for inst in decomposed_circuit.data:
            if len(inst.qubits) == 2 and inst.operation.name == 'cz':
                two_q_circuit.append(inst.operation, inst.qubits, inst.clbits)
        two_q_depth = two_q_circuit.depth()

        # Identify physical qubits actually touched
        active_physical = set()
        for inst in decomposed_circuit.data:
            for q in inst.qubits:
                active_physical.add(decomposed_circuit.find_bit(q).index)

        return {
            "physical_circuit": decomposed_circuit,
            "routed_intermediate_circuit": routed_circuit,
            "initial_layout": initial_layout,
            "final_layout": final_layout,
            "swaps_inserted": num_swaps,
            "swap_history": history,
            "total_depth": total_depth,
            "two_qubit_depth": two_q_depth,
            "cz_count": cz_count,
            "total_ops": sum(ops.values()),
            "active_physical_qubits": sorted(list(active_physical))
        }
