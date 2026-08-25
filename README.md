# SpendIntel

Spend analytics platform by Smartlinks Ltd. SpendIntel ingests company spend data, scores its quality, cleans and stores it, and turns it into KPIs, analysis and forecasts for finance and procurement teams.

## What works today (v0.1)

- **ETL engine**: extracts spend CSVs, standardizes columns, types and vendor names, drops invalid rows and duplicates, and loads clean data into DuckDB.
- **Data quality scoring**: scores each upload from 0 to 100 on completeness, validity and uniqueness before cleaning.
- **Lineage**: every pipeline run is recorded in `etl_runs` (source, rows in, rows loaded, quality score).
- **API** (FastAPI): `GET /health`, `POST /ingest`, `GET /kpis`, `GET /runs`.
- **Tests** (pytest) run automatically on every push with GitHub Actions.

## Run it locally

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest -q                        # all tests should pass
uvicorn app.main:app --reload    # API at http://127.0.0.1:8000/docs
```

Try it with the sample data: open http://127.0.0.1:8000/docs, use `POST /ingest` with `data/sample_spend.csv`, then call `GET /kpis`.

## Run it with Docker

```bash
docker compose up --build        # API at http://localhost:8080/docs
```

## Project layout

```
app/
  main.py      API endpoints
  etl.py       extract, transform, load, lineage
  quality.py   data profiling and quality score
tests/         pytest suite
data/          sample data (database files are git ignored)
docs/ROADMAP.md  weekly plan
```

## Roadmap

See [docs/ROADMAP.md](docs/ROADMAP.md).
