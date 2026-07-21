import sys
import os
import numpy as np
sys.path.append(os.path.abspath('ml-model'))
from l2_weighted_mitigation import train_mitigation_model, predict_l2_mitigated_fidelity

model, scaler = train_mitigation_model("data/quantum_research_dataset.csv")

# Dynamic layout averages (roughly)
t1, t2, ro, xg = 0.0001, 0.0001, 0.01, 0.0003
features = [[t1, t2, ro, xg]]
import pandas as pd
fdf = pd.DataFrame(features, columns=['T1', 'T2', 'readout_error', 'x_gate_error'])
sf = scaler.transform(fdf)
npn = np.dot(sf, model.coef_)[0]
ebf = model.intercept_ + npn
print(f"Expected Bell Fidelity: {ebf}")
print(f"Num Qubits: 4 => Circuit Fid: {ebf**(4/2)}")
