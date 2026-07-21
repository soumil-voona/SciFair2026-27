import pandas as pd
import numpy as np
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler

dataset_path = "/Users/soumil/Desktop/SciFair2026-27/data/quantum_research_dataset.csv"
df = pd.read_csv(dataset_path)
features = ['T1', 'T2', 'readout_error', 'x_gate_error']
target = 'bell_fidelity'
df = df.dropna()
X = df[features]
y = df[target]

scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

model = MLPRegressor(hidden_layer_sizes=(64, 32), max_iter=1000, random_state=42)
model.fit(X_scaled, y)
importance = np.sum(np.abs(model.coefs_[0]), axis=1)
print(importance)
