import os
import sys
import numpy as np
import pandas as pd
from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import Statevector, Operator

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'routing')))

from routing.hardware_graph import QuantumHardwareGraph
from routing.validation.demo_validation import (
    build_logical_circuit,
    build_target,
    generate_scenario_metadata,
    inject_regional_failure,
    get_qiskit_layout
)
from audit.phase2.strict_simulator import (
    validate_circuit_native_basis,
    build_strict_noisy_subsystem
)
from audit.phase2.corrected_l1_router import CorrectedL1Router
from audit.phase2.corrected_zne import (
    fold_native_circuit,
    measure_observable_subsystem,
    extrapolate_observable
)

def run_pilot():
    print("=" * 70)
    print("🔬 RUNNING PHASE 2 OFFLINE VALIDATION PILOT (Strict & Fair)")
    print("=" * 70)
    
    hw = QuantumHardwareGraph("ibm_marrakesh")
    hw.load_calibration_data("data/quantum_research_dataset.csv")
    
    router_calib = CorrectedL1Router(hw)
    router_unweighted = CorrectedL1Router(hw) # Ablation: unweighted router
    
    rng = np.random.default_rng(2026)
    
    # Target 4-qubit circuits
    circuits = ['ghz', 'qft']
    severities = ['mild', 'severe']
    
    records = []
    
    for ctype in circuits:
        for sev in severities:
            print(f"\n---> Testing Condition: Circuit={ctype}, Severity={sev}")
            center, _ = generate_scenario_metadata(hw, 'random', rng)
            failure_zone, snapshot, center = inject_regional_failure(hw, sev, center)
            hw.update_weights()
            
            qc_logical = build_logical_circuit(ctype, 4, seed=42)
            
            # Ground truth ideal reference operator:
            # We measure the Projector onto the ideal target state P_ideal = |psi_ideal><psi_ideal|
            # <P_ideal> = Tr(rho |psi><psi|) = <psi|rho|psi> (Physical State Overlap Observable)
            qc_log_clean = qc_logical.remove_final_measurements(inplace=False)
            psi_ideal = Statevector.from_instruction(qc_log_clean)
            P_ideal = Operator(psi_ideal.to_operator())
            
            # ----------------------------------------------------
            # Condition A: Standard IBM Level 3 Transpiler (Fair Native Basis)
            # ----------------------------------------------------
            target = build_target(hw, use_calibration=True)
            qc_ibm = transpile(qc_logical, target=target, optimization_level=3, seed_transpiler=42)
            validate_circuit_native_basis(qc_ibm)
            layout_ibm = get_qiskit_layout(qc_ibm, 4)
            
            exp_ibm, _ = measure_observable_subsystem(qc_ibm, layout_ibm, hw, 4, P_ideal)
            depth_ibm = qc_ibm.depth()
            cx_ibm = qc_ibm.count_ops().get('cx', 0)
            
            # ----------------------------------------------------
            # Condition B: IBM Level 3 + Native ZNE
            # ----------------------------------------------------
            scales = [1.0, 2.0, 3.0]
            ibm_scaled_obs = [exp_ibm]
            for s in [2.0, 3.0]:
                folded = fold_native_circuit(qc_ibm, s, rng=rng)
                exp_s, _ = measure_observable_subsystem(folded, layout_ibm, hw, 4, P_ideal)
                ibm_scaled_obs.append(exp_s)
            exp_ibm_zne = extrapolate_observable(scales, ibm_scaled_obs, model='richardson')
            
            # ----------------------------------------------------
            # Condition C: Corrected L1 Calibration-Aware Routing
            # ----------------------------------------------------
            comp_l1 = router_calib.compile(qc_logical, use_calibration=True)
            qc_l1 = comp_l1["physical_circuit"]
            layout_l1 = comp_l1["initial_layout"]
            validate_circuit_native_basis(qc_l1)
            
            exp_l1, _ = measure_observable_subsystem(qc_l1, layout_l1, hw, 4, P_ideal)
            depth_l1 = comp_l1["total_depth"]
            cx_l1 = comp_l1["cx_count"]
            swaps_l1 = comp_l1["swaps_inserted"]
            
            # ----------------------------------------------------
            # Condition D: Corrected L1 + Native ZNE (Phase L3)
            # ----------------------------------------------------
            l1_scaled_obs = [exp_l1]
            for s in [2.0, 3.0]:
                folded = fold_native_circuit(qc_l1, s, rng=rng)
                exp_s, _ = measure_observable_subsystem(folded, layout_l1, hw, 4, P_ideal)
                l1_scaled_obs.append(exp_s)
            exp_l3 = extrapolate_observable(scales, l1_scaled_obs, model='richardson')
            
            # ----------------------------------------------------
            # Condition E (Ablation): Custom Router UNWEIGHTED (Calibration-Blind)
            # ----------------------------------------------------
            comp_unweighted = router_unweighted.compile(qc_logical, use_calibration=False)
            qc_unw = comp_unweighted["physical_circuit"]
            layout_unw = comp_unweighted["initial_layout"]
            exp_unw, _ = measure_observable_subsystem(qc_unw, layout_unw, hw, 4, P_ideal)
            
            # Restore snapshot
            for q, props in snapshot.items():
                hw.qubit_properties[q] = dict(props)
            hw.update_weights()
            
            print(f"  [IBM L3] Depth: {depth_ibm:2d} | CX: {cx_ibm:2d} | <P>: {exp_ibm:.4f} -> ZNE: {exp_ibm_zne:.4f}")
            print(f"  [L1 Cal] Depth: {depth_l1:2d} | CX: {cx_l1:2d} (SWAPs: {swaps_l1}) | <P>: {exp_l1:.4f} -> L3: {exp_l3:.4f}")
            print(f"  [Ablate] Unweighted Router <P>: {exp_unw:.4f}")
            
            records.append({
                "Circuit": ctype,
                "Severity": sev,
                "IBM_Depth": depth_ibm,
                "IBM_CX": cx_ibm,
                "IBM_Obs": exp_ibm,
                "IBM_ZNE_Obs": exp_ibm_zne,
                "L1_Depth": depth_l1,
                "L1_CX": cx_l1,
                "L1_SWAPs": swaps_l1,
                "L1_Obs": exp_l1,
                "L3_Obs": exp_l3,
                "Ablation_Unweighted_Obs": exp_unw
            })
            
    df = pd.DataFrame(records)
    output_path = "audit/phase2/pilot_validation_results.csv"
    df.to_csv(output_path, index=False)
    print("\n" + "=" * 70)
    print(f"PILOT EXECUTION COMPLETE. Saved to {output_path}")
    print("=" * 70)
    print(df.to_string())
    return df

if __name__ == '__main__':
    run_pilot()
