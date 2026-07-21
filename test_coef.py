import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
df = pd.read_csv("data/quantum_research_dataset.csv").dropna()
features = ['T1', 'T2', 'readout_error', 'x_gate_error']
X = df[features]
y = df['bell_fidelity']
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)
model = Ridge(alpha=1.0)
model.fit(X_scaled, y)
print("Coefs:", model.coef_)
import numpy as np
target = scaler.transform(pd.DataFrame([[0.00020737634890970002, 0.00012167402342872175, 0.00933837890625, 0.000189864871150775]], columns=features))
correction = np.dot(target[0], model.coef_)
print("Correction:", correction)
