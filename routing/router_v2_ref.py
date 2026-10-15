import numpy as np
import networkx as nx
import copy
from qiskit import QuantumCircuit
from qiskit.converters import circuit_to_dag

class GraphPlacementRouterV2:
    """
    Implements a True Beam Search SABRE router with exact physical log-reliability SWAP cost models.
    """
    def __init__(self, hardware_graph, beta=1.0, beam_width=4):
        self.hw = hardware_graph
        self.beta = beta
        self.beam_width = beam_width
        self.dist_matrix = self._compute_exact_swap_costs()
        
    def _compute_exact_swap_costs(self):
        """
        Computes shortest paths based on the EXACT simulated decoherence Negative Log-Probability cost of a SWAP.
        Cost_swap = -log(P_success) ≈ 900ns * (1/T1_a + 2/T2_a + 1/T1_b + 2/T2_b) / 3.0
        """
        G = self.hw.graph.copy()
        
        for u, v in G.edges:
            props_u = self.hw.get_qubit_properties(u)
            props_v = self.hw.get_qubit_properties(v)
            
            t1_u, t2_u = props_u.get("T1", 1e-4), props_u.get("T2", 1e-4)
            t1_v, t2_v = props_v.get("T1", 1e-4), props_v.get("T2", 1e-4)
            
            # The simulator assumes thermal relaxation for a 300ns CX is applied 3 times for a SWAP.
            # Total time = 900ns.
            # Fidelity ~ 1 - (t/3) * (1/T1 + 2/T2).
            # Negative log probability (additive cost) is approx the decay exponent:
            decay_rate = (1.0/max(t1_u, 1e-8) + 2.0/max(t2_u, 1e-8) + 1.0/max(t1_v, 1e-8) + 2.0/max(t2_v, 1e-8)) / 3.0
            epsilon = 1e-4 # Tie breaker to minimize depth when routing through identical clean regions
            
            cost_swap = 900e-9 * decay_rate + epsilon
            
            G.edges[u, v]["weight"] = cost_swap
            
        return dict(nx.all_pairs_dijkstra_path_length(G, weight="weight"))

    def extract_interaction_graph(self, circuit):
        interaction_graph = nx.Graph()
        for q in range(circuit.num_qubits):
            interaction_graph.add_node(q, weight=0)
            
        for instruction in circuit.data:
            qubits = instruction.qubits
            if len(qubits) == 2:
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
        Greedy deterministic mapping using log-reliability routing cost.
        """
        logical_graph = self.extract_interaction_graph(circuit)
        physical_nodes = list(self.hw.graph.nodes)
        
        if use_calibration:
            node_scores = {p: self.hw.get_node_score(p) for p in physical_nodes}
            path_lengths = self.dist_matrix
        else:
            node_scores = {p: 1.0 for p in physical_nodes}
            path_lengths = dict(nx.all_pairs_shortest_path_length(self.hw.graph))
            
        sorted_physical = sorted(physical_nodes, key=lambda p: node_scores[p])
        seeds = sorted_physical[:25]
        
        best_mapping = None
        best_cost = float("inf")
        
        logical_degrees = sorted(
            list(logical_graph.nodes),
            key=lambda l: (logical_graph.degree(l, weight="weight"), logical_graph.nodes[l]["weight"]),
            reverse=True
        )
        
        for seed in seeds:
            mapping = {}
            mapped_physical = set()
            mapping[logical_degrees[0]] = seed
            mapped_physical.add(seed)
            
            for l in logical_degrees[1:]:
                best_p = None
                min_p_cost = float("inf")
                
                for p in physical_nodes:
                    if p in mapped_physical:
                        continue
                        
                    node_cost = node_scores[p]
                    comm_cost = 0.0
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
                    for p in physical_nodes:
                        if p not in mapped_physical:
                            mapping[l] = p
                            mapped_physical.add(p)
                            break
                            
            total_cost = sum(node_scores[p] for p in mapping.values())
            for u, v in logical_graph.edges:
                p_u = mapping[u]
                p_v = mapping[v]
                dist = path_lengths[p_u].get(p_v, 999.0)
                edge_weight = logical_graph.edges[u, v]["weight"]
                total_cost += self.beta * edge_weight * dist
                
            if total_cost < best_cost:
                best_cost = total_cost
                best_mapping = mapping
                
        # Forward-Backward pass with beam search width=1 for deterministic placement refinement
        current_mapping = best_mapping
        for _ in range(2):
            _, _, final_forward, _ = self.route_circuit(circuit, current_mapping, use_calibration, bw=1)
            rev_circuit = circuit.reverse_ops()
            _, _, final_backward, _ = self.route_circuit(rev_circuit, final_forward, use_calibration, bw=1)
            current_mapping = final_backward
            
        return current_mapping

    def route_circuit(self, logical_circuit, initial_layout, use_calibration=True, bw=None):
        """
        True Beam Search SABRE.
        Explores top B candidate routings simultaneously, scoring them using A*-like formulation.
        """
        beam_width = bw if bw is not None else self.beam_width
        
        initial_dag = circuit_to_dag(logical_circuit)
        
        physical_circuit = QuantumCircuit(self.hw.num_qubits)
        for creg in logical_circuit.cregs:
            physical_circuit.add_register(creg)
            
        active_layout = initial_layout.copy()
        physical_to_logical = {p: None for p in range(self.hw.num_qubits)}
        for l, p in active_layout.items():
            physical_to_logical[p] = l
            
        dist_matrix = self.dist_matrix if use_calibration else dict(nx.all_pairs_shortest_path_length(self.hw.graph))
        
        # Beam state: (f_score, g_score, state_id, layout, p2l, dag, p_circ, history)
        beam = [(0.0, 0.0, 0, active_layout, physical_to_logical, initial_dag, physical_circuit, [])]
        state_id = 1
        
        while True:
            # Check if any state is fully routed
            done_states = [state for state in beam if not state[5].front_layer()]
            if done_states:
                best_state = min(done_states, key=lambda s: s[0])
                optimized, num_swaps = self._optimize_peephole(best_state[6])
                return optimized, num_swaps, best_state[3], best_state[7]
                
            new_beam = []
            
            for f_score, g_score, _, layout, p2l, dag, p_circ, history in beam:
                front_layer = dag.front_layer()
                
                # Check for executable gates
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
                        p0 = layout.get(l0, None)
                        p1 = layout.get(l1, None)
                        if p0 is not None and p1 is not None and self.hw.graph.has_edge(p0, p1):
                            executable_nodes.append(node)
                            
                if executable_nodes:
                    # Execute all possible gates (strictly beneficial, so no branching needed)
                    new_dag = copy.deepcopy(dag)
                    new_p_circ = p_circ.copy()
                    
                    # Remove nodes from new_dag that match executable_nodes
                    nodes_to_remove = []
                    for node in new_dag.front_layer():
                        for ex_node in executable_nodes:
                            if node.op == ex_node.op and node.qargs == ex_node.qargs and node.cargs == ex_node.cargs:
                                nodes_to_remove.append(node)
                                break
                    
                    for node in nodes_to_remove:
                        qargs = node.qargs
                        cargs = node.cargs
                        op = node.op
                        if len(qargs) == 0:
                            new_p_circ.append(op, [], cargs)
                        elif len(qargs) == 1:
                            l = logical_circuit.find_bit(qargs[0]).index
                            p = layout[l]
                            new_p_circ.append(op, [p], cargs)
                        elif len(qargs) == 2:
                            l0 = logical_circuit.find_bit(qargs[0]).index
                            l1 = logical_circuit.find_bit(qargs[1]).index
                            p0 = layout[l0]
                            p1 = layout[l1]
                            new_p_circ.append(op, [p0, p1], cargs)
                        new_dag.remove_op_node(node)
                        
                    # Recalculate heuristic distance after executing gates
                    heuristic = 0.0
                    for n in new_dag.front_layer():
                        if len(n.qargs) == 2:
                            l0 = logical_circuit.find_bit(n.qargs[0]).index
                            l1 = logical_circuit.find_bit(n.qargs[1]).index
                            heuristic += dist_matrix[layout[l0]][layout[l1]]
                    new_f = g_score + heuristic
                        
                    new_beam.append((new_f, g_score, state_id, layout, p2l, new_dag, new_p_circ, history))
                    state_id += 1
                    continue
                    
                # If no gates are executable, expand by generating 1-SWAP candidates
                front_logical_qubits = set()
                for node in front_layer:
                    for q in node.qargs:
                        front_logical_qubits.add(logical_circuit.find_bit(q).index)
                        
                candidate_swaps = set()
                for l in front_logical_qubits:
                    p = layout[l]
                    for neighbor in self.hw.graph.neighbors(p):
                        candidate_swaps.add(tuple(sorted((p, neighbor))))
                        
                # Lookahead sets for heuristic evaluation
                lookahead_nodes = set()
                for node in front_layer:
                    for succ in dag.successors(node):
                        if hasattr(succ, 'op') and len(succ.qargs) == 2:
                            lookahead_nodes.add(succ)
                lookahead_nodes_2 = set()
                for node in lookahead_nodes:
                    for succ in dag.successors(node):
                        if hasattr(succ, 'op') and len(succ.qargs) == 2:
                            lookahead_nodes_2.add(succ)
                            
                for swap in candidate_swaps:
                    p_u, p_v = swap
                    l_u = p2l[p_u]
                    l_v = p2l[p_v]
                    
                    new_layout = layout.copy()
                    new_p2l = p2l.copy()
                    
                    if l_u is not None: new_layout[l_u] = p_v
                    if l_v is not None: new_layout[l_v] = p_u
                    new_p2l[p_u] = l_v
                    new_p2l[p_v] = l_u
                    
                    heuristic = 0.0
                    for node in front_layer:
                        if len(node.qargs) == 2:
                            l0 = logical_circuit.find_bit(node.qargs[0]).index
                            l1 = logical_circuit.find_bit(node.qargs[1]).index
                            heuristic += dist_matrix[new_layout[l0]][new_layout[l1]]
                            
                    lookahead_h1 = 0.0
                    for node in lookahead_nodes:
                        l0 = logical_circuit.find_bit(node.qargs[0]).index
                        l1 = logical_circuit.find_bit(node.qargs[1]).index
                        lookahead_h1 += dist_matrix[new_layout[l0]][new_layout[l1]]
                        
                    lookahead_h2 = 0.0
                    for node in lookahead_nodes_2:
                        l0 = logical_circuit.find_bit(node.qargs[0]).index
                        l1 = logical_circuit.find_bit(node.qargs[1]).index
                        lookahead_h2 += dist_matrix[new_layout[l0]][new_layout[l1]]
                        
                    # g is the accumulated path cost
                    edge_cost = dist_matrix[p_u].get(p_v, 1.0) if use_calibration else 1.0
                    new_g = g_score + edge_cost
                    
                    # Ping pong penalty to avoid useless cycles in the beam
                    if len(history) > 0 and history[-1] == swap:
                        new_g += 1000.0 
                        
                    W1 = 0.5
                    W2 = 0.25
                    total_f = new_g + heuristic + W1 * lookahead_h1 + W2 * lookahead_h2
                    
                    new_p_circ = p_circ.copy()
                    new_p_circ.swap(p_u, p_v)
                    new_history = history.copy()
                    new_history.append(swap)
                    
                    new_beam.append((total_f, new_g, state_id, new_layout, new_p2l, dag, new_p_circ, new_history))
                    state_id += 1
                    
            if not new_beam:
                print("WARNING: Empty beam. Stuck.")
                break
                
            # Truncate to top B, filtering duplicates
            unique_beam = []
            seen = set()
            for s in sorted(new_beam, key=lambda x: x[0]):
                state_hash = hash(frozenset(s[3].items()))
                if state_hash not in seen:
                    seen.add(state_hash)
                    unique_beam.append(s)
                    if len(unique_beam) >= beam_width:
                        break
            beam = unique_beam
            
        optimized, num_swaps = self._optimize_peephole(beam[0][6])
        return optimized, num_swaps, beam[0][3], beam[0][7]

    def _optimize_peephole(self, circuit):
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
