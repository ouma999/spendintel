# SpendIntel

Spend analytics platform by Smartlinks Ltd. SpendIntel ingests company spend data, scores its quality, cleans and stores it, and turns it into KPIs, analysis and forecasts for finance and procurement teams.

## What works today (v0.6)

- **ETL engine**: extracts spend CSV and Excel files, standardizes columns, types and vendor names, drops invalid rows and duplicates, and loads clean data into DuckDB.
- **Data quality scoring**: scores each upload from 0 to 100 on completeness, validity and uniqueness before cleaning.
- **Lineage**: every pipeline run is recorded in `etl_runs` (source, rows in, rows loaded, quality score).
- **Statistical analysis**: descriptive statistics, monthly trend with month over month change, budget variance prorated to date.
- **Anomaly detection**: flags transactions far from each vendor's typical amount, plus possible duplicate payments.
- **Forecasting**: 3 month spend forecast (Holt's method) for all spend or any category, with holdout error (MAPE).
- **Dashboard**: KPIs, charts, variance, anomalies and a data quality scorecard at `/`.
- **Scheduled ETL**: loads files dropped into `data/inbox/` and writes a rejected rows report.
- **API** (FastAPI): `/health`, `/ingest`, `/kpis`, `/stats`, `/variance`, `/anomalies`, `/forecast`, `/runs`.
- **Security**: optional API key for data loading, upload limits, and a dependency audit on every push.
- **Tests** (pytest) run automatically on every push with GitHub Actions.

## Run it locally

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest -q                        # all tests should pass
uvicorn app.main:app --reload    # dashboard at http://127.0.0.1:8000, API docs at /docs
```

Try it with the sample data: open http://127.0.0.1:8000/docs, use `POST /ingest` with `data/sample_spend.csv`, then call `GET /kpis`.

## Run it with Docker

```bash
docker compose up --build        # dashboard at http://localhost:8080
```

## Project layout

```
app/
  main.py      API endpoints
  etl.py       extract, transform, load, lineage
  quality.py   data profiling and quality score
  stats.py     descriptive statistics, trend, budget variance
  anomaly.py   anomaly detection
  forecast.py  spend forecasting
  scheduler.py scheduled ETL from data/inbox
  static/      dashboard
tests/         pytest suite
data/          sample data (database files are git ignored)
docs/          roadmap and user guide
```

## Documentation

- [User guide](docs/USER_GUIDE.md)
- [Deployment](docs/DEPLOYMENT.md)
- [Security](docs/SECURITY.md)
- [Roadmap](docs/ROADMAP.md)
- [Changelog](CHANGELOG.md)
