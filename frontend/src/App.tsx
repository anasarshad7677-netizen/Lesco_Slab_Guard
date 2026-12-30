import { useCallback, useEffect, useMemo, useState } from "react";
import { predictBill, type CountdownInfo, type PredictBillResponse } from "./api";

type Season = "summer" | "winter" | "spring_autumn";
type PresetKey = "protected" | "summer" | "winter" | "tou";

interface FormState {
  current_units: number;
  day_of_cycle: number;
  billing_days: number;
  prev_reading: string;
  curr_reading: string;
  sanctioned_kw: number;
  season: Season;
  ambient_temp_c: number;
  protected_eligible: boolean;
  lifeline_eligible: boolean;
  is_tax_filer: boolean;
  use_tou: boolean;
  household_size: number;
  ac_count: number;
  ac_daily_hours: number;
  ac_tonnage: number;
  ac_is_inverter: number;
  ac_set_temp_c: number;
  fridge_size_cuft: number;
  fridge_is_inverter: number;
  fan_count: number;
  fan_daily_hours: number;
  fan_is_inverter: number;
  led_lights_count: number;
  led_lights_hours: number;
  electric_geyser_hours: number;
  electric_heater_hours: number;
}

const INITIAL_STATE: FormState = {
  current_units: 55,
  day_of_cycle: 5,
  billing_days: 30,
  prev_reading: "",
  curr_reading: "",
  sanctioned_kw: 2,
  season: "summer",
  ambient_temp_c: 38,
  protected_eligible: true,
  lifeline_eligible: false,
  is_tax_filer: true,
  use_tou: false,
  household_size: 5,
  ac_count: 1,
  ac_daily_hours: 7,
  ac_tonnage: 1.5,
  ac_is_inverter: 1,
  ac_set_temp_c: 24,
  fridge_size_cuft: 12,
  fridge_is_inverter: 1,
  fan_count: 4,
  fan_daily_hours: 12,
  fan_is_inverter: 0,
  led_lights_count: 10,
  led_lights_hours: 8,
  electric_geyser_hours: 0,
  electric_heater_hours: 0,
};

const PRESETS: Record<PresetKey, { label: string; tag: string; patch: Partial<FormState> }> = {
  protected: {
    label: "Day 15 Protected",
    tag: "95 kWh",
    patch: {
      current_units: 95,
      day_of_cycle: 15,
      season: "spring_autumn",
      ambient_temp_c: 26,
      ac_count: 0,
      ac_daily_hours: 0,
      electric_geyser_hours: 0,
      electric_heater_hours: 0,
      protected_eligible: true,
      is_tax_filer: true,
      use_tou: false,
      sanctioned_kw: 2,
    },
  },
  summer: {
    label: "Day 5 Summer AC",
    tag: "55 kWh",
    patch: {
      current_units: 55,
      day_of_cycle: 5,
      season: "summer",
      ambient_temp_c: 39,
      ac_count: 1,
      ac_daily_hours: 8,
      electric_geyser_hours: 0,
      electric_heater_hours: 0,
      protected_eligible: true,
      is_tax_filer: true,
      use_tou: false,
      sanctioned_kw: 2,
    },
  },
  winter: {
    label: "Winter Non-Filer",
    tag: "240 kWh",
    patch: {
      current_units: 240,
      day_of_cycle: 18,
      season: "winter",
      ambient_temp_c: 14,
      ac_count: 0,
      ac_daily_hours: 0,
      electric_geyser_hours: 3,
      electric_heater_hours: 2,
      protected_eligible: false,
      is_tax_filer: false,
      use_tou: false,
      sanctioned_kw: 3,
    },
  },
  tou: {
    label: "ToU 5kW+",
    tag: "420 kWh",
    patch: {
      current_units: 420,
      day_of_cycle: 20,
      season: "summer",
      ambient_temp_c: 37,
      ac_count: 2,
      ac_daily_hours: 9,
      electric_geyser_hours: 0,
      electric_heater_hours: 0,
      protected_eligible: false,
      is_tax_filer: true,
      use_tou: true,
      sanctioned_kw: 6,
    },
  },
};

