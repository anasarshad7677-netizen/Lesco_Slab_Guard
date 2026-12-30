from dataclasses import dataclass


@dataclass
class BillEstimate:
    slab_label: str
    estimated_bill_pkr: float
    base_energy_pkr: float = 0.0
    fixed_charge_pkr: float = 0.0
    adjustments_pkr: float = 0.0
    duty_and_tax_pkr: float = 0.0


UNPROTECTED_SLABS = [
    (100, 22.44, 275.0),
    (200, 28.91, 300.0),
    (300, 33.10, 350.0),
    (400, 36.46, 400.0),
    (500, 38.95, 500.0),
    (600, 40.22, 675.0),
    (700, 41.85, 675.0),
    (10**9, 47.20, 675.0),
]

TOU_PEAK_RATE = 46.85
TOU_OFF_PEAK_RATE = 34.53
TOU_FIXED_PER_KW = 675.0


def slab_name(
    units: float,
    protected_eligible: bool,
    lifeline_eligible: bool = False,
    use_tou: bool = False,
) -> str:
    if use_tou:
        return "ToU (Peak / Off-Peak)"
    if lifeline_eligible and units <= 100:
        return "1 - 50 / 51 - 100 Units (Lifeline)"
    if protected_eligible and units <= 100:
        return "1 - 100 Units (Protected)"
    if protected_eligible and units <= 200:
        return "101 - 200 Units (Protected)"
    if units <= 100:
        return "1 - 100 Units (Unprotected)"
    if units <= 200:
        return "101 - 200 Units (Unprotected)"
    if units <= 300:
        return "201 - 300 Units (Unprotected - Landing Cliff)"
    if units <= 400:
        return "301 - 400 Units (Unprotected)"
    if units <= 500:
        return "401 - 500 Units (Unprotected)"
    if units <= 600:
        return "501 - 600 Units (Unprotected)"
    if units <= 700:
        return "601 - 700 Units (Unprotected)"
    return "701+ Units (Unprotected - Top Slab)"


def estimate_lesco_bill(
    units: float,
    protected_eligible: bool,
    sanctioned_kw: float = 2.0,
    ffca_per_unit: float = 2.86,
    qta_per_unit: float = 1.1948,
    gst_rate: float = 0.18,
    electricity_duty_rate: float = 0.015,
    ptv_fee: float = 35.0,
    is_tax_filer: bool = True,
    lifeline_eligible: bool = False,
    use_tou: bool = False,
    peak_units: float | None = None,
    off_peak_units: float | None = None,
) -> BillEstimate:
    u = max(0.0, float(units))
    kw = max(0.5, float(sanctioned_kw))

    if use_tou:
        if peak_units is not None or off_peak_units is not None:
            p_u = max(0.0, float(peak_units or 0.0))
            o_u = max(0.0, float(off_peak_units or 0.0))
            energy = p_u * TOU_PEAK_RATE + o_u * TOU_OFF_PEAK_RATE
            total_u = p_u + o_u
        else:
            # Fallback split if caller only passes total units
            energy = u * (0.25 * TOU_PEAK_RATE + 0.75 * TOU_OFF_PEAK_RATE)
            total_u = u
        fixed = kw * TOU_FIXED_PER_KW
        fc_surcharge = total_u * 3.23
        adjustments = total_u * (ffca_per_unit + qta_per_unit) + fc_surcharge
        label = slab_name(total_u, protected_eligible, use_tou=True)
    elif lifeline_eligible and u <= 100 and kw <= 1.0:
        first_50 = min(u, 50.0) * 3.95
        next_50 = max(0.0, u - 50.0) * 7.74
        energy = first_50 + next_50
        fixed = 0.0
        fc_surcharge = u * 0.43
        adjustments = u * (ffca_per_unit + qta_per_unit) + fc_surcharge
        label = slab_name(u, protected_eligible, lifeline_eligible=True)
    elif protected_eligible and u <= 200:
        # Telescopic one-previous-slab benefit
        first_100 = min(u, 100.0) * 10.54
        next_100 = max(0.0, u - 100.0) * 13.01
        energy = first_100 + next_100
        fixed_rate = 200.0 if u <= 100 else 300.0
        fixed = kw * fixed_rate
        fc_surcharge = u * 0.43
        adjustments = u * (ffca_per_unit + qta_per_unit) + fc_surcharge
        label = slab_name(u, protected_eligible)
    else:
        # Unprotected landing-slab rule: every unit uses the slab landed in
        rate, fixed_rate = next(
            (r, f) for cap, r, f in UNPROTECTED_SLABS if u <= cap
        )
        energy = u * rate
        fixed = kw * fixed_rate
        fc_surcharge = u * 3.23
        adjustments = u * (ffca_per_unit + qta_per_unit) + fc_surcharge
        label = slab_name(u, protected_eligible=False)

    duty = energy * electricity_duty_rate
    pre_gst = energy + fixed + adjustments + duty
    gst = pre_gst * gst_rate
    total_before_it = pre_gst + gst + ptv_fee

    income_tax = (total_before_it * 0.075) if (not is_tax_filer and total_before_it >= 25000.0) else 0.0
    total = total_before_it + income_tax

    return BillEstimate(
        slab_label=label,
        estimated_bill_pkr=round(total, 0),
        base_energy_pkr=round(energy, 2),
        fixed_charge_pkr=round(fixed, 2),
        adjustments_pkr=round(adjustments, 2),
        duty_and_tax_pkr=round(duty + gst + ptv_fee + income_tax, 2),
    )


