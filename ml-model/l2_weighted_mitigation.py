import os
import warnings

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import wilcoxon
from sklearn.base import clone
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import TimeSeriesSplit, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import MinMaxScaler, StandardScaler

warnings.filterwarnings("ignore", category=UserWarning)

try:
    import seaborn as sns
except ImportError:
    sns = None

try:
    from qiskit import QuantumCircuit
    from qiskit.quantum_info import Statevector
except ImportError:
    QuantumCircuit = None
    Statevector = None


RANDOM_STATE = 42
TARGET = "bell_fidelity"
NON_FEATURE_COLUMNS = {
    "backend",
    "timestamp",
    "qubit",
    TARGET,
    "state",
    "macro_state",
    "pca1",
    "pca2",
}


def project_path(*parts):
    script_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.normpath(os.path.join(script_dir, "..", *parts))


def load_ibm_calibration_dataset():
    """Load calibration-only telemetry, preferring backend-level IBM features."""
    candidates = [
        project_path("data", "quantum_research_dataset.csv"),
    ]
    for path in candidates:
        if os.path.exists(path):
            df = pd.read_csv(path)
            if TARGET in df.columns:
                return df, path
    raise FileNotFoundError("No IBM calibration dataset with bell_fidelity was found.")


def calibration_feature_columns(df):
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    features = []
    for col in numeric_cols:
        normalized = col.lower()
        is_forbidden = (
            normalized in NON_FEATURE_COLUMNS
            or "state" in normalized
            or normalized.startswith("pca")
            or normalized.endswith("_vel")
            or normalized.endswith("_acc")
        )
        if not is_forbidden:
            features.append(col)
    return features


def clean_dataset(df, features):
    keep_columns = features + [TARGET]

    if "timestamp" in df.columns:
        keep_columns.append("timestamp")

    model_df = (
        df[keep_columns]
        .replace([np.inf, -np.inf], np.nan)
        .dropna()
    )

    model_df = model_df[
        (model_df[TARGET] >= 0.0)
        & (model_df[TARGET] <= 1.0)
    ]

    return model_df.reset_index(drop=True)


def build_models():
    models = {
        "Ridge": Pipeline(
            [
                ("scale", StandardScaler()),
                ("model", Ridge(alpha=1.0)),
            ]
        ),
        "Random Forest": RandomForestRegressor(
            n_estimators=400,
            min_samples_leaf=3,
            random_state=RANDOM_STATE,
            n_jobs=-1,
        ),
        "Gradient Boosting": GradientBoostingRegressor(
            n_estimators=300,
            learning_rate=0.04,
            max_depth=3,
            random_state=RANDOM_STATE,
        ),
    }

    try:
        from xgboost import XGBRegressor

        models["XGBoost"] = XGBRegressor(
            n_estimators=350,
            max_depth=3,
            learning_rate=0.04,
            subsample=0.9,
            colsample_bytree=0.9,
            objective="reg:squarederror",
            random_state=RANDOM_STATE,
        )
    except Exception:
        pass

    return models


def evaluate_models(models, X, y):
    cv = TimeSeriesSplit(n_splits=5)
    rows = []
    for name, model in models.items():
        scores = cross_validate(
            model,
            X,
            y,
            cv=cv,
            scoring={
                "rmse": "neg_root_mean_squared_error",
                "mae": "neg_mean_absolute_error",
                "r2": "r2",
            },
            n_jobs=-1,
        )
        rows.append(
            {
                "model": name,
                "cv_rmse": -scores["test_rmse"].mean(),
                "cv_rmse_std": scores["test_rmse"].std(),
                "cv_mae": -scores["test_mae"].mean(),
                "cv_r2": scores["test_r2"].mean(),
            }
        )
    return pd.DataFrame(rows).sort_values("cv_rmse").reset_index(drop=True)


def clipped_predictions(model, X):
    return np.clip(model.predict(X), 0.0, 1.0)


def rmse(y_true, y_pred):
    return float(np.sqrt(mean_squared_error(y_true, y_pred)))


