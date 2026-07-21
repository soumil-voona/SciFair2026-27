import os

with open("ml-model/l2_weighted_mitigation.py", "w") as f:
    f.write("""import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, r2_score

def train_mitigation_model(dataset_path="../data/quantum_research_dataset.csv"):
    if not os.path.exists(dataset_path):
        return None, None
        
    df = pd.read_csv(dataset_path)
    features = ['T1', 'T2', 'readout_error', 'x_gate_error']
    target = 'bell_fidelity'
    
    df = df.dropna(subset=features + [target])
    X = df[features]
    y = df[target]
    
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    model = Ridge(alpha=1.0)
    model.fit(X_scaled, y)
    
    return model, scaler

def predict_l2_mitigated_fidelity(model, scaler, t1, t2, readout_error, x_gate_error, base_success_prob, num_qubits=4):
    features_df = pd.DataFrame([[t1, t2, readout_error, x_gate_error]], 
                               columns=['T1', 'T2', 'readout_error', 'x_gate_error'])
    scaled_features = scaler.transform(features_df)
    
    # 1. Expected deviation due to noise based on learned weights
    noise_penalty = np.dot(scaled_features, model.coef_)[0]
    
    # 2. Base expected fidelity for a 2-qubit Bell state based on these exact features
    expected_bell_fidelity = model.intercept_ + noise_penalty
    
    # 3. Expected noise loss (error) for the 2-qubit baseline
    expected_noise_loss = 1.0 - expected_bell_fidelity
    
    # 4. Scale error correction to the circuit's active logical qubits
    scaled_correction = expected_noise_loss * (num_qubits / 2.0)
    
    # 5. Algorithm: Mitigate the pure analytical success probability (DONT CONSIDER STATES)
    mitigated_fidelity = base_success_prob + scaled_correction
    return min(mitigated_fidelity, 0.999)

def main():
    print("=== L2: Weighted Mitigation Algorithm ===")
    model, scaler = train_mitigation_model()
    if model is None:
        return
        
    dataset_path = "../data/quantum_research_dataset.csv"
    df = pd.read_csv(dataset_path)
    features = ['T1', 'T2', 'readout_error', 'x_gate_error']
    X = df[features]
    y = df['bell_fidelity']
    
    weights = model.coef_
    feature_weights = {feat: weight for feat, weight in zip(features, weights)}
    
    print("\\nLearned Prediction Weights (Impact on Fidelity):")
    for feat, weight in feature_weights.items():
        print(f"  {feat}: {weight:.6f}")
        
    rsrcs_dir = "../rsrcs"
    os.makedirs(rsrcs_dir, exist_ok=True)
    
    plt.figure(figsize=(10, 6))
    sns.barplot(x=list(feature_weights.keys()), y=list(feature_weights.values()), hue=list(feature_weights.keys()), palette='viridis', legend=False)
    plt.title("L2: Weighted Mitigation - Differentiating Noise Factors")
    plt.ylabel("Learned Weight (Coefficient)")
    plt.xlabel("Continuous Error Features")
    plt.axhline(0, color='black', linewidth=1)
    plt.grid(axis='y', linestyle='--', alpha=0.7)
    weights_path = os.path.join(rsrcs_dir, "l2_mitigation_weights.png")
    plt.savefig(weights_path)
    plt.close()

if __name__ == "__main__":
    main()
""")

