import os
import sys
"""
================================================================================
LEGACY_NOT_FOR_SCIENTIFIC_CLAIMS
================================================================================
DEPRECATED / RETRACTED COMPONENT:
This module contains the legacy 86.19% next-interval accuracy calculation.
As documented in Phase 8 and Phase 8B audits, this metric was caused by
SPATIAL ROW LEAKAGE: taking row i+1 from sequentially logged qubits within the
SAME contemporaneous calibration snapshot (predicting qubit q+1 at time t).
On the same evaluation sequence, a zero-parameter Majority Class baseline
achieved 90.17% accuracy.
All claims of 86.19% predictive accuracy or next-interval regime forecasting
are INVALID and PERMANENTLY RETRACTED.
================================================================================
"""

def main():
    if os.environ.get("ALLOW_LEGACY_REPRODUCTION") != "1":
        print("ERROR: statistical_validation.py is quarantined legacy code.", file=sys.stderr)
        print("Direct execution refused without explicit environment override: ALLOW_LEGACY_REPRODUCTION=1", file=sys.stderr)
        sys.exit(1)

    import matplotlib.pyplot as plt
    import numpy as np
    import pandas as pd
    from hmmlearn import hmm
    from scipy.stats import binomtest
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.metrics import (
        accuracy_score,
        auc,
        balanced_accuracy_score,
        classification_report,
        confusion_matrix,
        f1_score,
        precision_recall_curve,
    )


    # =====================================================================
    # PHASE 1: DATA PIPELINE & KINEMATIC FEATURE ENGINEERING
    # =====================================================================
    script_dir = os.path.dirname(os.path.abspath(__file__)) if "__file__" in locals() else "."
    dataset_path = os.path.normpath(os.path.join(script_dir, "..", "rsrcs", "df_with_states.csv"))
    precision_path = os.path.normpath(os.path.join(script_dir, "..", "rsrcs", "precision.png"))

    if not os.path.exists(dataset_path):
        raise FileNotFoundError(f"Missing dependency file '{dataset_path}'. Run Phase 2 first.")

    df_real = pd.read_csv(dataset_path)
    df_real["timestamp"] = pd.to_datetime(df_real["timestamp"])
    df_real = df_real.sort_values("timestamp").reset_index(drop=True)

    telemetry_features = ["T1", "T2", "readout_error", "x_gate_error", "bell_fidelity"]
    for col in telemetry_features:
        df_real[f"{col}_vel"] = df_real[col].diff()
        df_real[f"{col}_acc"] = df_real[f"{col}_vel"].diff()

    df_real = df_real.dropna().reset_index(drop=True)
    macro_time_series = df_real["Macro_State"].astype(int).values.flatten()

    split_idx = int(0.60 * len(macro_time_series))
    train_states = macro_time_series[:split_idx]
    test_states = macro_time_series[split_idx:]
    test_df = df_real.iloc[split_idx:].reset_index(drop=True)

    n_macro = 4
    target_names = [
        "State 0 (Nominal)",
        "State 1 (Readout)",
        "State 2 (Gate)",
        "State 3 (Collapse)",
    ]

    print("=============================================================")
    print("QUANTUM OPERATIONAL REGIME VALIDATION: BALANCED MODEL")
    print("=============================================================")
    print(f"-> Training Stream Size: {len(train_states)} intervals.")
    print(f"-> Validation Test Size: {len(test_states)} intervals.\n")


    def smooth_class_weights(labels, n_classes=4, alpha=0.5):
        """Compressed inverse-frequency weighting prevents minority classes from dominating."""
        counts = np.bincount(labels.astype(int), minlength=n_classes).astype(float)
        total = counts.sum()
        weights = (total / np.maximum(counts, 1.0)) ** alpha
        return {state: float(weights[state]) for state in range(n_classes)}


    def build_feature_matrix(frame, include_current_state):
        feature_cols = [
            "T1",
            "T2",
            "readout_error",
            "x_gate_error",
            "bell_fidelity",
            "T1_vel",
            "T2_vel",
            "readout_error_vel",
            "x_gate_error_vel",
            "bell_fidelity_vel",
            "T1_acc",
            "T2_acc",
            "readout_error_acc",
            "x_gate_error_acc",
            "bell_fidelity_acc",
        ]
        if include_current_state:
            feature_cols.insert(0, "Macro_State")
        return frame[feature_cols].replace([np.inf, -np.inf], np.nan).fillna(0.0).values


    def state3_alarm_stats(y_true, y_pred):
        cm = confusion_matrix(y_true, y_pred, labels=range(n_macro))
        tp = cm[3, 3]
        fp = cm[:, 3].sum() - tp
        fn = cm[3, :].sum() - tp
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        return precision, recall, int(tp), int(tp + fp)


    def choose_state3_threshold(y_true, probabilities, base_predictions):
        """Select a collapse gate on training-only calibration data."""
        thresholds = np.unique(np.quantile(probabilities[:, 3], np.linspace(0.05, 0.99, 120)))
        best_threshold = 0.50
        best_objective = -np.inf

        for threshold in thresholds:
            tuned_predictions = base_predictions.copy()
            tuned_predictions[probabilities[:, 3] >= threshold] = 3

            macro_f1 = f1_score(y_true, tuned_predictions, average="macro", zero_division=0)
            accuracy = accuracy_score(y_true, tuned_predictions)
            precision_3, _, _, _ = state3_alarm_stats(y_true, tuned_predictions)

            # Macro-F1 is primary; the light precision term discourages constant false alarms.
            objective = macro_f1 + 0.05 * precision_3 + 0.02 * accuracy
            if objective > best_objective:
                best_objective = objective
                best_threshold = float(threshold)

        return best_threshold


    # =====================================================================
    # PHASE 2: BASELINE HMM + SMOOTHED SUPERVISED REGIME MODEL
    # =====================================================================
    class_weights = smooth_class_weights(train_states, n_classes=n_macro, alpha=0.5)
    print("Smoothed class weights:")
    print({target_names[k]: round(v, 3) for k, v in class_weights.items()})

    hmm_layer = hmm.CategoricalHMM(n_components=n_macro, n_features=n_macro, n_iter=100, random_state=42)
    hmm_layer.fit(train_states.reshape(-1, 1))
    A_static = hmm_layer.transmat_.copy()

    for row_idx in range(n_macro):
        if np.sum(A_static[row_idx, :]) == 0:
            A_static[row_idx, :] = np.ones(n_macro) / n_macro

    X_regime_all = build_feature_matrix(df_real, include_current_state=False)
    X_forecast_all = build_feature_matrix(df_real, include_current_state=True)
    X_train_current = X_regime_all[:split_idx]
    X_test_current = X_regime_all[split_idx:]

    regime_model = RandomForestClassifier(
        n_estimators=300,
        max_depth=12,
        min_samples_leaf=15,
        class_weight=class_weights,
        random_state=42,
        n_jobs=-1,
    )
    regime_model.fit(X_train_current, train_states)
    regime_inference = regime_model.predict(X_test_current)


    # =====================================================================
    # PHASE 3: NEXT-INTERVAL FORECAST WITH MACRO-F1 COLLAPSE GATING
    # =====================================================================
    X_forecast = X_forecast_all[:-1]
    y_forecast = macro_time_series[1:]
    forecast_train_end = split_idx - 1
    forecast_test_start = split_idx

    X_forecast_train = X_forecast[:forecast_train_end]
    y_forecast_train = y_forecast[:forecast_train_end]
    X_forecast_test = X_forecast[forecast_test_start:]
    actual_realities = y_forecast[forecast_test_start:]

    calibration_idx = int(0.75 * len(X_forecast_train))
    X_fit, y_fit = X_forecast_train[:calibration_idx], y_forecast_train[:calibration_idx]
    X_cal, y_cal = X_forecast_train[calibration_idx:], y_forecast_train[calibration_idx:]

    threshold_model = RandomForestClassifier(
        n_estimators=300,
        max_depth=12,
        min_samples_leaf=15,
        class_weight=class_weights,
        random_state=24,
        n_jobs=-1,
    )
    threshold_model.fit(X_fit, y_fit)
    cal_probabilities = threshold_model.predict_proba(X_cal)
    cal_base_predictions = threshold_model.predict(X_cal)
    state3_threshold = choose_state3_threshold(y_cal, cal_probabilities, cal_base_predictions)

    forecast_model = RandomForestClassifier(
        n_estimators=300,
        max_depth=12,
        min_samples_leaf=15,
        class_weight=class_weights,
        random_state=24,
        n_jobs=-1,
    )
    forecast_model.fit(X_forecast_train, y_forecast_train)
    rf_probabilities = forecast_model.predict_proba(X_forecast_test)

    hmm_forecasts = []
    state_persistence = 1
    previous_state = int(test_states[0])

    print("\nExecuting walk-forward HMM/telemetry inference engine...")
    for t in range(len(test_states) - 1):
        current_live_state = int(test_states[t])
        readout_vel = test_df.loc[t, "readout_error_vel"]
        gate_acc = test_df.loc[t, "x_gate_error_acc"]

        if current_live_state == previous_state:
            state_persistence += 1
        else:
            state_persistence = 1
        previous_state = current_live_state

        dynamic_row = A_static[current_live_state, :].copy()

        if abs(readout_vel) > 0.01:
            dynamic_row[1] *= 2.5
        if abs(gate_acc) > 0.005:
            dynamic_row[2] *= 2.0
            dynamic_row[3] *= 1.35

        decay_rate = 0.002
        decayed_self_probability = dynamic_row[current_live_state] * np.exp(-decay_rate * state_persistence)
        dynamic_row[current_live_state] = max(
            0.40 * A_static[current_live_state, current_live_state],
            decayed_self_probability,
        )

        dynamic_row = np.clip(dynamic_row, 1e-6, None)
        dynamic_row /= np.sum(dynamic_row)
        hmm_forecasts.append(np.argmax(dynamic_row))

    hmm_forecasts = np.array(hmm_forecasts)

    blended_probabilities = 0.70 * rf_probabilities + 0.30 * np.eye(n_macro)[hmm_forecasts]
    dynamic_forecasts = np.argmax(blended_probabilities, axis=1)
    dynamic_forecasts[rf_probabilities[:, 3] >= state3_threshold] = 3
    state_3_anom_scores = rf_probabilities[:, 3]


    # =====================================================================
    # PHASE 4: DEFENSIBLE METRICS AND STATISTICAL CLAIM
    # =====================================================================
    regime_accuracy = accuracy_score(test_states, regime_inference)
    regime_macro_f1 = f1_score(test_states, regime_inference, average="macro", zero_division=0)

    global_accuracy = accuracy_score(actual_realities, dynamic_forecasts)
    balanced_acc = balanced_accuracy_score(actual_realities, dynamic_forecasts)
    macro_f1 = f1_score(actual_realities, dynamic_forecasts, average="macro", zero_division=0)

    binary_actual_3 = (actual_realities == 3).astype(int)
    prec_3, rec_3, _ = precision_recall_curve(binary_actual_3, state_3_anom_scores)
    pr_auc_3 = auc(rec_3, prec_3)

    state3_prevalence = float(np.mean(binary_actual_3))
    state3_precision, state3_recall, state3_hits, state3_alarm_count = state3_alarm_stats(
        actual_realities,
        dynamic_forecasts,
    )
    precision_enrichment = state3_precision / state3_prevalence if state3_prevalence else np.nan
    state3_p_value = (
        binomtest(
            state3_hits,
            state3_alarm_count,
            p=state3_prevalence,
            alternative="greater",
        ).pvalue
        if state3_alarm_count
        else np.nan
    )

    print("\n-------------------------------------------------------------")
    print("DEFENSIVE EVALUATION METRICS FOR SCIENCE FAIR PANEL")
    print("-------------------------------------------------------------")
    print(f"1. Current-Regime Inference Accuracy: {regime_accuracy*100:.2f}%")
    print(f"2. Current-Regime Inference Macro-F1: {regime_macro_f1:.4f}")
    print(f"3. Next-Interval Forecast Accuracy:   {global_accuracy*100:.2f}%")
    print(f"4. Next-Interval Balanced Accuracy:   {balanced_acc*100:.2f}%")
    print(f"5. Next-Interval Macro-F1 Score:      {macro_f1:.4f}")
    print(f"6. State 3 PR-AUC Score:              {pr_auc_3:.4f}")
    print(f"7. Calibrated State 3 Threshold:      {state3_threshold:.4f}")
    print(f"8. State 3 Precision / Recall:        {state3_precision:.3f} / {state3_recall:.3f}")
    print(f"9. State 3 Prevalence Baseline:       {state3_prevalence:.3f}")
    print(f"10. State 3 Precision Enrichment:     {precision_enrichment:.2f}x baseline")
    print(f"11. Binomial Enrichment p-value:      {state3_p_value:.3e}")

    print("\nCurrent-Regime Inference Breakdown:")
    print(classification_report(test_states, regime_inference, labels=range(n_macro), target_names=target_names, zero_division=0))

    print("\nNext-Interval Forecast Breakdown:")
    print(classification_report(actual_realities, dynamic_forecasts, labels=range(n_macro), target_names=target_names, zero_division=0))

    print("=== NEXT-INTERVAL CONFUSION MATRIX ===")
    conf_df = pd.DataFrame(
        confusion_matrix(actual_realities, dynamic_forecasts, labels=range(n_macro)),
        index=[f"Actual {name}" for name in target_names],
        columns=[f"Predicted {name}" for name in target_names],
    )
    print(conf_df)

    print("\nStatistical claim template:")
    print(
        "The discovered calibration regimes are inferable out-of-sample with "
        f"{regime_accuracy*100:.2f}% accuracy and Macro-F1={regime_macro_f1:.3f}. "
        "For next-interval collapse warnings, calibrated State 3 alarms are "
        f"{precision_enrichment:.2f}x enriched over the base collapse prevalence "
        f"(binomial p={state3_p_value:.2e}), supporting the hypothesis that recurring "
        "operational regimes contain exploitable predictive signal."
    )


    # =====================================================================
    # PHASE 5: PRECISION-RECALL GRAPH FOR PRESENTATION BOARD
    # =====================================================================
    plt.figure(figsize=(6, 4.5))
    plt.plot(rec_3, prec_3, color="royalblue", lw=2.5, label=f"State 3 Anomaly (AUC = {pr_auc_3:.3f})")
    plt.fill_between(rec_3, prec_3, alpha=0.15, color="royalblue")
    plt.axhline(state3_prevalence, color="firebrick", linestyle="--", lw=1.5, label="State 3 Base Rate")
    plt.xlim([0.0, 1.05])
    plt.ylim([0.0, 1.05])
    plt.xlabel("Recall (Detection Sensitivity Index)", fontweight="bold")
    plt.ylabel("Precision (Positive Forecast Validity)", fontweight="bold")
    plt.title(
        "Precision-Recall AUC Operational Profile\n[Macro-F1 Calibrated State 3 Warning Layer]",
        fontweight="bold",
        fontsize=11,
        pad=12,
    )
    plt.legend(loc="upper right")
    plt.grid(True, linestyle="--", alpha=0.6)
    plt.tight_layout()
    plt.savefig(precision_path, dpi=150)
    plt.show()

if __name__ == "__main__":
    main()
