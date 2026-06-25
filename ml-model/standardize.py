import numpy as np
import pandas as pd
import joblib
import os
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.mixture import GaussianMixture
import matplotlib.pyplot as plt

# =============================================================================
# STEP 0: LOAD & STANDARDIZE
# =============================================================================

df = pd.read_csv("data/quantum_research_dataset.csv")

numerical_features = [
    "T1",
    "T2",
    "readout_error",
    "x_gate_error",
    "bell_fidelity"
]

scaler = StandardScaler()

# Clean, scaled numpy array containing only the isolated numerical features
X_scaled = scaler.fit_transform(df[numerical_features])

# Back up a copy of the dataframe with scaled values filled into the numeric columns
df_scaled = df.copy()
df_scaled[numerical_features] = X_scaled

# Persist artifacts
os.makedirs("ml-model", exist_ok=True)
os.makedirs("models", exist_ok=True)

scaled_dataset_path = "ml-model/quantum_research_dataset_scaled.csv"
df_scaled.to_csv(scaled_dataset_path, index=False)

scaler_path = "ml-model/standard_scaler.pkl"
joblib.dump(scaler, scaler_path)

print("Scaled Dataset Preview:")
print(df_scaled.tail(20))
print(f"\nScaled dataset saved to: {scaled_dataset_path}")
print(f"Scaler saved to:         {scaler_path}")
print(f"Dataset shape:           {df_scaled.shape}")

# =============================================================================
# STEP 1: PCA — REDUCE TO 2 COMPONENTS
# =============================================================================

pca = PCA(n_components=2)
pca_features = pca.fit_transform(X_scaled)   # operate on the clean scaled array

# Append PCA coordinates back to the original dataframe for plotting
df['PCA1'] = pca_features[:, 0]
df['PCA2'] = pca_features[:, 1]

# =============================================================================
# STEP 2: DETERMINE OPTIMAL MICROSTATES VIA BIC
# =============================================================================

print("\n--- BIC sweep to find optimal number of microstates ---")
bic_scores = []
k_range = range(2, 100)

for k in k_range:
    gmm = GaussianMixture(n_components=k, random_state=42)
    gmm.fit(pca_features)
    bic_scores.append(gmm.bic(pca_features))

optimal_k = k_range[np.argmin(bic_scores)]   # model that minimises information loss
print(f"🏆 Mathematically optimal microstate count: {optimal_k} states")

gmm_model = GaussianMixture(n_components=optimal_k, random_state=42)
gmm_model.fit(pca_features)

# Soft-clustering: percentage chance of each state assignment
state_probabilities = gmm_model.predict_proba(pca_features)
discovered_states   = gmm_model.predict(pca_features)
df['State'] = discovered_states

# --- Plot microstates ---
plt.figure(figsize=(8, 5))
scatter = plt.scatter(df['PCA1'], df['PCA2'], c=df['State'], cmap='viridis', alpha=0.6)
plt.title(f'Discovered Quantum Operational States (Optimal K={optimal_k})')
plt.xlabel('PCA Component 1')
plt.ylabel('PCA Component 2')
plt.colorbar(scatter, label='State ID')
plt.grid(True, linestyle='--')
plt.tight_layout()
plt.savefig('ml-model/microstate_clusters.png', dpi=150)
plt.show()

# =============================================================================
# STEP 3: SAVE ARTIFACTS FOR macro-regimes.py
# =============================================================================

# Save the enriched dataframe (now has PCA1, PCA2, State columns)
df.to_csv("ml-model/df_with_states.csv", index=False)

# Save pca_features as a numpy array
np.save("ml-model/pca_features.npy", pca_features)

# Save the trained GMM model
joblib.dump(gmm_model, "ml-model/gmm_model.pkl")

print("\n✅ Artifacts saved for macro-regimes.py:")
print("   ml-model/df_with_states.csv")
print("   ml-model/pca_features.npy")
print("   ml-model/gmm_model.pkl")