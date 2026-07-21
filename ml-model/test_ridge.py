import pandas as pd
from sklearn.linear_model import Ridge, LinearRegression
from sklearn.preprocessing import StandardScaler
dataset_path = "/Users/soumil/Desktop/SciFair2026-27/data/quantum_research_dataset.csv"
df = pd.read_csv(dataset_path).dropna()
features = ['T1', 'T2', 'readout_error', 'x_gate_error']
X = df[features]
y = df['bell_fidelity']
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)
target_scaled = scaler.transform(pd.DataFrame([[0.00020737634890970002, 0.00012167402342872175, 0.00933837890625, 0.000189864871150775]], columns=features))
for alpha in [0.0, 0.001, 0.01, 0.1, 1.0, 10.0, 100.0, 1000.0, 5000.0, 10000.0]:
    if alpha == 0.0:
        model = LinearRegression()
    else:
        model = Ridge(alpha=alpha)
    model.fit(X_scaled, y)
    pred = model.predict(target_scaled)[0]
    print(f"Alpha {alpha} -> {abs(0.9682 - pred)*100:.3f}% gap")
