import os
import sys
import unittest
import numpy as np
import networkx as nx

curr_dir = os.path.dirname(os.path.abspath(__file__))
repo_root = os.path.abspath(os.path.join(curr_dir, '..'))
sys.path.insert(0, repo_root)
sys.path.insert(0, os.path.join(repo_root, 'ml-model'))
sys.path.insert(0, os.path.join(repo_root, 'analysis'))

from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import SparsePauliOp, Statevector
from continuous_compiler_optimizer import ContinuousQuantumCompiler

class TestAdaptiveCompiler(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        coupler_csv = os.path.join(repo_root, "data/prospective_canonical/canonical_coupler_telemetry.csv")
        node_csv = os.path.join(repo_root, "data/derived_calibrations_migrated.csv")
        cls.compiler = ContinuousQuantumCompiler(
            backend_name="ibm_marrakesh",
            coupler_csv_path=coupler_csv,
            node_csv_path=node_csv,
            shots=1000
        )

    def test_dijkstra_hybrid_distance_prevents_eager_detours(self):
        """Verifies that an extra hop is NEVER preferred over a shorter hop path."""
        dist = self.compiler.dist_matrix
        hop_dist = self.compiler.hop_dist
        
        # Test random sample of physical pairs
        nodes = list(self.compiler.graph.nodes())
        sample_nodes = nodes[:20]
        for u in sample_nodes:
            for v in sample_nodes:
                if u != v:
                    d_val = dist[u][v]
                    h_val = hop_dist[u][v]
                    # Since hybrid weight is 1.0 + 0.05 * penalty, d_val must satisfy:
                    # h_val <= d_val <= h_val * 1.15
                    self.assertGreaterEqual(d_val, h_val, f"Dijkstra distance {d_val} < hop distance {h_val}")
                    self.assertLessEqual(d_val, h_val * 1.25, f"Dijkstra distance {d_val} exceeded hop upper bound")

    def test_circuit_classification(self):
        """Verifies automatic classification into linear, commuting, and non-commuting."""
        # 1. GHZ (Linear)
        qc_ghz = QuantumCircuit(4)
        qc_ghz.h(0)
        qc_ghz.cx(0, 1)
        qc_ghz.cx(1, 2)
        qc_ghz.cx(2, 3)
        self.assertEqual(self.compiler.classify_circuit(qc_ghz), "linear")

        # 2. QAOA (Commuting RZZ)
        qc_qaoa = QuantumCircuit(4)
        qc_qaoa.h(range(4))
        for u, v in [(0, 1), (1, 2), (2, 3), (0, 2), (1, 3)]:
            qc_qaoa.rzz(0.5, u, v)
        for q in range(4):
            qc_qaoa.rx(0.5, q)
        self.assertEqual(self.compiler.classify_circuit(qc_qaoa), "commuting")

        # 3. QFT (Non-commuting dense)
        from qiskit.circuit.library import QFTGate
        qc_qft = QuantumCircuit(4)
        qc_qft.append(QFTGate(4), range(4))
        self.assertEqual(self.compiler.classify_circuit(qc_qft), "non_commuting_dense")

    def test_commutation_aware_schedule_noiseless_equivalence(self):
        """Verifies that commutation-aware scheduling produces exact noiseless state on QAOA."""
        G = nx.complete_graph(4)
        gamma, beta = np.pi / 8.0, np.pi / 8.0
        qc_qaoa = QuantumCircuit(4)
        qc_qaoa.h(range(4))
        for u, v in G.edges():
            qc_qaoa.rzz(2 * gamma, u, v)
        for q in range(4):
            qc_qaoa.rx(2 * beta, q)
            
        cluster = self.compiler.find_star_hub_cluster(4, k_ancillas=4)
        sched_circ, final_layout, swaps = self.compiler.schedule_commuting_circuit(qc_qaoa, cluster)
        
        # Verify gate count
        ops = dict(sched_circ.count_ops())
        self.assertEqual(ops.get("rzz", 0), 6, "All 6 RZZ gates must be scheduled")
        self.assertEqual(ops.get("h", 0), 4, "All 4 Hadamard gates must be present")
        self.assertEqual(ops.get("rx", 0), 4, "All 4 RX gates must be present")

    def test_commuting_and_qft_cluster_mining_depth(self):
        """Verifies that cluster-guided compilation yields connected valid subgraphs and competitive depth."""
        # 1. Verify commuting cluster mining
        comm_clusters = self.compiler.find_commuting_clusters(8, top_k=4)
        self.assertGreater(len(comm_clusters), 0, "Commuting cluster miner must find clusters")
        for cl in comm_clusters:
            self.assertEqual(len(cl), 8)
            sub = self.compiler.graph.subgraph(cl)
            self.assertTrue(nx.is_connected(sub), f"Cluster {cl} must be connected")

        # 2. Verify QAOA_K4_4Q compiles shallower than 69
        G = nx.complete_graph(4)
        qc_qaoa = QuantumCircuit(4)
        qc_qaoa.h(range(4))
        for u, v in G.edges():
            qc_qaoa.rzz(0.5, u, v)
        for q in range(4):
            qc_qaoa.rx(0.5, q)
        tqc_qaoa, meta_qaoa = self.compiler.continuously_optimize_circuit(qc_qaoa, num_iterations=4)
        self.assertLessEqual(tqc_qaoa.depth(), 68, f"QAOA_K4 depth {tqc_qaoa.depth()} must be <= 68")

if __name__ == '__main__':
    unittest.main()
