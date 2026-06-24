import pandas as pd
import numpy as np
import joblib
import os
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.mixture import GaussianMixture
import matplotlib.pyplot as plt  # FIXED: Changed from 'import matplotlib as plt'

df = pd.read_csv("data/quantum_research_dataset.csv")

numerical_features = [
    "T1",
    "T2",
    "readout_error",
    "x_gate_error",
    "bell_fidelity"
]

scaler = StandardScaler()

# Create a clean, scaled numpy array containing only the isolated numerical features
df_scaled_numeric = scaler.fit_transform(df[numerical_features])

# Back up a copy of the dataframe with scaled values filled into the numeric columns
df_scaled = df.copy()
df_scaled[numerical_features] = df_scaled_numeric

# Create operational directories if they don't exist
os.makedirs("ml-model", exist_ok=True) # FIXED: Changed from 'data' to match your path below
os.makedirs("models", exist_ok=True)

scaled_dataset_path = "ml-model/quantum_research_dataset_scaled.csv"
df_scaled.to_csv(scaled_dataset_path, index=False)

scaler_path = "ml-model/standard_scaler.pkl"
joblib.dump(scaler, scaler_path)

print("\nScaled Dataset Preview:")
print(df_scaled.tail(20))

print(f"\nScaled dataset saved to: {scaled_dataset_path}")
print(f"Scaler saved to: {scaler_path}")
print(f"Dataset shape: {df_scaled.shape}")

# Reduce dimensions to 2 components using ONLY the clean numeric scaled data
pca = PCA(n_components=2)
pca_features = pca.fit_transform(df_scaled_numeric) # FIXED: Changed from 'df_scaled'

# Append PCA coordinates back to your original dataframe for visual plotting
df['PCA1'] = pca_features[:, 0]
df['PCA2'] = pca_features[:, 1]

# Determine optimal components via lowest BIC
bic_scores = []
k_range = range(2, 100) 
for k in k_range:
    gmm = GaussianMixture(n_components=k, random_state=42)
    gmm.fit(pca_features)
    bic_scores.append(gmm.bic(pca_features))

optimal_k = k_range[np.argmin(bic_scores)] # Selects model minimizing information loss
print(f"\n🏆 Mathematically optimal cluster size picked: {optimal_k} states")

gmm_model = GaussianMixture(n_components=optimal_k, random_state=42)
gmm_model.fit(pca_features)

# Extract percentage chance of given state assignments (Soft Clustering)
state_probabilities = gmm_model.predict_proba(pca_features)
discovered_states = gmm_model.predict(pca_features)
df['State'] = discovered_states

# Plot clusters
plt.figure(figsize=(8, 5))
scatter = plt.scatter(df['PCA1'], df['PCA2'], c=df['State'], cmap='viridis', alpha=0.6)
plt.title(f'Discovered Quantum Operational States (Optimal K={optimal_k})')
plt.xlabel('PCA Component 1')
plt.ylabel('PCA Component 2')
plt.colorbar(scatter, label='State ID')
plt.grid(True, linestyle='--')
plt.show()

plt.savefig('my_plot.png')