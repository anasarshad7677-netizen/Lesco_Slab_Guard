from pathlib import Path
import joblib
import pandas as pd
from fastapi.testclient import TestClient

from app.features import add_physics_features
from app.main import app
from app.schemas import PredictBillRequest
from app.tariff import build_cycle_warning, estimate_lesco_bill

client = TestClient(app)


def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_protected_vs_unprotected_slab_jump():
    low = estimate_lesco_bill(180, protected_eligible=True, sanctioned_kw=2.0)
    high = estimate_lesco_bill(220, protected_eligible=False, sanctioned_kw=2.0)
    assert "Protected" in low.slab_label
    assert "Unprotected" in high.slab_label
    assert high.estimated_bill_pkr > low.estimated_bill_pkr


def test_non_filer_tax_threshold():
    filer = estimate_lesco_bill(750, protected_eligible=False, sanctioned_kw=5.0, is_tax_filer=True)
    non_filer = estimate_lesco_bill(750, protected_eligible=False, sanctioned_kw=5.0, is_tax_filer=False)
    assert non_filer.estimated_bill_pkr > filer.estimated_bill_pkr


def test_already_crossed_200_countdown():
    w = build_cycle_warning(
        current_units=260,
        predicted_monthly_kwh=499.3,
        day_of_cycle=18,
        billing_days=30,
        ac_daily_hours=0.0,
        avg_temp_c=14.0,
        protected_eligible=False,
        sanctioned_kw=3.0,
    )
    assert w["countdown_200"]["status"] == "already_crossed"
    assert w["countdown_200"]["days_remaining"] == 0


def test_tou_requires_5kw():
    payload = {
        "current_units": 100,
        "day_of_cycle": 10,
        "use_tou": True,
        "sanctioned_kw": 3.0,
    }
    res = client.post("/predict-bill", json=payload)
    assert res.status_code == 422


def test_predict_bill_day5_sample():
    payload = {
        "current_units": 55,
        "day_of_cycle": 5,
        "billing_days": 30,
        "season": "summer",
        "ambient_temp_c": 38,
        "household_size": 5,
        "ac_count": 1,
        "ac_tonnage": 1.5,
        "ac_is_inverter": 1,
        "ac_set_temp_c": 24,
        "ac_daily_hours": 7,
        "fridge_size_cuft": 12,
        "fridge_is_inverter": 1,
        "fan_count": 4,
        "fan_is_inverter": 0,
        "fan_daily_hours": 12,
        "room_cooler_count": 0,
        "room_cooler_hours": 0,
        "water_pump_hp": 0.5,
        "water_pump_daily_mins": 30,
        "iron_daily_mins": 25,
        "washing_machine_type": "automatic_cold",
        "washing_runs_per_week": 3,
        "electric_geyser_hours": 0,
        "electric_heater_hours": 0,
        "microwave_mins_day": 10,
        "kettle_mins_day": 5,
        "dispenser_active": 1,
        "led_lights_count": 10,
        "led_lights_hours": 8,
        "tv_hours": 5,
        "chargers_and_routers_count": 6,
        "laptop_pc_hours": 4,
        "has_ups": 1,
        "daily_load_shedding_hours": 2,
        "sanctioned_kw": 2,
        "protected_eligible": True,
        "lifeline_eligible": False,
        "is_tax_filer": True,
        "use_tou": False,
        "peak_units": 0,
        "off_peak_units": 0,
    }
    res = client.post("/predict-bill", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["predicted_end_of_cycle_units"] >= 55


def test_feature_columns_match_request_row():
    artifact = joblib.load(Path("models/kwh_model.joblib"))
    expected = set(artifact["feature_columns"])

    sample = PredictBillRequest(current_units=50, day_of_cycle=5).model_dump()
    engineered = set(add_physics_features(pd.DataFrame([sample])).columns)
    assert expected.issubset(engineered)