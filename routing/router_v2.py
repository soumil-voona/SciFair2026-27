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
        Incorporate Macro_State penalties dynamically to steer lookahead around defect zones.
        """
        G = self.hw.graph.copy()
        
        for u, v in G.edges:
            props_u = self.hw.get_qubit_properties(u)
            props_v = self.hw.get_qubit_properties(v)
            
            t1_u, t2_u = props_u.get("T1", 1e-4), props_u.get("T2", 1e-4)
            t1_v, t2_v = props_v.get("T1", 1e-4), props_v.get("T2", 1e-4)
            state_u = props_u.get("Macro_State", 0)
            state_v = props_v.get("Macro_State", 0)
            
            decay_rate = (1.0/max(t1_u, 1e-8) + 2.0/max(t2_u, 1e-8) + 1.0/max(t1_v, 1e-8) + 2.0/max(t2_v, 1e-8)) / 3.0
            epsilon = 1e-4 
            
            # Incorporate macrostate routing penalties
            penalty = 0.0
            if state_u == 3 or state_v == 3:
                penalty = 100.0
            elif state_u == 2 or state_v == 2:
                penalty = 5.0
            elif state_u == 1 or state_v == 1:
                penalty = 1.0
                
            cost_swap = 900e-9 * decay_rate + penalty + epsilon
            G.edges[u, v]["weight"] = cost_swap
            
        return dict(nx.all_pairs_dijkstra_path_length(G, weight="weight"))

    def refresh_costs(self):
        """Recomputes all-pairs shortest path costs using the latest hardware graph state."""
        self.dist_matrix = self._compute_exact_swap_costs()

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
                
        current_mapping = best_mapping
        for _ in range(2):
            _, _, final_forward, _ = self.route_circuit(circuit, current_mapping, use_calibration, bw=1)
            rev_circuit = circuit.reverse_ops()
            _, _, final_backward, _ = self.route_circuit(rev_circuit, final_forward, use_calibration, bw=1)
            current_mapping = final_backward
            
        return current_mapping

    def route_circuit(self, logical_circuit, initial_layout, use_calibration=True, bw=None):
        beam_width = bw if bw is not None else self.beam_width
        
        # 1. Build Lightweight Dependency Graph
        # We must use DAG extraction to be strictly equivalent to Qiskit's topological ordering.
        initial_dag = circuit_to_dag(logical_circuit)
        
        gate_list = []
        in_degree = []
        successors = []
        node_to_idx = {}
        
        op_nodes = initial_dag.op_nodes()
        for idx, node in enumerate(op_nodes):
            node_to_idx[node] = idx
            gate_list.append((node.op, node.qargs, node.cargs))
            in_degree.append(0)
            successors.append([])
            
        for node in op_nodes:
            u = node_to_idx[node]
            for succ in initial_dag.successors(node):
                if succ in node_to_idx:
                    v = node_to_idx[succ]
                    successors[u].append(v)
                    in_degree[v] += 1
                    
        initial_front_layer = frozenset(i for i, d in enumerate(in_degree) if d == 0)
            
        active_layout = initial_layout.copy()
        physical_to_logical = {p: None for p in range(self.hw.num_qubits)}
        for l, p in active_layout.items():
            physical_to_logical[p] = l
            
        dist_matrix = self.dist_matrix if use_calibration else dict(nx.all_pairs_shortest_path_length(self.hw.graph))
        
        # Beam state: (f_score, g_score, state_id, layout, p2l, front_layer, in_degree, applied_ops, history)
        beam = [(0.0, 0.0, 0, active_layout, physical_to_logical, initial_front_layer, in_degree, [], [])]
        state_id = 1
        
        loop_counter = 0
        while True:
            loop_counter += 1
            if loop_counter > 5000:
                raise TimeoutError("L1 Routing timed out (infinite loop detected in beam search).")
            # Check if any state is fully routed
            done_states = [state for state in beam if len(state[5]) == 0]
            if done_states:
                best_state = min(done_states, key=lambda s: s[0])
                
                # Reconstruct physical_circuit from applied_ops
                physical_circuit = QuantumCircuit(self.hw.num_qubits)
                for creg in logical_circuit.cregs:
                    physical_circuit.add_register(creg)
                for op in best_state[7]:
                    if op[0] == 'swap':
                        physical_circuit.swap(op[1], op[2])
                    else:
                        inst_op, p_qubits, c_bits = op[1], op[2], op[3]
                        physical_circuit.append(inst_op, p_qubits, c_bits)
                        
                optimized, num_swaps = self._optimize_peephole(physical_circuit)
                return optimized, num_swaps, best_state[3], best_state[8]
                
            new_beam = []
            
            for f_score, g_score, _, layout, p2l, front_layer, current_in_degree, applied_ops, history in beam:
                # Check for executable gates
                executable_idx = []
                for idx in front_layer:
                    inst_op, qargs, cargs = gate_list[idx]
                    if inst_op.name in ['barrier', 'measure']:
                        executable_idx.append(idx)
                        continue
                        
                    if len(qargs) <= 1:
                        executable_idx.append(idx)
                    elif len(qargs) == 2:
                        l0 = logical_circuit.find_bit(qargs[0]).index
                        l1 = logical_circuit.find_bit(qargs[1]).index
                        p0 = layout.get(l0, None)
                        p1 = layout.get(l1, None)
                        if p0 is not None and p1 is not None and self.hw.graph.has_edge(p0, p1):
                            executable_idx.append(idx)
                            
                if executable_idx:
                    # Execute all possible gates
                    new_in_degree = list(current_in_degree)
                    new_front_layer = set(front_layer)
                    new_applied_ops = list(applied_ops)
                    
                    # Strictly ordered execution matching reference topology
                    sorted_executable = sorted(executable_idx)
                    for idx in sorted_executable:
                        new_front_layer.remove(idx)
                        inst_op, qargs, cargs = gate_list[idx]
                        if len(qargs) == 0:
                            new_applied_ops.append(('gate', inst_op, [], cargs))
                        elif len(qargs) == 1:
                            l = logical_circuit.find_bit(qargs[0]).index
                            p = layout[l]
                            new_applied_ops.append(('gate', inst_op, [p], cargs))
                        elif len(qargs) == 2:
                            l0 = logical_circuit.find_bit(qargs[0]).index
                            l1 = logical_circuit.find_bit(qargs[1]).index
                            p0 = layout[l0]
                            p1 = layout[l1]
                            new_applied_ops.append(('gate', inst_op, [p0, p1], cargs))
                            
                        for succ in successors[idx]:
                            new_in_degree[succ] -= 1
                            if new_in_degree[succ] == 0:
                                new_front_layer.add(succ)
                                
                    new_front_layer = frozenset(new_front_layer)
                        
                    heuristic = 0.0
                    for idx in new_front_layer:
                        qargs = gate_list[idx][1]
                        if len(qargs) == 2:
                            l0 = logical_circuit.find_bit(qargs[0]).index
                            l1 = logical_circuit.find_bit(qargs[1]).index
                            heuristic += dist_matrix[layout[l0]][layout[l1]]
                    new_f = g_score + heuristic
                        
                    new_beam.append((new_f, g_score, state_id, layout, p2l, new_front_layer, new_in_degree, new_applied_ops, history))
                    state_id += 1
                    continue
                    
                # If no gates are executable, expand by generating 1-SWAP candidates
                front_logical_qubits = set()
                for idx in front_layer:
                    qargs = gate_list[idx][1]
                    for q in qargs:
                        front_logical_qubits.add(logical_circuit.find_bit(q).index)
                        
                candidate_swaps = set()
                for l in front_logical_qubits:
                    p = layout[l]
                    for neighbor in self.hw.graph.neighbors(p):
                        candidate_swaps.add(tuple(sorted((p, neighbor))))
                        
                # Lookahead sets for heuristic evaluation
                lookahead_idx_1 = set()
                for idx in front_layer:
                    for succ in successors[idx]:
                        if len(gate_list[succ][1]) == 2:
                            lookahead_idx_1.add(succ)
                lookahead_idx_2 = set()
                for idx in lookahead_idx_1:
                    for succ in successors[idx]:
                        if len(gate_list[succ][1]) == 2:
                            lookahead_idx_2.add(succ)
                            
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
                    for idx in front_layer:
                        qargs = gate_list[idx][1]
                        if len(qargs) == 2:
                            l0 = logical_circuit.find_bit(qargs[0]).index
                            l1 = logical_circuit.find_bit(qargs[1]).index
                            heuristic += dist_matrix[new_layout[l0]][new_layout[l1]]
                            
                    lookahead_h1 = 0.0
                    for idx in lookahead_idx_1:
                        qargs = gate_list[idx][1]
                        l0 = logical_circuit.find_bit(qargs[0]).index
                        l1 = logical_circuit.find_bit(qargs[1]).index
                        lookahead_h1 += dist_matrix[new_layout[l0]][new_layout[l1]]
                        
                    lookahead_h2 = 0.0
                    for idx in lookahead_idx_2:
                        qargs = gate_list[idx][1]
                        l0 = logical_circuit.find_bit(qargs[0]).index
                        l1 = logical_circuit.find_bit(qargs[1]).index
                        lookahead_h2 += dist_matrix[new_layout[l0]][new_layout[l1]]
                        
                    edge_cost = dist_matrix[p_u].get(p_v, 1.0) if use_calibration else 1.0
                    new_g = g_score + edge_cost
                    
                    # Ping pong penalty to avoid useless cycles in the beam
                    if len(history) > 0 and history[-1] == swap:
                        new_g += 1000.0 
                        
                    W1 = 0.5
                    W2 = 0.25
                    total_f = new_g + heuristic + W1 * lookahead_h1 + W2 * lookahead_h2
                    
                    new_applied_ops = list(applied_ops)
                    new_applied_ops.append(('swap', p_u, p_v))
                    new_history = list(history)
                    new_history.append(swap)
                    
                    new_beam.append((total_f, new_g, state_id, new_layout, new_p2l, frozenset(front_layer), current_in_degree, new_applied_ops, new_history))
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
            
        return QuantumCircuit(self.hw.num_qubits), 0, beam[0][3], beam[0][8] # fallback if fails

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
