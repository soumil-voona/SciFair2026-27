import os
import sys
import numpy as np
from qiskit import QuantumCircuit, transpile


sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'routing')))

from routing.hardware_graph import QuantumHardwareGraph
from routing.router_v2 import GraphPlacementRouterV2
from audit.phase2.strict_simulator import validate_circuit_native_basis

NATIVE_BASIS = ['rz', 'sx', 'x', 'cx']

class CorrectedL1Router:
    """
    Corrected L1 Calibration-Aware SABRE Router:
    1. Extracts interaction graph and computes dynamic calibration costs.
    2. Runs True Beam Search SABRE placement and routing.
    3. MANDATORY: Fully unrolls and translates all operations (including SWAP and CP gates)
       into the strict native hardware basis ['rz', 'sx', 'x', 'cx'].
    4. Validates native basis compliance prior to returning the compiled circuit.
    """
    def __init__(self, hardware_graph: QuantumHardwareGraph, beta: float = 2.0, beam_width: int = 4):
        self.hw = hardware_graph
        self.beta = beta
        self.beam_width = beam_width
        self.raw_router = GraphPlacementRouterV2(self.hw, beta=self.beta, beam_width=self.beam_width)
        
    def compile(self, logical_circuit: QuantumCircuit, use_calibration: bool = True):
        # 1. Optimal initial mapping
        init_mapping = self.raw_router.find_optimal_mapping(logical_circuit, use_calibration=use_calibration)
        
        # 2. SABRE routing
        routed_circuit, num_swaps, final_layout, history = self.raw_router.route_circuit(
            logical_circuit, init_mapping, use_calibration=use_calibration
        )
        
        # 3. Strict basis translation into native hardware target
        # Transpile into strict native basis WITHOUT re-routing (optimization_level=1 applies peephole 1Q simplification)
        decomposed_circuit = transpile(
            routed_circuit,
            basis_gates=NATIVE_BASIS,
            optimization_level=1
        )
        
        # 4. Enforce strict verification gate
        validate_circuit_native_basis(decomposed_circuit)
        
        # Extract native metrics
        ops = decomposed_circuit.count_ops()
        native_2q = ops.get('cx', 0)
        total_depth = decomposed_circuit.depth()
        
        # Calculate 2Q depth
        two_q_circuit = QuantumCircuit(*decomposed_circuit.qregs)
        for inst in decomposed_circuit.data:
            if len(inst.qubits) == 2 and inst.operation.name == 'cx':
                two_q_circuit.append(inst.operation, inst.qubits, inst.clbits)
        two_q_depth = two_q_circuit.depth()
        
        return {
            "physical_circuit": decomposed_circuit,
            "initial_layout": init_mapping,
            "final_layout": final_layout,
            "swaps_inserted": num_swaps,
            "total_depth": total_depth,
            "two_qubit_depth": two_q_depth,
            "cx_count": native_2q,
            "total_ops": sum(ops.values())
        }
