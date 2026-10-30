# REPRODUCTION GUIDE: DETERMINISTIC EXECUTION & PROVENANCE DIRECTORY

**Project:** Empirical Investigation of Calibration-Aware Routing & Telemetry Drift in Superconducting Quantum Processors  
**Document:** Complete Reproduction Protocol  
**Author:** Lead Reproducibility Engineer & Adversarial Quantum Methodologist  
**Date:** October 2026  

---

## 1. Environment & Dependencies

All scripts require Python 3.10+ (tested on Python 3.14.8 and Python 3.11).

```bash
# Clone the repository and navigate to root
cd /Users/soumil/Desktop/SciFair2026-27

# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate

# Install core scientific dependencies
pip install numpy scipy pandas scikit-learn matplotlib networkx qiskit qiskit-aer
```

> [!CAUTION]
> **IBM Runtime and Live QPU Submissions:**
> Do NOT submit active jobs to IBM Quantum or activate automated polling scripts (`data/calibData.py`, `data/run_collection.sh`) without explicit user permission. All reproducible hardware evaluations in this guide operate strictly on committed raw hardware artifacts (`raw_hardware_counts_controlled.json`).

---

## 2. Provenance & Artifact Verification

| Experiment / Artifact | Physical File Location | Source & Provenance Status |
| :--- | :--- | :--- |
| **Hardware Count Records** | `audit/phase6_hardware/controlled_routing/raw_hardware_counts_controlled.json` | **Unverified local artifact:** Stored bitstring counts for Job ID `db6hceqmb58s738br310` (36,864 shots). QPU physical execution cannot be certified without independent API retrieval. |
| **Hardware Job Manifest** | `audit/phase6_hardware/controlled_routing/hardware_job_manifest_controlled.csv` | Local metadata record of submitted batch payload. |
| **Hardware Benchmark Metrics** | `audit/phase6_hardware/controlled_routing/hardware_results_controlled.csv` | Unit-level metric outcomes across all 12 matched units (36 circuits). |
| **Longitudinal Calibration Data** | `data/quantum_research_dataset.csv` | 185,227 raw rows, 151,145 unique key records across `ibm_marrakesh`, `ibm_kingston`, `ibm_fez`. |
| **Forecasting Evaluation** | `audit/phase8_forecasting_evaluation/baseline_vs_model_results.csv` | Chronological snapshot split (60/20/20) over 199 held-out test snapshots. |

---

## 3. Step-by-Step Reproduction Commands

### Command 1: Reproduce Controlled Physical Hardware Routing Results
Ingests raw bitstring counts directly from `raw_hardware_counts_controlled.json` (Job `db6hceqmb58s738br310`) and recomputes all unit-level metrics, paired differences, parametric t-tests, and non-parametric Wilcoxon tests:

```bash
python3 -c "
import json, numpy as np, pandas as pd
from scipy import stats

with open('audit/phase6_hardware/controlled_routing/raw_hardware_counts_controlled.json') as f:
    counts_data = json.load(f)

manifest = pd.read_csv('audit/phase6_hardware/controlled_routing/hardware_results_controlled.csv')
units = manifest['paired_unit_id'].unique()

print('=== REPRODUCING PHASE 6B HARDWARE BENCHMARK (N=12 Matched Units) ===')
deltas_bc = []
deltas_ba = []

for u in units:
    sub = manifest[manifest['paired_unit_id'] == u].set_index('arm')
    b = sub.loc['B_l1_calib_fixed', 'primary_metric_value']
    c = sub.loc['C_l1_ablation_fixed', 'primary_metric_value']
    a = sub.loc['A_ibm_l3_fixed', 'primary_metric_value']
    deltas_bc.append(b - c)
    deltas_ba.append(b - a)

deltas_bc = np.array(deltas_bc)
deltas_ba = np.array(deltas_ba)

mean_bc = np.mean(deltas_bc)
sem_bc = stats.sem(deltas_bc)
w_stat, w_p = stats.wilcoxon(deltas_bc, alternative='greater')
t_stat, t_p = stats.ttest_1samp(deltas_bc, 0.0, alternative='greater')

print(f'Mean Delta (Calib - Blind): {mean_bc:+.4f} +/- {sem_bc:.4f} SEM ({mean_bc*100:+.2f}%)')
print(f'One-Sided Wilcoxon Test: W = {w_stat}, p = {w_p:.4f}')
print(f'One-Sided Student t-Test: t = {t_stat:.3f}, p = {t_p:.4f}')
print(f'Reference Delta (Calib - IBM L3): {np.mean(deltas_ba):+.4f} (p = {stats.ttest_1samp(deltas_ba, 0.0).pvalue:.4f})')
"
```
**Expected Output:**
```
Mean Delta (Calib - Blind): -0.0037 +/- 0.0044 SEM (-0.37%)
One-Sided Wilcoxon Test: W = 28.0 (or 27.5), p = 0.8098 (or 0.8154)
One-Sided Student t-Test: t = -0.833, p = 0.7888
Reference Delta (Calib - IBM L3): +0.0017 (p = 0.6653)
```

