import pandas as pd

df = pd.read_csv('diagnostic_results.csv')

# Compute means across all 50 trials
columns = ['Gates', 'CX', 'SWAP', 'Sum_T1T2', 'Gates_Failed', 'Mean_T1', 'Depth']

print("--- MEAN METRICS ---")
for col in columns:
    print(f"\nMetric: {col}")
    print(f"StaticCalib: {df[f'StaticCalib_{col}'].mean():.4f}")
    print(f"L1:          {df[f'L1_{col}'].mean():.4f}")
    print(f"Oracle:      {df[f'Oracle_{col}'].mean():.4f}")

# Look at correlations
corr_static = df['StaticCalib_Fidelity'].corr(df['StaticCalib_Sum_T1T2'])
corr_l1 = df['L1_Fidelity'].corr(df['L1_Sum_T1T2'])
print(f"\nCorrelation between Fidelity and Sum_T1T2 (Static): {corr_static:.4f}")
print(f"Correlation between Fidelity and Sum_T1T2 (L1): {corr_l1:.4f}")

corr_l1_failed = df['L1_Fidelity'].corr(df['L1_Gates_Failed'])
print(f"Correlation between Fidelity and Gates_Failed (L1): {corr_l1_failed:.4f}")

corr_l1_cx = df['L1_Fidelity'].corr(df['L1_CX'])
print(f"Correlation between Fidelity and CX count (L1): {corr_l1_cx:.4f}")

