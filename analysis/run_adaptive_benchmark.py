"""
Comprehensive Benchmark Execution: Adaptive Continuous Quantum Compiler vs IBM Level 3
======================================================================================
Target Architecture: ibm_marrakesh (156 Qubits, Heavy-Hex Lattice)
Evaluates across:
1. Linear Workloads: GHZ_4Q, LinearGraph_4Q, EntanglingChain_4Q
2. Commuting Workloads: QAOA_K4_4Q, QAOA_Prism_6Q, QAOA_Cube_8Q
3. Non-Commuting Workloads: QFT_4Q, QFT_6Q
"""

import os
import sys
import time
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple

import qiskit
from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import SparsePauliOp

repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, repo_root)
sys.path.insert(0, os.path.join(repo_root, "ml-model"))
sys.path.insert(0, os.path.join(repo_root, "analysis"))

from continuous_compiler_optimizer import ContinuousQuantumCompiler
from independent_compiler_validator import build_audit_workload_suite

def main():
    print("="*85)
    print("   ADAPTIVE CONTINUOUS QUANTUM COMPILER VS IBM LEVEL 3 HEAD-TO-HEAD BENCHMARK")
    print("="*85)
    
    coupler_csv = os.path.join(repo_root, "data/prospective_canonical/canonical_coupler_telemetry.csv")
    node_csv = os.path.join(repo_root, "data/derived_calibrations_migrated.csv")
    
    compiler = ContinuousQuantumCompiler(
        backend_name="ibm_marrakesh",
        coupler_csv_path=coupler_csv,
        node_csv_path=node_csv,
        shots=20000
    )
    
    circuits = build_audit_workload_suite()
    test_suite = [
        "GHZ_4Q",
        "LinearGraph_4Q",
        "EntanglingChain_4Q",
        "QAOA_K4_4Q",
        "QAOA_Prism_6Q",
        "QAOA_Cube_8Q",
        "QFT_4Q",
        "QFT_6Q"
    ]
    
    records = []
    
    for name in test_suite:
        spec = circuits[name]
        qc = spec["circuit"]
        obs = spec["observable"]
        ideal = spec["ideal_expectation"]
        
        # 1. IBM Qiskit Level 3 Default
        t0 = time.time()
        tqc_ibm = transpile(
            qc,
            target=compiler.target,
            basis_gates=["cz", "rz", "sx", "x"],
            optimization_level=3,
            seed_transpiler=42
        )
        time_ibm = time.time() - t0
        obs_ibm = obs.apply_layout(tqc_ibm.layout)
        res_ibm = float(compiler.estimator.run([tqc_ibm], [obs_ibm]).result().values[0])
        err_ibm = abs(res_ibm - ideal)
        cz_ibm = dict(tqc_ibm.count_ops()).get("cz", 0)
        depth_ibm = tqc_ibm.depth()
        
        # 2. Adaptive Continuous Compiler (L1)
        t0 = time.time()
        tqc_our, meta_our = compiler.continuously_optimize_circuit(qc, num_iterations=15)
        time_our = time.time() - t0
        
        is_phys = meta_our.get("is_physical_wires", False)
        f_lay = meta_our.get("final_layout", None)
        
        # 3. Hermitian ZNE (L3)
        zne_res = compiler.execute_and_mitigate(
            tqc_our, obs,
            scale_factors=(1.0, 2.0, 3.0),
            method="exponential",
            final_layout=f_lay,
            is_physical_wires=is_phys
        )
        unmit_val = zne_res["unmitigated_expectation"]
        mit_val = zne_res["mitigated_expectation"]
        unmit_err = abs(unmit_val - ideal)
        mit_err = abs(mit_val - ideal)
        cz_our = meta_our["num_2q_gates"]
        depth_our = meta_our["depth"]
        
        depth_reduction_pct = ((depth_ibm - depth_our) / depth_ibm) * 100.0 if depth_ibm > 0 else 0.0
        err_reduction_pct = ((err_ibm - mit_err) / err_ibm) * 100.0 if err_ibm > 0 else 0.0
        
        print(f"\n--- {name} [{meta_our['category']}] ---")
        print(f"  Ideal Expectation:   {ideal:.4f}")
        print(f"  IBM L3 Default:      Depth = {depth_ibm:3d}, CZs = {cz_ibm:2d}, Error = {err_ibm:.4f}")
        print(f"  Our Adaptive L1:     Depth = {depth_our:3d}, CZs = {cz_our:2d}, Error = {unmit_err:.4f}")
        print(f"  Our L1 + ZNE (L3):   Depth = {depth_our:3d}, CZs = {cz_our:2d}, Error = {mit_err:.4f}")
        print(f"  -> Depth Delta:      {depth_reduction_pct:+.1f}%")
        print(f"  -> Fidelity Delta:   {err_reduction_pct:+.1f}% error reduction")
        
        records.append({
            "circuit": name,
            "category": meta_our["category"],
            "strategy": meta_our["strategy"],
            "ideal": ideal,
            "ibm_depth": depth_ibm,
            "ibm_cz": cz_ibm,
            "ibm_error": err_ibm,
            "our_depth": depth_our,
            "our_cz": cz_our,
            "our_unmit_error": unmit_err,
            "our_mit_error": mit_err,
            "depth_reduction_pct": depth_reduction_pct,
            "error_reduction_pct": err_reduction_pct,
            "ibm_compile_time_s": time_ibm,
            "our_compile_time_s": time_our
        })
        
    df = pd.DataFrame(records)
    out_dir = os.path.join(repo_root, "audit/20261029_adaptive_compiler_benchmark")
    os.makedirs(out_dir, exist_ok=True)
    out_csv = os.path.join(out_dir, "adaptive_compiler_benchmark_results.csv")
    df.to_csv(out_csv, index=False)
    
    print("\n" + "="*85)
    print(f"BENCHMARK COMPLETED SUCCESSFULLY! Saved to: {out_csv}")
    print("="*85)
    return df

if __name__ == "__main__":
    main()
