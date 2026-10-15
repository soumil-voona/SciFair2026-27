# Reproduction Commands and Execution Guide for SciFair Audit

> [!NOTE]
> **ARCHIVAL AUDIT RECORD — NOT FOR PRESENTATION CLAIMS**
> This document is a historical working audit record preserved for reproducibility and audit provenance.
> It contains discussions of unverified claims, intermediate hypotheses, and retrospective forensic analyses.
> Official, presentation-ready scientific findings and ISEF project conclusions are maintained exclusively in
> `SCIENTIFIC_STATUS.md`, `JUDGE_REPORT.md`, `METHODS_LIMITATIONS.md`, and `REPRODUCTION.md`.

This guide provides the exact instructions and terminal commands required to reproduce every component of the audit, re-run baseline evaluations, and execute controlled benchmarks.

## 1. Environment Requirements
- **OS**: macOS (tested on Darwin arm64) or Linux
- **Python**: Python 3.10+ (Current workspace uses Python 3.14 venv at `./venv`)
- **Key Dependencies**:
  - `qiskit >= 2.4.0`
  - `qiskit-aer >= 0.16.0`
  - `numpy >= 2.0.0`
  - `scipy >= 1.15.0`
  - `pandas >= 2.2.0`
  - `networkx >= 3.4.0`
  - `matplotlib >= 3.10.0`
  - `scikit-learn >= 1.6.0`

No IBM Quantum hardware API keys or paid cloud credentials are required to reproduce any of the reported benchmark tables, as all reported benchmark runs operate on offline calibration datasets and local Aer subsystem simulations.

---

## 2. Fast Recomputation of Reported Benchmark Numbers (No GPU/Heavy Compute Needed)

To recompute all mean fidelities, standard deviations, depth metrics, and win rates directly from the saved experimental datasets:

```bash
# Activate virtual environment
source venv/bin/activate

# Recompute statistical metrics from 100-run and 40-run CSVs
python -c "
import pandas as pd

for fname in ['routing/benchmark_l3_100runs.csv', 'routing/benchmark_l3_results.csv']:
    print('='*50)
    print('FILE:', fname)
    df = pd.read_csv(fname)
    print(f'Total Trials: {len(df)}')
    for col in ['IBM_Fidelity', 'IBM_ZNE_Fidelity', 'L1_Fidelity', 'L3_Fidelity']:
        print(f'{col:18s}: {df[col].mean()*100:.2f}% ± {df[col].std(ddof=1)*100:.2f}%')
    print(f'IBM Depth: {df[\"IBM_Depth\"].mean():.2f} ± {df[\"IBM_Depth\"].std(ddof=1):.2f}')
    print(f'L1 Depth:  {df[\"L1_Depth\"].mean():.2f} ± {df[\"L1_Depth\"].std(ddof=1):.2f}')
    for col in ['IBM_ZNE_Fidelity', 'L1_Fidelity', 'L3_Fidelity']:
        wins = (df[col] > df['IBM_Fidelity']).sum()
        print(f'Win rate {col} vs IBM: {wins}/{len(df)} ({wins/len(df)*100:.1f}%)')
"
```

---

## 3. Re-Running the Benchmark Generation Pipeline

If you wish to re-execute the exact script that generated `routing/benchmark_l3_100runs.csv`:

```bash
source venv/bin/activate

# Re-run 10-trial (40 runs) grand benchmark:
python routing/validation/grand_benchmark_l3.py --trials 10

# Re-run 25-trial (100 runs) grand benchmark:
python -c "
import sys, os
sys.path.append(os.path.abspath('routing/validation'))
from grand_benchmark_l3 import run_grand_benchmark
run_grand_benchmark(num_trials=25, output_csv='audit/reproduced_100runs.csv')
"
```
*Expected runtime*: ~35 seconds on Apple Silicon (M-series).

---

## 4. Reproducing the Circuit Basis Incommensurability Discrepancy

To demonstrate why L1 reported lower circuit depth and higher fidelity in QFT:

```bash
source venv/bin/activate

python -c "
import sys, os
sys.path.append('routing')
from hardware_graph import QuantumHardwareGraph
from router_v2 import GraphPlacementRouterV2
from validation.demo_validation import build_logical_circuit, build_target, get_qiskit_layout
from validation.simulator_validation import evaluate_circuit_metrics
from qiskit import transpile

hw = QuantumHardwareGraph('ibm_marrakesh')
hw.load_calibration_data('data/quantum_research_dataset.csv')
router = GraphPlacementRouterV2(hw)

qc_qft = build_logical_circuit('qft', 4, seed=1)

# L1 routing without decomposition:
m_qft = router.find_optimal_mapping(qc_qft)
r_qft, s_qft, _, _ = router.route_circuit(qc_qft, m_qft)
res_undec = evaluate_circuit_metrics(r_qft, m_qft, hw, 4, qc_qft)

# L1 routing with native decomposition into CX:
r_qft_basis = transpile(r_qft, basis_gates=['rz', 'sx', 'x', 'cx'], optimization_level=1)
res_dec = evaluate_circuit_metrics(r_qft_basis, m_qft, hw, 4, qc_qft)

# IBM Level 3 Transpiler:
target = build_target(hw)
qc_ibm = transpile(qc_qft, target=target, optimization_level=3)
layout_ibm = get_qiskit_layout(qc_ibm, 4)
res_ibm = evaluate_circuit_metrics(qc_ibm, layout_ibm, hw, 4, qc_qft)

print('--- QFT COMPILATION COMPARISON ---')
print(f'L1 (Un-decomposed CP): Depth = {r_qft.depth()}, Fidelity = {res_undec[\"Simulated_Fidelity\"]*100:.2f}%')
print(f'L1 (Decomposed to CX): Depth = {r_qft_basis.depth()}, Fidelity = {res_dec[\"Simulated_Fidelity\"]*100:.2f}%')
print(f'IBM Level 3 (Native):  Depth = {qc_ibm.depth()}, Fidelity = {res_ibm[\"Simulated_Fidelity\"]*100:.2f}%')
"
```