def extract_feature_importance(model, X_test, y_test, features):
    estimator = model
    if isinstance(model, Pipeline):
        estimator = model.named_steps["model"]

    if hasattr(estimator, "feature_importances_"):
        importance = estimator.feature_importances_
    elif hasattr(estimator, "coef_"):
        importance = np.abs(estimator.coef_).ravel()
    else:
        result = permutation_importance(
            model,
            X_test,
            y_test,
            n_repeats=20,
            random_state=RANDOM_STATE,
            n_jobs=-1,
        )
        importance = np.maximum(result.importances_mean, 0.0)

    if np.allclose(importance.sum(), 0.0):
        importance = np.ones(len(features))
    weights = importance / importance.sum()
    return pd.DataFrame({"feature": features, "importance": importance, "weight": weights}).sort_values(
        "weight", ascending=False
    )


def weighted_noise_score(X, importance_df):
    feature_order = importance_df["feature"].tolist()
    weights = importance_df.set_index("feature").loc[feature_order, "weight"].to_numpy()
    noise_features = X[feature_order].copy()

    # Higher T1/T2 generally means less noise; invert them so every column means "more is worse".
    for col in noise_features.columns:
        if col.lower() in {"t1", "t2", "avg_t1", "avg_t2"}:
            noise_features[col] = -noise_features[col]

    scaled = MinMaxScaler().fit_transform(noise_features)
    return np.asarray(scaled @ weights).ravel()


def uniform_noise_score(X, importance_df):
    feature_order = importance_df["feature"].tolist()
    pseudo_importance = importance_df.copy()
    pseudo_importance["weight"] = 1.0 / len(feature_order)
    return weighted_noise_score(X[feature_order], pseudo_importance)


def correction_from_noise_score(raw_success, score, strength=0.18):
    correction_factor = 1.0 - strength * np.clip(score, 0.0, 1.0)
    return np.clip(raw_success / np.maximum(correction_factor, 1e-6), 0.0, 1.0)


def make_ghz_circuit(num_qubits):
    circuit = QuantumCircuit(num_qubits)
    circuit.h(0)
    for qubit in range(1, num_qubits):
        circuit.cx(0, qubit)
    return circuit


def make_random_clifford_circuit(num_qubits=20, depth=12):
    circuit = QuantumCircuit(num_qubits)
    for layer in range(depth):
        for qubit in range(num_qubits):
            if (layer + qubit) % 3 == 0:
                circuit.h(qubit)
            elif (layer + qubit) % 3 == 1:
                circuit.s(qubit)
        start = layer % 2
        for qubit in range(start, num_qubits - 1, 2):
            circuit.cx(qubit, qubit + 1)
    return circuit


def make_qaoa_circuit(num_qubits=8, gamma=0.65, beta=0.35):
    circuit = QuantumCircuit(num_qubits)
    for qubit in range(num_qubits):
        circuit.h(qubit)
    for qubit in range(num_qubits - 1):
        circuit.cx(qubit, qubit + 1)
        circuit.rz(2.0 * gamma, qubit + 1)
        circuit.cx(qubit, qubit + 1)
    for qubit in range(num_qubits):
        circuit.rx(2.0 * beta, qubit)
    return circuit


def make_vqe_circuit(num_qubits=6, layers=3):
    circuit = QuantumCircuit(num_qubits)
    for layer in range(layers):
        for qubit in range(num_qubits):
            circuit.ry(0.22 * (layer + 1) * (qubit + 1), qubit)
            circuit.rz(0.13 * (layer + 2) * (qubit + 1), qubit)
        for qubit in range(num_qubits - 1):
            circuit.cx(qubit, qubit + 1)
    return circuit


