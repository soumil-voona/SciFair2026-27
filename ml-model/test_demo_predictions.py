import pandas as pd
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler

dataset_path = "/Users/soumil/Desktop/SciFair2026-27/data/quantum_research_dataset.csv"
df = pd.read_csv(dataset_path)
features = ['T1', 'T2', 'readout_error', 'x_gate_error']
target = 'bell_fidelity'
df = df.dropna(subset=features + [target])
X = df[features]
y = df[target]

scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# Vector from demo.py
target_features = pd.DataFrame([[0.00020737634890970002, 0.00012167402342872175, 0.00933837890625, 0.000189864871150775]], columns=features)
target_scaled = scaler.transform(target_features)

models = {
    "Ridge": Ridge(alpha=1.0),
    "RandomForest": RandomForestRegressor(n_estimators=100, random_state=42),
    "GradientBoosting": GradientBoostingRegressor(n_estimators=100, random_state=42),
    "MLP": MLPRegressor(hidden_layer_sizes=(64, 32), max_iter=1000, random_state=42)
}

for name, model in models.items():
    model.fit(X_scaled, y)
    pred = model.predict(target_scaled)[0]
    error = abs(0.9682 - pred) * 100
    print(f"{name} -> Predicted: {pred*100:.2f}%, Gap: {error:.2f}%")