def days_to_threshold(
    current_units: float,
    threshold: float,
    daily_rate: float,
    remaining_days: int,
) -> dict:
    if current_units >= threshold:
        return {
            "status": "already_crossed",
            "days_remaining": 0,
            "projected_day_of_cycle": None,
        }
    if daily_rate <= 0:
        return {
            "status": "not_projected",
            "days_remaining": None,
            "projected_day_of_cycle": None,
        }
    needed_days = (threshold - current_units) / daily_rate
    if needed_days > remaining_days:
        return {
            "status": "safe_this_cycle",
            "days_remaining": None,
            "projected_day_of_cycle": None,
        }
    return {
        "status": "will_cross",
        "days_remaining": round(needed_days, 1),
        "remaining_units_to_threshold": round(threshold - current_units, 1),
    }


def build_cycle_warning(
    current_units: float,
    predicted_monthly_kwh: float,
    day_of_cycle: int,
    billing_days: int,
    ac_daily_hours: float,
    avg_temp_c: float,
    protected_eligible: bool,
    sanctioned_kw: float,
    is_tax_filer: bool = True,
    lifeline_eligible: bool = False,
    use_tou: bool = False,
) -> dict:
    remaining_days = max(0, billing_days - day_of_cycle)
    actual_pace = current_units / max(1, day_of_cycle)
    model_pace = predicted_monthly_kwh / max(1, billing_days)

    # Early cycle mein model par zyada bharosa, late cycle mein actual meter speed par
    actual_weight = min(0.85, max(0.15, day_of_cycle / max(1, billing_days)))
    blended_daily_rate = max(
        0.1,
        (1.0 - actual_weight) * model_pace + actual_weight * actual_pace,
    )
    predicted_eom_units = max(current_units, current_units + blended_daily_rate * remaining_days)

    current_est = estimate_lesco_bill(
        current_units,
        protected_eligible,
        sanctioned_kw,
        is_tax_filer=is_tax_filer,
        lifeline_eligible=lifeline_eligible,
        use_tou=use_tou,
    )
    pred_est = estimate_lesco_bill(
        predicted_eom_units,
        protected_eligible,
        sanctioned_kw,
        is_tax_filer=is_tax_filer,
        lifeline_eligible=lifeline_eligible,
        use_tou=use_tou,
    )

    countdown_200 = days_to_threshold(current_units, 200.0, blended_daily_rate, remaining_days)
    countdown_300 = days_to_threshold(current_units, 300.0, blended_daily_rate, remaining_days)

    slab_jump_alert = (
        countdown_200["status"] == "will_cross"
        or countdown_300["status"] == "will_cross"
        or (protected_eligible and predicted_eom_units > 200)
    )

    if countdown_200["status"] == "will_cross":
        excess = max(0.0, predicted_eom_units - 200.0)
        if ac_daily_hours > 0:
            temp_factor = max(0.0, (avg_temp_c - 24.0) / 10.0)
            kwh_per_ac_hr = max(0.5, 0.95 + 0.55 * temp_factor)
            ac_cut = excess / (max(1, remaining_days) * kwh_per_ac_hr)
            advice = (
                f"~{countdown_200['days_remaining']} din baad 200 units cross ho jayenge. "
                f"Cut AC by ~{ac_cut:.1f} hrs/day (current: {ac_daily_hours:.1f} hrs/day) to protect slab."
            )
        else:
            daily_cut = excess / max(1, remaining_days)
            advice = (
                f"~{countdown_200['days_remaining']} din baad 200 units cross ho jayenge. "
                f"AC band hai; fridge, fans aur pump se ~{daily_cut:.1f} kWh/day kam karo."
            )
    elif countdown_200["status"] == "already_crossed" and countdown_300["status"] == "will_cross":
        advice = (
            f"200 units cross ho chuke hain; ~{countdown_300['days_remaining']} din baad 300 units "
            f"cross honge (landing-slab rate jump)."
        )
    else:
        advice = f"On track within {pred_est.slab_label}."

    return {
        "predicted_daily_rate_kwh": round(blended_daily_rate, 2),
        "predicted_end_of_cycle_units": round(predicted_eom_units, 1),
        "current_slab": current_est.slab_label,
        "predicted_slab": pred_est.slab_label,
        "slab_jump_alert": slab_jump_alert,
        "estimated_bill_pkr": int(pred_est.estimated_bill_pkr),
        "bill_breakdown": {
            "base_energy_pkr": pred_est.base_energy_pkr,
            "fixed_charge_pkr": pred_est.fixed_charge_pkr,
            "adjustments_pkr": pred_est.adjustments_pkr,
            "duty_and_tax_pkr": pred_est.duty_and_tax_pkr,
        },
        "countdown_200": countdown_200,
        "countdown_300": countdown_300,
        "actionable_advice": advice,
    }