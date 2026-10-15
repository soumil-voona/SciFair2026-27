"""
Phase 4A: Repaired Failure Injection & Scenario Generation
File: audit/phase4/repaired_scenario.py

Ensures that failure injection parameters:
1. Actively degrade physical T1 and T2 relaxation times in the failure zone.
2. Actively degrade single-qubit gate errors and readout errors.
3. Actively degrade coupler edge errors on all adjacent physical links in the failure zone.
4. Provide clean reversible snapshotting for both node properties and edge attributes.
5. Guarantee monotonic physical severity ordering: Baseline < Mild < Severe.
"""

import networkx as nx


def inject_repaired_regional_failure(hw_graph, severity: str, center_qubit: int, radius_hops: int = 2):
    """
    Injects a localized physical defect cluster centered at center_qubit:
      - 'mild': Realistic drift (1.5x degradation in T1, T2, gate, readout, and coupler errors).
      - 'severe': Catastrophic localized breakdown (20x degradation in T1, T2, gate, readout, and coupler errors).
    
    Returns:
      failure_zone: list of physical qubits within radius_hops
      snapshot: dictionary restoring both node properties and edge attributes
      center_qubit: the center node
    """
    lengths = nx.single_source_shortest_path_length(hw_graph.graph, center_qubit, cutoff=radius_hops)
    failure_zone = list(lengths.keys())

    if severity == 'mild':
        mult_coherence = 1.5
        mult_gate = 1.5
        macro_state = 1
    elif severity == 'severe':
        mult_coherence = 20.0
        mult_gate = 20.0
        macro_state = 3
    else:
        raise ValueError(f"Unknown severity '{severity}'. Expected 'mild' or 'severe'.")

    node_snapshot = {}
    edge_snapshot = {}

    # 1. Mutate physical qubit properties
    for q in failure_zone:
        node_snapshot[q] = dict(hw_graph.qubit_properties[q])
        orig_t1 = hw_graph.qubit_properties[q]["T1"]
        orig_t2 = hw_graph.qubit_properties[q]["T2"]
        orig_gate = hw_graph.qubit_properties[q]["x_gate_error"]
        orig_ro = hw_graph.qubit_properties[q]["readout_error"]

        # Scale coherence times downward (lower T1/T2 = higher decoherence)
        new_t1 = max(1.0e-6, orig_t1 / mult_coherence)
        new_t2 = max(1.0e-6, orig_t2 / mult_coherence)
        # Ensure T2 <= 2 * T1
        new_t2 = min(new_t2, 2.0 * new_t1)

        # Scale gate errors upward
        new_gate = min(0.50, orig_gate * mult_gate)
        new_ro = min(0.50, orig_ro * mult_gate)

        hw_graph.qubit_properties[q]["T1"] = new_t1
        hw_graph.qubit_properties[q]["T2"] = new_t2
        hw_graph.qubit_properties[q]["x_gate_error"] = new_gate
        hw_graph.qubit_properties[q]["readout_error"] = new_ro
        hw_graph.qubit_properties[q]["Macro_State"] = macro_state

    # 2. Mutate physical coupler edge errors
    failure_set = set(failure_zone)
    for u, v in list(hw_graph.graph.edges()):
        if u in failure_set or v in failure_set:
            edge_snapshot[(u, v)] = dict(hw_graph.graph.edges[u, v])
            orig_err = hw_graph.graph.edges[u, v].get("error", 0.01)
            hw_graph.graph.edges[u, v]["error"] = min(0.80, orig_err * mult_gate)

    hw_graph.update_weights()

    snapshot = {
        "nodes": node_snapshot,
        "edges": edge_snapshot
    }
    return failure_zone, snapshot, center_qubit


def revert_repaired_regional_failure(hw_graph, snapshot: dict):
    """Restores hardware graph node properties and edge attributes from snapshot."""
    for q, props in snapshot.get("nodes", {}).items():
        hw_graph.qubit_properties[q] = dict(props)

    for (u, v), attrs in snapshot.get("edges", {}).items():
        if hw_graph.graph.has_edge(u, v):
            hw_graph.graph.edges[u, v].update(dict(attrs))

    hw_graph.update_weights()
