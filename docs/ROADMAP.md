# SpendIntel roadmap: November 27, 2026 to January 11, 2027

Each week has one goal, a list of tasks, and a definition of done. Tick tasks off as you commit them. Log the hours you actually worked in the Smartlinks weekly hours tracker, with links to that week's commits.

## Week 0 (Nov 27 to Nov 29): Project setup
- [ ] Create the GitHub repo and push this starter code
- [ ] Confirm the CI workflow passes on GitHub (Actions tab shows a green check)
- [ ] Run the API locally and with Docker

Done when: the repo is public or shared, CI is green, and `/kpis` works on sample data.

## Week 1 (Nov 30 to Dec 6): Statistical analysis engine
- [ ] `app/stats.py`: descriptive statistics of spend by category and vendor
- [ ] Monthly spend trend with month over month change
- [ ] Variance analysis: actual vs budget by category (budget file input)
- [ ] `GET /stats` endpoint and tests

Done when: tests pass and `/stats` returns trend and variance tables.

## Week 2 (Dec 7 to Dec 13): Anomaly detection
- [ ] `app/anomaly.py`: flag unusual transactions (robust z score by vendor, then Isolation Forest)
- [ ] Store flags with a reason for each one
- [ ] `GET /anomalies` endpoint and tests with planted anomalies

Done when: planted anomalies in the test data are caught and normal rows are not.

## Week 3 (Dec 14 to Dec 20): Spend forecasting
- [ ] `app/forecast.py`: monthly spend forecast per category (exponential smoothing)
- [ ] Holdout evaluation with MAPE reported
- [ ] `GET /forecast` endpoint and tests

Done when: the forecast endpoint returns 3 months ahead with an error metric.

## Week 4 (Dec 21 to Dec 27): Dashboard and quality scorecard
- [ ] Web dashboard served by FastAPI: KPI tiles, spend by category, trend, anomalies, forecast
- [ ] Data quality scorecard page using `etl_runs`
- [ ] Dated screenshots saved in `docs/screenshots/`

Done when: the dashboard loads in a browser from the running app.

## Week 5 (Dec 28 to Jan 3): Scheduled ETL and hardening
- [ ] Scheduled ETL job that ingests new files from an input folder
- [ ] Validation rules with a rejected rows report
- [ ] Security review: input limits, file type checks, dependency audit (`pip-audit`)

Done when: dropping a file in the input folder loads it automatically and the audit is clean.

## Week 6 (Jan 4 to Jan 11): Staging deployment and release
- [ ] Deploy the Docker image to a cloud server with HTTPS
- [ ] User guide in `docs/USER_GUIDE.md`
- [ ] Tag release `v0.5.0` with a changelog

Done when: the staging URL is live and the release is tagged on GitHub.