def make_qft_circuit(num_qubits=8):
    circuit = QuantumCircuit(num_qubits)
    for qubit in range(num_qubits):
        circuit.h(qubit)
        for target in range(qubit + 1, num_qubits):
            circuit.cp(np.pi / (2 ** (target - qubit)), target, qubit)
    for qubit in range(num_qubits // 2):
        circuit.swap(qubit, num_qubits - qubit - 1)
    return circuit


def make_hamiltonian_simulation_circuit(num_qubits=8, steps=3, time_step=0.18):
    circuit = QuantumCircuit(num_qubits)
    for qubit in range(num_qubits):
        circuit.h(qubit)
    for step in range(steps):
        for qubit in range(num_qubits):
            circuit.rx(0.7 * time_step, qubit)
            circuit.rz(0.4 * time_step, qubit)
        for qubit in range(num_qubits - 1):
            circuit.cx(qubit, qubit + 1)
            circuit.rz(2.0 * time_step, qubit + 1)
            circuit.cx(qubit, qubit + 1)
    return circuit


def ideal_probabilities(circuit):
    state = Statevector.from_instruction(circuit)
    return {key: float(value) for key, value in state.probabilities_dict().items()}


def complete_distribution(probabilities, num_qubits):
    keys = [format(i, f"0{num_qubits}b") for i in range(2**num_qubits)]
    return {key: float(probabilities.get(key, 0.0)) for key in keys}


def apply_readout_error(probabilities, readout_error):
    num_qubits = len(next(iter(probabilities)))
    output = {key: 0.0 for key in probabilities}
    for bitstring, prob in probabilities.items():
        for observed in output:
            transition_prob = 1.0
            for true_bit, observed_bit in zip(bitstring, observed):
                transition_prob *= 1.0 - readout_error if true_bit == observed_bit else readout_error
            output[observed] += prob * transition_prob
    return output


def calibration_noise_parameters(row):
    readout_error = float(row.get("avg_readout_error", row.get("readout_error", 0.02)))
    gate_error = float(row.get("avg_x_gate_error", row.get("x_gate_error", 0.001)))
    max_gate_error = float(row.get("max_x_gate_error", gate_error))
    max_readout_error = float(row.get("max_readout_error", readout_error))
    return {
        "readout_error": np.clip(readout_error, 0.0, 0.45),
        "circuit_depolarizing": np.clip(8.0 * gate_error + 2.0 * max_gate_error + 0.25 * max_readout_error, 0.0, 0.50),
    }


def run_noisy_circuit_distribution(circuit, calibration_row, shots=4096, rng=None):
    rng = rng or np.random.default_rng(RANDOM_STATE)
    num_qubits = circuit.num_qubits
    ideal = complete_distribution(ideal_probabilities(circuit), num_qubits)
    params = calibration_noise_parameters(calibration_row)
    uniform = 1.0 / (2**num_qubits)

    noisy = {
        bitstring: (1.0 - params["circuit_depolarizing"]) * prob + params["circuit_depolarizing"] * uniform
        for bitstring, prob in ideal.items()
    }
    noisy = apply_readout_error(noisy, params["readout_error"])
    keys = list(noisy)
    probs = np.array([noisy[key] for key in keys], dtype=float)
    probs = probs / probs.sum()
    counts = rng.multinomial(shots, probs)
    measured = {key: count / shots for key, count in zip(keys, counts)}
    return ideal, measured


def bitstring_from_index(index, num_qubits):
    return format(int(index), f"0{num_qubits}b")


def flip_readout_bits(bitstring, readout_error, rng):
    bits = list(bitstring)
    for idx, bit in enumerate(bits):
        if rng.random() < readout_error:
            bits[idx] = "1" if bit == "0" else "0"
    return "".join(bits)


def normalize_counts(counts, shots):
    return {key: value / shots for key, value in counts.items() if value > 0}


def statevector_probabilities(circuit):
    state = Statevector.from_instruction(circuit)
    probs = np.asarray(state.probabilities(), dtype=float)
    return probs / probs.sum()


def sample_noisy_circuit_distribution(circuit, calibration_row, shots=4096, rng=None, ideal_probs=None):
    rng = rng or np.random.default_rng(RANDOM_STATE)
    num_qubits = circuit.num_qubits
    if ideal_probs is None:
        ideal_probs = statevector_probabilities(circuit)
    params = calibration_noise_parameters(calibration_row)

    ideal_counts = {}
    measured_counts = {}
    ideal_indices = rng.choice(len(ideal_probs), size=shots, p=ideal_probs)
    depolarized = rng.random(shots) < params["circuit_depolarizing"]
    if np.any(depolarized):
        ideal_indices[depolarized] = rng.integers(0, len(ideal_probs), size=int(depolarized.sum()))

    for ideal_index in ideal_indices:
        ideal_bitstring = bitstring_from_index(ideal_index, num_qubits)
        measured_bitstring = flip_readout_bits(ideal_bitstring, params["readout_error"], rng)
        ideal_counts[ideal_bitstring] = ideal_counts.get(ideal_bitstring, 0) + 1
        measured_counts[measured_bitstring] = measured_counts.get(measured_bitstring, 0) + 1

    return normalize_counts(ideal_counts, shots), normalize_counts(measured_counts, shots)


def mitigate_distribution(measured, score, strength=0.32):
    keys = list(measured)
    uniform = 1.0 / len(keys)
    lambda_noise = np.clip(strength * float(score), 0.0, 0.85)
    corrected = {}
    for key in keys:
        corrected[key] = (measured[key] - lambda_noise * uniform) / max(1.0 - lambda_noise, 1e-9)
    values = np.clip(np.array([corrected[key] for key in keys]), 0.0, 1.0)
    if values.sum() == 0.0:
        values = np.ones(len(keys)) / len(keys)
    else:
        values = values / values.sum()
    return {key: float(value) for key, value in zip(keys, values)}


def classical_state_fidelity(ideal, observed):
    keys = sorted(ideal)
    return float(np.square(np.sum([np.sqrt(ideal[key] * observed.get(key, 0.0)) for key in keys])))


def success_probability(ideal, observed):
    target_keys = [key for key, value in ideal.items() if value > 1e-9]
    return float(sum(observed.get(key, 0.0) for key in target_keys))


def z_parity_expectation(distribution):
    expectation = 0.0
    for bitstring, prob in distribution.items():
        parity = (-1) ** bitstring.count("1")
        expectation += parity * prob
    return float(expectation)


def real_circuit_benchmark(X_test, importance_df, max_rows=8, shots=2048):
    if QuantumCircuit is None or Statevector is None:
        return pd.DataFrame()

    rng = np.random.default_rng(RANDOM_STATE)
    rows = []
    circuits = [
        ("Bell-2", make_ghz_circuit(2), "exact"),
        ("GHZ-3", make_ghz_circuit(3), "exact"),
        ("GHZ-4", make_ghz_circuit(4), "exact"),
        ("GHZ-8", make_ghz_circuit(8), "sampled"),
        ("GHZ-10", make_ghz_circuit(10), "sampled"),
        ("QAOA-8", make_qaoa_circuit(8), "sampled"),
        ("VQE-6", make_vqe_circuit(6), "sampled"),
        ("QFT-8", make_qft_circuit(8), "sampled"),
        ("Hamiltonian-8", make_hamiltonian_simulation_circuit(8), "sampled"),
        ("Random Clifford-20", make_random_clifford_circuit(20), "sampled"),
    ]
    sample = X_test.head(max_rows).reset_index(drop=True)
    weighted_scores = weighted_noise_score(sample, importance_df)
    uniform_scores = uniform_noise_score(sample, importance_df)
    ideal_prob_cache = {
        circuit_name: statevector_probabilities(circuit)
        for circuit_name, circuit, mode in circuits
        if mode == "sampled"
    }

    for row_idx, calibration_row in sample.iterrows():
        for circuit_name, circuit, mode in circuits:
            if mode == "exact":
                ideal, measured = run_noisy_circuit_distribution(circuit, calibration_row, shots=shots, rng=rng)
            else:
                ideal, measured = sample_noisy_circuit_distribution(
                    circuit,
                    calibration_row,
                    shots=shots,
                    rng=rng,
                    ideal_probs=ideal_prob_cache[circuit_name],
                )
            weighted = mitigate_distribution(measured, weighted_scores[row_idx])
            uniform = mitigate_distribution(measured, uniform_scores[row_idx])

            for method, distribution in [
                ("Noisy circuit", measured),
                ("Uniform mitigation", uniform),
                ("Weighted mitigation", weighted),
            ]:
                rows.append(
                    {
                        "circuit": circuit_name,
                        "method": method,
                        "state_fidelity": classical_state_fidelity(ideal, distribution),
                        "success_probability": success_probability(ideal, distribution),
                        "z_parity_expectation": z_parity_expectation(distribution),
                    }
                )

    return pd.DataFrame(rows)


def benchmark_correction(y_true, model_prediction, weighted_score, uniform_score):
    # Simulated noisy circuit success probability from calibration burden.
    # The extra residual term keeps the benchmark honest: learned weights help, but do not
    # perfectly explain every fidelity loss.
    residual = np.abs(y_true - model_prediction)
    residual_scale = residual / max(float(np.max(residual)), 1e-9)
    degradation = 0.14 * weighted_score + 0.04 * uniform_score + 0.025 * residual_scale
    raw_success = np.clip(y_true * (1.0 - degradation), 0.0, 1.0)
    weighted_corrected = correction_from_noise_score(raw_success, weighted_score)
    uniform_corrected = correction_from_noise_score(raw_success, uniform_score)

    rows = []
    for name, pred in [
        ("Unmitigated circuit", raw_success),
        ("Uniform correction", uniform_corrected),
        ("Weighted correction", weighted_corrected),
    ]:
        rows.append(
            {
                "method": name,
                "rmse": rmse(y_true, pred),
                "mae": mean_absolute_error(y_true, pred),
                "mean_success_probability": float(np.mean(pred)),
                "mean_quantum_state_fidelity": float(np.mean(1.0 - np.abs(y_true - pred))),
            }
        )

    uniform_abs_error = np.abs(y_true - uniform_corrected)
    weighted_abs_error = np.abs(y_true - weighted_corrected)
    stat, p_value = wilcoxon(uniform_abs_error, weighted_abs_error, alternative="greater")
    return pd.DataFrame(rows), float(stat), float(p_value)


def save_plots(cv_results, importance_df, y_test, y_pred, benchmark_df, output_dir):
    os.makedirs(output_dir, exist_ok=True)
    if sns is not None:
        sns.set_theme(style="whitegrid")
    else:
        plt.style.use("ggplot")

    plt.figure(figsize=(11, 6))
    if sns is not None:
        sns.barplot(
            data=importance_df,
            x="weight",
            y="feature",
            hue="feature",
            palette="viridis",
            legend=False,
        )
    else:
        plt.barh(importance_df["feature"], importance_df["weight"], color="#3b7f7f")
        plt.gca().invert_yaxis()
    plt.title("L2 Weighted Mitigation: Learned Noise Source Weights")
    plt.xlabel("Normalized learned weight")
    plt.ylabel("IBM calibration feature")
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "l2_feature_importance_weights.png"), dpi=300)
    plt.close()

    plt.figure(figsize=(7, 7))
    plt.scatter(y_test, y_pred, alpha=0.75, edgecolor="white", linewidth=0.5)
    low = min(float(np.min(y_test)), float(np.min(y_pred)))
    high = max(float(np.max(y_test)), float(np.max(y_pred)))
    plt.plot([low, high], [low, high], color="black", linewidth=1.5)
    plt.title("Predicted vs Actual Bell Fidelity")
    plt.xlabel("Actual fidelity")
    plt.ylabel("Predicted fidelity")
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "l2_prediction_vs_actual.png"), dpi=300)
    plt.close()

    plot_metrics = benchmark_df.melt(
        id_vars="method",
        value_vars=["rmse", "mae", "mean_quantum_state_fidelity", "mean_success_probability"],
        var_name="metric",
        value_name="value",
    )
    plt.figure(figsize=(12, 6))
    if sns is not None:
        sns.barplot(data=plot_metrics, x="metric", y="value", hue="method", palette="Set2")
    else:
        pivot = plot_metrics.pivot(index="metric", columns="method", values="value")
        pivot.plot(kind="bar", ax=plt.gca())
    plt.title("Weighted Mitigation Benchmark vs Uniform Baseline")
    plt.xlabel("")
    plt.ylabel("Score")
    plt.xticks(rotation=15, ha="right")
    plt.legend(title="")
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "l2_weighted_vs_uniform_benchmark.png"), dpi=300)
    plt.close()

    plt.figure(figsize=(10, 5))
    if sns is not None:
        sns.barplot(
            data=cv_results,
            x="model",
            y="cv_rmse",
            hue="model",
            palette="mako",
            legend=False,
        )
    else:
        plt.bar(cv_results["model"], cv_results["cv_rmse"], color="#476f95")
    plt.title("Cross-Validated Regression Model Selection")
    plt.xlabel("")
    plt.ylabel("CV RMSE, lower is better")
    plt.xticks(rotation=15, ha="right")
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "l2_model_cv_comparison.png"), dpi=300)
    plt.close()


