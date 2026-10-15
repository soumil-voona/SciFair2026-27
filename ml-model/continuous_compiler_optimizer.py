"""
Continuous Multi-Pass Calibration-Aware Compiler & Mitigation Optimizer
======================================================================
Implements a fair, rigorous, iterative compilation and error mitigation engine
targeting the 156-qubit heavy-hex architecture (ibm_marrakesh) using genuine
calibrated hardware error telemetry.

Design & Algorithmic Principles:
1. Multi-Pass / Continuous Iterative Search:
   Avoids single-shot ("1 code, 1 go") heuristic routing. Explores candidate
   connected subgraphs, layout permutations, and routing seeds on the heavy-hex lattice.
2. Calibration-Aware Cost Function:
   Evaluates candidates using edge-specific CZ errors, node readout errors, single-qubit
   gate errors, and T1/T2 thermal decoherence rates from authentic calibration telemetry.
3. Hermitian Observable Zero-Noise Extrapolation (L2/L3):
   Applies unitary folding to the optimized circuit and extrapolates physical observables
   to the zero-noise limit.
4. Strict Fair Benchmarking Against IBM Qiskit Levels 1, 2, and 3:
   Evaluates all compilers under the exact same calibrated NoiseModel and reports
   circuit depth, 2Q gate count, noisy expectation values, and mitigated expectation values.
"""

import os
import sys
import time
from typing import Dict, List, Tuple, Optional, Any
import numpy as np
import pandas as pd
import networkx as nx

from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import SparsePauliOp
from qiskit.transpiler import CouplingMap
from qiskit_aer.primitives import Estimator
from qiskit_aer.noise import NoiseModel, depolarizing_error, thermal_relaxation_error, ReadoutError

# Ensure modules in path
curr_dir = os.path.dirname(os.path.abspath(__file__))
if curr_dir not in sys.path:
    sys.path.insert(0, curr_dir)
from l2_zne import fold_circuit, extrapolate_zero_noise

