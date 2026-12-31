import os
from pathlib import Path
import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.features import add_physics_features
from app.schemas import PredictBillRequest, PredictBillResponse
from app.tariff import build_cycle_warning, estimate_lesco_bill

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "models" / "kwh_model.joblib"

app = FastAPI(title="LESCO Slab Guard API", version="0.1.0")
STATIC_DIR = ROOT / "static"
STATIC_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/ui", StaticFiles(directory=STATIC_DIR, html=True), name="ui")

artifact = joblib.load(MODEL_PATH) if MODEL_PATH.exists() else None
model = artifact["model"] if artifact else None
feature_columns = artifact["feature_columns"] if artifact else []

allowed_origins = [
    origin.strip()
    for origin in os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["POST", "GET", "OPTIONS"],
    allow_headers=["Content-Type"],
)


@app.get("/health")
@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "model_loaded": model is not None}


@app.post("/predict-bill", response_model=PredictBillResponse)
@app.post("/api/predict-bill", response_model=PredictBillResponse)
def predict_bill(req: PredictBillRequest) -> PredictBillResponse:
    if model is None:
        raise HTTPException(
            status_code=503,
            detail="Model file models/kwh_model.joblib nahi mili; pehle scripts/train.py chalao.",
        )

    if req.use_tou and req.sanctioned_kw < 5.0:
        raise HTTPException(
            status_code=422,
            detail="ToU tariff ke liye sanctioned_kw kam az kam 5.0 hona chahiye.",
        )

    row = {
        "season": req.season,
        "ambient_temp_c": req.ambient_temp_c,
        "household_size": req.household_size,
        "ac_count": req.ac_count,
        "ac_tonnage": req.ac_tonnage,
        "ac_is_inverter": req.ac_is_inverter,
        "ac_set_temp_c": req.ac_set_temp_c,
        "ac_daily_hours": req.ac_daily_hours,
        "fridge_size_cuft": req.fridge_size_cuft,
        "fridge_is_inverter": req.fridge_is_inverter,
        "fan_count": req.fan_count,
        "fan_is_inverter": req.fan_is_inverter,
        "fan_daily_hours": req.fan_daily_hours,
        "room_cooler_count": req.room_cooler_count,
        "room_cooler_hours": req.room_cooler_hours,
        "water_pump_hp": req.water_pump_hp,
        "water_pump_daily_mins": req.water_pump_daily_mins,
        "iron_daily_mins": req.iron_daily_mins,
        "washing_machine_type": req.washing_machine_type,
        "washing_runs_per_week": req.washing_runs_per_week,
        "electric_geyser_hours": req.electric_geyser_hours,
        "electric_heater_hours": req.electric_heater_hours,
        "microwave_mins_day": req.microwave_mins_day,
        "kettle_mins_day": req.kettle_mins_day,
        "dispenser_active": req.dispenser_active,
        "led_lights_count": req.led_lights_count,
        "led_lights_hours": req.led_lights_hours,
        "tv_hours": req.tv_hours,
        "chargers_and_routers_count": req.chargers_and_routers_count,
        "laptop_pc_hours": req.laptop_pc_hours,
        "has_ups": req.has_ups,
        "daily_load_shedding_hours": req.daily_load_shedding_hours,
    }

    df_row = add_physics_features(pd.DataFrame([row]))
    missing_cols = [c for c in feature_columns if c not in df_row.columns]
    if missing_cols:
        raise HTTPException(
            status_code=500,
            detail=f"Model feature mismatch: {missing_cols}",
        )

    X = df_row[feature_columns]
    predicted_monthly_kwh = float(model.predict(X)[0])

    warning = build_cycle_warning(
        current_units=req.current_units,
        predicted_monthly_kwh=predicted_monthly_kwh,
        day_of_cycle=req.day_of_cycle,
        billing_days=req.billing_days,
        ac_daily_hours=req.ac_daily_hours,
        avg_temp_c=req.ambient_temp_c,
        protected_eligible=req.protected_eligible,
        sanctioned_kw=req.sanctioned_kw,
        is_tax_filer=req.is_tax_filer,
        lifeline_eligible=req.lifeline_eligible,
        use_tou=req.use_tou,
    )

    # Agar user ne ToU peak/off-peak units diye hain to exact estimate bhi override kar sakte hain
    if req.use_tou and (req.peak_units is not None or req.off_peak_units is not None):
        tou_est = estimate_lesco_bill(
            units=(req.peak_units or 0.0) + (req.off_peak_units or 0.0),
            protected_eligible=req.protected_eligible,
            sanctioned_kw=req.sanctioned_kw,
            is_tax_filer=req.is_tax_filer,
            use_tou=True,
            peak_units=req.peak_units,
            off_peak_units=req.off_peak_units,
        )
        warning["estimated_bill_pkr"] = int(tou_est.estimated_bill_pkr)
        warning["bill_breakdown"] = {
            "base_energy_pkr": tou_est.base_energy_pkr,
            "fixed_charge_pkr": tou_est.fixed_charge_pkr,
            "adjustments_pkr": tou_est.adjustments_pkr,
            "duty_and_tax_pkr": tou_est.duty_and_tax_pkr,
        }

    return PredictBillResponse(
        model_predicted_monthly_kwh=round(predicted_monthly_kwh, 1),
        **warning,
    )