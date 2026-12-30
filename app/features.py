import numpy as np
import pandas as pd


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