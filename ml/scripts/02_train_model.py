"""Phase 4: Train & Evaluate Random Forest Regressor for Restaurant Food Demand Forecasting.

Features used (all available at prediction time without future-data leakage):
- lag_1: Previous period daily portions
- lag_2: Two periods ago daily portions
- rolling_mean_4: 4-period rolling mean of past daily portions
- rolling_std_4: 4-period rolling std of past daily portions
- month: Calendar month (1-12)
- unit_price: Dish price
- category: Dish category (encoded with unknown-category fallback)

Chronological Split:
- Training: weeks <= 116 (~80% of timeline)
- Testing:  weeks > 116  (~20% of timeline, unseen future dates)
"""

import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_absolute_percentage_error, r2_score, root_mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OrdinalEncoder

ROOT_DIR = Path(__file__).resolve().parents[2]
DATASET_PATH = ROOT_DIR / "ml" / "datasets" / "restaurant_sales.csv"
MODELS_DIR = ROOT_DIR / "ml" / "models"
PLOTS_DIR = ROOT_DIR / "ml" / "plots"
MODELS_DIR.mkdir(parents=True, exist_ok=True)
PLOTS_DIR.mkdir(parents=True, exist_ok=True)

FEATURE_COLUMNS = [
    "lag_1",
    "lag_2",
    "rolling_mean_4",
    "rolling_std_4",
    "month",
    "unit_price",
    "category",
]
NUMERIC_FEATURES = ["lag_1", "lag_2", "rolling_mean_4", "rolling_std_4", "month", "unit_price"]
CATEGORICAL_FEATURES = ["category"]


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_values(["center_id", "meal_id", "week"]).copy()
    grouped = df.groupby(["center_id", "meal_id"])["daily_portions"]

    df["lag_1"] = grouped.shift(1)
    df["lag_2"] = grouped.shift(2).fillna(df["lag_1"])
    df["rolling_mean_4"] = grouped.transform(lambda s: s.shift(1).rolling(4, min_periods=1).mean())
    df["rolling_std_4"] = grouped.transform(lambda s: s.shift(1).rolling(4, min_periods=1).std()).fillna(0.0)
    df["unit_price"] = df["checkout_price"]

    # Drop only the very first record per series where lag_1 is unavailable
    df = df.dropna(subset=["lag_1"]).reset_index(drop=True)
    return df


def train_and_evaluate() -> None:
    print("Loading cleaned dataset...")
    raw_df = pd.read_csv(DATASET_PATH)
    df = build_features(raw_df)
    print(f"Feature-engineered dataset shape: {df.shape}")

    # Chronological split to prevent future-data leakage
    split_week = 116
    train_df = df[df["week"] <= split_week]
    test_df = df[df["week"] > split_week]

    X_train = train_df[FEATURE_COLUMNS]
    y_train = train_df["daily_portions"]
    X_test = test_df[FEATURE_COLUMNS]
    y_test = test_df["daily_portions"]

    print(f"Train rows (week <= {split_week}): {len(X_train):,}")
    print(f"Test rows  (week >  {split_week}): {len(X_test):,}")

    preprocessor = ColumnTransformer(
        transformers=[
            (
                "cat",
                OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1),
                CATEGORICAL_FEATURES,
            ),
            ("num", "passthrough", NUMERIC_FEATURES),
        ]
    )

    model_pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            (
                "regressor",
                RandomForestRegressor(
                    n_estimators=100,
                    max_depth=16,
                    min_samples_leaf=4,
                    random_state=42,
                    n_jobs=-1,
                ),
            ),
        ]
    )

    print("\nTraining Random Forest Regressor...")
    model_pipeline.fit(X_train, y_train)

    # Evaluate on unseen chronological test set
    preds = np.clip(model_pipeline.predict(X_test), 0, None)
    mae = float(mean_absolute_error(y_test, preds))
    rmse = float(root_mean_squared_error(y_test, preds))
    r2 = float(r2_score(y_test, preds))
    mape = float(mean_absolute_percentage_error(y_test, preds)) * 100.0

    # Naive baseline (predicting yesterday/previous period lag_1)
    baseline_mae = float(mean_absolute_error(y_test, X_test["lag_1"]))

    print(f"\n--- Chronological Test Set Evaluation ---")
    print(f"Random Forest MAE:  {mae:.4f} daily portions")
    print(f"Random Forest RMSE: {rmse:.4f} daily portions")
    print(f"Random Forest R2:   {r2:.4f}")
    print(f"Random Forest MAPE: {mape:.2f}%")
    print(f"Naive Lag-1 MAE:    {baseline_mae:.4f} daily portions")

    # Save model artifact
    model_path = MODELS_DIR / "food_demand_model.pkl"
    joblib.dump(model_pipeline, model_path)
    print(f"\nSaved trained model to: {model_path}")

    # Save real evaluation metrics
    metrics = {
        "model_type": "RandomForestRegressor",
        "model_version": "rf_v1",
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "split_criterion": f"chronological week <= {split_week} vs week > {split_week}",
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "r2": round(r2, 4),
        "mape_pct": round(mape, 2),
        "baseline_lag1_mae": round(baseline_mae, 4),
        "features": FEATURE_COLUMNS,
    }
    metrics_path = MODELS_DIR / "model_metrics.json"
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)
    print(f"Saved model metrics to: {metrics_path}")

    # Plot Predicted vs Actual on sample of unseen test set
    sample_idx = np.random.RandomState(42).choice(len(y_test), size=min(1000, len(y_test)), replace=False)
    plt.figure(figsize=(7, 6))
    plt.scatter(y_test.iloc[sample_idx], preds[sample_idx], alpha=0.35, color="#0f766e", s=18)
    max_val = max(float(y_test.iloc[sample_idx].max()), float(preds[sample_idx].max()))
    plt.plot([0, max_val], [0, max_val], "r--", linewidth=1.5, label="Perfect Prediction")
    plt.title(f"Random Forest: Predicted vs Actual Daily Portions (MAE={mae:.2f}, RMSE={rmse:.2f})")
    plt.xlabel("Actual Daily Portions")
    plt.ylabel("Predicted Daily Portions")
    plt.legend()
    plt.tight_layout()
    plt.savefig(PLOTS_DIR / "05_predicted_vs_actual.png", dpi=150)
    plt.close()

    # Smoke test on unseen sample inputs (including a zero-sales dish)
    unseen_samples = pd.DataFrame(
        [
            {"lag_1": 52.0, "lag_2": 48.0, "rolling_mean_4": 50.5, "rolling_std_4": 3.2, "month": 12, "unit_price": 12.50, "category": "Rice Bowl"},
            {"lag_1": 0.0, "lag_2": 0.0, "rolling_mean_4": 0.0, "rolling_std_4": 0.0, "month": 12, "unit_price": 10.00, "category": "Main Course"},
        ]
    )
    sample_preds = np.clip(model_pipeline.predict(unseen_samples), 0, None)
    print("\n--- Unseen Input Smoke Test ---")
    print("Active dish prediction:", round(float(sample_preds[0]), 2))
    print("Zero-sales dish prediction:", round(float(sample_preds[1]), 2))


if __name__ == "__main__":
    train_and_evaluate()
