import pandas as pd
from sklearn.preprocessing import StandardScaler

df = pd.read_csv("data/quantum_research_dataset.csv")

features = [
    "T1",
    "T2",
    "readout_error",
    "x_gate_error",
    "bell_fidelity"
]

X = df[features]

scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

print(X_scaled.shape)