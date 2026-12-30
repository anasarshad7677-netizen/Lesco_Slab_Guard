from typing import Literal
from pydantic import BaseModel, Field


class PredictBillRequest(BaseModel):
    current_units: float = Field(..., gt=0, description="Meter units consumed so far this cycle")
    day_of_cycle: int = Field(..., ge=1, le=31)
    billing_days: int = Field(30, ge=28, le=31)

    # Core household & appliance inputs (matching dataset columns)
    season: Literal["summer", "winter", "spring_autumn"] = "summer"
    ambient_temp_c: float = Field(32.0, ge=5, le=55)
    household_size: int = Field(5, ge=1, le=25)

    ac_count: int = Field(1, ge=0, le=10)
    ac_tonnage: float = Field(1.5, ge=0, le=5)
    ac_is_inverter: int = Field(1, ge=0, le=1)
    ac_set_temp_c: int = Field(24, ge=0, le=35)
    ac_daily_hours: float = Field(6.0, ge=0, le=24)

    fridge_size_cuft: int = Field(12, ge=0, le=40)
    fridge_is_inverter: int = Field(1, ge=0, le=1)

    fan_count: int = Field(4, ge=0, le=25)
    fan_is_inverter: int = Field(0, ge=0, le=1)
    fan_daily_hours: float = Field(10.0, ge=0, le=24)

    room_cooler_count: int = Field(0, ge=0, le=10)
    room_cooler_hours: float = Field(0.0, ge=0, le=24)

    water_pump_hp: float = Field(0.5, ge=0, le=5)
    water_pump_daily_mins: float = Field(30.0, ge=0, le=300)

    iron_daily_mins: float = Field(20.0, ge=0, le=240)
    washing_machine_type: Literal["twin_tub", "automatic_cold", "automatic_hot"] = "twin_tub"
    washing_runs_per_week: float = Field(3.0, ge=0, le=21)

    electric_geyser_hours: float = Field(0.0, ge=0, le=24)
    electric_heater_hours: float = Field(0.0, ge=0, le=24)
    microwave_mins_day: int = Field(5, ge=0, le=180)
    kettle_mins_day: int = Field(5, ge=0, le=180)
    dispenser_active: int = Field(0, ge=0, le=1)

    led_lights_count: int = Field(10, ge=0, le=100)
    led_lights_hours: float = Field(8.0, ge=0, le=24)
    tv_hours: float = Field(4.0, ge=0, le=24)
    chargers_and_routers_count: int = Field(6, ge=0, le=50)
    laptop_pc_hours: float = Field(4.0, ge=0, le=24)
    has_ups: int = Field(1, ge=0, le=1)
    daily_load_shedding_hours: float = Field(2.0, ge=0, le=24)

    # Tariff & S.R.O. 279(I)/2026 options
    sanctioned_kw: float = Field(2.0, gt=0, le=50)
    protected_eligible: bool = True
    lifeline_eligible: bool = False
    is_tax_filer: bool = True
    use_tou: bool = False
    peak_units: float | None = Field(None, ge=0)
    off_peak_units: float | None = Field(None, ge=0)


class BillBreakdown(BaseModel):
    base_energy_pkr: float
    fixed_charge_pkr: float
    adjustments_pkr: float
    duty_and_tax_pkr: float


class PredictBillResponse(BaseModel):
    model_predicted_monthly_kwh: float
    predicted_daily_rate_kwh: float
    predicted_end_of_cycle_units: float
    current_slab: str
    predicted_slab: str
    slab_jump_alert: bool
    estimated_bill_pkr: int
    bill_breakdown: BillBreakdown
    countdown_200: dict
    countdown_300: dict
    actionable_advice: str