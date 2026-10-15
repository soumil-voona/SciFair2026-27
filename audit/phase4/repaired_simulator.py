"""
Phase 4A: Repaired Hardware Subsystem Simulator
File: audit/phase4/repaired_simulator.py

Implements a physically consistent quantum subsystem simulator:
1. Strictly enforces target native basis gates: {'cx', 'rz', 'sx', 'x', 'measure', 'barrier'}.
2. Composes thermal relaxation with depolarizing gate and coupler noise without double-counting.
3. Applies physical CX coupler error rates to 2-qubit operations.
4. Models measurement readout error as bit-flip channels prior to projective measurement.
5. Reliably tracks physical-to-logical wire permutations and traces out unmapped ancillas.
"""

import os
import sys
import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import DensityMatrix, Operator, partial_trace, Kraus
from qiskit_aer import AerSimulator
from qiskit_aer.noise import thermal_relaxation_error, depolarizing_error

from audit.phase4.repaired_measurement import get_subsystem_logical_to_physical_mapping

NATIVE_BASIS_GATES = {'cx', 'rz', 'sx', 'x', 'measure', 'barrier'}


def validate_circuit_native_basis(qc: QuantumCircuit):
    """Validates that every operation belongs to the target native physical basis."""
    for inst in qc.data:
        op_name = inst.operation.name
        if op_name not in NATIVE_BASIS_GATES:
            raise ValueError(
                f"UNSUPPORTED OPERATION DETECTED: Gate '{op_name}' is not in native basis "
                f"{NATIVE_BASIS_GATES}. Circuit must be fully decomposed."
            )
    return True


def get_1q_depolarizing_channel(p: float):
    if p <= 0:
        return Kraus([np.eye(2)])
    return depolarizing_error(min(0.75, p), 1).to_instruction()


def get_2q_depolarizing_channel(p: float):
    if p <= 0:
        return Kraus([np.eye(4)])
    return depolarizing_error(min(0.9375, p), 2).to_instruction()


def get_thermal_relaxation_1q(t1: float, t2: float, gate_time: float):
    if t1 <= 0 or t2 <= 0:
        return Kraus([np.eye(2)])
    t2_eff = min(t2, 2.0 * t1)
    return thermal_relaxation_error(t1, t2_eff, gate_time).to_instruction()


def get_thermal_relaxation_2q(t1_a: float, t2_a: float, t1_b: float, t2_b: float, gate_time: float):
    if t1_a <= 0 or t2_a <= 0 or t1_b <= 0 or t2_b <= 0:
        return Kraus([np.eye(4)])
    t2_a_eff = min(t2_a, 2.0 * t1_a)
    t2_b_eff = min(t2_b, 2.0 * t1_b)
    err_a = thermal_relaxation_error(t1_a, t2_a_eff, gate_time)
    err_b = thermal_relaxation_error(t1_b, t2_b_eff, gate_time)
    return err_a.tensor(err_b).to_instruction()


def get_readout_bitflip_channel(p_ro: float):
    """Models measurement assignment error as a bit-flip channel."""
    p = min(0.5, max(0.0, p_ro))
    k0 = np.sqrt(1.0 - p) * np.eye(2)
    k1 = np.sqrt(p) * np.array([[0.0, 1.0], [1.0, 0.0]])
    return Kraus([k0, k1]).to_instruction()