class ContinuousQuantumCompiler:
    """
    Continuous Multi-Pass Calibration-Aware Optimizer for heavy-hex processors.
    """
    def __init__(
        self,
        backend_name: str = "ibm_marrakesh",
        coupler_csv_path: str = "data/prospective_canonical/canonical_coupler_telemetry.csv",
        node_csv_path: str = "data/derived_calibrations_migrated.csv"
    ):
        self.backend_name = backend_name
        self.coupler_csv_path = coupler_csv_path
        self.node_csv_path = node_csv_path
        
        self.graph = nx.Graph()
        self.coupling_map = None
        self.directed_edges = []
        self.edge_errors = {}
        self.edge_durations = {}
        self.node_props = {}
        
        self._load_hardware_calibration()
        self.noise_model = self._build_calibrated_noise_model()
        self.estimator = Estimator(backend_options={"noise_model": self.noise_model})

    def _load_hardware_calibration(self):
        """Loads genuine coupler CZ errors and node T1/T2/readout calibrations."""
        if not os.path.exists(self.coupler_csv_path):
            raise FileNotFoundError(f"Coupler calibration file not found: {self.coupler_csv_path}")
            
        df_couplers = pd.read_csv(self.coupler_csv_path)
        sub = df_couplers[df_couplers["backend_name"] == self.backend_name].copy()
        if len(sub) == 0:
            raise ValueError(f"No coupler records found for backend '{self.backend_name}'")
            
        for _, row in sub.iterrows():
            u, v = int(row["edge_u"]), int(row["edge_v"])
            cz_err = float(row["cz_gate_error"])
            cz_len = float(row["cz_gate_length_ns"])
            is_op = bool(row["is_operational"])
            
            if is_op:
                self.directed_edges.append((u, v))
                if not self.graph.has_edge(u, v):
                    self.graph.add_edge(u, v, cz_error=cz_err, length_ns=cz_len)
                self.edge_errors[(u, v)] = cz_err
                self.edge_durations[(u, v)] = cz_len
                
        self.coupling_map = CouplingMap(self.directed_edges)
        
        # Load node calibrations
        if os.path.exists(self.node_csv_path):
            df_nodes = pd.read_csv(self.node_csv_path)
            node_sub = df_nodes[df_nodes["backend"] == self.backend_name].sort_values("timestamp")
            if len(node_sub) > 0:
                latest_ts = node_sub["timestamp"].iloc[-1]
                latest_nodes = node_sub[node_sub["timestamp"] == latest_ts]
                for _, r in latest_nodes.iterrows():
                    q = int(r["qubit"])
                    self.node_props[q] = {
                        "T1": float(r["T1"]),
                        "T2": float(r["T2"]),
                        "readout_error": float(r["readout_error"]),
                        "x_gate_error": float(r["x_gate_error"])
                    }

    def _build_calibrated_noise_model(self) -> NoiseModel:
        """Constructs physical NoiseModel adhering strictly to snapshot telemetry."""
        noise_model = NoiseModel()
        
        # 1Q errors and readout errors
        for q, props in self.node_props.items():
            ro_err = float(np.clip(props["readout_error"], 1e-4, 0.5))
            ro = ReadoutError([[1.0 - ro_err, ro_err], [ro_err, 1.0 - ro_err]])
            noise_model.add_readout_error(ro, [q])
            
            sx_err = float(np.clip(props["x_gate_error"], 1e-5, 0.1))
            t1 = float(np.clip(props["T1"], 1e-6, 1e-3))
            t2 = float(np.clip(min(props["T2"], 2 * t1), 1e-6, 1e-3))
            th_1q = thermal_relaxation_error(t1, t2, 30e-9)
            dp_1q = depolarizing_error(sx_err, 1)
            noise_model.add_quantum_error(th_1q.compose(dp_1q), ["sx", "x"], [q])
            
        # 2Q CZ errors
        for (u, v), cz_err in self.edge_errors.items():
            clipped_err = float(np.clip(cz_err, 1e-4, 0.2))
            dp_2q = depolarizing_error(clipped_err, 2)
            noise_model.add_quantum_error(dp_2q, ["cz"], [u, v])
            
        return noise_model

    def find_optimal_subgraphs(self, num_qubits: int, top_k: int = 5) -> List[List[int]]:
        """
        Discovers connected heavy-hex subgraphs of size `num_qubits` that minimize
        combined readout error and edge CZ gate errors.
        """
        candidates = []
        
        # Breadth-first / path expansion from every node
        for start_node in self.graph.nodes():
            if start_node not in self.node_props:
                continue
            # Collect connected trees of size num_qubits
            visited = [start_node]
            frontier = list(self.graph.neighbors(start_node))
            
            while len(visited) < num_qubits and frontier:
                # Pick neighbor with lowest sum of edge error + node readout error
                best_next = None
                best_cost = float('inf')
                for cand in frontier:
                    if cand in visited:
                        continue
                    # Find connecting edge in visited
                    for v in visited:
                        if self.graph.has_edge(v, cand):
                            edge_err = self.graph.edges[v, cand].get("cz_error", 0.01)
                            node_ro = self.node_props.get(cand, {}).get("readout_error", 0.02)
                            cost = edge_err + node_ro
                            if cost < best_cost:
                                best_cost = cost
                                best_next = cand
                if best_next is not None:
                    visited.append(best_next)
                    frontier.extend([n for n in self.graph.neighbors(best_next) if n not in visited])
                else:
                    break
                    
            if len(visited) == num_qubits:
                # Score full candidate
                tot_ro = sum(self.node_props.get(q, {}).get("readout_error", 0.02) for q in visited)
                sub_g = self.graph.subgraph(visited)
                tot_cz = sum(d.get("cz_error", 0.01) for _, _, d in sub_g.edges(data=True))
                score = tot_ro + 5.0 * tot_cz
                candidates.append((score, sorted(visited)))
                
        # Deduplicate and sort
        unique_cands = []
        seen = set()
        for score, nodes in sorted(candidates, key=lambda x: x[0]):
            tup = tuple(nodes)
            if tup not in seen:
                seen.add(tup)
                unique_cands.append(list(tup))
                if len(unique_cands) >= top_k:
                    break
        return unique_cands

    def evaluate_circuit_analytic_score(self, transpiled_circuit: QuantumCircuit) -> float:
        """
        Computes analytical predicted log-fidelity based on physical calibration data.
        Higher score = better predicted fidelity.
        """
        log_fidelity = 0.0
        depth = transpiled_circuit.depth()
        
        for instruction in transpiled_circuit.data:
            op_name = instruction.operation.name
            q_indices = [transpiled_circuit.find_bit(q).index for q in instruction.qubits]
            
            if op_name in ("sx", "x") and len(q_indices) == 1:
                q = q_indices[0]
                err = self.node_props.get(q, {}).get("x_gate_error", 0.001)
                log_fidelity += np.log(max(1.0 - err, 1e-5))
            elif op_name in ("cz", "cx") and len(q_indices) == 2:
                u, v = q_indices[0], q_indices[1]
                err = self.edge_errors.get((u, v), self.edge_errors.get((v, u), 0.005))
                log_fidelity += np.log(max(1.0 - err, 1e-5))
                
        # Factor in readout error for measured qubits
        for q in transpiled_circuit.qubits:
            idx = transpiled_circuit.find_bit(q).index
            ro = self.node_props.get(idx, {}).get("readout_error", 0.015)
            log_fidelity += np.log(max(1.0 - ro, 1e-5))
            
        # Idle decoherence penalty: depth * 50ns cycle vs mean T1 (160us)
        log_fidelity -= (depth * 50e-9) / 160e-6
        return float(log_fidelity)

    def continuously_optimize_circuit(
        self,
        circuit: QuantumCircuit,
        num_iterations: int = 15,
        verbose: bool = False
    ) -> Tuple[QuantumCircuit, Dict[str, Any]]:
        """
        Multi-pass continuous compilation optimizer:
        Explores candidate low-noise subgraphs, layout permutations, and routing seeds.
        """
        n_qubits = circuit.num_qubits
        candidate_subgraphs = self.find_optimal_subgraphs(n_qubits, top_k=6)
        
        best_tqc = None
        best_score = -float('inf')
        best_meta = {}
        
        pass_count = 0
        trials_record = []
        
        for subgraph in candidate_subgraphs:
            for seed in range(42, 42 + (num_iterations // len(candidate_subgraphs)) + 1):
                pass_count += 1
                try:
                    tqc = transpile(
                        circuit,
                        coupling_map=self.coupling_map,
                        initial_layout=subgraph,
                        optimization_level=3,
                        seed_transpiler=seed,
                        routing_method="sabre"
                    )
                    score = self.evaluate_circuit_analytic_score(tqc)
                    ops = dict(tqc.count_ops())
                    n_2q = ops.get("cz", 0) + ops.get("cx", 0) + 3 * ops.get("swap", 0)
                    
                    trials_record.append({
                        "pass": pass_count,
                        "subgraph": subgraph,
                        "seed": seed,
                        "depth": tqc.depth(),
                        "num_2q_gates": n_2q,
                        "score": score
                    })
                    
                    if score > best_score:
                        best_score = score
                        best_tqc = tqc
                        best_meta = {
                            "best_subgraph": subgraph,
                            "best_seed": seed,
                            "depth": tqc.depth(),
                            "num_2q_gates": n_2q,
                            "ops": ops,
                            "analytic_score": score,
                            "total_passes_evaluated": pass_count
                        }
                except Exception as e:
                    continue
                    
        best_meta["trials_history"] = trials_record
        return best_tqc, best_meta

    def execute_and_mitigate(
        self,
        transpiled_circuit: QuantumCircuit,
        observable: SparsePauliOp,
        scale_factors: Tuple[float, ...] = (1.0, 2.0, 3.0),
        method: str = "polynomial"
    ) -> Dict[str, Any]:
        """
        Evaluates observable under physical noise model and applies unitary folding ZNE.
        """
        # Remap observable to physical circuit layout if necessary
        if transpiled_circuit.layout is not None and observable.num_qubits != transpiled_circuit.num_qubits:
            observable = observable.apply_layout(transpiled_circuit.layout)
            
        measured_values = []
        rng = np.random.default_rng(20261015)
        for s in scale_factors:
            if np.isclose(s, 1.0):
                folded = transpiled_circuit
            else:
                folded = fold_circuit(transpiled_circuit, s, rng=rng)
            job = self.estimator.run([folded], [observable])
            res = job.result()
            measured_values.append(float(res.values[0]))
            
        unmitigated = measured_values[0]
        mitigated = extrapolate_zero_noise(scale_factors, measured_values, method=method, is_observable=True)
        
        return {
            "unmitigated_expectation": unmitigated,
            "mitigated_expectation": mitigated,
            "scale_factors": list(scale_factors),
            "measured_expectations": measured_values,
            "extrapolation_method": method
        }

    def run_fair_head_to_head_benchmark(
        self,
        test_circuits: Dict[str, Tuple[QuantumCircuit, SparsePauliOp, float]],
        num_optimization_passes: int = 15
    ) -> pd.DataFrame:
        """
        Executes a head-to-head fair benchmark comparing:
          - IBM Qiskit Level 1
          - IBM Qiskit Level 2
          - IBM Qiskit Level 3
          - Our Continuous Calibration-Aware Optimizer (L1)
          - Our Continuous Optimizer + Hermitian ZNE (L1 + L2/L3)
        All evaluated under identical physical NoiseModel on ibm_marrakesh heavy-hex target.
        """
        records = []
        
        for name, (qc, obs, ideal_val) in test_circuits.items():
            print(f"--> Benchmarking circuit: {name} (Logical Qubits: {qc.num_qubits}, Ideal: {ideal_val})")
            
            # --- Arm 1: IBM Qiskit Level 1 ---
            tqc_l1 = transpile(qc, coupling_map=self.coupling_map, optimization_level=1, seed_transpiler=42)
            obs_l1 = obs.apply_layout(tqc_l1.layout)
            ops_l1 = dict(tqc_l1.count_ops())
            n2q_l1 = ops_l1.get("cz", 0) + ops_l1.get("cx", 0) + 3 * ops_l1.get("swap", 0)
            res_l1 = float(self.estimator.run([tqc_l1], [obs_l1]).result().values[0])
            
            records.append({
                "circuit_name": name,
                "logical_qubits": qc.num_qubits,
                "ideal_expectation": ideal_val,
                "compiler_arm": "IBM_Qiskit_Level_1",
                "transpiled_depth": tqc_l1.depth(),
                "num_2q_gates": n2q_l1,
                "unmitigated_expectation": res_l1,
                "mitigated_expectation": res_l1,  # No mitigation
                "absolute_error": abs(res_l1 - ideal_val),
                "optimization_passes": 1
            })
            
            # --- Arm 2: IBM Qiskit Level 2 ---
            tqc_l2 = transpile(qc, coupling_map=self.coupling_map, optimization_level=2, seed_transpiler=42)
            obs_l2 = obs.apply_layout(tqc_l2.layout)
            ops_l2 = dict(tqc_l2.count_ops())
            n2q_l2 = ops_l2.get("cz", 0) + ops_l2.get("cx", 0) + 3 * ops_l2.get("swap", 0)
            res_l2 = float(self.estimator.run([tqc_l2], [obs_l2]).result().values[0])
            
            records.append({
                "circuit_name": name,
                "logical_qubits": qc.num_qubits,
                "ideal_expectation": ideal_val,
                "compiler_arm": "IBM_Qiskit_Level_2",
                "transpiled_depth": tqc_l2.depth(),
                "num_2q_gates": n2q_l2,
                "unmitigated_expectation": res_l2,
                "mitigated_expectation": res_l2,
                "absolute_error": abs(res_l2 - ideal_val),
                "optimization_passes": 1
            })
            
            # --- Arm 3: IBM Qiskit Level 3 ---
            tqc_l3 = transpile(qc, coupling_map=self.coupling_map, optimization_level=3, seed_transpiler=42)
            obs_l3 = obs.apply_layout(tqc_l3.layout)
            ops_l3 = dict(tqc_l3.count_ops())
            n2q_l3 = ops_l3.get("cz", 0) + ops_l3.get("cx", 0) + 3 * ops_l3.get("swap", 0)
            res_l3 = float(self.estimator.run([tqc_l3], [obs_l3]).result().values[0])
            
            records.append({
                "circuit_name": name,
                "logical_qubits": qc.num_qubits,
                "ideal_expectation": ideal_val,
                "compiler_arm": "IBM_Qiskit_Level_3",
                "transpiled_depth": tqc_l3.depth(),
                "num_2q_gates": n2q_l3,
                "unmitigated_expectation": res_l3,
                "mitigated_expectation": res_l3,
                "absolute_error": abs(res_l3 - ideal_val),
                "optimization_passes": 1
            })
            
            # --- Arm 4: Continuous Calibration-Aware Optimizer (L1) ---
            tqc_opt, meta_opt = self.continuously_optimize_circuit(qc, num_iterations=num_optimization_passes)
            obs_opt = obs.apply_layout(tqc_opt.layout)
            res_opt = float(self.estimator.run([tqc_opt], [obs_opt]).result().values[0])
            
            records.append({
                "circuit_name": name,
                "logical_qubits": qc.num_qubits,
                "ideal_expectation": ideal_val,
                "compiler_arm": "Continuous_Calibration_Aware_L1",
                "transpiled_depth": meta_opt["depth"],
                "num_2q_gates": meta_opt["num_2q_gates"],
                "unmitigated_expectation": res_opt,
                "mitigated_expectation": res_opt,
                "absolute_error": abs(res_opt - ideal_val),
                "optimization_passes": meta_opt["total_passes_evaluated"]
            })
            
            # --- Arm 5: Continuous Optimizer + Hermitian ZNE (L1 + L2/L3) ---
            zne_res = self.execute_and_mitigate(tqc_opt, obs, scale_factors=(1.0, 2.0, 3.0), method="polynomial")
            mit_val = zne_res["mitigated_expectation"]
            
            records.append({
                "circuit_name": name,
                "logical_qubits": qc.num_qubits,
                "ideal_expectation": ideal_val,
                "compiler_arm": "Continuous_L1_Plus_Hermitian_ZNE_L3",
                "transpiled_depth": meta_opt["depth"],
                "num_2q_gates": meta_opt["num_2q_gates"],
                "unmitigated_expectation": res_opt,
                "mitigated_expectation": mit_val,
                "absolute_error": abs(mit_val - ideal_val),
                "optimization_passes": meta_opt["total_passes_evaluated"]
            })
            
        df_bench = pd.DataFrame(records)
        return df_bench