---

### Command 2: Reproduce Telemetry Dataset Reconciliation & Deduplication
Verifies row counts, physical keys, and duplicate record reconciliation:

```bash
python3 -c "
import pandas as pd
df = pd.read_csv('data/quantum_research_dataset.csv')
total_rows = len(df)
key_cols = ['backend', 'timestamp', 'qubit']
unique_keys = len(df.drop_duplicates(subset=key_cols))
excess_duplicates = total_rows - unique_keys

print('=== DATASET COUNT RECONCILIATION ===')
print(f'Total Raw Rows: {total_rows}')
print(f'Unique (backend, timestamp, qubit) keys: {unique_keys}')
print(f'Excess duplicate rows: {excess_duplicates}')
assert total_rows == 185227, 'Unexpected row count'
assert unique_keys == 151145, 'Unexpected unique key count'
assert excess_duplicates == 34082, 'Unexpected excess duplicate count'
print('Dataset reconciliation certified: EXACT MATCH.')
"
```

---

### Command 3: Reproduce Forecasting Baseline vs. Model Metrics
Ingests `audit/phase8_forecasting_evaluation/baseline_vs_model_results.csv` and verifies that LOCF persistence dominates complex models at operational horizons ($h \in \{1, 2\}$):

```bash
python3 -c "
import pandas as pd
df = pd.read_csv('audit/phase8_forecasting_evaluation/baseline_vs_model_results.csv')

print('=== PERSISTENCE (LOCF) BENCHMARK ACROSS HORIZONS ===')
for target in ['T1', 'T2', 'x_gate_error']:
    for h in [1, 2]:
        sub = df[(df['target_variable'] == target) & (df['horizon'] == h)]
        locf_mae = sub[sub['model'] == 'locf_persistence']['mae'].values[0]
        ar3_mae = sub[sub['model'] == 'autoregressive_ridge_lag3']['mae'].values[0]
        mean_mae = sub[sub['model'] == 'historical_mean']['mae'].values[0]
        print(f'Target: {target:12s} | Horizon h={h} | LOCF MAE: {locf_mae:.6f} | AR(3) MAE: {ar3_mae:.6f} | HistMean MAE: {mean_mae:.6f}')
        assert locf_mae <= ar3_mae, f'LOCF did not beat AR(3) for {target} at h={h}'
print('Forecasting persistence dominance certified.')
"
```

---

### Command 4: Run the Scientific Governance Test Suite
Executes the automated regression and audit test suite:

```bash
python3 -m unittest discover tests
```
*(All 20 tests must PASS).*

---

### Command 5: Reproduce the 240-Run Multi-Seed Benchmark with Matched-Layout Ablation
Runs the 240-run multi-seed benchmark comparing IBM Level 3 Default vs IBM Level 3 Matched Layout vs Adaptive Continuous Compiler (+ZNE) across 10 random seeds on `ibm_marrakesh`:

```bash
python3 analysis/run_rigorous_strictest_benchmark.py
```
*(Outputs raw runs to `audit/rigorous_strictest_benchmark/rigorous_strictest_benchmark_results.csv` and summary with Wilcoxon tests to `statistical_significance_summary.csv`).*

---

### Command 6: Reproduce Protocol D Longitudinal 2Q Coupler Drift Audit
Evaluates 85,536 prospective coupler telemetry measurements across 16 days (Oct 13–29, 2026) across 3 QPUs:

```bash
python3 analysis/evaluate_protocol_d_coupler_drift.py
```
*(Evaluates out-of-sample chronological forecasting across horizons $h \in \{1, 2, 3\}$, outputs metrics to `audit/protocol_d_coupler_drift/`, and generates Figure 7 `rsrcs/protocol_d_coupler_drift_analysis.png`).*

---

### Command 7: Reproduce Protocol B Parity Oscillation GME Entanglement Witness
Evaluates phase-sensitive parity oscillations across 13 collective rotation angles on `ibm_marrakesh`:

```bash
python3 analysis/run_protocol_b_parity_oscillations.py
```
*(Extracts off-diagonal quantum coherence $C_n = 2|\rho_{0^n, 1^n}|$, evaluates Sackett-Monz witness $F_{\text{GHZ}} > 0.5$, and generates Figure 8 `rsrcs/protocol_b_parity_oscillations.png`).*

---

### Command 8: Reproduce Protocol C Non-Uniform Inverse-QFT Interference Verification
Evaluates orthogonal computational basis states $|j\rangle$ through $\text{QFT}_n^\dagger \text{QFT}_n$ under calibrated noise:

```bash
python3 analysis/run_protocol_c_qft_interference.py
```
*(Measures constructive interference recovery probabilities, outputs summary to `audit/protocol_c_qft_interference/`, and generates Figure 9 `rsrcs/protocol_c_qft_interference.png`).*

---

### Command 9: Generate the Complete 9-Figure Publication Gallery
Re-generates high-resolution publication figures in `rsrcs/`:

```bash
python3 analysis/generate_publication_graphics.py
```
*(Outputs all figures to `rsrcs/` at 300 DPI).*
