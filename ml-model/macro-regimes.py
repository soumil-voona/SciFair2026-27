import numpy as np
import pandas as pd
import joblib
import os
from sklearn.cluster import AgglomerativeClustering, SpectralClustering
from sklearn.metrics import silhouette_score
import matplotlib.pyplot as plt
from scipy.cluster.hierarchy import dendrogram, linkage

# =============================================================================
# STEP 0: LOAD ARTIFACTS FROM standardize.py
# =============================================================================

df           = pd.read_csv("ml-model/df_with_states.csv")
pca_features = np.load("ml-model/pca_features.npy")
gmm_model    = joblib.load("ml-model/gmm_model.pkl")
optimal_k    = gmm_model.n_components

print(f"✅ Loaded {optimal_k}-microstate GMM and {len(df)} data points.")

# =============================================================================
# STEP 1: EXTRACT MICROSTATE CENTROIDS FROM THE TRAINED GMM
# =============================================================================

centroids = gmm_model.means_   # shape: (optimal_k, 2)
print(f"Successfully extracted {len(centroids)} microstate centroids from the GMM.")

# =============================================================================
# STEP 2: SWEEP MACRO-STATE COUNT VIA SILHOUETTE SCORES
# =============================================================================

print("\n--- Sweeping Macro-K via Silhouette Scores ---")

# Upper bound: at most 15, but must be < number of centroids
macro_range  = range(2, min(15, len(centroids) - 1))
macro_scores = []

for k in macro_range:
    agg        = AgglomerativeClustering(n_clusters=k, linkage="ward")
    agg_labels = agg.fit_predict(centroids)
    agg_score  = silhouette_score(centroids, agg_labels)

    spec        = SpectralClustering(
        n_clusters=k,
        affinity="nearest_neighbors",
        random_state=42
    )
    spec_labels = spec.fit_predict(centroids)
    spec_score  = silhouette_score(centroids, spec_labels)

    macro_scores.append(agg_score)

    print(
        f"Macro-States (K) = {k} | "
        f"Agglomerative Silhouette: {agg_score:.3f} | "
        f"Spectral Silhouette: {spec_score:.3f}"
    )

# Force macro-state count to 4
optimal_macro_k = 4
print(f"\nUsing fixed Macrostates: {optimal_macro_k}")

# =============================================================================
# STEP 3: SILHOUETTE PLOT  (highlight the chosen k=4)
# =============================================================================

plt.figure(figsize=(8, 5))
plt.plot(list(macro_range), macro_scores, marker="o")
plt.axvline(x=optimal_macro_k, color="r", linestyle="--", label=f"Chosen K={optimal_macro_k}")
plt.xlabel("Number of Macrostates")
plt.ylabel("Silhouette Score")
plt.title("Macrostate Selection (Agglomerative / Ward)")
plt.legend()
plt.grid(True)
plt.tight_layout()
plt.savefig("ml-model/macrostate_silhouette.png", dpi=150)
plt.close()

# =============================================================================
# STEP 4: DENDROGRAM — VISUALISE THE HIERARCHICAL CUT
# =============================================================================

# Build linkage matrix first so we can compute the exact cut height.
Z = linkage(centroids, method="ward")

# The linkage matrix Z has shape (n-1, 4). The merge heights are in column 2.
# To get exactly `optimal_macro_k` clusters we cut *between* the merge that
# brings us from (k+1) clusters down to k clusters and the one that goes from
# k to (k-1).  In a linkage matrix sorted ascending by distance:
#   - After row  (n - optimal_macro_k)     we have exactly optimal_macro_k clusters.
#   - Before row (n - optimal_macro_k + 1) we had optimal_macro_k + 1 clusters.
# So the cut should be placed between those two merge heights.
n = len(centroids)
cut_idx_low  = n - optimal_macro_k - 1   # last merge *inside* optimal_macro_k clusters
cut_idx_high = n - optimal_macro_k        # first merge that *reduces* to fewer clusters
cut_height   = (Z[cut_idx_low, 2] + Z[cut_idx_high, 2]) / 2.0

# Compute micro→macro mapping early so we can label leaves.
final_macro_model_dendro = AgglomerativeClustering(n_clusters=optimal_macro_k, linkage="ward")
micro_to_macro_mapping   = final_macro_model_dendro.fit_predict(centroids)

# Build leaf labels that show both the microstate index and its macro label.
leaf_labels = [
    f"μ{i}\n(M{micro_to_macro_mapping[i]})"
    for i in range(len(centroids))
]

