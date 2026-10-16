"""
Continuous Multi-Pass Calibration-Aware Compiler & Mitigation Optimizer
======================================================================
Implements a fair, rigorous, iterative compilation and error mitigation engine
targeting the 156-qubit heavy-hex architecture (ibm_marrakesh) using genuine
calibrated hardware error telemetry.

Design & Algorithmic Principles:
1. Native Physical Basis Enforcement:
   Transpiles strictly into native basis ['cz', 'rz', 'sx', 'x'] across ALL arms.
   Completely decomposes high-level H and CX gates into native pulses so every gate
   experiences authentic physical noise channels.
2. Fully Calibrated Qiskit Target:
   Populates a complete Qiskit Target with qubit T1/T2, sx/x gate errors, readout errors,
   and coupler CZ error rates and gate durations. Passes target=self.target to Qiskit
   transpilation for ALL arms, ensuring Qiskit Levels 1-3 have full access to calibration telemetry.
3. Accurate Active-Qubit Analytic Scoring:
   Evaluates candidate circuits by summing readout and single-qubit errors ONLY over
   the active physical qubits that participate in the circuit, plus coupler CZ errors
   and decoherence penalties.
4. Shot-Noise Free / High-Precision ZNE:
   Configures Aer Estimator with 100,000 shots (suppressing Monte Carlo variance to < 0.003)
   and applies bounded monotonic exponential / linear extrapolation on folded physical CZ gates.
"""

import os
import sys
import time
from typing import Dict, List, Tuple, Optional, Any, Set
import numpy as np
import pandas as pd
import networkx as nx

