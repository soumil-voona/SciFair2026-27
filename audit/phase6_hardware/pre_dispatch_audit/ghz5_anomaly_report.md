# Phase 6 Pre-Dispatch Audit: GHZ-5 L1 Compilation Anomaly Report

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

**Project:** SciFair 2026–27 Quantum Compilation Showcase  
**Document:** Deliverable 1 — GHZ-5 Anomaly Investigation  
**Date:** October 12, 2026  
**Auditor:** Independent Quantum Hardware Experimentalist & Adversarial Auditor  
**Backend:** `ibm_marrakesh` (156-Qubit Heron r2 Architecture)  

---

## 1. The Anomaly Statement

In the frozen compiled circuit manifest ([`audit/phase6_hardware/compiled_circuit_manifest.csv`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/compiled_circuit_manifest.csv)), a striking gate count and depth discrepancy was flagged for the 5-qubit Greenberger-Horne-Zeilinger workload (`ghz_5q`):

| Experimental Arm | Circuit Identifier | Circuit Depth | Native CZ Count | Physical SWAPs | Active Physical Qubits |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Arm A (IBM Level 3)** | `ghz_5q_a_ibm_l3` | **16** | **4** | 0 | `[14, 15, 19, 34, 35]` |
| **Arm B (L1 Calibration-Aware)** | `ghz_5q_b_l1_calib` | **31** | **10** | **2** | `[5, 6, 7, 8, 9]` |
| **Arm C (L1 Ablation Blind)** | `ghz_5q_c_l1_ablation` | **20** | **4** | 0 | `[0, 1, 2, 3, 4]` |

Arm B (our calibration-aware compiler) required **6 additional native CZ gates** (10 vs. 4) and nearly double the circuit depth (31 vs. 16) compared to IBM Level 3, and substantially underperformed its own calibration-blind ablation (Arm C, 4 CZ gates, depth 20).

---

## 2. Exhaustive Step-by-Step Diagnostic Investigation

To determine the exact root cause, we inspected the logical circuit, graph placement heuristics, intermediate routing structures, final unrolled QASM, and backend coupling topology.

### Check 1: Logical Circuit Equivalence Across Arms
- **Verification:** Logical circuits for all three arms were constructed via `build_logical_circuit('ghz', 5)`.
- **Instruction Sequence:** `h(0)`, `cx(0, 1)`, `cx(1, 2)`, `cx(2, 3)`, `cx(3, 4)`, `barrier()`, `measure_all()`.
- **Logical Graph:** 5 vertices forming a simple linear chain:
  $$0 \longleftrightarrow 1 \longleftrightarrow 2 \longleftrightarrow 3 \longleftrightarrow 4$$
- **Logical SHA-256 Hash:** `727750e47eb374c761b3b399cdf68e679693d8efe740e477afc66cdc65898b8a` (identical across Arms A, B, and C).
- **Finding:** The logical input is identical across all three arms.

### Check 2: Physical Topology of `ibm_marrakesh`
On `ibm_marrakesh`, the physical connectivity in the selected cluster is an exact linear heavy-hex segment:
$$4 \longleftrightarrow 5 \longleftrightarrow 6 \longleftrightarrow 7 \longleftrightarrow 8 \longleftrightarrow 9 \longleftrightarrow 10$$
Every adjacent pair in this sub-chain is a valid bidirectional coupling edge.

### Check 3: Initial Physical Placement Decided by L1
The initial layout returned by `find_optimal_mapping(qc, use_calibration=True)` in L1 was:
$$\text{Initial Layout} = \{0 \rightarrow 7,\; 1 \rightarrow 6,\; 2 \rightarrow 5,\; 3 \rightarrow 8,\; 4 \rightarrow 9\}$$

Tracing the logical chain $0 - 1 - 2 - 3 - 4$ onto these physical assignments reveals:
1. Logical pair $(0, 1) \rightarrow \text{Physical } (7, 6)$: **Adjacent in hardware ($7 \leftrightarrow 6$)**.
2. Logical pair $(1, 2) \rightarrow \text{Physical } (6, 5)$: **Adjacent in hardware ($6 \leftrightarrow 5$)**.
3. Logical pair $(2, 3) \rightarrow \text{Physical } (5, 8)$: **SEPARATED BY 3 HOPS ($5 \dots 8$)! NOT ADJACENT!**
4. Logical pair $(3, 4) \rightarrow \text{Physical } (8, 9)$: **Adjacent in hardware ($8 \leftrightarrow 9$)**.

L1 placed logical qubits $0, 1, 2$ in decreasing physical order ($7 \rightarrow 6 \rightarrow 5$), but then placed logical qubits $3, 4$ in increasing physical order ($8 \rightarrow 9$). This created an internal **hairpin folding** where Logical 2 ended up at Physical 5 and Logical 3 at Physical 8, separated by Physical Qubits 6 and 7.

