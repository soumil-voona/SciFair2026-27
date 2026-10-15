import os
import sys
import numpy as np
import networkx as nx
from qiskit import QuantumCircuit, transpile

# Include routing directory in path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'routing')))

from routing.router_v2 import GraphPlacementRouterV2


class RealHardwareGraph:
    """
    Constructs a weighted hardware graph directly from a physical IBM backend
    (e.g., ibm_marrakesh, 156-qubit Heron architecture), replacing the idealized
    12x13 grid with the actual heavy-hex coupling map and real timestamped calibration metrics.
    """
    def __init__(self, backend, calibration_snapshot=None):
        self.backend = backend
        self.backend_name = backend.name
        self.num_qubits = backend.num_qubits
        self.graph = nx.DiGraph()

        # Build topology from real backend coupling map
        cm = backend.coupling_map
        if cm is not None:
            for u, v in cm.get_edges():
                self.graph.add_edge(u, v)
        else:
            raise ValueError(f"Backend {backend.name} does not have a coupling map.")

        self.qubit_properties = {}
        props = backend.properties()
        target = backend.target
        qp = target.qubit_properties

        for q in range(self.num_qubits):
            # Extract T1 and T2 from target or fallback to properties
            t1 = qp[q].t1 if (qp and q < len(qp) and qp[q] and qp[q].t1 is not None) else None
            t2 = qp[q].t2 if (qp and q < len(qp) and qp[q] and qp[q].t2 is not None) else None

            # Readout error
            try:
                ro = props.readout_error(q) if props else 0.01
            except Exception:
                ro = 0.01

            # Single-qubit SX gate error
            try:
                sx_err = props.gate_error('sx', [q]) if props else 0.0003
            except Exception:
                sx_err = 0.0003

            # Identify uncalibrated / defective qubits
            is_defective = (t1 is None or t2 is None or t1 <= 0 or t2 <= 0)
            macro_state = 3 if is_defective else 0

            self.qubit_properties[q] = {
                'T1': t1 if t1 is not None and t1 > 0 else 1e-4,
                'T2': t2 if t2 is not None and t2 > 0 else 1e-4,
                'readout_error': float(ro) if ro is not None else 0.01,
                'x_gate_error': float(sx_err) if sx_err is not None else 0.0003,
                'Macro_State': macro_state
            }

        self.update_weights()

    def update_weights(self):
        """
        Computes physical node scores and edge weights from live calibration metrics.
        """
        w_t1 = 1e-6
        w_t2 = 1e-6
        w_readout = 20.0
        w_gate = 1000.0

        for q in self.graph.nodes:
            p = self.qubit_properties.get(q, {})
            state = p.get('Macro_State', 0)
            state_penalty = 50.0 if state == 3 else 0.0

            score = (
                w_t1 * (1.0 / max(p.get('T1', 1e-4), 1e-8)) +
                w_t2 * (1.0 / max(p.get('T2', 1e-4), 1e-8)) +
                w_readout * p.get('readout_error', 0.01) +
                w_gate * p.get('x_gate_error', 0.0003) +
                state_penalty
            )
            self.graph.nodes[q]['score'] = score

        # Two-qubit edge weights (CZ error rate on directed pairs)
        props = self.backend.properties()
        for u, v in self.graph.edges:
            state_u = self.qubit_properties.get(u, {}).get('Macro_State', 0)
            state_v = self.qubit_properties.get(v, {}).get('Macro_State', 0)

            try:
                cz_err = props.gate_error('cz', [u, v]) if props else None
            except Exception:
                cz_err = None

            if cz_err is None or cz_err <= 0:
                gate_u = self.qubit_properties[u]['x_gate_error']
                gate_v = self.qubit_properties[v]['x_gate_error']
                cz_err = 10.0 * gate_v + 2.0 * gate_u

            edge_penalty = 100.0 if (state_u == 3 or state_v == 3) else 0.0
            weight = float(cz_err) + edge_penalty + 0.01

            self.graph.edges[u, v]['weight'] = weight
            self.graph.edges[u, v]['error'] = min(0.99, float(cz_err))

    def get_qubit_properties(self, q):
        return self.qubit_properties.get(q, {})

    def get_node_score(self, q):
        return self.graph.nodes[q].get('score', 1.0)


class RealHardwareL1Router:
    """
    Hardware-adapted L1 Calibration-Aware SABRE Router:
    1. Operates on physical IBM backend connectivity and calibration metrics.
    2. Executes beam search placement and routing on the true coupling map.
    3. Guarantees 100% native basis decomposition (rz, sx, x, cz, measure) matching backend target.
    4. Preserves all routing decisions without Qiskit rerouting.
    """
    def __init__(self, hardware_graph: RealHardwareGraph, beta: float = 2.0, beam_width: int = 4):
        self.hw = hardware_graph
        self.backend = hardware_graph.backend
        self.beta = beta
        self.beam_width = beam_width
        self.raw_router = GraphPlacementRouterV2(self.hw, beta=self.beta, beam_width=self.beam_width)

    def refresh_costs(self):
        self.raw_router.refresh_costs()

    def compile(self, logical_circuit: QuantumCircuit, use_calibration: bool = True):
        if use_calibration:
            self.refresh_costs()

        init_mapping = self.raw_router.find_optimal_mapping(logical_circuit, use_calibration=use_calibration)

        routed_circuit, num_swaps, final_layout, history = self.raw_router.route_circuit(
            logical_circuit, init_mapping, use_calibration=use_calibration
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

        return {
            "physical_circuit": decomposed_circuit,
            "routed_intermediate_circuit": routed_circuit,
            "initial_layout": init_mapping,
            "final_layout": final_layout,
            "swaps_inserted": num_swaps,
            "total_depth": total_depth,
            "two_qubit_depth": two_q_depth,
            "cz_count": cz_count,
            "total_ops": sum(ops.values())
        }
