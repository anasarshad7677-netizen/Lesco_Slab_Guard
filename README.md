# LESCO Slab Guard 🛡️⚡

**Proactive electricity bill prediction and slab protection for Pakistani households.**

Most online electricity calculators (like Qaaf and similar tools) only work *after* the damage is done—you enter your units at month-end and they tell you what you already owe. **LESCO Slab Guard** combines a **Scikit-Learn ML model** with a **rule-based LESCO tariff engine** to forecast your monthly consumption mid-cycle and warn you *before* you cross critical thresholds like the **200-unit Protected Slab**.

---

## Why LESCO Slab Guard?

- **Early Warning, Not Just a Calculator:** Analyzes your household appliance load (AC tonnage, inverter/non-inverter, fans, fridge, UPS, load shedding), **ambient temperature, and season** to estimate how many days are left before crossing into a heavier slab.
- **Rule-Based Tariff & Tax Breakdown:** Computes estimated PKR bills across LESCO tariff rules including:
  - Protected vs. Non-Protected slabs
  - Lifeline slabs
  - Filer vs. Non-Filer tax differences
  - Fixed charges, adjustments, and applicable taxes
  - **ToU (Time of Use) 5kW+** Peak / Off-Peak tariff calculations
- **Interactive Cycle Tracking:** Enter your current meter reading and day of the billing cycle to see your safety buffer, projected kWh, and bill breakdown in real time.

---

## Tech Stack

- **Backend:** Python, FastAPI, Uvicorn, Pydantic
- **Machine Learning:** Scikit-Learn (`models/kwh_model.joblib`), Pandas, NumPy, Joblib
- **Frontend:** React, TypeScript, Vite
- **Testing:** Pytest
- **Hosting Architecture:** React SPA on **Vercel** + FastAPI ML inference API (local or dedicated Python container host — see Deployment Note below)

---

## Project Structure

```text
Lesco_Slab_Guard/
├── api/
│   └── index.py               # Vercel serverless entrypoint (FastAPI app export)
├── app/
│   └── main.py                # FastAPI server, ML inference & tariff calculation routes
├── frontend/
│   ├── src/
│   │   └── api.ts             # Frontend API client
│   ├── .env.local             # Local Vite env (VITE_API_BASE_URL=[http://127.0.0.1:8000](http://127.0.0.1:8000))
│   └── package.json           # React + Vite configuration
├── models/
│   └── kwh_model.joblib       # Trained Scikit-Learn kWh prediction model
├── requirements.txt           # Python backend dependencies
├── vercel.json                # Vercel SPA routing configuration
└── README.md