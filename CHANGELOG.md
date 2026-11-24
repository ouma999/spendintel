# Changelog

## 0.6.0

- Excel (.xlsx) uploads in the dashboard, API and inbox scheduler
- Per category forecasts with a category picker on the dashboard
- API key authentication for data loading (`SPENDINTEL_API_KEY`), constant time comparison
- Dependency vulnerability audit (`pip-audit`) in GitHub Actions; first audit found no known vulnerabilities
- Deployment guide (Render and AWS Lightsail) and security notes

## 0.5.0

- Statistical analysis engine: descriptive statistics by category or vendor, monthly trend with month over month change, budget variance prorated to date
- Anomaly detection: robust z scores on a log scale per vendor, relative deviation rule, duplicate payment check
- Forecasting: Holt's linear exponential smoothing with parameter search and holdout MAPE
- Web dashboard: KPI tiles, category chart, trend and forecast chart, budget variance, data quality scorecard, anomalies, CSV upload
- Scheduled ETL from an inbox folder with a rejected rows report
- Hardening: upload size limit, empty and unreadable file checks, clear errors for missing columns
- Realistic sample data with planted anomalies; sample budget file
- User guide

## 0.1.0

- ETL engine with lineage, data quality scoring, FastAPI service, tests, Docker and CI