from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import SparsePauliOp
from qiskit.transpiler import CouplingMap, Target, InstructionProperties
from qiskit.circuit.library import CZGate, RZGate, SXGate, XGate, Measure
from qiskit.circuit import Parameter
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
        node_csv_path: str = "data/derived_calibrations_migrated.csv",
        shots: int = 100000
    ):
        self.backend_name = backend_name
        self.coupler_csv_path = coupler_csv_path
        self.node_csv_path = node_csv_path
        self.shots = shots
        
        self.graph = nx.Graph()
        self.coupling_map = None
        self.directed_edges = []
        self.edge_errors = {}
        self.edge_durations = {}
        self.node_props = {}
        
        self._load_hardware_calibration()
        self.target = self._build_calibrated_target()
        self.noise_model = self._build_calibrated_noise_model()
        self.estimator = Estimator(
            backend_options={"noise_model": self.noise_model},
            run_options={"shots": self.shots}
        )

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
            cz_len = float(row["cz_gate_length_ns"]) * 1e-9  # seconds
            is_op = bool(row["is_operational"])
            
            if is_op:
                self.directed_edges.append((u, v))
                if not self.graph.has_edge(u, v):
                    self.graph.add_edge(u, v, cz_error=cz_err, length_s=cz_len)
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

    def _build_calibrated_target(self) -> Target:
        """
        Builds a full Qiskit Target populated with authentic physical error rates and durations.
        Enables Qiskit's VF2Layout and SabreLayout to make calibration-informed choices.
        """
        num_qubits = 156
        target = Target(num_qubits=num_qubits)
        
        # RZ (virtual, zero error, zero duration)
        rz_props = {(q,): InstructionProperties(error=0.0, duration=0.0) for q in range(num_qubits)}
        target.add_instruction(RZGate(Parameter('lambda')), rz_props)
        
        # 1Q Gates (SX, X) and Measurement
        sx_props = {}
        x_props = {}
        meas_props = {}
        for q in range(num_qubits):
            props = self.node_props.get(q, {"x_gate_error": 0.001, "readout_error": 0.02})
            x_err = float(np.clip(props["x_gate_error"], 1e-5, 0.1))
            ro_err = float(np.clip(props["readout_error"], 1e-4, 0.5))
            sx_props[(q,)] = InstructionProperties(error=x_err / 2.0, duration=30e-9)
            x_props[(q,)] = InstructionProperties(error=x_err, duration=30e-9)
            meas_props[(q,)] = InstructionProperties(error=ro_err, duration=800e-9)
            
        target.add_instruction(SXGate(), sx_props)
        target.add_instruction(XGate(), x_props)
        target.add_instruction(Measure(), meas_props)
        
        # 2Q CZ Gates
        cz_props = {}
        for (u, v), cz_err in self.edge_errors.items():
            cz_dur = self.edge_durations.get((u, v), 68e-9)
            cz_props[(u, v)] = InstructionProperties(error=float(np.clip(cz_err, 1e-4, 0.5)), duration=cz_dur)
            
        target.add_instruction(CZGate(), cz_props)
        return target

    def _build_calibrated_noise_model(self) -> NoiseModel:
        """
        Constructs a complete NoiseModel adhering strictly to snapshot telemetry,
        including 1Q thermal/depolarizing, readout, and 2Q thermal/depolarizing channels.
        """
        noise_model = NoiseModel()
        
        # 1Q errors and readout errors
        for q in range(156):
            props = self.node_props.get(q, {"T1": 150e-6, "T2": 120e-6, "readout_error": 0.02, "x_gate_error": 0.001})
            ro_err = float(np.clip(props["readout_error"], 1e-4, 0.5))
            ro = ReadoutError([[1.0 - ro_err, ro_err], [ro_err, 1.0 - ro_err]])
            noise_model.add_readout_error(ro, [q])
            
            sx_err = float(np.clip(props["x_gate_error"], 1e-5, 0.1))
            t1 = float(np.clip(props["T1"], 1e-6, 1e-3))
            t2 = float(np.clip(min(props["T2"], 2 * t1), 1e-6, 1e-3))
            th_1q = thermal_relaxation_error(t1, t2, 30e-9)
            dp_1q = depolarizing_error(sx_err, 1)
            noise_model.add_quantum_error(th_1q.compose(dp_1q), ["sx", "x"], [q])
            
        # 2Q CZ errors with both depolarizing and thermal relaxation channels
        for (u, v), cz_err in self.edge_errors.items():
            clipped_err = float(np.clip(cz_err, 1e-4, 0.2))
            cz_dur = self.edge_durations.get((u, v), 68e-9)
            
            p_u = self.node_props.get(u, {"T1": 150e-6, "T2": 120e-6})
            p_v = self.node_props.get(v, {"T1": 150e-6, "T2": 120e-6})
            t1_u = float(np.clip(p_u["T1"], 1e-6, 1e-3))
            t2_u = float(np.clip(min(p_u["T2"], 2 * t1_u), 1e-6, 1e-3))
            t1_v = float(np.clip(p_v["T1"], 1e-6, 1e-3))
            t2_v = float(np.clip(min(p_v["T2"], 2 * t1_v), 1e-6, 1e-3))
            
            th_u = thermal_relaxation_error(t1_u, t2_u, cz_dur)
            th_v = thermal_relaxation_error(t1_v, t2_v, cz_dur)
            th_2q = th_u.tensor(th_v)
            dp_2q = depolarizing_error(clipped_err, 2)
            noise_model.add_quantum_error(th_2q.compose(dp_2q), ["cz"], [u, v])
            
        return noise_model

    def find_optimal_subgraphs(self, num_qubits: int, top_k: int = 5) -> List[List[int]]:
        """
        Discovers connected heavy-hex subgraphs of size `num_qubits` that minimize
        combined readout error and edge CZ gate errors.
        """
        candidates = []
        for start_node in self.graph.nodes():
            if start_node not in self.node_props:
                continue
            visited = [start_node]
            frontier = list(self.graph.neighbors(start_node))
            
            while len(visited) < num_qubits and frontier:
                best_next = None
                best_cost = float('inf')
                for cand in frontier:
                    if cand in visited:
                        continue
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
                tot_ro = sum(self.node_props.get(q, {}).get("readout_error", 0.02) for q in visited)
                sub_g = self.graph.subgraph(visited)
                tot_cz = sum(d.get("cz_error", 0.01) for _, _, d in sub_g.edges(data=True))
                score = tot_ro + 5.0 * tot_cz
                candidates.append((score, sorted(visited)))
                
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
        Sums readout error ONLY over active qubits that participate in the circuit.
        """
        log_fidelity = 0.0
        depth = transpiled_circuit.depth()
        active_qubits: Set[int] = set()
        
        for instruction in transpiled_circuit.data:
            op_name = instruction.operation.name
            if op_name in ("barrier", "id"):
                continue
            q_indices = [transpiled_circuit.find_bit(q).index for q in instruction.qubits]
            for q in q_indices:
                active_qubits.add(q)
                
            if op_name in ("sx", "x") and len(q_indices) == 1:
                q = q_indices[0]
                err = self.node_props.get(q, {}).get("x_gate_error", 0.001)
                log_fidelity += np.log(max(1.0 - err, 1e-5))
            elif op_name == "cz" and len(q_indices) == 2:
                u, v = q_indices[0], q_indices[1]
                err = self.edge_errors.get((u, v), self.edge_errors.get((v, u), 0.005))
                log_fidelity += np.log(max(1.0 - err, 1e-5))
                
        # Factor in readout error ONLY for active qubits
        for q in active_qubits:
            ro = self.node_props.get(q, {}).get("readout_error", 0.015)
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
        Strictly enforces native basis ['cz', 'rz', 'sx', 'x'].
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
                        target=self.target,
                        basis_gates=["cz", "rz", "sx", "x"],
                        initial_layout=subgraph,
                        optimization_level=3,
                        seed_transpiler=seed,
                        routing_method="sabre"
                    )
                    score = self.evaluate_circuit_analytic_score(tqc)
                    ops = dict(tqc.count_ops())
                    n_2q = ops.get("cz", 0)
                    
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
        method: str = "exponential"
    ) -> Dict[str, Any]:
        """
        Evaluates observable under physical noise model with 100k shots and applies unitary folding ZNE.
        """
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
        Executes a rigorous, un-blinded head-to-head fair benchmark comparing:
          - IBM Qiskit Level 1 (with Target)
          - IBM Qiskit Level 2 (with Target)
          - IBM Qiskit Level 3 (with Target)
          - Our Continuous Calibration-Aware Optimizer (L1)
          - Our Continuous Optimizer + Hermitian ZNE (L1 + L2/L3)
        ALL arms transpile to native basis ['cz', 'rz', 'sx', 'x'] using target=self.target.
        Evaluated under identical physical NoiseModel on ibm_marrakesh heavy-hex target.
        """
        records = []
        
        for name, (qc, obs, ideal_val) in test_circuits.items():
            print(f"--> Benchmarking circuit: {name} (Logical Qubits: {qc.num_qubits}, Ideal: {ideal_val})")
            
            # --- Arm 1: IBM Qiskit Level 1 (Target-Aware) ---
            tqc_l1 = transpile(qc, target=self.target, basis_gates=["cz", "rz", "sx", "x"], optimization_level=1, seed_transpiler=42)
            obs_l1 = obs.apply_layout(tqc_l1.layout)
            ops_l1 = dict(tqc_l1.count_ops())
            res_l1 = float(self.estimator.run([tqc_l1], [obs_l1]).result().values[0])
            
            records.append({
                "circuit_name": name,
                "logical_qubits": qc.num_qubits,
                "ideal_expectation": ideal_val,
                "compiler_arm": "IBM_Qiskit_Level_1",
                "transpiled_depth": tqc_l1.depth(),
                "num_2q_gates": ops_l1.get("cz", 0),
                "unmitigated_expectation": res_l1,
                "mitigated_expectation": res_l1,
                "absolute_error": abs(res_l1 - ideal_val),
                "optimization_passes": 1
            })
            
            # --- Arm 2: IBM Qiskit Level 2 (Target-Aware) ---
            tqc_l2 = transpile(qc, target=self.target, basis_gates=["cz", "rz", "sx", "x"], optimization_level=2, seed_transpiler=42)
            obs_l2 = obs.apply_layout(tqc_l2.layout)
            ops_l2 = dict(tqc_l2.count_ops())
            res_l2 = float(self.estimator.run([tqc_l2], [obs_l2]).result().values[0])
            
            records.append({
                "circuit_name": name,
                "logical_qubits": qc.num_qubits,
                "ideal_expectation": ideal_val,
                "compiler_arm": "IBM_Qiskit_Level_2",
                "transpiled_depth": tqc_l2.depth(),
                "num_2q_gates": ops_l2.get("cz", 0),
                "unmitigated_expectation": res_l2,
                "mitigated_expectation": res_l2,
                "absolute_error": abs(res_l2 - ideal_val),
                "optimization_passes": 1
            })
            
            # --- Arm 3: IBM Qiskit Level 3 (Target-Aware) ---
            tqc_l3 = transpile(qc, target=self.target, basis_gates=["cz", "rz", "sx", "x"], optimization_level=3, seed_transpiler=42)
            obs_l3 = obs.apply_layout(tqc_l3.layout)
            ops_l3 = dict(tqc_l3.count_ops())
            res_l3 = float(self.estimator.run([tqc_l3], [obs_l3]).result().values[0])
            
            records.append({
                "circuit_name": name,
                "logical_qubits": qc.num_qubits,
                "ideal_expectation": ideal_val,
                "compiler_arm": "IBM_Qiskit_Level_3",
                "transpiled_depth": tqc_l3.depth(),
                "num_2q_gates": ops_l3.get("cz", 0),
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
            zne_res = self.execute_and_mitigate(tqc_opt, obs, scale_factors=(1.0, 2.0, 3.0), method="exponential")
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