plt.figure(figsize=(max(10, len(centroids) * 0.8), 5))
dendrogram(
    Z,
    labels=leaf_labels,
    leaf_rotation=0.0,
    leaf_font_size=7.0,
)
plt.title(f"Hierarchical Dendrogram of {optimal_k} Quantum Microstate Centroids")
plt.xlabel(f"Microstate Index  (M# = Macro-State assignment)")
plt.ylabel("Ward Distance (Dissimilarity)")
plt.axhline(
    y=cut_height,
    color="r",
    linestyle="--",
    label=f"Cut → {optimal_macro_k} Macro-States (y={cut_height:.2f})",
)
plt.legend()
plt.tight_layout()
plt.savefig("ml-model/microstate_dendrogram.png", dpi=150)
plt.close()
print(f"Dendrogram cut height set to {cut_height:.4f} → {optimal_macro_k} macro-states")

# =============================================================================
# STEP 5: GENERATE FINAL MACRO-REGIME LABELS (Agglomerative / Ward)
# =============================================================================

# Reuse the mapping already computed for the dendrogram labels above.
final_macro_model = final_macro_model_dendro

# Map every raw data point to its macro-regime via its microstate label
df["Macro_State"] = [micro_to_macro_mapping[lbl] for lbl in df["State"]]

print(f"\nMacro-regime assignment complete (K={optimal_macro_k}).")
print(df[["PCA1", "PCA2", "State", "Macro_State"]].head(10))

# =============================================================================
# STEP 6: MACRO-STATE SUMMARY STATISTICS
# =============================================================================

features = [
    "T1",
    "T2",
    "readout_error",
    "x_gate_error",
    "bell_fidelity"
]

macro_summary = (
    df.groupby("Macro_State")[features]
      .mean()
      .round(4)
)

print("\nMacro-State Feature Means:")
print(macro_summary)

# =============================================================================
# STEP 7: STATE-SWITCH STATISTICS
# =============================================================================

macro_sequence = df["Macro_State"].values

changes = np.sum(macro_sequence[:-1] != macro_sequence[1:])
print("\nState switches:", changes)
print("Switch rate:   ", changes / len(macro_sequence))

durations = []
current   = macro_sequence[0]
count     = 1

for s in macro_sequence[1:]:
    if s == current:
        count += 1
    else:
        durations.append(count)
        count   = 1
        current = s

durations.append(count)

print("Mean duration: ", np.mean(durations))
print("Max duration:  ", np.max(durations))

# =============================================================================
# STEP 8: TRANSITION MATRIX
# =============================================================================

n_states          = optimal_macro_k
transition_matrix = np.zeros((n_states, n_states))

for i in range(len(macro_sequence) - 1):
    transition_matrix[macro_sequence[i], macro_sequence[i + 1]] += 1

# Normalise rows (avoid division by zero)
row_sums = transition_matrix.sum(axis=1, keepdims=True)
transition_matrix = np.divide(
    transition_matrix,
    row_sums,
    where=row_sums != 0
)

print("\nTransition Matrix:")
print(pd.DataFrame(transition_matrix).round(3))

# =============================================================================
# STEP 9: VISUALISE MACROSTATES IN PCA SPACE
# =============================================================================

plt.figure(figsize=(9, 6))
scatter = plt.scatter(
    df["PCA1"],
    df["PCA2"],
    c=df["Macro_State"],
    cmap="tab10",
    alpha=0.7
)
plt.colorbar(scatter, label="Macro-State")
plt.title(f"Macro-Regimes in PCA Space (K={optimal_macro_k})")
plt.xlabel("PCA Component 1")
plt.ylabel("PCA Component 2")
plt.grid(True, linestyle="--")
plt.tight_layout()
plt.savefig("ml-model/macrostate_clusters.png", dpi=150)
plt.close()

# =============================================================================
# STEP 10: SAVE ALL OUTPUTS
# =============================================================================

os.makedirs("ml-model", exist_ok=True)

df.to_csv("ml-model/df_with_states.csv", index=False)
np.save("ml-model/transition_matrix.npy", transition_matrix)

print("\n✅ Saved all outputs to ml-model/:")
print("   df_with_states.csv       (with Macro_State column added)")
print("   transition_matrix.npy")
print("   macrostate_silhouette.png")
print("   macrostate_clusters.png")
print("   microstate_dendrogram.png")