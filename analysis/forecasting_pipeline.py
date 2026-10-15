"""
Continuous Telemetry Forecasting Pipeline
=========================================
Production-grade, leakage-free forecasting benchmark for superconducting QPU telemetry.

Methodological Constraints:
1. Strict (backend, qubit, timestamp) identity.
2. Predictions target strictly FUTURE snapshots of the SAME physical qubit.
3. Chronological snapshot-level train/validation/test partitions (zero timestamp sharing).
4. Imputers, scalers, and models fitted STRICTLY on training partition.
5. Primary baseline: LOCF (Last Observation Carried Forward / Persistence).
6. Performance reported as MAE and RMSE with snapshot-clustered bootstrap standard errors.
7. Rejects any attempt to use Bell-fidelity or discrete macrostate classifications.
"""

import os
import sys
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer

try:
    from analysis.forecasting_schema import (
        validate_and_deduplicate_dataset,
        REQUIRED_METRICS,
        TelemetrySchemaError
    )
except ImportError:
    from forecasting_schema import (
        validate_and_deduplicate_dataset,
        REQUIRED_METRICS,
        TelemetrySchemaError
    )

class ForecastingPipeline:
    def __init__(
        self,
        train_frac: float = 0.60,
        val_frac: float = 0.20,
        test_frac: float = 0.20,
        horizons: List[int] = [1, 2, 3]
    ):
        if not np.isclose(train_frac + val_frac + test_frac, 1.0):
            raise ValueError("Partitions must sum to 1.0")
        self.train_frac = train_frac
        self.val_frac = val_frac
        self.test_frac = test_frac
        self.horizons = horizons

    def partition_snapshots_chronologically(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """
        Partitions snapshots chronologically at the snapshot level.
        Ensures NO timestamp is shared across train, val, or test partitions.
        """
        snapshots = df["timestamp"].drop_duplicates().sort_values().reset_index(drop=True)
        n_snaps = len(snapshots)
        if n_snaps < 10:
            raise ValueError(f"Insufficient snapshots ({n_snaps}) for longitudinal evaluation.")

        n_train = int(n_snaps * self.train_frac)
        n_val = int(n_snaps * self.val_frac)

        train_snaps = set(snapshots.iloc[:n_train])
        val_snaps = set(snapshots.iloc[n_train:n_train + n_val])
        test_snaps = set(snapshots.iloc[n_train + n_val:])

        # Verify zero overlap
        if train_snaps & val_snaps or train_snaps & test_snaps or val_snaps & test_snaps:
            raise TelemetrySchemaError("Snapshot overlap detected between partitions!")

        train_df = df[df["timestamp"].isin(train_snaps)].copy()
        val_df = df[df["timestamp"].isin(val_snaps)].copy()
        test_df = df[df["timestamp"].isin(test_snaps)].copy()

        # Strict timestamp bounds check
        assert train_df["timestamp"].max() < val_df["timestamp"].min(), "Train/Val timestamp leakage"
        assert val_df["timestamp"].max() < test_df["timestamp"].min(), "Val/Test timestamp leakage"

        return train_df, val_df, test_df

    def create_longitudinal_targets(self, df: pd.DataFrame, target_metric: str, horizon: int) -> pd.DataFrame:
        """
        Generates genuine future targets:
        For a given (backend, qubit), shifts by `horizon` snapshot steps using vectorized operations.
        Ensures target is strictly from the SAME qubit at a strictly LATER timestamp.
        """
        df_sorted = df.sort_values(["backend", "qubit", "timestamp"]).copy()
        
        # Groupby shifts
        grouped = df_sorted.groupby(["backend", "qubit"])
        df_sorted["target_timestamp"] = grouped["timestamp"].shift(-horizon)
        df_sorted["y_true"] = grouped[target_metric].shift(-horizon)
        df_sorted["y_locf"] = df_sorted[target_metric]
        df_sorted["lag_0"] = df_sorted[target_metric]
        df_sorted["lag_1"] = grouped[target_metric].shift(1)
        df_sorted["lag_2"] = grouped[target_metric].shift(2)
        df_sorted["current_timestamp"] = df_sorted["timestamp"]
        
        # Valid pairs have non-null target_timestamp and target_timestamp > current_timestamp
        valid = df_sorted.dropna(subset=["target_timestamp", "y_true"]).copy()
        valid = valid[valid["target_timestamp"] > valid["current_timestamp"]]
        
        cols = [
            "backend", "qubit", "current_timestamp", "target_timestamp",
            "y_locf", "y_true", "lag_0", "lag_1", "lag_2"
        ]
        return valid[cols].reset_index(drop=True)

    def compute_clustered_uncertainty(self, errors: np.ndarray, clusters: np.ndarray, n_boot: int = 500) -> Tuple[float, float]:
        """
        Computes snapshot-clustered bootstrap standard error for MAE and RMSE.
        """
        unique_clusters = np.unique(clusters)
        n_clusters = len(unique_clusters)
        if n_clusters < 5:
            return float(np.std(errors, ddof=1) / np.sqrt(len(errors))), float(np.std(errors**2, ddof=1) / np.sqrt(len(errors)))

        cluster_map = {c: np.where(clusters == c)[0] for c in unique_clusters}
        boot_maes = []
        boot_rmses = []
        rng = np.random.default_rng(20261014)

        for _ in range(n_boot):
            sampled_clusters = rng.choice(unique_clusters, size=n_clusters, replace=True)
            sampled_indices = np.concatenate([cluster_map[c] for c in sampled_clusters])
            samp_err = errors[sampled_indices]
            boot_maes.append(np.mean(np.abs(samp_err)))
            boot_rmses.append(np.sqrt(np.mean(samp_err**2)))

        return float(np.std(boot_maes, ddof=1)), float(np.std(boot_rmses, ddof=1))

    def evaluate_persistence_vs_models(
        self,
        df: pd.DataFrame,
        target_metrics: List[str] = ["T1", "T2", "readout_error", "x_gate_error"]
    ) -> pd.DataFrame:
        """
        Runs the leakage-free evaluation of LOCF Persistence vs. Ridge AR(3) vs. Historical Mean.
        Imputers and scalers are fitted EXCLUSIVELY on training partition.
        """
        train_df, val_df, test_df = self.partition_snapshots_chronologically(df)

        results = []

        for target in target_metrics:
            # Fit training-partition baseline statistics
            train_mean = train_df[target].dropna().mean()

            for h in self.horizons:
                # Build train targets and test targets
                df_train_pairs = self.create_longitudinal_targets(train_df, target, horizon=h)
                df_test_pairs = self.create_longitudinal_targets(test_df, target, horizon=h)

                if len(df_test_pairs) == 0:
                    continue

                # Drop NaNs
                train_clean = df_train_pairs.dropna(subset=["lag_0", "lag_1", "lag_2", "y_true"]).copy()
                test_clean = df_test_pairs.dropna(subset=["lag_0", "lag_1", "lag_2", "y_true"]).copy()

                X_train = train_clean[["lag_0", "lag_1", "lag_2"]].values
                y_train = train_clean["y_true"].values
                X_test = test_clean[["lag_0", "lag_1", "lag_2"]].values
                y_test = test_clean["y_true"].values

                # Fit scaler strictly on training features
                scaler = StandardScaler()
                X_train_scaled = scaler.fit_transform(X_train)
                X_test_scaled = scaler.transform(X_test)

                # Fit Ridge AR(3) strictly on train
                model_ridge = Ridge(alpha=1.0)
                model_ridge.fit(X_train_scaled, y_train)
                y_pred_ridge = model_ridge.predict(X_test_scaled)

                # Baselines
                y_locf = test_clean["y_locf"].values
                y_hist_mean = np.full_like(y_test, fill_value=train_mean)

                models = {
                    "LOCF_Persistence": y_locf,
                    "Historical_Mean": y_hist_mean,
                    "Autoregressive_Ridge_Lag3": y_pred_ridge,
                }

                clusters = test_clean["current_timestamp"].astype(str).values

                for model_name, y_pred in models.items():
                    err = y_pred - y_test
                    mae = float(np.mean(np.abs(err)))
                    rmse = float(np.sqrt(np.mean(err**2)))
                    mae_se, rmse_se = self.compute_clustered_uncertainty(err, clusters)

                    results.append({
                        "calibration_variable": target,
                        "forecast_horizon_steps": h,
                        "model_name": model_name,
                        "n_eval_observations": len(y_test),
                        "mae": round(mae, 8),
                        "mae_se_clustered": round(mae_se, 8),
                        "rmse": round(rmse, 8),
                        "rmse_se_clustered": round(rmse_se, 8),
                    })

        return pd.DataFrame(results)

def main():
    print("=" * 80)
    print("PRODUCTION TELEMETRY FORECASTING PIPELINE (LEAKAGE-FREE)")
    print("=" * 80)
    dataset_path = os.path.join(os.path.dirname(__file__), "..", "data", "quantum_research_dataset.csv")
    if not os.path.exists(dataset_path):
        print(f"Dataset not found at {dataset_path}", file=sys.stderr)
        sys.exit(1)

    print("Loading and validating raw calibration telemetry...")
    df_raw = pd.read_csv(dataset_path)
    # Remove prohibited columns if present before production schema check
    cols_to_drop = [c for c in ["bell_fidelity", "Macro_State"] if c in df_raw.columns]
    df_filtered = df_raw.drop(columns=cols_to_drop)
    
    df_clean = validate_and_deduplicate_dataset(df_filtered)
    print(f"Cleaned dataset: {len(df_clean)} records across {df_clean['backend'].nunique()} backends.")

    pipeline = ForecastingPipeline()
    print("Evaluating persistence baseline against autoregressive models...")
    df_results = pipeline.evaluate_persistence_vs_models(df_clean)
    print("\n--- BENCHMARK RESULTS SUMMARY ---")
    print(df_results.to_string())
    out_csv = os.path.join(os.path.dirname(__file__), "reproduced_forecasting_metrics.csv")
    df_results.to_csv(out_csv, index=False)
    print(f"\nSaved results to {out_csv}")

if __name__ == "__main__":
    main()
