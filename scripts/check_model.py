from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split

from app.features import add_physics_features
from app.schemas import PredictBillRequest

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "pakistan_household_electricity_dataset.csv"
MODEL_PATH = ROOT / "models" / "kwh_model.joblib"

DROP_COLS = [
    "household_id",
    "monthly_kwh",
    "tariff_slab",
    "units_to_next_slab",
    "slab_jump_risk_alert",
]


def main() -> None:
    artifact = joblib.load(MODEL_PATH)
    model = artifact["model"]
    feature_cols = artifact["feature_columns"]

    # 1. Schema / Feature Mapping Check (raw inputs + engineered proxies)
    sample_row = PredictBillRequest(current_units=50, day_of_cycle=5).model_dump()
    engineered_cols = set(add_physics_features(pd.DataFrame([sample_row])).columns)
    missing_in_pipeline = set(feature_cols) - engineered_cols

    print("=== 1. FEATURE MAPPING CHECK ===")
    print(f"Model expects {len(feature_cols)} features.")
    if missing_in_pipeline:
        print(f"MISMATCH! Missing after feature engineering: {sorted(missing_in_pipeline)}")
    else:
        print("OK: Every model feature exists after add_physics_features().")

    # 2. Slice-wise Accuracy Check (exact same split as train.py)
    df = pd.read_csv(DATA_PATH)
    X_raw = df.drop(columns=DROP_COLS)
    X = add_physics_features(X_raw)
    y = df["monthly_kwh"]
    _, X_test, _, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    preds = model.predict(X_test[feature_cols])

    print("\n=== 2. SLICE ACCURACY CHECK ===")
    print(
        f"Overall -> MAE: {mean_absolute_error(y_test, preds):.2f} kWh "
        f"| R2: {r2_score(y_test, preds):.4f}"
    )
    slices = [
        ("Protected (<=200)", y_test <= 200),
        ("Mid (201-500)", (y_test > 200) & (y_test <= 500)),
        ("Heavy (501+)", y_test > 500),
    ]
    for label, mask in slices:
        if mask.any():
            mae = mean_absolute_error(y_test[mask], preds[mask])
            print(f"{label:20s} ({mask.sum():3d} rows) -> MAE: {mae:.2f} kWh")

    # 3. Directional Sanity Check (recompute physics proxies on each edit)
    print("\n=== 3. DIRECTIONAL SANITY CHECK ===")
    base = X_raw.iloc[[0]].copy()

    ac_hrs = [0.0, 4.0, 8.0, 12.0]
    ac_preds = []
    for h in ac_hrs:
        row = base.copy()
        row["ac_count"] = 1 if h > 0 else 0
        row["ac_daily_hours"] = h
        feat = add_physics_features(row)
        ac_preds.append(round(float(model.predict(feat[feature_cols])[0]), 1))
    print("ac_daily_hours [0, 4, 8, 12] ->", ac_preds)

    temps = [15.0, 28.0, 38.0, 44.0]
    temp_preds = []
    for t in temps:
        row = base.copy()
        row["ac_count"] = 1
        row["ac_daily_hours"] = 6.0
        row["ambient_temp_c"] = t
        feat = add_physics_features(row)
        temp_preds.append(round(float(model.predict(feat[feature_cols])[0]), 1))
    print("ambient_temp_c [15, 28, 38, 44] ->", temp_preds)

    # 4. Worst 5 Errors
    err = np.abs(y_test.to_numpy() - preds)
    top_idx = np.argsort(err)[-5:][::-1]
    print("\n=== 4. TOP 5 WORST ERRORS ===")
    for i in top_idx:
        print(
            f"Actual: {y_test.iloc[i]:7.1f} | Pred: {preds[i]:7.1f} | "
            f"Err: {err[i]:6.1f} | Season: {X_test.iloc[i]['season']}"
        )


if __name__ == "__main__":
    main()