# SpendIntel user guide

SpendIntel turns company spend data into KPIs, trends, budget variance, anomaly flags and forecasts.

## 1. Start the app

```bash
source .venv/bin/activate
uvicorn app.main:app --reload
```

Open **http://127.0.0.1:8000** for the dashboard, or **http://127.0.0.1:8000/docs** for the API.

With Docker: `docker compose up --build`, then open **http://localhost:8080**.

## 2. Load data

Your CSV or Excel (.xlsx) file needs four columns: `transaction_date`, `vendor`, `category`, `amount`.

- **Dashboard:** choose a file next to *Load spend file* and click **Ingest**. If an API key is set, the dashboard asks for it once.
- **Inbox folder:** drop files into `data/inbox/` and run `python -m app.scheduler --once`
  (or `python -m app.scheduler --interval 300` to check every 5 minutes).

Every load gets a **data quality score** (0 to 100) based on completeness, validity and uniqueness. Invalid rows are dropped; when loading from the inbox, they are listed with a reason in `data/reports/<file>_rejected.csv`.

Uploads over 20 MB are refused (change with `SPENDINTEL_MAX_UPLOAD_MB`).

## 3. Read the dashboard

| Section | What it shows |
|---|---|
| KPI tiles | Total spend, transactions, vendors, flagged anomalies |
| Spend by category | Where the money goes |
| Monthly spend and forecast | Actual monthly spend and a 3 month forecast for all spend or the category you pick, with the forecast's error on the last 3 known months (MAPE) |
| Budget variance | Actual spend against the annual budget prorated to the months in the data; red means over budget |
| Data quality scorecard | Every load with rows in, rows loaded and quality score |
| Anomalies | Transactions far from that vendor's typical amount, with the typical amount and the reason |

## 4. Budgets

Edit `data/sample_budget.csv` (columns `category`, `annual_budget`) or point `SPENDINTEL_BUDGET` to your own file.

## 5. Protecting uploads

Set `SPENDINTEL_API_KEY` before starting the app. Loading data then needs the header `X-API-Key: <your key>`; viewing the dashboard does not.

## 6. API reference

| Endpoint | Purpose |
|---|---|
| `GET /health` | Service status and version |
| `POST /ingest` | Load a CSV or Excel file (needs `X-API-Key` when a key is set) |
| `GET /kpis` | Headline KPIs and spend by category |
| `GET /stats?by=category` or `by=vendor` | Descriptive statistics and monthly trend |
| `GET /variance` | Budget variance by category |
| `GET /anomalies` | Flagged transactions |
| `GET /forecast?category=Travel&horizon=3` | Monthly forecast (all spend or one category) |
| `GET /runs` | Load history and quality scores |

## 7. How the analytics work

- **Anomalies:** a modified z score (median and median absolute deviation) on the log of amounts within each vendor, or within the category for vendors with fewer than 5 transactions. A transaction is flagged when the score is at least 3.5 and the amount is at least 50% away from the typical amount. Same vendor, date and amount is flagged as a possible duplicate payment.
- **Forecast:** Holt's linear exponential smoothing, with smoothing parameters chosen by one step ahead error on the history. Accuracy is reported as MAPE on the last 3 known months.
- **Variance:** annual budget × months covered ÷ 12, compared with actual spend.
