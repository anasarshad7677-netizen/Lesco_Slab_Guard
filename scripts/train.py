import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from app.features import add_physics_features
ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "pakistan_household_electricity_dataset.csv"
MODEL_PATH = ROOT / "models" / "kwh_model.joblib"
METRICS_PATH = ROOT / "models" / "metrics.json"

DROP_COLS = [
    "household_id",
    "monthly_kwh",
    "tariff_slab",
    "units_to_next_slab",
    "slab_jump_risk_alert",
]
TARGET_COL = "monthly_kwh"


def add_physics_features(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    temp_gap = np.clip(out["ambient_temp_c"] - 24.0, 0.0, None)
    out["cooling_load_proxy"] = (
        out["ac_count"] * out["ac_tonnage"] * out["ac_daily_hours"] * (1.0 + 0.03 * temp_gap)
    )
    out["inverter_ac_hours"] = out["ac_daily_hours"] * out["ac_is_inverter"]
    out["fan_load_proxy"] = out["fan_count"] * out["fan_daily_hours"] * np.where(
        out["fan_is_inverter"] == 1, 0.035, 0.075
    )
    out["heating_load_proxy"] = (
        out["electric_geyser_hours"] * 2.0 + out["electric_heater_hours"] * 1.5
    )
    out["lighting_load_proxy"] = out["led_lights_count"] * out["led_lights_hours"] * 0.012
    return out


def eval_slices(y_true: pd.Series, preds: np.ndarray) -> dict:
    masks = {
        "protected_200": y_true <= 200,
        "mid_201_500": (y_true > 200) & (y_true <= 500),
        "heavy_501_plus": y_true > 500,
    }
    out = {}
    for name, mask in masks.items():
        if mask.any():
            out[name] = {
                "rows": int(mask.sum()),
                "mae": round(float(mean_absolute_error(y_true[mask], preds[mask])), 2),
            }
    return out


def build_pipeline(cat_cols: list[str], num_cols: list[str], loss: str) -> Pipeline:
    preprocessor = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore"), cat_cols),
            ("num", "passthrough", num_cols),
        ]
    )
    return Pipeline(
        steps=[
            ("prep", preprocessor),
            (
                "reg",
                HistGradientBoostingRegressor(
                    loss=loss,
                    max_depth=7,
                    learning_rate=0.05,
                    max_iter=400,
                    min_samples_leaf=20,
                    random_state=42,
                ),
            ),
        ]
    )


def main() -> None:
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset nahi mila: {DATA_PATH}")

    df = pd.read_csv(DATA_PATH)
    X = add_physics_features(df.drop(columns=DROP_COLS))
    y = df[TARGET_COL]

    cat_cols = X.select_dtypes(include=["object", "string"]).columns.tolist()
    num_cols = [c for c in X.columns if c not in cat_cols]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    candidates = {
        "squared_error": build_pipeline(cat_cols, num_cols, "squared_error"),
        "absolute_error": build_pipeline(cat_cols, num_cols, "absolute_error"),
    }

    report = {}
    best_name = None
    best_mae = float("inf")
    best_pipe = None

    for name, pipe in candidates.items():
        pipe.fit(X_train, y_train)
        preds = pipe.predict(X_test)
        mae = float(mean_absolute_error(y_test, preds))
        r2 = float(r2_score(y_test, preds))
        slices = eval_slices(y_test, preds)

        report[name] = {
            "mae": round(mae, 2),
            "r2": round(r2, 4),
            "slices": slices,
        }
        print(f"[{name}] MAE: {mae:.2f} | R2: {r2:.4f} | Slices: {slices}")

        if mae < best_mae:
            best_mae = mae
            best_name = name
            best_pipe = pipe

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "model": best_pipe,
            "selected_loss": best_name,
            "feature_columns": X.columns.tolist(),
            "cat_columns": cat_cols,
            "num_columns": num_cols,
        },
        MODEL_PATH,
    )

    METRICS_PATH.write_text(
        json.dumps({"selected_loss": best_name, "candidates": report}, indent=2),
        encoding="utf-8",
    )
    print(f"\nBest model ({best_name}) saved -> {MODEL_PATH}")
    print(f"Metrics saved -> {METRICS_PATH}")


if __name__ == "__main__":
    main()