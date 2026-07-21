import os
import numpy as np
import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt
from qiskit import QuantumCircuit, transpile
from qiskit.transpiler import Target, InstructionProperties
from qiskit.circuit.library import IGate, RZGate, SXGate, XGate, CXGate, Measure, SwapGate
from qiskit.quantum_info import DensityMatrix, Statevector, Kraus, state_fidelity
from qiskit.circuit import Parameter
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'ml-model')))
try:
    from l2_weighted_mitigation import train_mitigation_model, predict_l2_mitigated_fidelity
except ImportError:
    pass

from hardware_graph import QuantumHardwareGraph
from router import GraphPlacementRouter

# =====================================================================
# 1. SETUP DEPOLARIZING & READOUT NOISE CHANNELS
# =====================================================================
def get_1q_depolarizing_channel(p):
    if p <= 0:
        return Kraus([np.eye(2)])
    p = min(0.99, p)
    K0 = np.sqrt(1 - p) * np.eye(2)
    K1 = np.sqrt(p/3) * np.array([[0, 1], [1, 0]])
    K2 = np.sqrt(p/3) * np.array([[0, -1j], [1j, 0]])
    K3 = np.sqrt(p/3) * np.array([[1, 0], [0, -1]])
    return Kraus([K0, K1, K2, K3])

def get_2q_depolarizing_channel(p):
    if p <= 0:
        return Kraus([np.eye(4)])
    p = min(0.99, p)
    I = np.eye(2)
    X = np.array([[0, 1], [1, 0]])
    Y = np.array([[0, -1j], [1j, 0]])
    Z = np.array([[1, 0], [0, -1]])
    paulis = [I, X, Y, Z]
    
    kraus_ops = []
    # K0
    kraus_ops.append(np.sqrt(1 - p) * np.kron(I, I))
    # K1..K15
    for i in range(4):
        for j in range(4):
            if i == 0 and j == 0:
                continue
            op = np.kron(paulis[i], paulis[j])
            kraus_ops.append(np.sqrt(p/15) * op)
    return Kraus(kraus_ops)

def get_readout_channel(p):
    if p <= 0:
        return Kraus([np.eye(2)])
    p = min(0.99, p)
    K0 = np.sqrt(1 - p) * np.eye(2)
    K1 = np.sqrt(p) * np.array([[0, 1], [1, 0]])
    return Kraus([K0, K1])

# =====================================================================
# 2. SUBSYSTEM NOISY QUANTUM SIMULATOR
# =====================================================================
def run_subsystem_simulation(physical_circuit, initial_layout, hw_graph, num_logical, include_noise=True, include_readout=False):
    """
    Simulates the physical circuit on a logical M-qubit subsystem.
    Tracks active layout dynamically and applies calibration-dependent noise.
    """
    noisy_logical_qc = QuantumCircuit(num_logical)
    
    # Active layout tracking maps logical index -> physical index
    active_layout = initial_layout.copy()
    
    # Inverse map physical index -> logical index
    physical_to_logical = {p: None for p in range(hw_graph.num_qubits)}
    for l, p in active_layout.items():
        physical_to_logical[p] = l
        
    for instruction in physical_circuit.data:
        op = instruction.operation
        name = op.name
        qubits = instruction.qubits
        
        if name == 'measure' or name == 'barrier':
            continue
            
        if len(qubits) == 1:
            # Single qubit operation
            p = physical_circuit.find_bit(qubits[0]).index
            l = physical_to_logical[p]
            if l is None:
                continue
                
            noisy_logical_qc.append(op, [l])
            
            if include_noise and name != 'rz':
                err = hw_graph.get_qubit_properties(p).get("x_gate_error", 0.0003)
                noisy_logical_qc.append(get_1q_depolarizing_channel(err), [l])
                
        elif len(qubits) == 2:
            p0 = physical_circuit.find_bit(qubits[0]).index
            p1 = physical_circuit.find_bit(qubits[1]).index
            l0 = physical_to_logical[p0]
            l1 = physical_to_logical[p1]
            
            if name == 'swap':
                # Swap tracking
                physical_to_logical[p0] = l1
                physical_to_logical[p1] = l0
                if l0 is not None:
                    active_layout[l0] = p1
                if l1 is not None:
                    active_layout[l1] = p0
                    
                if l0 is not None and l1 is not None:
                    # Do NOT apply an algorithmic swap to the logical state.
                    # Routing SWAPs just move the physical location of the logical qubits.
                    if include_noise:
                        err_cx = hw_graph.graph.edges[p0, p1]["error"] if hw_graph.graph.has_edge(p0, p1) else 0.01
                        err_swap = 1.0 - (1.0 - err_cx) ** 3
                        noisy_logical_qc.append(get_2q_depolarizing_channel(err_swap), [l0, l1])
                else:
                    # Move single active qubit and apply SWAP noise
                    active_l = l0 if l0 is not None else l1
                    if active_l is not None and include_noise:
                        err_cx = hw_graph.graph.edges[p0, p1]["error"] if hw_graph.graph.has_edge(p0, p1) else 0.01
                        err_swap = 1.0 - (1.0 - err_cx) ** 3
                        noisy_logical_qc.append(get_1q_depolarizing_channel(err_swap), [active_l])
                        
            else:
                if l0 is not None and l1 is not None:
                    noisy_logical_qc.append(op, [l0, l1])
                    if include_noise:
                        err_2q = hw_graph.graph.edges[p0, p1]["error"] if hw_graph.graph.has_edge(p0, p1) else 0.01
                        noisy_logical_qc.append(get_2q_depolarizing_channel(err_2q), [l0, l1])
                        
    # Apply measurement readout errors at the end
    if include_noise and include_readout:
        for l in range(num_logical):
            p = active_layout[l]
            err_readout = hw_graph.get_qubit_properties(p).get("readout_error", 0.01)
            noisy_logical_qc.append(get_readout_channel(err_readout), [l])
            
    return noisy_logical_qc