### Check 4: Router SWAP Generation
Because Physical 5 and Physical 8 are not adjacent, SABRE was forced to route Logical 2 across the chip to reach Logical 3:
1. `CX(0, 1)` executed on `[7, 6]`.
2. `CX(1, 2)` executed on `[6, 5]`.
3. To execute `CX(2, 3)`, Logical 2 (at physical 5) had to move to physical 7:
   - Inserted **`SWAP(5, 6)`** (Logical 2 moves to 6; Logical 1 moves to 5).
   - Inserted **`SWAP(6, 7)`** (Logical 2 moves to 7; Logical 0 moves to 6).
4. `CX(2, 3)` executed on `[7, 8]`.
5. `CX(3, 4)` executed on `[8, 9]`.

### Check 5: Gate Unrolling & CZ Counting
In IBM Heron r2 architecture (`ibm_marrakesh`), the native two-qubit gate is CZ. Each physical SWAP gate decomposes into exactly three native CZ gates:
$$\text{SWAP}(u, v) \equiv \text{CX}(u, v) \cdot \text{CX}(v, u) \cdot \text{CX}(u, v) \equiv 3 \times \text{CZ} + \text{single-qubit rotations}$$

Therefore:
$$\text{Total Native CZ} = 4 \text{ (logical CX)} + [2 \text{ SWAPs} \times 3 \text{ CZ/SWAP}] = 4 + 6 = \mathbf{10\text{ CZ gates}}$$
This matches the exact gate count in `ghz_5q_b_l1_calib.qasm` (lines 14, 18, 23, 26, 29, 32, 35, 38, 42, 49).

### Check 6: Terminal Classical Bit Mapping & Correctness
Did the SWAPs corrupt measurement semantics?
In [`ghz_5q_b_l1_calib.qasm`](file:///Users/soumil/Desktop/SciFair2026-27/audit/phase6_hardware/circuits/ghz_5q_b_l1_calib.qasm):
```qasm
measure q[6] -> c[0];  // Logical 0 moved from 7 to 6
measure q[5] -> c[1];  // Logical 1 moved from 6 to 5
measure q[7] -> c[2];  // Logical 2 moved from 5 to 6 to 7
measure q[8] -> c[3];  // Logical 3 stayed at 8
measure q[9] -> c[4];  // Logical 4 stayed at 9
```
Every logical qubit was correctly tracked through the permutation. Noiseless simulation of the compiled circuit yielded:
$$P(00000) = 0.5002, \quad P(11111) = 0.4998, \quad P_{\text{GHZ}} = \mathbf{1.0000}$$
**Logical correctness is 100% intact.**

---

## 3. Why Did L1 Make This Decision? (Implementation vs. Objective)

The anomaly is **not a random bug, syntax error, or compiler rerouting defect**. It is an **inherent structural characteristic of the frozen L1 heuristic greedy mapping algorithm**:

1. **Greedy Degree-Order Traversal:** `find_optimal_mapping` sorts logical vertices by degree/weight: `[1, 2, 3, 0, 4]`. It places vertices greedily one-by-one.
2. **Local Calibration Bias:**
   - Physical Qubit 5 has an exceptionally low node score ($0.2763$; readout error $0.54\%$).
   - Physical Qubit 7 has a low node score ($0.3792$; readout error $1.03\%$).
   - In contrast, Physical Qubit 4 has an elevated readout error ($5.96\%$; score $1.5615$).
3. **The Heuristic Tradeoff Failure:**
   The greedy placer placed Logical 1 at physical 6, then placed Logical 2 at physical 5 to exploit its low error. When placing Logical 3, it sought a neighbor with low error. Because physical 4 had high error, the placer chose physical 8 (score $0.7704$), placing it on the other side of the chain.
4. **Contrast with IBM Level 3 and Ablation C:**
   - **IBM Level 3 (Arm A):** Uses global VF2 subgraph isomorphism search, finding a contiguous 5-qubit path ($14-15-19-35-34$) with 0 SWAPs.
   - **L1 Ablation (Arm C):** Uses uniform costs ($1.0$ for all nodes). Because all nodes are identical, it placed qubits consecutively on $0-1-2-3-4$ without hairpin folding, requiring 0 SWAPs.

---

## 4. Auditor Conclusion & Recommendation

1. **Classification:** **STRUCTURAL HEURISTIC ARTIFACT (VALID CONFORMING BEHAVIOR).**
   The compiled circuit is 100% logically valid, passes noiseless parity validation, obeys the hardware target, and accurately reflects the frozen L1 optimization objective.
2. **Scientific Significance:** This finding demonstrates an authentic compiler tradeoff: *Greedy calibration-aware placement can over-prioritize low-noise physical qubits at the expense of topology, introducing routing SWAPs that negate the initial noise advantage.*
3. **Integrity Rule:** In accordance with non-negotiable rules, this circuit **must not be manually modified, filtered, or regenerated** to hide the SWAPs. It must run in the frozen pilot exactly as compiled.
