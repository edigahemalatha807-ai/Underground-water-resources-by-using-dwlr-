
# Real-time Groundwater Evaluation — Prototype Streamlit App

## What's included
- `app.py` — Streamlit prototype dashboard (map, timeseries, recharge estimator)
- `requirements.txt` — required Python packages
- `Dockerfile` — build container image for deployment
- `sample_dwlr.csv` — small synthetic sample dataset
- `slides.md` — 6-slide content for PPT (copy into PowerPoint or use pandoc to convert)

## How to run locally
1. Create a Python virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate   # on Windows: venv\Scripts\activate
   pip install -r requirements.txt
   streamlit run app.py
   ```

2. Open `http://localhost:8501` in your browser.

## How to build Docker image
```bash
docker build -t groundwater-dashboard:latest .
docker run -p 8501:8501 groundwater-dashboard:latest
```

## Notes
- The recharge estimator uses a simple specific-yield (Sy) method: `recharge_mm = max(0, Δh)*Sy*1000`.
- For production, use a time-series DB (e.g., TimescaleDB), background workers for ingestion, authentication, and calibration of Sy values per aquifer.