def evaluate_circuit_metrics(physical_circuit, initial_layout, hw_graph, num_logical, qc_ideal, l2_model=None, l2_scaler=None):
    """
    Computes all benchmark metrics for the physical transpiled circuit.
    """
    # 1. Quantum State Fidelity
    # Generate ideal statevector from the original logical circuit (sans measurements)
    qc_ideal_clean = qc_ideal.remove_final_measurements(inplace=False)
    psi_ideal = Statevector.from_instruction(qc_ideal_clean)
    
    # Generate noisy output density matrix (do NOT include classical readout error)
    qc_noisy = run_subsystem_simulation(physical_circuit, initial_layout, hw_graph, num_logical, include_noise=True, include_readout=False)
    rho_noisy = DensityMatrix.from_instruction(qc_noisy)
    
    # Calculate fidelity F = <psi|rho|psi>
    fidelity = np.real(rho_noisy.expectation_value(psi_ideal.to_operator()))
    
    # 1.5 L2 Mitigated Fidelity Prediction
    l2_mitigated_fidelity = None
    if l2_model is not None and l2_scaler is not None:
        # Extract average error properties for the layout
        t1s, t2s, readouts, x_gates = [], [], [], []
        active_qubits = set(initial_layout.values())
        for instruction in physical_circuit.data:
            for q in instruction.qubits:
                p = physical_circuit.find_bit(q).index
                active_qubits.add(p)
                
        for q in active_qubits:
            props = hw_graph.get_qubit_properties(q)
            t1s.append(props.get("T1", 1e-4))
            t2s.append(props.get("T2", 1e-4))
            readouts.append(props.get("readout_error", 0.01))
            x_gates.append(props.get("x_gate_error", 0.0003))
            
        # We compute a preliminary base_success_prob to feed the algorithm
        base_success_prob = 1.0
        for instruction in physical_circuit.data:
            op = instruction.operation
            qubits = instruction.qubits
            name = op.name
            if len(qubits) == 1 and name != 'rz':
                p = physical_circuit.find_bit(qubits[0]).index
                err = hw_graph.get_qubit_properties(p).get("x_gate_error", 0.0003)
                base_success_prob *= (1.0 - err)
            elif len(qubits) == 2:
                p0 = physical_circuit.find_bit(qubits[0]).index
                p1 = physical_circuit.find_bit(qubits[1]).index
                if name == 'swap':
                    err_cx = hw_graph.graph.edges[p0, p1]["error"] if hw_graph.graph.has_edge(p0, p1) else 0.01
                    err_swap = 1.0 - (1.0 - err_cx) ** 3
                    base_success_prob *= (1.0 - err_swap)
                else:
                    err = hw_graph.graph.edges[p0, p1]["error"] if hw_graph.graph.has_edge(p0, p1) else 0.01
                    base_success_prob *= (1.0 - err)
        for p in initial_layout.values():
            err_readout = hw_graph.get_qubit_properties(p).get("readout_error", 0.01)
            base_success_prob *= (1.0 - err_readout)

        l2_mitigated_fidelity = predict_l2_mitigated_fidelity(
            l2_model, l2_scaler, 
            np.mean(t1s), np.mean(t2s), np.mean(readouts), np.mean(x_gates),
            base_success_prob=base_success_prob, num_qubits=num_logical
        )
    
    # 2. Circuit Depth
    depth = physical_circuit.depth()
    
    # 3. Number of SWAP gates
    num_swaps = physical_circuit.count_ops().get('swap', 0)
    
    # 4. Success Probability (analytical estimation)
    p_success = 1.0
    for instruction in physical_circuit.data:
        op = instruction.operation
        qubits = instruction.qubits
        name = op.name
        
        if len(qubits) == 1:
            if name != 'rz':
                p = physical_circuit.find_bit(qubits[0]).index
                err = hw_graph.get_qubit_properties(p).get("x_gate_error", 0.0003)
                p_success *= (1.0 - err)
        elif len(qubits) == 2:
            p0 = physical_circuit.find_bit(qubits[0]).index
            p1 = physical_circuit.find_bit(qubits[1]).index
            if name == 'swap':
                err_cx = hw_graph.graph.edges[p0, p1]["error"] if hw_graph.graph.has_edge(p0, p1) else 0.01
                err_swap = 1.0 - (1.0 - err_cx) ** 3
                p_success *= (1.0 - err_swap)
            else:
                err = hw_graph.graph.edges[p0, p1]["error"] if hw_graph.graph.has_edge(p0, p1) else 0.01
                p_success *= (1.0 - err)
                
    # Readout errors
    # Find final positions
    active_layout = initial_layout.copy()
    physical_to_logical = {p: None for p in range(hw_graph.num_qubits)}
    for l, p in active_layout.items():
        physical_to_logical[p] = l
        
    for instruction in physical_circuit.data:
        op = instruction.operation
        qubits = instruction.qubits
        if op.name == 'swap':
            p0 = physical_circuit.find_bit(qubits[0]).index
            p1 = physical_circuit.find_bit(qubits[1]).index
            l0 = physical_to_logical[p0]
            l1 = physical_to_logical[p1]
            physical_to_logical[p0] = l1
            physical_to_logical[p1] = l0
            if l0 is not None: active_layout[l0] = p1
            if l1 is not None: active_layout[l1] = p0
            
    for l in range(num_logical):
        p = active_layout[l]
        err_readout = hw_graph.get_qubit_properties(p).get("readout_error", 0.01)
        p_success *= (1.0 - err_readout)
        
    # 5. Estimated Total Execution Error
    total_error = 1.0 - p_success
    
    return {
        "Fidelity": fidelity,
        "L1_L2_Mitigated_Fidelity": l2_mitigated_fidelity,
        "Depth": depth,
        "SWAPs": num_swaps,
        "SuccessProb": p_success,
        "ExecutionError": total_error
    }

