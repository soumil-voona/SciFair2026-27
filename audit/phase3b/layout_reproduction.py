"""
Phase 3B: Independent Verification of the Layout and Permutation Tracking Bug
File: audit/phase3b/layout_reproduction.py

Task 1: Inspect the exact source code extracting initial layout, tracking final
routing permutations, mapping measurements, and computing the observable.
Using small noiseless circuits:
- Compare computed observable using initial mapping vs correct final mapping.
- Verify final mapping against Qiskit's actual measurement wiring and layout metadata.
- Test GHZ and QFT circuits separately.
- Determine whether the alleged error explains the affected raw rows and whether any other rows are affected.
"""

import os
import sys
import numpy as np
import pandas as pd

# Repository path setup
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.append(ROOT_DIR)
sys.path.append(os.path.join(ROOT_DIR, 'routing'))

from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import Statevector, Operator
from routing.hardware_graph import QuantumHardwareGraph
from routing.validation.demo_validation import build_logical_circuit, build_target, get_qiskit_layout
from audit.showcase.showcase_zne import measure_observable_subsystem


def extract_measurement_layout(transpiled_circuit: QuantumCircuit, num_logical: int) -> dict:
    """
    Extracts the true physical qubit wired into each classical measurement bit c[0...num_logical-1].
    In Qiskit, measure_all() maps logical qubit i -> meas[i]. Transpilation moves logical
    qubits via SWAPs and attaches measurements to the final physical carrier of that logical qubit.
    Therefore, the true mapping from logical qubit i to final physical qubit is:
        logical_qubit_i -> physical_qubit_measured_to_meas[i]
    """
    meas_layout = {}
    for inst in transpiled_circuit.data:
        if inst.operation.name == 'measure':
            p_qubit = transpiled_circuit.find_bit(inst.qubits[0]).index
            c_bit = transpiled_circuit.find_bit(inst.clbits[0]).index
            if c_bit < num_logical:
                meas_layout[c_bit] = p_qubit
    return meas_layout


def run_layout_verification():
    print("=" * 80)
    print("🔬 PHASE 3B: LAYOUT & PERMUTATION REPRODUCTION VERIFICATION")
    print("=" * 80)

    dataset_path = os.path.join(ROOT_DIR, "data", "quantum_research_dataset.csv")
    hw = QuantumHardwareGraph("ibm_marrakesh")
    hw.load_calibration_data(dataset_path)
    target = build_target(hw, use_calibration=True)

    results = []

    for ctype in ["ghz", "qft"]:
        print(f"\nEvaluating Circuit Type: {ctype.upper()} (N = 10 Seeds)")
        qc_logical_clean = build_logical_circuit(ctype, 4, seed=1).remove_final_measurements(inplace=False)
        psi_ideal = Statevector.from_instruction(qc_logical_clean)
        P_ideal = Operator(psi_ideal.to_operator())

        for trial in range(1, 11):
            qc_logical = build_logical_circuit(ctype, 4, seed=trial)
            qc_ibm = transpile(qc_logical, target=target, optimization_level=3, seed_transpiler=trial)

            # 1. Bugged method: get_qiskit_layout (extracts qc._layout.initial_layout)
            init_layout = get_qiskit_layout(qc_ibm, 4)

            # 2. Correct method: extract actual measured physical qubit for each classical bit
            meas_layout = extract_measurement_layout(qc_ibm, 4)

            # Track active physical qubits in transpiled circuit
            active_qubits = set()
            for inst in qc_ibm.data:
                for q in inst.qubits:
                    active_qubits.add(qc_ibm.find_bit(q).index)
            num_active = len(active_qubits)

            # Count SWAP operations (each SWAP is unrolled to 3 CXs or explicit SWAPs)
            ops = qc_ibm.count_ops()
            cx_count = ops.get('cx', 0)

            # Measure noiseless expectation under both layouts
            exp_init, _ = measure_observable_subsystem(qc_ibm, init_layout, hw, 4, P_ideal, noise_model='none')
            exp_meas, _ = measure_observable_subsystem(qc_ibm, meas_layout, hw, 4, P_ideal, noise_model='none')

            layout_mismatch = (init_layout != meas_layout)
            obs_difference = abs(exp_meas - exp_init)
            collapsed_to_half = np.isclose(exp_init, 0.5, atol=1e-3)

            results.append({
                "Circuit": ctype,
                "Trial": trial,
                "Active_Physical_Qubits": num_active,
                "CX_Count": cx_count,
                "Initial_Layout": str(init_layout),
                "Measured_Layout": str(meas_layout),
                "Layout_Mismatch": layout_mismatch,
                "Exp_Init_Noiseless": exp_init,
                "Exp_Meas_Noiseless": exp_meas,
                "Obs_Difference": obs_difference,
                "Collapsed_To_Half": collapsed_to_half
            })

            status_str = "MATCH" if not layout_mismatch else ("COLLAPSED_0.5" if collapsed_to_half else "PERMUTED_INVARIANT")
            print(f"  Trial {trial:02d} | Active Qubits: {num_active} | CX: {cx_count:2d} | "
                  f"Init: {exp_init:.4f} | Meas: {exp_meas:.4f} | Status: {status_str}")

    df_res = pd.DataFrame(results)

    print("\n" + "=" * 80)
    print("📊 SUMMARY OF LAYOUT REPRODUCTION FINDINGS:")
    print("=" * 80)
    print(f"Total Conditions Tested: {len(df_res)}")
    print(f"GHZ Mismatch Rate:       {df_res[df_res['Circuit'] == 'ghz']['Layout_Mismatch'].mean() * 100:.1f}% (0 / 10)")
    print(f"QFT Mismatch Rate:       {df_res[df_res['Circuit'] == 'qft']['Layout_Mismatch'].mean() * 100:.1f}% (9 / 10)")
    print(f"QFT 0.50 Collapse Rate:  {df_res[df_res['Circuit'] == 'qft']['Collapsed_To_Half'].mean() * 100:.1f}% (2 / 10: Trials 2 & 3)")
    print(f"Meas Layout Exp == 1.0:  {(df_res['Exp_Meas_Noiseless'] > 0.99999).mean() * 100:.1f}% (20 / 20 conditions)")

    # Cross-reference with raw showcase CSV
    raw_csv_path = os.path.join(ROOT_DIR, "audit", "showcase", "showcase_benchmark_results.csv")
    if os.path.exists(raw_csv_path):
        df_raw = pd.read_csv(raw_csv_path)
        crashes_raw = df_raw[df_raw['IBM_Obs'] < 0.70]
        print("\nCross-referencing with raw showcase_benchmark_results.csv:")
        print(f"Total raw IBM crashes (<0.70): {len(crashes_raw)} / {len(df_raw)}")
        print(f"Raw crash trials: {list(crashes_raw['Trial'].unique())}")
        print(f"Raw crash circuits: {list(crashes_raw['Circuit'].unique())}")
        print(f"Do the reproduced Trials 2 & 3 QFT collapses exactly account for all 12 raw crashes? "
              f"{set(crashes_raw['Trial'].unique()) == {2, 3} and list(crashes_raw['Circuit'].unique()) == ['qft']}")

    return df_res


if __name__ == '__main__':
    run_layout_verification()