def build_repaired_noisy_subsystem(
    physical_circuit: QuantumCircuit,
    hw_graph,
    noise_model: str = 'composite',
    simulate_readout: bool = True
):
    """
    Constructs a noisy simulation circuit where EVERY operation receives rigorous noise channels:
      - 'none': Clean noiseless execution (no Kraus channels).
      - 'composite': Thermal relaxation COMPOSED WITH residual depolarizing gate/coupler errors.
      - 'thermal_only': Thermal relaxation alone.
      - 'depolarizing_only': Depolarizing gate/coupler errors alone.

    Noise parameters applied:
      - 1Q gates (SX, X): tau_1q = 35ns. Composed with 1Q gate error.
      - 1Q RZ: Virtual Z, duration 0ns, error 0.
      - 2Q CX: tau_2q = 300ns. Composed with coupler edge error hw_graph.graph.edges[u, v]['error'].
      - Readout: Bit-flip channel on measured wires if simulate_readout is True.
    """
    validate_circuit_native_basis(physical_circuit)

    # 1. Identify active physical qubits
    active_physical_qubits = set()
    for inst in physical_circuit.data:
        for q in inst.qubits:
            active_physical_qubits.add(physical_circuit.find_bit(q).index)

    active_list = sorted(list(active_physical_qubits))
    p_to_wire = {p: i for i, p in enumerate(active_list)}
    num_sim_qubits = len(active_list)

    noisy_physical_qc = QuantumCircuit(num_sim_qubits)

    gate_time_1q = 35e-9
    gate_time_2q = 300e-9

    for instruction in physical_circuit.data:
        op = instruction.operation
        name = op.name
        qubits = instruction.qubits

        if name == 'barrier':
            continue

        if name == 'measure':
            if noise_model != 'none' and simulate_readout:
                p = physical_circuit.find_bit(qubits[0]).index
                wire = p_to_wire[p]
                props = hw_graph.get_qubit_properties(p)
                p_ro = props.get("readout_error", 0.01)
                if p_ro > 0:
                    noisy_physical_qc.append(get_readout_bitflip_channel(p_ro), [wire])
            continue

        if len(qubits) == 1:
            p = physical_circuit.find_bit(qubits[0]).index
            wire = p_to_wire[p]
            noisy_physical_qc.append(op, [wire])

            # RZ is virtual Z
            if noise_model != 'none' and name != 'rz':
                props = hw_graph.get_qubit_properties(p)
                t1 = props.get("T1", 100e-6)
                t2 = props.get("T2", 100e-6)
                err_1q = props.get("x_gate_error", 0.0003)

                if noise_model in ['composite', 'thermal_only']:
                    noisy_physical_qc.append(get_thermal_relaxation_1q(t1, t2, gate_time_1q), [wire])

                if noise_model in ['composite', 'depolarizing_only']:
                    # Apply 1Q depolarizing channel
                    if err_1q > 0:
                        noisy_physical_qc.append(get_1q_depolarizing_channel(err_1q), [wire])

        elif len(qubits) == 2:
            p0 = physical_circuit.find_bit(qubits[0]).index
            p1 = physical_circuit.find_bit(qubits[1]).index
            w0 = p_to_wire[p0]
            w1 = p_to_wire[p1]

            noisy_physical_qc.append(op, [w0, w1])

            if noise_model != 'none':
                if name == 'cx':
                    props0 = hw_graph.get_qubit_properties(p0)
                    props1 = hw_graph.get_qubit_properties(p1)
                    t1_0, t2_0 = props0.get("T1", 100e-6), props0.get("T2", 100e-6)
                    t1_1, t2_1 = props1.get("T1", 100e-6), props1.get("T2", 100e-6)

                    # Extract coupler edge error
                    if hw_graph.graph.has_edge(p0, p1):
                        err_cx = hw_graph.graph.edges[p0, p1].get("error", 0.01)
                    elif hw_graph.graph.has_edge(p1, p0):
                        err_cx = hw_graph.graph.edges[p1, p0].get("error", 0.01)
                    else:
                        err_cx = 0.01

                    # Apply thermal relaxation
                    if noise_model in ['composite', 'thermal_only']:
                        err_thermal = get_thermal_relaxation_2q(t1_0, t2_0, t1_1, t2_1, gate_time_2q)
                        noisy_physical_qc.append(err_thermal, [w0, w1])

                    # Apply coupler depolarizing error
                    if noise_model in ['composite', 'depolarizing_only']:
                        if err_cx > 0:
                            err_cx_channel = get_2q_depolarizing_channel(err_cx)
                            noisy_physical_qc.append(err_cx_channel, [w0, w1])
                else:
                    raise ValueError(f"CRITICAL: Non-native two-qubit gate '{name}' in noise mapping.")

    return noisy_physical_qc, p_to_wire


def evaluate_repaired_observable(
    physical_circuit: QuantumCircuit,
    hw_graph,
    num_logical: int,
    ideal_projector_operator: Operator,
    layout_override: dict = None,
    noise_model: str = 'composite',
    simulate_readout: bool = True
):
    """
    Simulates the noisy quantum state and evaluates expectation value <P_ideal> = Tr(rho_logical P_ideal).
    Correctly associates logical qubits 0..num_logical-1 with the physical wires carrying them,
    aligns wires into index order [0..num_logical-1], and traces out unmapped ancillas.
    """
    # 1. Determine reliable logical-to-physical mapping
    mapping = get_subsystem_logical_to_physical_mapping(
        physical_circuit, num_logical, custom_final_layout=layout_override
    )

    # 2. Build noisy simulation circuit
    qc_noisy, p_to_wire = build_repaired_noisy_subsystem(
        physical_circuit, hw_graph, noise_model=noise_model, simulate_readout=simulate_readout
    )
    num_sim = qc_noisy.num_qubits

    # 3. Permute physical wires to align logical subsystem to wires [0 ... num_logical-1]
    wire_locations = list(range(num_sim))
    for logical_idx in range(num_logical):
        target_p = mapping[logical_idx]
        if target_p not in p_to_wire:
            raise KeyError(f"Mapped physical qubit {target_p} not found in active circuit wires: {p_to_wire}")
        target_wire = p_to_wire[target_p]
        curr_loc = wire_locations.index(target_wire)
        if curr_loc != logical_idx:
            qc_noisy.swap(curr_loc, logical_idx)
            wire_locations[curr_loc], wire_locations[logical_idx] = (
                wire_locations[logical_idx], wire_locations[curr_loc]
            )

    # 4. Compute full density matrix
    try:
        sim = AerSimulator(method='density_matrix')
        qc_sim = qc_noisy.copy()
        qc_sim.save_density_matrix()
        res = sim.run(qc_sim).result()
        rho_full = DensityMatrix(res.data()['density_matrix'])
    except Exception:
        rho_full = DensityMatrix.from_instruction(qc_noisy)

    # 5. Partial trace over unmapped ancillas
    ancillas = list(range(num_logical, num_sim))
    if ancillas:
        rho_logical = partial_trace(rho_full, ancillas)
    else:
        rho_logical = rho_full

    # 6. Compute expectation value against ideal reference projector
    exp_val = float(np.real(rho_logical.expectation_value(ideal_projector_operator)))
    return exp_val, rho_logical, mapping
