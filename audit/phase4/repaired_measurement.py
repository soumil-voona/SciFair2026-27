"""
Phase 4A: Repaired Subsystem Layout & Measurement Mapping
File: audit/phase4/repaired_measurement.py

Provides reliable methods for associating the logical subsystem used by the ideal
reference with the actual physical wires and measured classical bits, accounting for:
- Initial placement
- Dynamic routing SWAPs
- Ancilla wires and subsystem tracing
- Classical measurement bit mappings
"""

from qiskit import QuantumCircuit


def extract_transpiled_measurement_mapping(circuit: QuantumCircuit, num_logical: int) -> dict:
    """
    Extracts the mapping from logical qubit index `i` (where i corresponds to classical bit
    meas[i] from logical circuit `measure_all()`) to the physical qubit wire holding that
    logical qubit at the end of execution.

    In Qiskit:
      logical circuit: measure q[i] -> meas[i]
      transpiled circuit: routing inserts SWAPs, moving logical qubit q[i] to physical wire p.
      At termination, transpiler places: measure physical_wire p -> meas[i].
    
    Therefore, the true mapping from logical index i to final physical wire is:
        i -> p where (measure p -> meas[i])
    """
    mapping = {}
    for inst in circuit.data:
        if inst.operation.name == 'measure':
            p_qubit = circuit.find_bit(inst.qubits[0]).index
            c_bit = circuit.find_bit(inst.clbits[0]).index
            if c_bit < num_logical:
                mapping[c_bit] = p_qubit
    return mapping


def get_subsystem_logical_to_physical_mapping(
    physical_circuit: QuantumCircuit,
    num_logical: int,
    custom_final_layout: dict = None
) -> dict:
    """
    Determines the final logical-to-physical qubit mapping for subsystem observable evaluation.

    Priority order:
    1. Direct measurement instruction mapping (for circuits transpiled with measurements).
    2. Explicit custom_final_layout dictionary (e.g. from ShowcaseL1Router.compile()['final_layout']).
    3. Qiskit TranspileLayout final_index_layout() if available.
    4. Fallback to TranspileLayout initial_layout if no routing occurred.
    """
    # 1. Highest Priority: Explicit custom_final_layout override
    if custom_final_layout is not None and len(custom_final_layout) >= num_logical:
        return {i: custom_final_layout[i] for i in range(num_logical)}

    # 2. Try measurement instructions
    meas_map = extract_transpiled_measurement_mapping(physical_circuit, num_logical)
    if len(meas_map) == num_logical:
        return meas_map

    # 3. Try Qiskit TranspileLayout final_index_layout()
    if hasattr(physical_circuit, '_layout') and physical_circuit._layout is not None:
        layout_obj = physical_circuit._layout
        if hasattr(layout_obj, 'final_index_layout'):
            try:
                fil = layout_obj.final_index_layout()
                if fil is not None and len(fil) >= num_logical:
                    return {i: fil[i] for i in range(num_logical)}
            except Exception:
                pass

        # 4. Fallback: initial_layout
        if hasattr(layout_obj, 'initial_layout') and layout_obj.initial_layout is not None:
            v_dict = layout_obj.initial_layout.get_virtual_bits()
            init_map = {}
            for k, v in v_dict.items():
                if getattr(k, 'register', None) and k.register.name == 'q' and k.index < num_logical:
                    init_map[k.index] = v
            if len(init_map) == num_logical:
                return init_map

    # Last resort default
    return {i: i for i in range(num_logical)}
