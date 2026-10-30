"""
Protocol C: Non-Uniform Input / Inverse-QFT Interference Verification
=====================================================================
Validates Quantum Fourier Transform (QFT) phase coherence and controlled
phase gate accuracy by preparing orthogonal non-uniform basis states |j>,
applying QFT_n followed by inverse QFT_n^dagger, and measuring deterministic
constructive interference back into state |j>.

Protocol:
1. State Preparation: |j> for representative bitstrings (e.g. |0>, |3>, |5>, |10>, |15>)
2. Unitary Transformation: U = QFT_n^dagger * QFT_n
   - Ideal: U |j> = |j> (constructive interference probability P(j) = 1.0)
   - Phase-sensitive: Phase errors in CZ/RZ gates cause destructive leakage to k != j.
3. Measurement: Projector observable Pi_j = |j><j|
   - Evaluated under authentic ibm_marrakesh noise model (20,000 shots)
4. Comparison across 3 compiler arms:
   - IBM Qiskit Level 3 Default
   - IBM Qiskit Level 3 Matched Layout
   - Adaptive Continuous Compiler + ZNE (Ours)
5. Generates publication-grade figure: rsrcs/protocol_c_qft_interference.png
"""

import os
import sys
import time
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

curr_dir = os.path.dirname(os.path.abspath(__file__))
repo_root = os.path.abspath(os.path.join(curr_dir, '..'))
sys.path.insert(0, repo_root)
sys.path.insert(0, os.path.join(repo_root, 'ml-model'))

from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import QFTGate
from qiskit.quantum_info import SparsePauliOp
from continuous_compiler_optimizer import ContinuousQuantumCompiler

def build_projector_observable(j: int, n_qubits: int) -> SparsePauliOp:
    """
    Constructs the Hermitian projector Pi_j = |j><j| as a linear combination of Paulis:
    Pi_j = (1/2^n) * sum_{s in {0, 1}^n} (-1)^{s . j} Z^s
    For efficient execution, maps directly into a SparsePauliOp.
    """
    bitstring = format(j, f"0{n_qubits}b") # little-endian or big-endian
    # Each bit projector: P_0 = (I + Z)/2, P_1 = (I - Z)/2
    terms = []
    # Qiskit qubit 0 is rightmost bit in bitstring
    factors = []
    for b in reversed(bitstring):
        if b == "0":
            factors.append([("I", 0.5), ("Z", 0.5)])
        else:
            factors.append([("I", 0.5), ("Z", -0.5)])

    # Expand tensor product of 1Q operators
    import itertools
    for combo in itertools.product(*factors):
        coeff = 1.0
        pauli_str = ""
        for p, c in combo:
            pauli_str = p + pauli_str
            coeff *= c
        terms.append((pauli_str, coeff))

    return SparsePauliOp.from_list(terms)

