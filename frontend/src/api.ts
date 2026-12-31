export interface CountdownInfo {
  status?: string;
  days_remaining?: number;
  days_left?: number;
  days?: number;
}

export interface BillBreakdown {
  base_energy_pkr?: number;
  fixed_charge_pkr?: number;
  adjustments_pkr?: number;
  duty_and_tax_pkr?: number;
}

export interface PredictBillResponse {
  current_slab: string;
  predicted_slab: string;
  slab_jump_alert: boolean;
  estimated_bill_pkr: number;
  predicted_end_of_cycle_units: number;
  predicted_daily_rate_kwh: number;
  model_predicted_monthly_kwh?: number;
  countdown_200?: CountdownInfo;
  countdown_300?: CountdownInfo;
  bill_breakdown?: BillBreakdown;
  actionable_advice?: string;
}

// On Vercel, VITE_API_BASE_URL is empty so it calls the same domain (/api/predict-bill).
// Locally, you can set VITE_API_BASE_URL=http://127.0.0.1:8000 in frontend/.env
const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/$/, "");

export async function predictBill(
  payload: Record<string, unknown>,
): Promise<PredictBillResponse> {
  const endpoint = API_BASE ? `${API_BASE}/predict-bill` : "/api/predict-bill";
  const res = await fetch(endpoint, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API Error (${res.status}): ${text || res.statusText}`);
  }

  return (await res.json()) as PredictBillResponse;
}

export async function checkHealth(): Promise<{ status?: string }> {
  const endpoint = API_BASE ? `${API_BASE}/health` : "/api/health";
  const res = await fetch(endpoint);

  if (!res.ok) {
    throw new Error(`Health check failed (${res.status})`);
  }

  return (await res.json()) as { status?: string };
}