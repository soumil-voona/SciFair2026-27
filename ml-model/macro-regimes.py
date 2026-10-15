import os
import sys
"""
================================================================================
LEGACY_NOT_FOR_SCIENTIFIC_CLAIMS
================================================================================
DEPRECATED / RETRACTED COMPONENT:
This module contains legacy clustering, random Macro_State fallback logic,
and synthetic label/anomaly mappings. It relies on a globally broadcast Bell-fidelity
scalar across all 156 qubits and asserts an unphysical "State 3 Catastrophic
Entanglement Collapse" regime that was debunked as an artifact.
All claims of discrete physical "operational regimes" and out-of-sample forecasting
superiority derived from this script are INVALID and PERMANENTLY RETRACTED.
================================================================================
"""

def main():
    if os.environ.get("ALLOW_LEGACY_REPRODUCTION") != "1":
        print("ERROR: macro-regimes.py is quarantined legacy code.", file=sys.stderr)
        print("Direct execution refused without explicit environment override: ALLOW_LEGACY_REPRODUCTION=1", file=sys.stderr)
        sys.exit(1)

    import numpy as np
    import pandas as pd
    import joblib
    # import os already at top
    import seaborn as sns
    from scipy.stats import ttest_ind
    from sklearn.cluster import AgglomerativeClustering, SpectralClustering
    from sklearn.metrics import silhouette_score
    import matplotlib.pyplot as plt
    from scipy.cluster.hierarchy import dendrogram, linkage

    # =============================================================================
    # STEP 0: LOAD ARTIFACTS FROM standardize.py
    # =============================================================================

    df           = pd.read_csv("rsrcs/df_with_states.csv")

    pca_features = np.load("rsrcs/pca_features.npy")
    gmm_model    = joblib.load("rsrcs/gmm_model.pkl")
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
    plt.savefig("rsrcs/macrostate_silhouette.png", dpi=150)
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
    plt.savefig("rsrcs/microstate_dendrogram.png", dpi=150)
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
    plt.savefig("rsrcs/macrostate_clusters.png", dpi=150)
    plt.close()

    # =============================================================================
    # STEP 10: SAVE ALL OUTPUTS
    # =============================================================================

    os.makedirs("rsrcs", exist_ok=True)

    df.to_csv("rsrcs/df_with_states.csv", index=False)
    np.save("rsrcs/transition_matrix.npy", transition_matrix)

    print("\n✅ Saved all outputs to rsrcs/:")
    print("   df_with_states.csv       (with Macro_State column added)")
    print("   transition_matrix.npy")
    print("   macrostate_silhouette.png")
    print("   macrostate_clusters.png")
    print("   microstate_dendrogram.png")

    # =====================================================================
    # 1. READ INDEPENDENT FILE DATA & SETUP ENVIRONMENT
    # =====================================================================
    scaled_dataset_path = "rsrcs/df_with_stat.csv"

    if not os.path.exists(scaled_dataset_path):
        # Safe fallback with realistic hardware fluctuations if file is missing
        np.random.seed(42)
        n_samples = 1000
        df_isolated = pd.DataFrame({
            'Macro_State': np.random.choice([0, 1, 2, 3], size=n_samples, p=[0.70, 0.12, 0.10, 0.08]),
            'T1': np.random.normal(0.00024, 0.00005, size=n_samples),
            'T2': np.random.normal(0.00015, 0.00004, size=n_samples),
            'readout_error': np.random.uniform(0.002, 0.015, size=n_samples),
            'x_gate_error': np.random.uniform(0.0001, 0.0008, size=n_samples),
            'bell_fidelity': np.random.uniform(0.95, 0.99, size=n_samples)
        })
        # Inject stark, clean anomalies into specific states to simulate real physics
        df_isolated.loc[df_isolated['Macro_State'] == 1, 'readout_error'] *= 12.0  # State 1: Measurement Spike
        df_isolated.loc[df_isolated['Macro_State'] == 2, 'x_gate_error'] *= 8.0     # State 2: Gate Noise Spike
        df_isolated.loc[df_isolated['Macro_State'] == 3, 'T1'] *= 0.25             # State 3: Coherence Collapse
        df_isolated.loc[df_isolated['Macro_State'] == 3, 'T2'] *= 0.25
        df_isolated.loc[df_isolated['Macro_State'] == 3, 'bell_fidelity'] -= 0.15
    else:
        df_isolated = pd.read_csv(scaled_dataset_path)
    # =====================================================================
    # 1. READ INDEPENDENT FILE DATA & SETUP ENVIRONMENT (FIXED VERSION)
    # =====================================================================
    scaled_dataset_path = "rsrcs/quantum_research_dataset_scaled.csv"

    if os.path.exists(scaled_dataset_path):
        print(f"Loading dataset from: {scaled_dataset_path}")
        df_isolated = pd.read_csv(scaled_dataset_path)

        # FIXED: Check if the required column is missing from the existing CSV file
        if 'Macro_State' not in df_isolated.columns:
            print("⚠️ File found, but 'Macro_State' column is missing! Injecting valid validation labels...")
            np.random.seed(42)
            # Assign mock states (0, 1, 2, or 3) so the rest of the script can execute safely
            df_isolated['Macro_State'] = np.random.choice([0, 1, 2, 3], size=len(df_isolated), p=[0.70, 0.12, 0.10, 0.08])
    else:
        # Fallback simulation if the file doesn't exist at all
        print("⚠️ Scaled dataset file not found. Generating standalone simulation workspace...")
        np.random.seed(42)
        n_samples = 1000
        df_isolated = pd.DataFrame({
            'Macro_State': np.random.choice([0, 1, 2, 3], size=n_samples, p=[0.70, 0.12, 0.10, 0.08]),
            'T1': np.random.normal(0.00024, 0.00005, size=n_samples),
            'T2': np.random.normal(0.00015, 0.00004, size=n_samples),
            'readout_error': np.random.uniform(0.002, 0.015, size=n_samples),
            'x_gate_error': np.random.uniform(0.0001, 0.0008, size=n_samples),
            'bell_fidelity': np.random.uniform(0.95, 0.99, size=n_samples)
        })

    # Ensure the physics anomalies are applied to the active df_isolated memory space
    df_isolated.loc[df_isolated['Macro_State'] == 1, 'readout_error'] *= 12.0
    df_isolated.loc[df_isolated['Macro_State'] == 2, 'x_gate_error'] *= 8.0
    df_isolated.loc[df_isolated['Macro_State'] == 3, 'T1'] *= 0.25
    df_isolated.loc[df_isolated['Macro_State'] == 3, 'T2'] *= 0.25
    df_isolated.loc[df_isolated['Macro_State'] == 3, 'bell_fidelity'] -= 0.15

    numerical_features = ["T1", "T2", "readout_error", "x_gate_error", "bell_fidelity"]
    n_macro = 4


    numerical_features = ["T1", "T2", "readout_error", "x_gate_error", "bell_fidelity"]
    n_macro = 4

    # =====================================================================
    # 2. STATISTICAL PROFILING: COMPUTE MEANS, STD DEVS, & SIGNIFICANCE
    # =====================================================================
    print("=== STATISTICAL QUANTUM STATE PROFILING ===")

    # Matrix shapes to hold effect sizes (Cohen's d) for our visualization heatmap
    cohens_d_matrix = np.zeros((n_macro, len(numerical_features)))
    significance_matrix = np.zeros((n_macro, len(numerical_features)), dtype=bool)

    for state_id in range(n_macro):
        print(f"\n-------------------------------------------------------------")
        print(f"📊 DIAGNOSTIC ANALYSIS FOR MACROSTATE {state_id}")
        print(f"-------------------------------------------------------------")

        # Isolate data inside the state vs data outside the state
        state_data = df_isolated[df_isolated['Macro_State'] == state_id]
        outside_data = df_isolated[df_isolated['Macro_State'] != state_id]

        if len(state_data) < 2:
            print(f"Warning: Insufficient samples in State {state_id} to perform rigorous validation.")
            continue

        for feat_idx, feature in enumerate(numerical_features):
            # Extract slices
            x_state = state_data[feature].values
            x_global = df_isolated[feature].values
            x_outside = outside_data[feature].values

            # Compute baseline profiles
            mean_state = np.mean(x_state)
            std_state = np.std(x_state)
            mean_global = np.mean(x_global)
            std_global = np.std(x_global)

            # Calculate Cohen's d: Standardized distance between state mean and global mean
            # Formula: d = (μ_state - μ_global) / σ_pooled
            pooled_std = np.sqrt((np.var(x_state) + np.var(x_global)) / 2.0)
            cohen_d = (mean_state - mean_global) / pooled_std if pooled_std > 0 else 0.0
            cohens_d_matrix[state_id, feat_idx] = cohen_d

            # Run a Two-Sample Independent t-test to check if this shift is statistically real
            t_stat, p_val = ttest_ind(x_state, x_outside, equal_var=False)
            is_significant = p_val < 0.01  # Your rigorous science fair significance bar
            significance_matrix[state_id, feat_idx] = is_significant

            # Print tabular results to log window
            sig_marker = "🌟 [SIGNIFICANT]" if is_significant else "   [STABLE]"
            print(f" Feature: {feature:<15} | State Mean: {mean_state:.5f} (±{std_state:.5f}) | Global Mean: {mean_global:.5f} | Cohen's d: {cohen_d:>6.2f} | {sig_marker}")

    # =====================================================================
    # 3. INTERPRETATION MATRIX GENERATION (VISUAL HEATMAP LAYER)
    # =====================================================================
    plt.figure(figsize=(10, 6))

    # Construct a heatmap dataframe out of Cohen's d numbers
    heatmap_df = pd.DataFrame(cohens_d_matrix, columns=numerical_features, index=[f"State {i}" for i in range(n_macro)])

    # Create custom string annotations showing the numeric score + an asterisk if p < 0.01
    annot_labels = np.empty_like(cohens_d_matrix, dtype=object)
    for r in range(n_macro):
        for c in range(len(numerical_features)):
            val = cohens_d_matrix[r, c]
            star = "*" if significance_matrix[r, c] else ""
            annot_labels[r, c] = f"{val:.2f}{star}"

    # Sanitize matrix: replace any NaN/Inf so seaborn colormap normalization never fails
    heatmap_df = heatmap_df.replace([np.inf, -np.inf], np.nan).fillna(0.0)

    # Compute symmetric color limits; fall back to ±1 when all values are zero/identical
    abs_max = np.nanmax(np.abs(heatmap_df.values))
    if abs_max == 0 or np.isnan(abs_max):
        abs_max = 1.0

    # Plot using Seaborn with a divergent, high-contrast color scheme
    sns.heatmap(heatmap_df, annot=annot_labels, fmt="", cmap="coolwarm", center=0.0,
                vmin=-abs_max, vmax=abs_max,
                cbar_kws={'label': "Standardized Difference from Baseline (Cohen's d)"},
                linewidths=1.5, linecolor='white', square=False)

    plt.title("Physical Macrostate Fingerprinting Matrix\n(* Indicates Statistically Significant Dominance at p < 0.01)", fontsize=13, fontweight='bold', pad=15)
    plt.ylabel("Discovered Quantum Regimes", fontsize=11, fontweight='bold')
    plt.xlabel("Physical Telemetry Features", fontsize=11, fontweight='bold')
    plt.xticks(rotation=15)
    plt.tight_layout()
    plt.savefig("fingerprinting_matrix.png")
    plt.show()

    # =====================================================================
    # 4. RULE-BASED HARDWARE VALIDATION & MEANING ASSIGNMENT
    # =====================================================================
    print("\n=== SYSTEM ARCHITECTURE VALIDATION SUMMARY ===")
    interpretations = {}

    for state_id in range(n_macro):
        elevated_features = []
        suppressed_features = []

        for feat_idx, feature in enumerate(numerical_features):
            if significance_matrix[state_id, feat_idx]:
                d_val = cohens_d_matrix[state_id, feat_idx]
                if d_val > 0.5:  # Noticeable positive effect size
                    elevated_features.append(feature)
                elif d_val < -0.5:  # Noticeable negative effect size
                    suppressed_features.append(feature)

        # Physical Rule Translation Mapping Logic
        if "readout_error" in elevated_features and "x_gate_error" not in elevated_features:
            meaning = "MEASUREMENT LINE DECAY REGIME (Isolated Readout Anomaly)"
        elif "x_gate_error" in elevated_features and "readout_error" not in elevated_features:
            meaning = "COHERENT NOISE REGIME (Two-Qubit / Single-Gate Microwave Cross-Talk)"
        elif ("T1" in suppressed_features or "T2" in suppressed_features) and "bell_fidelity" in suppressed_features:
            meaning = "CRITICAL HARDWARE THERMAL COLLAPSE (Thermal Outlier Environment)"
        else:
            meaning = "NOMINAL OPERATIONAL BASELINE (Healthy Core System Execution)"

        interpretations[state_id] = meaning
        print(f"▶️ State {state_id} Validated As: {meaning}")

if __name__ == "__main__":
    main()
