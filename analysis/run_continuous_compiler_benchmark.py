"""
Runner for Fair Continuous Compiler Benchmark vs IBM Qiskit (Levels 1, 2, 3)
=============================================================================
Runs multi-pass continuous calibration-aware compilation and Hermitian ZNE
against IBM Qiskit Transpiler optimization levels on the ibm_marrakesh heavy-hex processor.
Saves results to analysis/continuous_compiler_benchmark_results.csv.
"""

import os
import sys
import pandas as pd
from qiskit import QuantumCircuit
from qiskit.quantum_info import SparsePauliOp

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'ml-model')))
from continuous_compiler_optimizer import ContinuousQuantumCompiler

def build_test_circuits():
    circuits = {}
    
    # 1. Bell State (2-qubit)
    qc_bell = QuantumCircuit(2)
    qc_bell.h(0)
    qc_bell.cx(0, 1)
    circuits["Bell_2Q"] = (qc_bell, SparsePauliOp("ZZ"), 1.0)
    
    # 2. GHZ-4 (4-qubit)
    qc_ghz4 = QuantumCircuit(4)
    qc_ghz4.h(0)
    for i in range(3):
        qc_ghz4.cx(i, i+1)
    circuits["GHZ_4Q"] = (qc_ghz4, SparsePauliOp("ZZZZ"), 1.0)
    
    # 3. GHZ-6 (6-qubit)
    qc_ghz6 = QuantumCircuit(6)
    qc_ghz6.h(0)
    for i in range(5):
        qc_ghz6.cx(i, i+1)
    circuits["GHZ_6Q"] = (qc_ghz6, SparsePauliOp("ZZZZZZ"), 1.0)
    
    # 4. Linear Graph State 4 (4-qubit) - Stabilizer Generator K_0 = X_0 Z_1
    qc_lg4 = QuantumCircuit(4)
    for i in range(4):
        qc_lg4.h(i)
    for i in range(3):
        qc_lg4.cz(i, i+1)
    circuits["LinearGraph_4Q"] = (qc_lg4, SparsePauliOp("IIZX"), 1.0)
    
    # 5. Entangling Chain 4 (4-qubit) - Preserved Bell Stabilizer
    qc_ec4 = QuantumCircuit(4)
    qc_ec4.h(0)
    qc_ec4.h(2)
    qc_ec4.cx(0, 1)
    qc_ec4.cx(2, 3)
    qc_ec4.cx(1, 2)
    circuits["EntanglingChain_4Q"] = (qc_ec4, SparsePauliOp("IIZZ"), 1.0)
    
    return circuits

def main():
    print("="*75)
    print("FAIR HEAD-TO-HEAD QUANTUM COMPILER BENCHMARK: CONTINUOUS L1-L3 VS IBM QISKIT")
    print("Target Architecture: ibm_marrakesh (156-qubit Heron r2 Heavy-Hex)")
    print("Hardware Calibration Provenance: 2026-10-13T03:43:02+00:00 Snapshot")
    print("Noise Model: Calibrated T1, T2, Readout, SX/X Gate Errors, and Coupler CZ Errors")
    print("="*75)
    
    compiler = ContinuousQuantumCompiler(backend_name="ibm_marrakesh")
    test_circuits = build_test_circuits()
    
    df_results = compiler.run_fair_head_to_head_benchmark(test_circuits, num_optimization_passes=20)
    
    output_path = "analysis/continuous_compiler_benchmark_results.csv"
    df_results.to_csv(output_path, index=False)
    print(f"\n[SUCCESS] Benchmark results saved to: {output_path}")
    print("\nSummary Results Table:")
    print(df_results[["circuit_name", "compiler_arm", "transpiled_depth", "num_2q_gates", "unmitigated_expectation", "mitigated_expectation", "absolute_error"]].to_string())

if __name__ == "__main__":
    main()