function formatPkr(value?: number): string {
  return `PKR ${Number(value ?? 0).toLocaleString()}`;
}

function formatCountdown(cd?: CountdownInfo): string {
  if (!cd) return "-";
  const status = cd.status ?? "n/a";
  const days = cd.days_remaining ?? cd.days_left ?? cd.days;
  return days !== undefined ? `${status} (${days}d)` : String(status);
}

function buildPayload(draft: FormState): Record<string, unknown> {
  return {
    current_units: Math.max(1, Number(draft.current_units || 1)),
    day_of_cycle: Number(draft.day_of_cycle),
    billing_days: Number(draft.billing_days),
    season: draft.season,
    ambient_temp_c: Number(draft.ambient_temp_c),
    household_size: Number(draft.household_size),
    ac_count: Number(draft.ac_count),
    ac_tonnage: Number(draft.ac_tonnage),
    ac_is_inverter: Number(draft.ac_is_inverter),
    ac_set_temp_c: Number(draft.ac_set_temp_c),
    ac_daily_hours: Number(draft.ac_daily_hours),
    fridge_size_cuft: Number(draft.fridge_size_cuft),
    fridge_is_inverter: Number(draft.fridge_is_inverter),
    fan_count: Number(draft.fan_count),
    fan_is_inverter: Number(draft.fan_is_inverter),
    fan_daily_hours: Number(draft.fan_daily_hours),
    room_cooler_count: 0,
    room_cooler_hours: 0,
    water_pump_hp: 0.5,
    water_pump_daily_mins: 30,
    iron_daily_mins: 25,
    washing_machine_type: "automatic_cold",
    washing_runs_per_week: 3,
    electric_geyser_hours: Number(draft.electric_geyser_hours),
    electric_heater_hours: Number(draft.electric_heater_hours),
    microwave_mins_day: 10,
    kettle_mins_day: 5,
    dispenser_active: 1,
    led_lights_count: Number(draft.led_lights_count),
    led_lights_hours: Number(draft.led_lights_hours),
    tv_hours: 5,
    chargers_and_routers_count: 6,
    laptop_pc_hours: 4,
    has_ups: 1,
    daily_load_shedding_hours: 2,
    sanctioned_kw: Number(draft.sanctioned_kw),
    protected_eligible: draft.protected_eligible,
    lifeline_eligible: draft.lifeline_eligible,
    is_tax_filer: draft.is_tax_filer,
    use_tou: draft.use_tou,
    peak_units: 0,
    off_peak_units: 0,
  };
}

const INPUT_CLASS =
  "mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-slate-900 shadow-2xs outline-none transition focus:border-teal-700 focus:ring-2 focus:ring-teal-700/15";

