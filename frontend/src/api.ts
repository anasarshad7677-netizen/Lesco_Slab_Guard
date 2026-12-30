export interface BillBreakdown {
  base_energy_pkr: number;
  fixed_charge_pkr: number;
  adjustments_pkr: number;
  duty_and_tax_pkr: number;
}

export interface CountdownInfo {
  status?: string;
  days_remaining?: number;
  days_left?: number;
  days?: number;
}

export interface PredictBillResponse {
  model_predicted_monthly_kwh: number;
  predicted_daily_rate_kwh: number;
  predicted_end_of_cycle_units: number;
  current_slab: string;
  predicted_slab: string;
  slab_jump_alert: boolean;
  estimated_bill_pkr: number;
  bill_breakdown: BillBreakdown;
  countdown_200: CountdownInfo;
  countdown_300: CountdownInfo;
  actionable_advice: string;
}

const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/$/, "");

export async function predictBill(payload: Record<string, unknown>): Promise<PredictBillResponse> {
  const res = await fetch(`${API_BASE}/predict-bill`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  const data = await res.json();
  if (!res.ok) {
    const msg = Array.isArray(data?.detail)
      ? data.detail
          .map((d: { loc?: string[]; msg?: string }) => `${(d.loc ?? []).join(".")}: ${d.msg ?? ""}`)
          .join(" | ")
      : data?.detail || `Request failed (${res.status})`;
    throw new Error(String(msg));
  }

  return data as PredictBillResponse;
}