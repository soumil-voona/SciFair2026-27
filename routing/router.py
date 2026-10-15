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
            # Scale beta up drastically because weighted distances are very small (~0.01)
            # We want the cost of a SWAP (extra hop) to strongly outweigh minor node score differences,
            # unless a node is catastrophically collapsed (score > 50).
            effective_beta = self.beta * 50.0
        else:
            node_scores = {p: 1.0 for p in physical_nodes}
            path_lengths = dict(nx.all_pairs_shortest_path_length(self.hw.graph))
            effective_beta = self.beta
            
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
                            
                    total_p_cost = node_cost + effective_beta * comm_cost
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
                total_cost += effective_beta * edge_weight * dist
                
            if total_cost < best_cost:
                best_cost = total_cost
                best_mapping = mapping
                
        # SABRE Iterative Layout Refinement
        # Do a few forward-backward routing passes to organically settle the mapping
        current_mapping = best_mapping
        iterations = 2
        for _ in range(iterations):
            # Forward pass
            _, _, final_forward, _ = self.route_circuit(circuit, current_mapping, use_calibration)
            
            # Reverse circuit
            rev_circuit = circuit.reverse_ops()
            
            # Backward pass starting from final_forward
            _, _, final_backward, _ = self.route_circuit(rev_circuit, final_forward, use_calibration)
            
            # The final mapping of the backward pass is the new initial mapping for the forward pass
            current_mapping = final_backward
            
        return current_mapping

    def route_circuit(self, logical_circuit, initial_layout, use_calibration=True):
        """
        Routes the logical circuit onto the physical backend using a SABRE-style algorithm:
        1. Maintains a Front Layer of executable gates and a Lookahead Layer for heuristic scoring.
        2. Evaluates candidate SWAPs based on how they improve distances for current and future gates.
        3. Dynamically avoids noisy hardware paths while optimizing for minimal depth.
        """
        from qiskit.converters import circuit_to_dag
        
        physical_circuit = QuantumCircuit(self.hw.num_qubits)
        for creg in logical_circuit.cregs:
            physical_circuit.add_register(creg)
            
        active_layout = initial_layout.copy()
        physical_to_logical = {p: None for p in range(self.hw.num_qubits)}
        for l, p in active_layout.items():
            physical_to_logical[p] = l
            
        weight_key = "weight" if use_calibration else None
        
        # Precompute path matrices
        if use_calibration:
            dist_matrix = dict(nx.all_pairs_dijkstra_path_length(self.hw.graph, weight="weight"))
        else:
            dist_matrix = dict(nx.all_pairs_shortest_path_length(self.hw.graph))
            
        dag = circuit_to_dag(logical_circuit)
        front_layer = dag.front_layer()
        
        routing_history = []
        recent_swaps = []
        swap_count = 0
        
        while front_layer:
            if swap_count > 1000:
                print("WARNING: Router trapped in infinite loop. Breaking.")
                break
            
            executable_nodes = []
            for node in front_layer:
                if node.op.name in ['barrier', 'measure']:
                    executable_nodes.append(node)
                    continue
                
                qargs = node.qargs
                if len(qargs) <= 1:
                    executable_nodes.append(node)
                elif len(qargs) == 2:
                    l0 = logical_circuit.find_bit(qargs[0]).index
                    l1 = logical_circuit.find_bit(qargs[1]).index
                    p0 = active_layout.get(l0, None)
                    p1 = active_layout.get(l1, None)
                    if p0 is not None and p1 is not None and self.hw.graph.has_edge(p0, p1):
                        executable_nodes.append(node)
                        
            if executable_nodes:
                for node in executable_nodes:
                    qargs = node.qargs
                    cargs = node.cargs
                    op = node.op
                    
                    if len(qargs) == 0:
                        physical_circuit.append(op, [], cargs)
                    elif len(qargs) == 1:
                        l = logical_circuit.find_bit(qargs[0]).index
                        p = active_layout[l]
                        physical_circuit.append(op, [p], cargs)
                    elif len(qargs) == 2:
                        l0 = logical_circuit.find_bit(qargs[0]).index
                        l1 = logical_circuit.find_bit(qargs[1]).index
                        p0 = active_layout[l0]
                        p1 = active_layout[l1]
                        physical_circuit.append(op, [p0, p1], cargs)
                        
                    dag.remove_op_node(node)
                front_layer = dag.front_layer()
                recent_swaps.clear()  # Cleared because we successfully executed gates!
                continue
                
            # Need to insert SWAP
            front_logical_qubits = set()
            for node in front_layer:
                for q in node.qargs:
                    front_logical_qubits.add(logical_circuit.find_bit(q).index)
                    
            candidate_swaps = set()
            for l in front_logical_qubits:
                p = active_layout[l]
                for neighbor in self.hw.graph.neighbors(p):
                    candidate_swaps.add(tuple(sorted((p, neighbor))))
                    
            # Define lookahead nodes
            lookahead_nodes = set()
            for node in front_layer:
                for succ in dag.successors(node):
                    if hasattr(succ, 'op') and len(succ.qargs) == 2:
                        lookahead_nodes.add(succ)
                        
            best_swap = None
            best_score = float('inf')
            
            for swap in candidate_swaps:
                p_u, p_v = swap
                l_u = physical_to_logical[p_u]
                l_v = physical_to_logical[p_v]
                
                h_layout = active_layout.copy()
                if l_u is not None: h_layout[l_u] = p_v
                if l_v is not None: h_layout[l_v] = p_u
                    
                score = 0.0
                for node in front_layer:
                    if len(node.qargs) == 2:
                        l0 = logical_circuit.find_bit(node.qargs[0]).index
                        l1 = logical_circuit.find_bit(node.qargs[1]).index
                        score += dist_matrix[h_layout[l0]][h_layout[l1]]
                        
                lookahead_score = 0.0
                for node in lookahead_nodes:
                    l0 = logical_circuit.find_bit(node.qargs[0]).index
                    l1 = logical_circuit.find_bit(node.qargs[1]).index
                    lookahead_score += dist_matrix[h_layout[l0]][h_layout[l1]]
                    
                W = 0.5
                total_score = score + W * lookahead_score
                
                if use_calibration:
                    edge_err = self.hw.graph.edges[p_u, p_v]["error"] if self.hw.graph.has_edge(p_u, p_v) else 0.01
                    total_score += 15.0 * edge_err
                    
                if swap in recent_swaps:
                    total_score += 1000.0  # Huge penalty to prevent ping-pong loops
                    
                if total_score < best_score:
                    best_score = total_score
                    best_swap = swap
                    
            p_u, p_v = best_swap
            physical_circuit.swap(p_u, p_v)
            routing_history.append((p_u, p_v))
            recent_swaps.append(best_swap)
            swap_count += 1
            if len(recent_swaps) > 5:
                recent_swaps.pop(0)
            
            l_u = physical_to_logical[p_u]
            l_v = physical_to_logical[p_v]
            physical_to_logical[p_u] = l_v
            physical_to_logical[p_v] = l_u
            if l_u is not None: active_layout[l_u] = p_v
            if l_v is not None: active_layout[l_v] = p_u

        optimized, num_swaps = self._optimize_peephole(physical_circuit)
        return optimized, num_swaps, active_layout, routing_history

    def _optimize_peephole(self, circuit):
        """
        Runs a peephole optimization pass over the physical circuit to:
        1. Cancel adjacent identical CX gates.
        2. Merge consecutive RZ gates.
        """
        from qiskit.transpiler import PassManager
        from qiskit.transpiler.passes import InverseCancellation, Optimize1qGatesDecomposition
        from qiskit.circuit.library import CXGate
        
        pm = PassManager([
            InverseCancellation([CXGate()]),
            Optimize1qGatesDecomposition(basis=['rz', 'sx', 'x'])
        ])
        optimized_circuit = pm.run(circuit)
        
        num_swaps = optimized_circuit.count_ops().get('swap', 0)
        return optimized_circuit, num_swaps