def run_qft_interference_benchmark():
    print("=" * 75)
    print("   PROTOCOL C: NON-UNIFORM INPUT INVERSE-QFT INTERFERENCE AUDIT")
    print("   Target: ibm_marrakesh (156 Qubits, Heavy-Hex Topology, Calibrated Noise)")
    print("=" * 75)

    coupler_csv = os.path.join(repo_root, "data/prospective_canonical/canonical_coupler_telemetry.csv")
    node_csv = os.path.join(repo_root, "data/derived_calibrations_migrated.csv")
    compiler = ContinuousQuantumCompiler(
        backend_name="ibm_marrakesh",
        coupler_csv_path=coupler_csv,
        node_csv_path=node_csv,
        shots=20000
    )

    test_cases = [
        {"name": "QFT_4Q", "num_qubits": 4, "test_states": [0, 3, 5, 10, 15]},
        {"name": "QFT_6Q", "num_qubits": 6, "test_states": [0, 9, 21, 42, 63]}
    ]

    raw_records = []
    summary_records = []

    out_dir = os.path.join(repo_root, "audit", "protocol_c_qft_interference")
    os.makedirs(out_dir, exist_ok=True)

    fig, axes = plt.subplots(1, 2, figsize=(16, 6))
    fig.suptitle("Protocol C: Non-Uniform Input Inverse-QFT Constructive Interference Benchmark\n"
                 "Phase-Sensitive Validation of QFT Phase Gates Under Calibrated Hardware Noise",
                 fontweight="bold", fontsize=13, y=0.98)

    for p_idx, tc in enumerate(test_cases):
        c_name = tc["name"]
        n_q = tc["num_qubits"]
        test_states = tc["test_states"]

        print(f"\n---> Evaluating {c_name} ({n_q} qubits) across {len(test_states)} input states...")

        # Base circuit for optimal layout mining
        base_qc = QuantumCircuit(n_q)
        base_qc.append(QFTGate(n_q), range(n_q))
        base_qc.append(QFTGate(n_q).inverse(), range(n_q))
        _, meta_base = compiler.continuously_optimize_circuit(base_qc, num_iterations=6)
        matched_layout = meta_base.get("best_subgraph", list(range(n_q)))

        def_fids = []
        mat_fids = []
        our_fids = []

        for j in test_states:
            b_str = format(j, f"0{n_q}b")
            qc = QuantumCircuit(n_q)
            # 1. State preparation: apply X on qubits where bit is 1
            for q_idx, b in enumerate(reversed(b_str)):
                if b == "1":
                    qc.x(q_idx)

            # 2. Forward QFT followed by Inverse QFT
            qc.append(QFTGate(n_q), range(n_q))
            qc.append(QFTGate(n_q).inverse(), range(n_q))

            # Projector observable for state |j>
            obs = build_projector_observable(j, n_q)

            # Arm 1: IBM L3 Default
            tqc_def = transpile(
                qc,
                target=compiler.target,
                basis_gates=["cz", "rz", "sx", "x"],
                optimization_level=3,
                seed_transpiler=42
            )
            obs_def = obs.apply_layout(tqc_def.layout)
            fid_def = float(compiler.estimator.run([tqc_def], [obs_def]).result().values[0])
            def_fids.append(fid_def)

            # Arm 2: IBM L3 Matched Layout
            tqc_mat = transpile(
                qc,
                target=compiler.target,
                basis_gates=["cz", "rz", "sx", "x"],
                initial_layout=matched_layout,
                optimization_level=3,
                seed_transpiler=42
            )
            obs_mat = obs.apply_layout(tqc_mat.layout)
            fid_mat = float(compiler.estimator.run([tqc_mat], [obs_mat]).result().values[0])
            mat_fids.append(fid_mat)

            # Arm 3: Adaptive Compiler + ZNE
            tqc_our, meta_our = compiler.continuously_optimize_circuit(qc, num_iterations=4)
            zne_res = compiler.execute_and_mitigate(
                tqc_our, obs,
                scale_factors=(1.0, 2.0, 3.0),
                method="exponential",
                is_physical_wires=meta_our.get("is_physical_wires", False)
            )
            fid_our = zne_res["mitigated_expectation"]
            our_fids.append(fid_our)

            raw_records.append({
                "circuit": c_name,
                "num_qubits": n_q,
                "input_state_int": j,
                "bitstring": b_str,
                "ideal_recovery_prob": 1.0,
                "ibm_l3_def_prob": fid_def,
                "ibm_l3_mat_prob": fid_mat,
                "adaptive_compiler_zne_prob": fid_our
            })

            print(f"      State |{b_str}> ({j}): IBM Def P={fid_def:.4f} | IBM Mat P={fid_mat:.4f} | Ours ZNE P={fid_our:.4f}")

        mean_def = np.mean(def_fids)
        mean_mat = np.mean(mat_fids)
        mean_our = np.mean(our_fids)

        summary_records.append({
            "circuit": c_name,
            "num_qubits": n_q,
            "ibm_def_mean_interference_prob": mean_def,
            "ibm_mat_mean_interference_prob": mean_mat,
            "our_mean_interference_prob": mean_our,
            "prob_gain_vs_def_pct": ((mean_our - mean_def) / mean_def) * 100.0,
            "prob_gain_vs_mat_pct": ((mean_our - mean_mat) / mean_mat) * 100.0
        })

        # Plot Panel
        ax = axes[p_idx]
        x = np.arange(len(test_states))
        width = 0.26
        labels = [f"|{format(j, f'0{n_q}b')}>" for j in test_states]

        ax.bar(x - width, def_fids, width, label="IBM L3 Default", color="#3182bd", edgecolor="#222")
        ax.bar(x, mat_fids, width, label="IBM L3 Matched", color="#756bb1", edgecolor="#222", alpha=0.85)
        ax.bar(x + width, our_fids, width, label="Adaptive Compiler (Ours)", color="#31a354", edgecolor="#222")

        ax.axhline(1.0, color="black", linestyle="--", linewidth=1.0, label="Ideal (P=1.0)")
        ax.set_xticks(x)
        ax.set_xticklabels(labels, fontsize=9)
        ax.set_ylabel("Constructive Interference Recovery P(|j>)", fontweight="bold")
        ax.set_title(f"{c_name} State Recovery Fidelity\nMean: {mean_def:.3f} (IBM) -> {mean_our:.3f} (Ours, +{((mean_our-mean_def)/mean_def)*100:.1f}%)", fontweight="bold")
        ax.set_ylim(0.0, 1.1)
        ax.legend(loc="upper right", fontsize=8.5, framealpha=0.95)
        ax.grid(True, axis="y")

    plt.tight_layout(rect=[0, 0.03, 1, 0.93])
    out_fig = "rsrcs/protocol_c_qft_interference.png"
    plt.savefig(out_fig, dpi=300)
    plt.close()
    print(f"\n[SAVED FIGURE] Saved to {out_fig}")

    df_raw = pd.DataFrame(raw_records)
    raw_csv = os.path.join(out_dir, "qft_interference_data.csv")
    df_raw.to_csv(raw_csv, index=False)
    print(f"[SAVED RAW DATA] Saved to {raw_csv}")

    df_sum = pd.DataFrame(summary_records)
    sum_csv = os.path.join(out_dir, "interference_summary.csv")
    df_sum.to_csv(sum_csv, index=False)
    print(f"[SAVED SUMMARY] Saved to {sum_csv}")

    report_md = f"""# PROTOCOL C QFT INTERFERENCE AUDIT REPORT
## Non-Uniform Input Inverse-QFT Phase Coherence Benchmark

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is an archival independent audit record preserved for scientific provenance and reproducibility.
> Official presentation-ready scientific findings are maintained in governance-approved documents.

**Target Processor:** `ibm_marrakesh` (156 Qubits, Heavy-Hex Topology)  
**Noise Model:** Authenticated Prospective Telemetry Snapshot (`2026-10-13T03:43:02+00:00`)  
**Shots per State:** 20,000  
**Transformation:** Orthogonal input states $|j\\rangle$ evaluated through $\\text{{QFT}}_n^\\dagger \\text{{QFT}}_n$  

---

### 1. Theoretical Motivation

Historical evaluations of QFT initialized states to $|0^{{\\otimes n}}\\rangle$, yielding an equal-amplitude computational basis superposition that cannot detect controlled-phase rotation errors.
Protocol C resolves this limitation by evaluating constructive interference $P(|j\\rangle)$ across non-uniform orthogonal computational basis states $|j\\rangle$. Phase deviations directly induce destructive interference, leaking amplitude to orthogonal states $k \\neq j$.

---

### 2. Empirical Interference Recovery Results

| Workload | Qubits | IBM L3 Def Recovery $P(j)$ | IBM L3 Mat Recovery $P(j)$ | Our Recovery $P(j)$ | Fidelity Gain vs Def | Fidelity Gain vs Matched |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
"""
    for _, row in df_sum.iterrows():
        c = row["circuit"]
        nq = int(row["num_qubits"])
        m_def = row["ibm_def_mean_interference_prob"]
        m_mat = row["ibm_mat_mean_interference_prob"]
        m_our = row["our_mean_interference_prob"]
        g_def = row["prob_gain_vs_def_pct"]
        g_mat = row["prob_gain_vs_mat_pct"]
        report_md += f"| **{c}** | {nq} | {m_def:.4f} | {m_mat:.4f} | **{m_our:.4f}** | **+{g_def:.1f}%** | **+{g_mat:.1f}%** |\n"

    report_path = os.path.join(out_dir, "PROTOCOL_C_INTERFERENCE_REPORT.md")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report_md)
    print(f"[SAVED REPORT] Saved to {report_path}")
    print("=" * 75)

if __name__ == "__main__":
    run_qft_interference_benchmark()