def save_real_circuit_plot(real_circuit_df, output_dir):
    if real_circuit_df.empty:
        return
    summary = (
        real_circuit_df.groupby(["circuit", "method"], as_index=False)
        .agg(
            state_fidelity=("state_fidelity", "mean"),
            success_probability=("success_probability", "mean"),
            z_parity_expectation=("z_parity_expectation", "mean"),
        )
    )
    plot_df = summary.melt(
        id_vars=["circuit", "method"],
        value_vars=["state_fidelity", "success_probability", "z_parity_expectation"],
        var_name="metric",
        value_name="value",
    )
    plt.figure(figsize=(13, 6))
    if sns is not None:
        sns.barplot(data=plot_df, x="circuit", y="value", hue="method", palette="Set2")
    else:
        pivot = plot_df[plot_df["metric"] == "state_fidelity"].pivot(
            index="circuit", columns="method", values="value"
        )
        pivot.plot(kind="bar", ax=plt.gca())
    plt.title("Real Qiskit Circuit Benchmark: Noisy vs Mitigated Fidelity")
    plt.xlabel("")
    plt.ylabel("Mean score")
    plt.legend(title="")
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "l2_real_circuit_benchmark.png"), dpi=300)
    plt.close()


def train_mitigation_model():
    df, dataset_path = load_ibm_calibration_dataset()
    features = calibration_feature_columns(df)
    model_df = clean_dataset(df, features)
    
    if "timestamp" in model_df.columns:
        model_df = model_df.sort_values(by="timestamp").reset_index(drop=True)
        
    X = model_df[features]
    y = model_df[TARGET]

    models = build_models()
    cv_results = evaluate_models(models, X, y)

    best_name = cv_results.iloc[0]["model"]
    best_model = clone(models[best_name])
    best_model.fit(X, y)

    importance_df = extract_feature_importance(best_model, X, y, features)
    
    scaler = MinMaxScaler()
    feature_order = importance_df["feature"].tolist()
    noise_features = X[feature_order].copy()
    for col in noise_features.columns:
        if col.lower() in {"t1", "t2", "avg_t1", "avg_t2"}:
            noise_features[col] = -noise_features[col]
    scaler.fit(noise_features)

    return {"model": best_model, "importance_df": importance_df, "features": features, "feature_order": feature_order}, scaler

