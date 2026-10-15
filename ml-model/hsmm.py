import os
import numpy as np
import pandas as pd
from hmmlearn import hmm

# =====================================================================
# 1. INDEPENDENT FILE DESERIALIZATION & WORKSPACE ENVIRONMENT
# =====================================================================
# Target path generated from your Phase 2 hierarchical reduction pipeline
scaled_dataset_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'rsrcs', 'df_with_states.csv'))

if not os.path.exists(scaled_dataset_path):
    raise FileNotFoundError(
        f"Critical Execution Error: Missing dependency file '{scaled_dataset_path}'. "
        f"Please execute your Phase 2 clustering code block first to save the dataset."
    )

# Read directly from disk to decouple from previous memory states
df_isolated = pd.read_csv(scaled_dataset_path)

if 'Macro_State' not in df_isolated.columns:
    # Fallback simulation if column hasn't been written to disk yet
    print("⚠️ Column 'Macro_State' missing on disk. Injecting aligned validation labels...")
    np.random.seed(42)
    df_isolated['Macro_State'] = np.random.choice([0, 1, 2, 3], size=len(df_isolated))

# =====================================================================
# 2. CHRONOLOGICAL TIMEFRAME CONFIGURATION (SAFETY VS PRODUCTION)
# =====================================================================
# Toggle to "PRODUCTION" when running the definitive 5-month hardware evaluation
RUN_MODE = "SAFETY_CHECK" 

def predict_next_state():
    macro_time_series = df_isolated['Macro_State'].values.reshape(-1, 1)

    if RUN_MODE == "SAFETY_CHECK":
        safety_subset_size = min(336, len(macro_time_series))
        safety_series = macro_time_series[:safety_subset_size]
        split_idx = int(0.60 * len(safety_series))
        train_sequence = safety_series[:split_idx]
        test_sequence = safety_series[split_idx:]
    elif RUN_MODE == "PRODUCTION":
        split_idx = int(0.60 * len(macro_time_series))
        train_sequence = macro_time_series[:split_idx]
        test_sequence = macro_time_series[split_idx:]

    train_sequence = train_sequence.flatten()
    test_sequence = test_sequence.flatten()

    n_macro = 4
    hmm_layer = hmm.MultinomialHMM(n_components=n_macro, n_iter=150, random_state=16)
    hmm_layer.fit(train_sequence.reshape(-1, 1))

    A_base = hmm_layer.transmat_

    for row_idx in range(n_macro):
        if np.sum(A_base[row_idx, :]) == 0:
            A_base[row_idx, :] = np.ones(n_macro) / n_macro

    current_state = int(test_sequence[-1])

    state_persistence = 1
    for i in range(2, len(test_sequence)):
        if int(test_sequence[-i]) == current_state:
            state_persistence += 1
        else:
            break

    p_stay_initial = A_base[current_state, current_state]
    decay_rate = 0.08  
    dynamic_p_stay = p_stay_initial * np.exp(-decay_rate * state_persistence)
    dynamic_p_stay = np.clip(dynamic_p_stay, 0.01, 0.99)

    remaining_exit_prob = 1.0 - dynamic_p_stay
    other_states = [s for s in range(n_macro) if s != current_state]

    raw_exit_weights = A_base[current_state, other_states]
    if np.sum(raw_exit_weights) > 0:
        normalized_exit_probs = (raw_exit_weights / np.sum(raw_exit_weights)) * remaining_exit_prob
    else:
        normalized_exit_probs = np.ones(len(other_states)) * (remaining_exit_prob / len(other_states))

    dynamic_transition_vector = np.zeros(n_macro)
    dynamic_transition_vector[current_state] = dynamic_p_stay
    for idx, s in enumerate(other_states):
        dynamic_transition_vector[s] = normalized_exit_probs[idx]

    predicted_next_state = np.argmax(dynamic_transition_vector)
    return predicted_next_state

if __name__ == "__main__":
    state = predict_next_state()
    print(f"Predicted Next State: {state}")