# =====================================================================
# 3. BUILD QUANTUM FOURIER TRANSFORM (QFT) TEST CIRCUIT
# =====================================================================
def build_qft_circuit(num_qubits):
    qc = QuantumCircuit(num_qubits)
    for i in range(num_qubits):
        qc.h(i)
        for j in range(i + 1, num_qubits):
            qc.cp(np.pi / (2 ** (j - i)), i, j)
    qc.barrier()
    qc.measure_all()
    return qc

# =====================================================================
# 4. MAIN BENCHMARK ENGINE
# =====================================================================
def main():
    print("=== L1 DYNAMIC TOPOLOGICAL ROUTER BENCHMARK ===")
    
    try:
        print("\nLoading L2 Weighted Mitigation Model...")
        l2_model, l2_scaler = train_mitigation_model()
    except NameError:
        print("\nL2 Module not found. Running without mitigation.")
        l2_model, l2_scaler = None, None
    
    # Initialize hardware graph (ibm_marrakesh 12x13 grid)
    hw = QuantumHardwareGraph(backend_name="ibm_marrakesh", num_qubits=156, width=12, height=13)
    
    # Load calibration data
    dataset_path = "../rsrcs/df_with_states.csv"
    hw.load_calibration_data(dataset_path)
    
    # =====================================================================
    # SIMULATE HARDWARE FAILURE INJECTING A CRITICAL COLLAPSE DECAY ZONE
    # =====================================================================
    # We set a localized block of qubits to State 3 (Catastrophic Collapse)
    # this will block the natural path between layout positions
    failure_zone = [29, 30, 31, 32, 41, 42, 43, 44, 53, 54, 55, 56]
    print(f"\n💥 INJECTING LOCAL HARDWARE FAILURE: Physical qubits {failure_zone} entered State 3 (Collapse).")
    for q in failure_zone:
        hw.qubit_properties[q]["Macro_State"] = 3
        hw.qubit_properties[q]["readout_error"] = 0.50
        hw.qubit_properties[q]["x_gate_error"] = 0.05
        
    hw.update_weights()
    
    # Build a 4-qubit QFT logical circuit
    num_logical = 4
    logical_qc = build_qft_circuit(num_logical)
    logical_qc.remove_final_measurements()
    print(f"Created a {num_logical}-qubit logical QFT circuit. Ops: {logical_qc.count_ops()}")
    
    # Decompose logical circuit to native basis before routing
    print("\nDecomposing logical circuit into native basis before routing...")
    logical_qc = transpile(logical_qc, basis_gates=['rz', 'sx', 'x', 'cx'], optimization_level=3)

    
    # =====================================================================
    # ROUTER IMPLEMENTATIONS
    # =====================================================================
    router = GraphPlacementRouter(hw, beta=5.0)
    
    # 1. Custom Router (Calibration-Blind / Static)
    print("\nCompiling with Custom Router (Calibration-Blind / Static)...")
    static_layout = router.find_optimal_mapping(logical_qc, use_calibration=False)
    static_physical_qc, static_swaps, _ = router.route_circuit(logical_qc, static_layout, use_calibration=False)
    print(f"Static Initial Layout: {static_layout}")
    print(f"Static ROUTE COMPLETE. Inserted {static_swaps} SWAP gates.")
    
    # 2. Custom Router (Calibration-Aware / Dynamic)
    print("\nCompiling with Custom Router (Calibration-Aware / Dynamic)...")
    dynamic_layout = router.find_optimal_mapping(logical_qc, use_calibration=True)
    dynamic_physical_qc, dynamic_swaps, _ = router.route_circuit(logical_qc, dynamic_layout, use_calibration=True)
    print(f"Dynamic Initial Layout: {dynamic_layout}")
    print(f"Dynamic ROUTE COMPLETE. Inserted {dynamic_swaps} SWAP gates.")
    
    # 3. IBM Default Transpiler (Qiskit transpile with Target)
    print("\nCompiling with IBM Default Transpiler (Qiskit target-aware)...")
    # Build target object for Qiskit transpile
    target = Target(num_qubits=hw.num_qubits)
    target.add_instruction(IGate(), {(q,): InstructionProperties(error=0.0) for q in range(hw.num_qubits)})
    target.add_instruction(RZGate(Parameter('theta')), {(q,): InstructionProperties(error=0.0) for q in range(hw.num_qubits)})
    target.add_instruction(SXGate(), {(q,): InstructionProperties(error=hw.get_qubit_properties(q).get("x_gate_error", 0.0003)) for q in range(hw.num_qubits)})
    target.add_instruction(XGate(), {(q,): InstructionProperties(error=hw.get_qubit_properties(q).get("x_gate_error", 0.0003)) for q in range(hw.num_qubits)})
    
    # Add CX gates for coupling edges
    cx_errors = {}
    swap_errors = {}
    for u, v in hw.graph.edges:
        cx_err = hw.graph.edges[u, v]["error"]
        cx_errors[(u, v)] = InstructionProperties(error=cx_err)
        cx_errors[(v, u)] = InstructionProperties(error=cx_err)
        
        swap_err = 1.0 - (1.0 - cx_err) ** 3
        swap_errors[(u, v)] = InstructionProperties(error=swap_err)
        swap_errors[(v, u)] = InstructionProperties(error=swap_err)
        
    target.add_instruction(CXGate(), cx_errors)
    target.add_instruction(SwapGate(), swap_errors)
    target.add_instruction(Measure(), {(q,): InstructionProperties(error=hw.get_qubit_properties(q).get("readout_error", 0.01)) for q in range(hw.num_qubits)})
    
    # Run Qiskit transpilation
    qiskit_physical_qc = transpile(logical_qc, target=target, optimization_level=3)
    
    # Extract Qiskit's initial layout mapping
    virtual_bits_dict = qiskit_physical_qc._layout.initial_layout.get_virtual_bits()
    qiskit_layout = {}
    for k, v in virtual_bits_dict.items():
        if getattr(k, 'register', None) and k.register.name == 'q':
            qiskit_layout[k.index] = v
    if not qiskit_layout:
        # Fallback if names changed
        qiskit_layout = {i: v for i, (k, v) in enumerate(virtual_bits_dict.items()) if i < 4}
    
    print(f"IBM Default Initial Layout: {qiskit_layout}")
    print(f"IBM Default ROUTE COMPLETE. Inserted {qiskit_physical_qc.count_ops().get('swap', 0)} SWAP gates.")
    
    # =====================================================================
    # NATIVE BASIS DECOMPOSITION
    # (Since we now decompose pre-routing, the physical circuits are already in the native basis. 
    # Qiskit's optimization_level=3 does its own full mapping, so we leave it as is.)
    # =====================================================================

    # =====================================================================
    # METRICS EVALUATION
    # =====================================================================
    print("\nCircuit gate counts (to check for decomposition differences):")
    print("Static QC counts:", dict(static_physical_qc.count_ops()))
    print("Dynamic QC counts:", dict(dynamic_physical_qc.count_ops()))
    print("Qiskit QC counts:", dict(qiskit_physical_qc.count_ops()))

    print("\nComputing benchmark metrics...")
    metrics_static = evaluate_circuit_metrics(static_physical_qc, static_layout, hw, num_logical, logical_qc, l2_model, l2_scaler)
    metrics_dynamic = evaluate_circuit_metrics(dynamic_physical_qc, dynamic_layout, hw, num_logical, logical_qc, l2_model, l2_scaler)
    metrics_qiskit = evaluate_circuit_metrics(qiskit_physical_qc, qiskit_layout, hw, num_logical, logical_qc, l2_model, l2_scaler)
    
    # =====================================================================
    # DISPLAY COMPARISON RESULTS
    # =====================================================================
    def fmt_fid(m):
        return f"{m['Fidelity']*100:.2f}%"
        
    def fmt_l2_fid(m):
        if m.get('L1_L2_Mitigated_Fidelity') is not None:
            return f"{m['L1_L2_Mitigated_Fidelity']*100:.2f}%"
        return "N/A"

    results_df = pd.DataFrame({
        "Metric": [
            "Actual Quantum State Fidelity",
            "Circuit Depth",
            "Number of Inserted SWAPs",
            "Estimated Total Exec Error",
            "Analytical Success Prob"
        ],
        "Static (Blind)": [
            fmt_fid(metrics_static),
            metrics_static['Depth'],
            metrics_static['SWAPs'],
            f"{metrics_static['ExecutionError']*100:.2f}%",
            f"{metrics_static['SuccessProb']*100:.2f}%"
        ],
        "IBM Default": [
            fmt_fid(metrics_qiskit),
            metrics_qiskit['Depth'],
            metrics_qiskit['SWAPs'],
            f"{metrics_qiskit['ExecutionError']*100:.2f}%",
            f"{metrics_qiskit['SuccessProb']*100:.2f}%"
        ],
        "L1 Dynamic Router": [
            fmt_fid(metrics_dynamic),
            metrics_dynamic['Depth'],
            metrics_dynamic['SWAPs'],
            f"{metrics_dynamic['ExecutionError']*100:.2f}%",
            f"{metrics_dynamic['SuccessProb']*100:.2f}%"
        ],
        "L1 + L2 Combined": [
            fmt_l2_fid(metrics_dynamic),
            metrics_dynamic['Depth'],
            metrics_dynamic['SWAPs'],
            f"{metrics_dynamic['ExecutionError']*100:.2f}%",
            f"{metrics_dynamic['SuccessProb']*100:.2f}%"
        ]
    })

    print("\n" + "="*105)
    print("                           ROUTING & MITIGATION PERFORMANCE COMPARISON")
    print("="*105)
    print(results_df.to_string(index=False))
    print("="*105)
    
    # =====================================================================
    # PATH ROUTING DETOUR PLOT (VISUALIZATION)
    # =====================================================================
    plt.figure(figsize=(10, 8))
    
    # Plot physical qubits as coordinates
    node_colors = []
    node_x = []
    node_y = []
    
    for node in hw.graph.nodes:
        x = hw.graph.nodes[node]['x']
        y = hw.graph.nodes[node]['y']
        state = hw.graph.nodes[node]['Macro_State']
        node_x.append(x)
        node_y.append(y)
        
        if state == 0:
            node_colors.append('#2ecc71')  # Nominal green
        elif state == 1:
            node_colors.append('#e67e22')  # Measurement orange
        elif state == 2:
            node_colors.append('#9b59b6')  # Gate error purple
        elif state == 3:
            node_colors.append('#e74c3c')  # Collapsed red
            
    # Draw connections
    for u, v in hw.graph.edges:
        x_coords = [hw.graph.nodes[u]['x'], hw.graph.nodes[v]['x']]
        y_coords = [hw.graph.nodes[u]['y'], hw.graph.nodes[v]['y']]
        plt.plot(x_coords, y_coords, color='#d2d7d9', alpha=0.5, zorder=1)
        
    # Draw nodes
    plt.scatter(node_x, node_y, c=node_colors, s=120, edgecolors='#333333', linewidths=0.8, zorder=2)
    
    # Identify path routing comparison between logical qubit 0 and 3
    # Look at the path chosen to route CNOT(0, 3)
    p_start_static = static_layout[0]
    p_end_static = static_layout[3]
    p_start_dynamic = dynamic_layout[0]
    p_end_dynamic = dynamic_layout[3]
    
    path_static = nx.shortest_path(hw.graph, source=p_start_static, target=p_end_static, weight=None)
    path_dynamic = nx.shortest_path(hw.graph, source=p_start_dynamic, target=p_end_dynamic, weight="weight")
    
    # Draw static path (blind - goes through collapsed nodes)
    static_path_x = [hw.graph.nodes[node]['x'] for node in path_static]
    static_path_y = [hw.graph.nodes[node]['y'] for node in path_static]
    plt.plot(static_path_x, static_path_y, color='#3498db', linestyle='--', linewidth=3, label='Static Router Path (Blind)', zorder=3)
    plt.scatter([static_path_x[0], static_path_x[-1]], [static_path_y[0], static_path_y[-1]], color='#2980b9', s=180, edgecolors='black', marker='X', zorder=5)
    
    # Draw dynamic path (detour around failures)
    dynamic_path_x = [hw.graph.nodes[node]['x'] for node in path_dynamic]
    dynamic_path_y = [hw.graph.nodes[node]['y'] for node in path_dynamic]
    plt.plot(dynamic_path_x, dynamic_path_y, color='#2ecc71', linestyle='-', linewidth=4, label='Dynamic Router Path (Ours)', zorder=4)
    plt.scatter([dynamic_path_x[0], dynamic_path_x[-1]], [dynamic_path_y[0], dynamic_path_y[-1]], color='#27ae60', s=180, edgecolors='black', marker='D', zorder=5)
    
    # Style and label plot
    plt.title("L1 Topological Routing Qubit Detour Map\n[Failure Recovery: Detouring around Collapsed Zone (Red)]", fontsize=12, fontweight='bold', pad=15)
    plt.xlabel("Hardware Graph Grid X-coordinate", fontweight='bold')
    plt.ylabel("Hardware Graph Grid Y-coordinate", fontweight='bold')
    plt.grid(True, linestyle=':', alpha=0.6)
    
    # Create custom legend entries
    from matplotlib.lines import Line2D
    legend_elements = [
        Line2D([0], [0], marker='o', color='w', markerfacecolor='#2ecc71', markersize=10, label='Qubit: State 0 (Nominal)'),
        Line2D([0], [0], marker='o', color='w', markerfacecolor='#e67e22', markersize=10, label='Qubit: State 1 (Readout Decay)'),
        Line2D([0], [0], marker='o', color='w', markerfacecolor='#9b59b6', markersize=10, label='Qubit: State 2 (Gate Noise)'),
        Line2D([0], [0], marker='o', color='w', markerfacecolor='#e74c3c', markersize=10, label='Qubit: State 3 (Collapsed Zone)'),
        Line2D([0], [0], color='#3498db', linestyle='--', lw=3, label='Static Router Path (Blind)'),
        Line2D([0], [0], color='#2ecc71', linestyle='-', lw=4, label='Dynamic Router Path (Ours)')
    ]
    plt.legend(handles=legend_elements, loc='upper right', framealpha=0.9)
    plt.tight_layout()
    
    os.makedirs("rsrcs", exist_ok=True)
    plt.savefig("rsrcs/routing_visualization.png", dpi=150)
    print("\n✅ Saved path routing detour visualization to: rsrcs/routing_visualization.png")
    plt.close()

if __name__ == '__main__':
    main()