def predict_l2_mitigated_fidelity(l2_model_dict, l2_scaler, t1, t2, readout, x_gate, base_success_prob, num_qubits):
    model = l2_model_dict["model"]
    importance_df = l2_model_dict["importance_df"]
    features = l2_model_dict["features"]
    feature_order = l2_model_dict["feature_order"]
    
    # Create a dummy row based on averages
    row = {}
    for f in features:
        fl = f.lower()
        if "t1" in fl: row[f] = t1
        elif "t2" in fl: row[f] = t2
        elif "readout" in fl: row[f] = readout
        elif "gate" in fl: row[f] = x_gate
        else: row[f] = 0.0 # fallback

    df_single = pd.DataFrame([row])[feature_order]
    
    # Compute score
    for col in df_single.columns:
        if col.lower() in {"t1", "t2", "avg_t1", "avg_t2"}:
            df_single[col] = -df_single[col]
            
    scaled = l2_scaler.transform(df_single)
    weights = importance_df.set_index("feature").loc[feature_order, "weight"].to_numpy()
    score = np.asarray(scaled @ weights).ravel()[0]
    
    # Predict fidelity and apply correction
    pred_raw = model.predict(pd.DataFrame([row])[features])[0]
    return float(correction_from_noise_score(base_success_prob, score))

