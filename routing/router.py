import numpy as np
import networkx as nx
from qiskit import QuantumCircuit
from qiskit.circuit import Qubit

class GraphPlacementRouter:
    """
    Implements a graph-optimization router that:
    1. Finds an optimal initial layout (logical -> physical mapping) based on node scores and connectivity.
    2. Routes two-qubit gates by inserting SWAP gates along calibration-weighted paths.
    """
    def __init__(self, hardware_graph, beta=5.0):
        """
        Args:
            hardware_graph (QuantumHardwareGraph): The physical hardware representation.
            beta (float): Penalty weight for communication (distance) relative to node quality.
        """
        self.hw = hardware_graph
        self.beta = beta

    def extract_interaction_graph(self, circuit):
        """
        Extracts the interaction graph from a logical circuit.
        Nodes are logical qubit indices, edges are weighted by the count of 2-qubit gates.
        """
        interaction_graph = nx.Graph()
        # Initialize nodes
        for q in range(circuit.num_qubits):
            interaction_graph.add_node(q, weight=0)
            
        # Count interactions
        for instruction in circuit.data:
            operation = instruction.operation
            qubits = instruction.qubits
            
            # Count 2-qubit gates
            if len(qubits) == 2:
                # Get logical indices of the qubits
                u = circuit.find_bit(qubits[0]).index
                v = circuit.find_bit(qubits[1]).index
                
                if interaction_graph.has_edge(u, v):
                    interaction_graph.edges[u, v]["weight"] += 1
                else:
                    interaction_graph.add_edge(u, v, weight=1)
            elif len(qubits) == 1:
                u = circuit.find_bit(qubits[0]).index
                interaction_graph.nodes[u]["weight"] += 1
                
        return interaction_graph

    def find_optimal_mapping(self, circuit, use_calibration=True):
        """
        Finds a mapping from logical qubits to physical qubits.
        Minimizes: Sum of physical node scores + beta * Sum of path distances for interacting qubits.
        """
        logical_graph = self.extract_interaction_graph(circuit)
        num_logical = circuit.num_qubits
        
        # Get physical node scores
        physical_nodes = list(self.hw.graph.nodes)
        
        if use_calibration:
            node_scores = {p: self.hw.get_node_score(p) for p in physical_nodes}
            # Shortest path distances in the weighted hardware graph
            path_lengths = dict(nx.all_pairs_dijkstra_path_length(self.hw.graph, weight="weight"))
        else:
            node_scores = {p: 1.0 for p in physical_nodes}
            path_lengths = dict(nx.all_pairs_shortest_path_length(self.hw.graph))
            
        # Select best physical nodes as potential seeds (e.g. top 25 cleanest)
        sorted_physical = sorted(physical_nodes, key=lambda p: node_scores[p])
        seeds = sorted_physical[:25]
        
        best_mapping = None
        best_cost = float("inf")
        
        # Decide placement order of logical qubits based on connectivity
        # Place logical qubits with more gates first
        logical_degrees = sorted(
            list(logical_graph.nodes),
            key=lambda l: (logical_graph.degree(l, weight="weight"), logical_graph.nodes[l]["weight"]),
            reverse=True
        )
        
        for seed in seeds:
            mapping = {}  # logical -> physical
            mapped_physical = set()
            
            # Map the most connected logical qubit to the seed
            first_logical = logical_degrees[0]
            mapping[first_logical] = seed
            mapped_physical.add(seed)
            
            # Greedily place the remaining logical qubits
            for l in logical_degrees[1:]:
                best_p = None
                min_p_cost = float("inf")
                
                # We search physical nodes
                for p in physical_nodes:
                    if p in mapped_physical:
                        continue
                        
                    # Calculate cost for placing logical 'l' at physical 'p'
                    node_cost = node_scores[p]
                    comm_cost = 0.0
                    
                    # Sum distance to already mapped logical neighbors
                    for neighbor in logical_graph.neighbors(l):
                        if neighbor in mapping:
                            p_neighbor = mapping[neighbor]
                            dist = path_lengths[p].get(p_neighbor, 999.0)
                            edge_weight = logical_graph.edges[l, neighbor]["weight"]
                            comm_cost += edge_weight * dist
                            
                    total_p_cost = node_cost + self.beta * comm_cost
                    if total_p_cost < min_p_cost:
                        min_p_cost = total_p_cost
                        best_p = p
                        
                if best_p is not None:
                    mapping[l] = best_p
                    mapped_physical.add(best_p)
                else:
                    # Fallback (should not happen on connected component)
                    for p in physical_nodes:
                        if p not in mapped_physical:
                            mapping[l] = p
                            mapped_physical.add(p)
                            break
                            
            # Evaluate total cost of this mapping candidate
            total_cost = 0.0
            for l, p in mapping.items():
                total_cost += node_scores[p]
                
            for u, v in logical_graph.edges:
                p_u = mapping[u]
                p_v = mapping[v]
                dist = path_lengths[p_u].get(p_v, 999.0)
                edge_weight = logical_graph.edges[u, v]["weight"]
                total_cost += self.beta * edge_weight * dist
                
            if total_cost < best_cost:
                best_cost = total_cost
                best_mapping = mapping
                
        return best_mapping

    def route_circuit(self, logical_circuit, initial_layout, use_calibration=True):
        """
        Routes the logical circuit onto the physical backend by:
        1. Mapping qubits to the physical layout.
        2. Swapping qubits dynamically along Dijkstra shortest paths for non-local interactions.
        3. Returning a physical circuit and execution stats.
        """
        # Create a new physical circuit with size matching the backend and same classical registers
        physical_circuit = QuantumCircuit(self.hw.num_qubits)
        for creg in logical_circuit.cregs:
            physical_circuit.add_register(creg)
        
        # Track the active mapping: logical qubit index -> physical qubit index
        active_layout = initial_layout.copy()
        # Inverse mapping: physical qubit index -> logical qubit index (or None if empty)
        physical_to_logical = {p: None for p in range(self.hw.num_qubits)}
        for l, p in active_layout.items():
            physical_to_logical[p] = l
            
        num_swaps = 0
        
        # We define path weights based on routing mode
        weight_key = "weight" if use_calibration else None
        
        for instruction in logical_circuit.data:
            operation = instruction.operation
            qubits = instruction.qubits
            clbits = instruction.clbits
            
            if len(qubits) == 1:
                # Map single-qubit gate to the current physical qubit holding it
                logical_idx = logical_circuit.find_bit(qubits[0]).index
                physical_idx = active_layout[logical_idx]
                physical_circuit.append(operation, [physical_idx], clbits)
                
            elif len(qubits) == 2:
                # 2-qubit gate
                l_ctrl = logical_circuit.find_bit(qubits[0]).index
                l_tgt = logical_circuit.find_bit(qubits[1]).index
                
                p_ctrl = active_layout[l_ctrl]
                p_tgt = active_layout[l_tgt]
                
                # Check if physical qubits are adjacent in hardware
                if self.hw.graph.has_edge(p_ctrl, p_tgt):
                    physical_circuit.append(operation, [p_ctrl, p_tgt], clbits)
                else:
                    # Qubits are not adjacent, need to route using SWAP gates
                    # Find shortest path in hardware graph from p_ctrl to p_tgt
                    path = nx.shortest_path(self.hw.graph, source=p_ctrl, target=p_tgt, weight=weight_key)
                    
                    # We swap the control qubit along the path until it is adjacent to the target
                    # Path: [q_0, q_1, ..., q_k] where q_0 = p_ctrl and q_k = p_tgt
                    for i in range(len(path) - 2):
                        u = path[i]
                        v = path[i + 1]
                        
                        # Append SWAP to physical circuit
                        physical_circuit.swap(u, v)
                        num_swaps += 1
                        
                        # Update layout mapping
                        l_u = physical_to_logical[u]
                        l_v = physical_to_logical[v]
                        
                        # Update the virtual-to-physical locations
                        active_layout[l_ctrl] = v
                        physical_to_logical[v] = l_ctrl
                        physical_to_logical[u] = l_v
                        if l_v is not None:
                            active_layout[l_v] = u
                            
                    # Now the control qubit is at path[-2], which is adjacent to path[-1] (p_tgt)
                    p_ctrl_new = path[-2]
                    physical_circuit.append(operation, [p_ctrl_new, p_tgt], clbits)
                    
            elif len(qubits) == 0:
                # Barrier or other non-qubit operations
                physical_circuit.append(operation, [], clbits)
                
        return physical_circuit, num_swaps
