# Cross-Border Payments AI Dashboard

A professional Flask + Chart.js dashboard for analyzing cross-border payment flows with AI-assisted insights
(anomaly detection, fee/spread optimization hints, corridor analytics). Comes with a realistic synthetic dataset.

## Features
- KPI cards: total volume, fee %, FX spread, success rate
- Time-series of volume & fees
- Corridor leaderboard (origin→destination pairs)
- Provider and method breakdowns
- AI insights (basic anomaly scoring + fee optimization hints)
- Filter by date range, corridor, provider, method, status
- Clean, responsive UI with Bootstrap & Chart.js
- REST API endpoints powering the dashboard

## Quick Start
```bash
# 1) Create and activate a virtual environment (suggested)
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

# 2) Install requirements
pip install -r requirements.txt

# 3) Run the app
python app.py

# 4) Open in your browser
http://127.0.0.1:5000
```

## Project Structure
```
crossborder_ai_dashboard/
├─ app.py
├─ config.py
├─ requirements.txt
├─ data/
│  └─ payments_sample.csv
├─ models/
│  └─ fee_optimizer.py
├─ templates/
│  └─ index.html
└─ static/
   ├─ css/style.css
   └─ js/dashboard.js
```

## Notes
- The AI components here are lightweight and fast by design. You can swap in your own models (XGBoost, Prophet, etc.).
- For production, run with Gunicorn + Nginx and point to a WSGI entry (Flask) and a real database.
