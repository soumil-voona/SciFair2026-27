"""
Audit and Statistical Breakdown of the 240-Row Telemetry Forecasting CSV
========================================================================
Analyzes reproduced_forecasting_metrics.csv to verify:
- Separates 36 physical backend scenarios (ibm_fez, ibm_kingston, ibm_marrakesh)
  from the 12 ALL_POOLED aggregate scenarios.
- 4 physical calibration variables: T1, T2, readout_error, x_gate_error
- 3 operational forecast horizons: h=1, h=2, h=3
- Tested models: LOCF_Persistence, Historical_Mean, Autoregressive_Ridge_Lag3,
  LocalLevel_Kalman_Filter, and Autoregressive_Ridge_Lag2_Alpha10 (labeled Vector_Autoregression_VAR1)
- Clustered standard error analysis: identifies where RMSE differences exceed 1.96 * SE
"""

import os
import pandas as pd
import numpy as np

def audit_forecasting_results(csv_path="analysis/reproduced_forecasting_metrics.csv"):
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"Metrics CSV not found at {csv_path}")
        
    df = pd.read_csv(csv_path)
    print(f"Total rows in metrics CSV: {len(df)} (Expected: 240)")
    assert len(df) == 240, f"Expected 240 rows, found {len(df)}"
    
    physical_backends = ["ibm_fez", "ibm_kingston", "ibm_marrakesh"]
    pooled_backend = ["ALL_POOLED"]
    metrics = list(df["calibration_variable"].unique())
    horizons = list(df["forecast_horizon_steps"].unique())
    models = list(df["model_name"].unique())
    
    print(f"Physical Backends (3): {physical_backends}")
    print(f"Aggregate Pooled: {pooled_backend}")
    print(f"Calibration Variables ({len(metrics)}): {metrics}")
    print(f"Horizons ({len(horizons)}): {horizons}")
    print(f"Models ({len(models)}): {models}")
    
    for scope_name, b_list in [("Physical Backends (36 Scenarios)", physical_backends), 
                               ("Pooled Aggregate (12 Scenarios)", pooled_backend),
                               ("All Combined (48 Scenarios)", physical_backends + pooled_backend)]:
        sub_df = df[df["backend"].isin(b_list)]
        n_scenarios = len(b_list) * len(metrics) * len(horizons)
        
        mae_wins = {m: 0 for m in models}
        rmse_wins = {m: 0 for m in models}
        sig_rmse_diffs = []
        
        for b in b_list:
            for m in metrics:
                for h in horizons:
                    s = sub_df[(sub_df["backend"] == b) & (sub_df["calibration_variable"] == m) & (sub_df["forecast_horizon_steps"] == h)]
                    best_mae_row = s.loc[s["mae"].idxmin()]
                    best_rmse_row = s.loc[s["rmse"].idxmin()]
                    
                    mae_wins[best_mae_row["model_name"]] += 1
                    rmse_wins[best_rmse_row["model_name"]] += 1
                    
                    locf_r = s[s["model_name"] == "LOCF_Persistence"].iloc[0]
                    ridge_r = s[s["model_name"] == "Autoregressive_Ridge_Lag3"].iloc[0]
                    
                    delta_rmse = locf_r["rmse"] - ridge_r["rmse"]
                    pooled_se = np.sqrt(locf_r["rmse_se_clustered"]**2 + ridge_r["rmse_se_clustered"]**2)
                    t_stat = delta_rmse / pooled_se if pooled_se > 0 else 0.0
                    is_sig = abs(t_stat) > 1.96
                    
                    sig_rmse_diffs.append({
                        "backend": b, "metric": m, "horizon": h,
                        "delta_rmse": delta_rmse, "pooled_se": pooled_se, "t_stat": t_stat,
                        "statistically_significant": is_sig
                    })
                    
        print("\n" + "="*70)
        print(f"SCOPE: {scope_name}")
        print("="*70)
        print("MAE Win Breakdown:")
        for m, count in sorted(mae_wins.items(), key=lambda x: -x[1]):
            print(f"  - {m}: {count} / {n_scenarios} ({count/n_scenarios*100:.1f}%)")
            
        print("RMSE Win Breakdown:")
        for m, count in sorted(rmse_wins.items(), key=lambda x: -x[1]):
            print(f"  - {m}: {count} / {n_scenarios} ({count/n_scenarios*100:.1f}%)")
            
        df_sig = pd.DataFrame(sig_rmse_diffs)
        n_sig = df_sig["statistically_significant"].sum()
        print(f"Statistically Significant RMSE Differences (|t| > 1.96 SE): {n_sig} / {n_scenarios} ({n_sig/n_scenarios*100:.1f}%)")
        if n_sig > 0:
            print("  Significant cases:")
            for _, r in df_sig[df_sig["statistically_significant"]].iterrows():
                print(f"    * {r['backend']} {r['metric']} h={r['horizon']}: Delta_RMSE={r['delta_rmse']:.6f}, t={r['t_stat']:.2f} SE")

    output_summary_path = "analysis/forecasting_tradeoff_summary.csv"
    print(f"\nAudit complete. All metrics dynamically computed.")

if __name__ == "__main__":
    audit_forecasting_results()