export function App() {
  const [form, setForm] = useState<FormState>(INITIAL_STATE);
  const [activePreset, setActivePreset] = useState<PresetKey | null>("summer");
  const [showSecondary, setShowSecondary] = useState<boolean>(false);
  const [result, setResult] = useState<PredictBillResponse | null>(null);
  const [error, setError] = useState<string>("");
  const [status, setStatus] = useState<string>("Ready.");
  const [loading, setLoading] = useState<boolean>(false);

  const loadShare = useMemo(() => {
    const ac =
      form.ac_count *
      form.ac_tonnage *
      form.ac_daily_hours *
      (form.ac_is_inverter ? 1.0 : 1.35) *
      30;
    const fridge = form.fridge_size_cuft > 0 ? (form.fridge_is_inverter ? 38 : 65) : 0;
    const fans = form.fan_count * form.fan_daily_hours * (form.fan_is_inverter ? 1.05 : 2.25);
    const lights = form.led_lights_count * form.led_lights_hours * 0.36;
    const total = Math.max(1, ac + fridge + fans + lights);
    return {
      ac: (ac / total) * 100,
      fridge: (fridge / total) * 100,
      fans: (fans / total) * 100,
      lights: (lights / total) * 100,
    };
  }, [form]);

  const executePredict = useCallback(async (draft: FormState, isCancelled?: () => boolean) => {
    setLoading(true);
    setError("");
    setStatus("Calculating estimate...");

    try {
      const data = await predictBill(buildPayload(draft));
      if (isCancelled?.()) return;
      setResult(data);
      setStatus(`Synced with /predict-bill · ${data.current_slab} → ${data.predicted_slab}`);
    } catch (err) {
      if (isCancelled?.()) return;
      const message = err instanceof Error ? err.message : "Network error: backend unreachable.";
      setError(message);
      setStatus("Request failed.");
    } finally {
      if (!isCancelled?.()) setLoading(false);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    const timer = window.setTimeout(() => {
      void executePredict(INITIAL_STATE, () => cancelled);
    }, 0);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [executePredict]);

  const updateReadingDiff = (prevReading: string, currReading: string) => {
    setActivePreset(null);
    setForm((prev) => {
      const next: FormState = { ...prev, prev_reading: prevReading, curr_reading: currReading };
      if (prevReading !== "" && currReading !== "" && Number(currReading) > Number(prevReading)) {
        next.current_units = Number(currReading) - Number(prevReading);
      }
      return next;
    });
  };

  const applyPreset = (key: PresetKey) => {
    const next: FormState = {
      ...form,
      ...PRESETS[key].patch,
      prev_reading: "",
      curr_reading: "",
    };
    setActivePreset(key);
    setForm(next);
    void executePredict(next);
  };

  const copySummary = async () => {
    const slab = result
      ? `${result.predicted_slab}${result.slab_jump_alert ? " · Slab Jump Alert" : ""}`
      : "Estimate";
    const text = [
      `LESCO Slab Guard — ${slab}`,
      `Estimated Bill: ${formatPkr(result?.estimated_bill_pkr)}`,
      `Predicted EOM: ${result?.predicted_end_of_cycle_units ?? "-"} kWh`,
      `Daily Rate: ${result?.predicted_daily_rate_kwh ?? "-"} kWh/day`,
      `200-Unit Countdown: ${formatCountdown(result?.countdown_200)}`,
      `300-Unit Countdown: ${formatCountdown(result?.countdown_300)}`,
      `Advice: ${error || result?.actionable_advice || "No advice returned."}`,
    ].join("\n");

    try {
      await navigator.clipboard.writeText(text);
      setStatus("Summary copied to clipboard.");
    } catch {
      setStatus("Clipboard blocked; use Print.");
    }
  };

  const daysLeft = Math.max(0, form.billing_days - form.day_of_cycle);
  const cyclePct = Math.min(100, Math.max(0, (form.day_of_cycle / Math.max(1, form.billing_days)) * 100));
  const eomDelta = result ? Number((result.predicted_end_of_cycle_units - form.current_units).toFixed(1)) : 0;
  const slabPct = result ? Math.min(100, Math.max(0, (result.predicted_end_of_cycle_units / 500) * 100)) : 0;

  return (
    <div className="min-h-screen bg-[#F4F7FA] text-slate-900">
      {/* Top Bar */}
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-5 py-3.5">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-teal-700 text-sm font-bold text-white shadow-xs">
              LG
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-base font-bold tracking-tight text-slate-900">LESCO Slab Guard</h1>
                <span className="rounded-md bg-teal-50 px-2 py-0.5 text-[11px] font-semibold text-teal-800 ring-1 ring-teal-700/15">
                  S.R.O. 279(I)/2026
                </span>
              </div>
              <p className="text-xs text-slate-500">Domestic Electricity Bill &amp; Slab Cliff Estimator</p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-1.5">
            {(Object.keys(PRESETS) as PresetKey[]).map((key) => {
              const item = PRESETS[key];
              const isActive = activePreset === key;
              return (
                <button
                  key={key}
                  type="button"
                  onClick={() => applyPreset(key)}
                  className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
                    isActive
                      ? "border-teal-700 bg-teal-700 text-white"
                      : "border-slate-200 bg-slate-50 text-slate-700 hover:border-slate-300 hover:bg-white"
                  }`}
                >
                  {item.label} <span className={isActive ? "text-teal-100" : "text-slate-400"}>· {item.tag}</span>
                </button>
              );
            })}
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-5 px-5 py-6">
        {/* Hero Summary Band */}
        <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xs">
          <div className="grid divide-y divide-slate-200 md:grid-cols-4 md:divide-x md:divide-y-0">
            <div className="bg-teal-700 p-5 text-white">
              <div className="text-[11px] font-semibold uppercase tracking-wider text-teal-100">
                Estimated Bill
              </div>
              <div className="mt-1.5 text-2xl font-extrabold tracking-tight">
                {formatPkr(result?.estimated_bill_pkr)}
              </div>
              <div className="mt-1 text-xs text-teal-100/90">
                Day {form.day_of_cycle} of {form.billing_days} · {daysLeft} days left
              </div>
            </div>

            <div className="p-5">
              <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                Predicted EOM Usage
              </div>
              <div className="mt-1.5 flex items-baseline gap-1.5">
                <span className="text-2xl font-extrabold text-slate-900">
                  {result?.predicted_end_of_cycle_units ?? "-"}
                </span>
                <span className="text-xs font-medium text-slate-500">kWh</span>
              </div>
              <div className="mt-1 text-xs font-medium text-teal-700">
                {eomDelta >= 0 ? `+${eomDelta}` : eomDelta} kWh from current meter
              </div>
            </div>

            <div className="p-5">
              <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                Slab Status
              </div>
              <div className="mt-2">
                <span
                  className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-semibold ${
                    result?.slab_jump_alert
                      ? "bg-amber-50 text-amber-900 ring-1 ring-amber-300"
                      : "bg-emerald-50 text-emerald-800 ring-1 ring-emerald-200"
                  }`}
                >
                  <span
                    className={`h-1.5 w-1.5 rounded-full ${
                      result?.slab_jump_alert ? "bg-amber-500" : "bg-emerald-600"
                    }`}
                  />
                  {result?.slab_jump_alert ? "Slab Jump Alert" : "Within Slab"}
                </span>
              </div>
              <div className="mt-2 truncate text-xs text-slate-600" title={result?.predicted_slab}>
                {result?.predicted_slab || "Waiting for estimate..."}
              </div>
            </div>

            <div className="p-5">
              <div className="flex items-center justify-between text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                <span>Billing Cycle</span>
                <span>{cyclePct.toFixed(0)}%</span>
              </div>
              <div className="mt-2.5 h-2 overflow-hidden rounded-full bg-slate-100">
                <div
                  className="h-full rounded-full bg-teal-700 transition-all duration-300"
                  style={{ width: `${cyclePct}%` }}
                />
              </div>
              <div className="mt-2 text-xs text-slate-600">
                Pace: <strong className="text-slate-900">{result?.predicted_daily_rate_kwh ?? "-"}</strong> kWh/day
              </div>
            </div>
          </div>
        </section>

        {/* Main Calculator + Breakdown Grid */}
        <div className="grid gap-5 lg:grid-cols-[1.15fr_0.85fr]">
          <div className="space-y-4">
            <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <div className="mb-4 flex items-center justify-between border-b border-slate-100 pb-3">
                <div>
                  <h2 className="text-sm font-bold text-slate-900">Meter Cycle &amp; Tariff Flags</h2>
                  <p className="text-xs text-slate-500">Enter current meter units, billing window, and LESCO eligibility</p>
                </div>
                <span className="rounded-md bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-700">
                  {form.season}
                </span>
              </div>

              <div className="grid gap-3.5 sm:grid-cols-3">
                <label className="text-xs font-semibold text-slate-600">
                  Current Units
                  <input
                    type="number"
                    min={1}
                    value={form.current_units}
                    onChange={(e) => {
                      setActivePreset(null);
                      setForm({ ...form, current_units: Number(e.target.value) });
                    }}
                    className={INPUT_CLASS}
                  />
                </label>
                <label className="text-xs font-semibold text-slate-600">
                  Day of Cycle
                  <input
                    type="number"
                    min={1}
                    max={31}
                    value={form.day_of_cycle}
                    onChange={(e) => {
                      setActivePreset(null);
                      setForm({ ...form, day_of_cycle: Number(e.target.value) });
                    }}
                    className={INPUT_CLASS}
                  />
                </label>
                <label className="text-xs font-semibold text-slate-600">
                  Billing Days
                  <input
                    type="number"
                    min={28}
                    max={31}
                    value={form.billing_days}
                    onChange={(e) => {
                      setActivePreset(null);
                      setForm({ ...form, billing_days: Number(e.target.value) });
                    }}
                    className={INPUT_CLASS}
                  />
                </label>
              </div>

              <div className="mt-3.5 grid gap-3.5 sm:grid-cols-3">
                <label className="text-xs font-semibold text-slate-600">
                  Sanctioned kW
                  <input
                    type="number"
                    step={0.5}
                    min={0.5}
                    max={50}
                    value={form.sanctioned_kw}
                    onChange={(e) => {
                      setActivePreset(null);
                      setForm({ ...form, sanctioned_kw: Number(e.target.value) });
                    }}
                    className={INPUT_CLASS}
                  />
                </label>
                <label className="text-xs font-semibold text-slate-600">
                  Season
                  <select
                    value={form.season}
                    onChange={(e) => {
                      setActivePreset(null);
                      setForm({ ...form, season: e.target.value as Season });
                    }}
                    className={INPUT_CLASS}
                  >
                    <option value="summer">summer</option>
                    <option value="winter">winter</option>
                    <option value="spring_autumn">spring_autumn</option>
                  </select>
                </label>
                <label className="text-xs font-semibold text-slate-600">
                  Ambient Temp (°C)
                  <input
                    type="number"
                    step={0.5}
                    value={form.ambient_temp_c}
                    onChange={(e) => {
                      setActivePreset(null);
                      setForm({ ...form, ambient_temp_c: Number(e.target.value) });
                    }}
                    className={INPUT_CLASS}
                  />
                </label>
              </div>

              <div className="mt-4 grid grid-cols-2 gap-2.5 sm:grid-cols-4">
                {[
                  ["Protected", "protected_eligible"],
                  ["Lifeline", "lifeline_eligible"],
                  ["Tax Filer", "is_tax_filer"],
                  ["ToU (5kW+)", "use_tou"],
                ].map(([label, key]) => {
                  const checked = Boolean(form[key as keyof FormState]);
                  return (
                    <label
                      key={String(key)}
                      className={`flex cursor-pointer items-center gap-2 rounded-lg border px-3 py-2 text-xs font-semibold transition ${
                        checked
                          ? "border-teal-700/40 bg-teal-50 text-teal-900"
                          : "border-slate-200 bg-slate-50 text-slate-600"
                      }`}
                    >
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={(e) => {
                          setActivePreset(null);
                          setForm({ ...form, [key]: e.target.checked });
                        }}
                        className="accent-teal-700"
                      />
                      {label}
                    </label>
                  );
                })}
              </div>

              <div className="mt-4 border-t border-slate-100 pt-3">
                <button
                  type="button"
                  onClick={() => setShowSecondary((prev) => !prev)}
                  className="text-xs font-semibold text-teal-700 hover:text-teal-900"
                >
                  {showSecondary ? "Hide Meter Diff & Extra Appliances ▲" : "Meter Diff & Extra Appliances ▼"}
                </button>

                {showSecondary && (
                  <div className="mt-3 space-y-3 rounded-xl bg-slate-50 p-3.5 ring-1 ring-slate-200/80">
                    <div className="grid gap-3 sm:grid-cols-2">
                      <label className="text-xs font-semibold text-slate-600">
                        Prev Reading (Auto-Diff)
                        <input
                          type="number"
                          placeholder="e.g. 1200"
                          value={form.prev_reading}
                          onChange={(e) => updateReadingDiff(e.target.value, form.curr_reading)}
                          className={INPUT_CLASS}
                        />
                      </label>
                      <label className="text-xs font-semibold text-slate-600">
                        Curr Reading (Auto-Diff)
                        <input
                          type="number"
                          placeholder="e.g. 1255"
                          value={form.curr_reading}
                          onChange={(e) => updateReadingDiff(form.prev_reading, e.target.value)}
                          className={INPUT_CLASS}
                        />
                      </label>
                    </div>

                    <div className="grid gap-3 sm:grid-cols-3">
                      {[
                        ["Household Size", "household_size", 1],
                        ["AC Tonnage", "ac_tonnage", 0.5],
                        ["AC Inverter (0/1)", "ac_is_inverter", 1],
                        ["AC Set Temp (°C)", "ac_set_temp_c", 1],
                        ["Fridge Size (cuft)", "fridge_size_cuft", 1],
                        ["Fridge Inverter (0/1)", "fridge_is_inverter", 1],
                        ["Fan Inverter (0/1)", "fan_is_inverter", 1],
                        ["LED Lights Count", "led_lights_count", 1],
                        ["LED Daily Hours", "led_lights_hours", 1],
                      ].map(([label, key, step]) => (
                        <label key={String(key)} className="text-xs font-semibold text-slate-600">
                          {label}
                          <input
                            type="number"
                            step={Number(step)}
                            value={form[key as keyof FormState] as number}
                            onChange={(e) => {
                              setActivePreset(null);
                              setForm({ ...form, [key]: Number(e.target.value) });
                            }}
                            className={INPUT_CLASS}
                          />
                        </label>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </section>

            <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <h2 className="mb-3 border-b border-slate-100 pb-3 text-sm font-bold text-slate-900">
                Core Load Drivers
              </h2>
              <div className="grid gap-3.5 sm:grid-cols-3">
                {[
                  ["AC Count", "ac_count", 1],
                  ["AC Daily Hours", "ac_daily_hours", 0.5],
                  ["Fans Count", "fan_count", 1],
                  ["Fan Daily Hours", "fan_daily_hours", 1],
                  ["Geyser Hours/Day", "electric_geyser_hours", 0.5],
                  ["Heater Hours/Day", "electric_heater_hours", 0.5],
                ].map(([label, key, step]) => (
                  <label key={String(key)} className="text-xs font-semibold text-slate-600">
                    {label}
                    <input
                      type="number"
                      step={Number(step)}
                      value={form[key as keyof FormState] as number}
                      onChange={(e) => {
                        setActivePreset(null);
                        setForm({ ...form, [key]: Number(e.target.value) });
                      }}
                      className={INPUT_CLASS}
                    />
                  </label>
                ))}
              </div>

              <div className="no-print mt-5 flex flex-wrap items-center gap-2.5">
                <button
                  type="button"
                  disabled={loading}
                  onClick={() => void executePredict(form)}
                  className="rounded-lg bg-teal-700 px-5 py-2.5 text-xs font-bold text-white shadow-xs transition hover:bg-teal-800 disabled:opacity-60"
                >
                  {loading ? "Estimating..." : "Estimate Bill"}
                </button>
                <button
                  type="button"
                  onClick={() => void copySummary()}
                  className="rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  Copy Summary
                </button>
                <button
                  type="button"
                  onClick={() => window.print()}
                  className="rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  Print
                </button>
              </div>
              <p className="mt-3 break-words text-xs text-slate-500">{status}</p>
            </section>
          </div>

          {/* Right Column: Breakdown, Countdowns, Advice */}
          <div className="space-y-4">
            <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <div className="flex items-center justify-between gap-2 border-b border-slate-100 pb-3">
                <h2 className="text-sm font-bold text-slate-900">Slab Countdowns &amp; Model</h2>
                <span className="text-xs font-medium text-slate-500">{result?.current_slab ?? "-"}</span>
              </div>

              <div className="mt-3.5">
                <div className="flex justify-between text-[11px] font-medium text-slate-500">
                  <span>0 kWh</span>
                  <span>200</span>
                  <span>300</span>
                  <span>500+ kWh</span>
                </div>
                <div className="mt-1.5 h-2.5 overflow-hidden rounded-full bg-slate-100">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-emerald-600 via-amber-500 to-rose-600 transition-all duration-300"
                    style={{ width: `${slabPct}%` }}
                  />
                </div>
              </div>

              <div className="mt-4 divide-y divide-slate-100 text-xs">
                <div className="flex justify-between py-2.5">
                  <span className="text-slate-500">ML Monthly kWh</span>
                  <strong className="text-slate-900">{result?.model_predicted_monthly_kwh ?? "-"} kWh</strong>
                </div>
                <div className="flex justify-between py-2.5">
                  <span className="text-slate-500">200-Unit Countdown</span>
                  <strong className="text-teal-800">{formatCountdown(result?.countdown_200)}</strong>
                </div>
                <div className="flex justify-between py-2.5">
                  <span className="text-slate-500">300-Unit Countdown</span>
                  <strong className="text-amber-800">{formatCountdown(result?.countdown_300)}</strong>
                </div>
              </div>
            </section>

            <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <h2 className="mb-3 border-b border-slate-100 pb-3 text-sm font-bold text-slate-900">
                Bill Breakdown
              </h2>
              <div className="divide-y divide-slate-100 text-xs">
                <div className="flex justify-between py-2.5">
                  <span className="text-slate-500">Base Energy</span>
                  <strong className="text-slate-900">{formatPkr(result?.bill_breakdown?.base_energy_pkr)}</strong>
                </div>
                <div className="flex justify-between py-2.5">
                  <span className="text-slate-500">Fixed Charge</span>
                  <strong className="text-slate-900">{formatPkr(result?.bill_breakdown?.fixed_charge_pkr)}</strong>
                </div>
                <div className="flex justify-between py-2.5">
                  <span className="text-slate-500">Adjustments</span>
                  <strong className="text-slate-900">{formatPkr(result?.bill_breakdown?.adjustments_pkr)}</strong>
                </div>
                <div className="flex justify-between py-2.5">
                  <span className="text-slate-500">Duty &amp; Taxes</span>
                  <strong className="text-slate-900">{formatPkr(result?.bill_breakdown?.duty_and_tax_pkr)}</strong>
                </div>
              </div>
            </section>

            <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
              <h2 className="mb-2.5 text-sm font-bold text-slate-900">Input Load Share</h2>
              <div className="flex h-2.5 overflow-hidden rounded-full bg-slate-100">
                <span style={{ width: `${loadShare.ac}%` }} className="bg-teal-700" />
                <span style={{ width: `${loadShare.fridge}%` }} className="bg-sky-600" />
                <span style={{ width: `${loadShare.fans}%` }} className="bg-amber-500" />
                <span style={{ width: `${loadShare.lights}%` }} className="bg-slate-500" />
              </div>
              <p className="mt-2.5 text-xs text-slate-600">
                AC {loadShare.ac.toFixed(0)}% · Fridge {loadShare.fridge.toFixed(0)}% · Fans{" "}
                {loadShare.fans.toFixed(0)}% · Lights {loadShare.lights.toFixed(0)}%
              </p>
            </section>

            <section
              className={`rounded-2xl border p-5 shadow-xs ${
                error
                  ? "border-rose-300 bg-rose-50"
                  : "border-amber-300 bg-amber-50"
              }`}
            >
              <h2
                className={`mb-1.5 text-sm font-bold ${
                  error ? "text-rose-900" : "text-amber-950"
                }`}
              >
                Actionable Advice
              </h2>
              <p
                className={`break-words text-xs font-medium leading-relaxed ${
                  error ? "text-rose-900" : "text-amber-950"
                }`}
              >
                {error || result?.actionable_advice || "Run Estimate Bill to see slab-jump guidance."}
              </p>
            </section>
          </div>
        </div>
      </main>
    </div>
  );
}

export default App;