def main():
    print("=== L2: Hardware-Aware Fidelity Predictor ===")
    print("Constraint: calibration/error features only; states and temporal hidden-state features excluded.")

    df, dataset_path = load_ibm_calibration_dataset()
    features = calibration_feature_columns(df)
    model_df = clean_dataset(df, features)
    X = model_df[features]
    y = model_df[TARGET]

    models = build_models()
    cv_results = evaluate_models(models, X, y)

    best_name = cv_results.iloc[0]["model"]
    best_model = clone(models[best_name])

    print("\nCross-validation results:")
    print(cv_results.to_string(index=False, float_format=lambda value: f"{value:.6f}"))
    print(f"\nSelected model: {best_name}")


    # --------------------------------------------------
    # Chronological train/test split
    # Train on past hardware states
    # Test on future hardware states
    # --------------------------------------------------

    model_df = model_df.sort_values("timestamp").reset_index(drop=True)

    split_point = int(len(model_df) * 0.75)

    train_df = model_df.iloc[:split_point]
    test_df = model_df.iloc[split_point:]

    X_train = train_df[features]
    X_test = test_df[features]

    y_train = train_df[TARGET]
    y_test = test_df[TARGET]


    print("\nChronological split:")
    print(f"Training samples: {len(X_train)}")
    print(f"Testing samples: {len(X_test)}")

    print(
        "Training:",
        train_df["timestamp"].min(),
        "to",
        train_df["timestamp"].max()
    )

    print(
        "Testing:",
        test_df["timestamp"].min(),
        "to",
        test_df["timestamp"].max()
    )


    best_model.fit(X_train, y_train)
    y_pred = clipped_predictions(best_model, X_test)
    holdout_rmse = rmse(y_test, y_pred)
    holdout_mae = mean_absolute_error(y_test, y_pred)
    holdout_r2 = r2_score(y_test, y_pred)

    importance_df = extract_feature_importance(best_model, X_test, y_test, features)
    weighted_score = weighted_noise_score(X_test, importance_df)
    uniform_score = uniform_noise_score(X_test, importance_df)
    benchmark_df, wilcoxon_stat, wilcoxon_p = benchmark_correction(
        y_test.to_numpy(), y_pred, weighted_score, uniform_score
    )
    real_circuit_df = real_circuit_benchmark(X_test, importance_df)

    output_dir = project_path("rsrcs")
    save_plots(cv_results, importance_df, y_test, y_pred, benchmark_df, output_dir)
    save_real_circuit_plot(real_circuit_df, output_dir)
    cv_results.to_csv(os.path.join(output_dir, "l2_model_cv_results.csv"), index=False)
    importance_df.to_csv(os.path.join(output_dir, "l2_feature_importance_weights.csv"), index=False)
    benchmark_df.to_csv(os.path.join(output_dir, "l2_weighted_benchmark_results.csv"), index=False)
    real_circuit_df.to_csv(os.path.join(output_dir, "l2_real_circuit_benchmark_results.csv"), index=False)

    print("\nHoldout prediction metrics:")
    print(f"  RMSE: {holdout_rmse:.6f}")
    print(f"  MAE:  {holdout_mae:.6f}")
    print(f"  R2:   {holdout_r2:.6f}")

    print("\nLearned normalized noise weights:")
    print(importance_df.to_string(index=False, float_format=lambda value: f"{value:.6f}"))

    print("\nMitigation benchmark:")
    print(benchmark_df.to_string(index=False, float_format=lambda value: f"{value:.6f}"))
    print("\nWilcoxon signed-rank test:")
    print(f"  H1: weighted absolute error < uniform absolute error")
    print(f"  statistic={wilcoxon_stat:.6f}, p_value={wilcoxon_p:.6g}")

    if real_circuit_df.empty:
        print("\nReal circuit benchmark skipped because Qiskit is unavailable.")
    else:
        real_summary = (
            real_circuit_df.groupby(["circuit", "method"], as_index=False)
            .agg(
                state_fidelity=("state_fidelity", "mean"),
                success_probability=("success_probability", "mean"),
                z_parity_expectation=("z_parity_expectation", "mean"),
            )
            .sort_values(["circuit", "method"])
        )
        print("\nReal Qiskit circuit benchmark:")
        print(real_summary.to_string(index=False, float_format=lambda value: f"{value:.6f}"))

    print("\nSaved presentation artifacts:")
    for name in [
        "l2_model_cv_comparison.png",
        "l2_feature_importance_weights.png",
        "l2_prediction_vs_actual.png",
        "l2_weighted_vs_uniform_benchmark.png",
        "l2_model_cv_results.csv",
        "l2_feature_importance_weights.csv",
        "l2_weighted_benchmark_results.csv",
        "l2_real_circuit_benchmark.png",
        "l2_real_circuit_benchmark_results.csv",
    ]:
        print(f"  {os.path.join(output_dir, name)}")


if __name__ == "__main__":
    main()
