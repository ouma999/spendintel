import numpy as np
import pandas as pd

from app import anomaly, etl, forecast, stats

SAMPLE = "data/sample_spend.csv"


def clean():
    return etl.transform(etl.extract(SAMPLE))


def test_descriptive_totals_match():
    df = clean()
    rows = stats.descriptive(df, "category")
    assert round(sum(r["total"] for r in rows), 2) == round(df["amount"].sum(), 2)
    assert all(r["min"] <= r["median"] <= r["max"] for r in rows)


def test_monthly_trend_mom():
    df = pd.DataFrame({
        "transaction_date": pd.to_datetime(["2026-01-05", "2026-02-05", "2026-03-05"]),
        "vendor": ["A"] * 3, "category": ["X"] * 3, "amount": [100.0, 150.0, 75.0],
    })
    t = stats.monthly_trend(df)
    assert [r["total"] for r in t] == [100.0, 150.0, 75.0]
    assert t[0]["mom_change"] is None
    assert t[1]["mom_change_pct"] == 50.0
    assert t[2]["mom_change"] == -75.0


def test_budget_variance_prorates():
    df = pd.DataFrame({
        "transaction_date": pd.to_datetime(["2026-01-05", "2026-06-05"]),
        "vendor": ["A", "B"], "category": ["Travel", "Travel"], "amount": [700.0, 700.0],
    })
    budget = pd.DataFrame({"category": ["Travel"], "annual_budget": [2400]})
    v = stats.budget_variance(df, budget, months=6)
    assert v[0]["budget_to_date"] == 1200.0
    assert v[0]["variance"] == 200.0
    assert v[0]["status"] == "Over budget"


def test_anomalies_catch_planted_outliers_only():
    rng = np.random.default_rng(1)
    n = 60
    df = pd.DataFrame({
        "transaction_date": pd.date_range("2026-01-01", periods=n, freq="5D"),
        "vendor": ["Uber"] * n, "category": ["Travel"] * n,
        "amount": rng.normal(40, 5, n).round(2),
    })
    df.loc[10, "amount"] = 900.0  # planted spike
    flags = anomaly.detect(df)
    flagged = {f["amount"] for f in flags}
    assert 900.0 in flagged
    assert len(flags) <= 2  # normal rows are not flagged


def test_anomaly_flags_duplicate_payment():
    df = pd.DataFrame({
        "transaction_date": pd.to_datetime(["2026-03-01", "2026-03-01"]),
        "vendor": ["AWS", "AWS"], "category": ["Cloud", "Cloud"], "amount": [500.0, 500.0],
    })
    reasons = [f["reason"] for f in anomaly.detect(df)]
    assert any("duplicate" in r for r in reasons)


def test_holt_follows_trend():
    y = np.array([100, 110, 120, 130, 140, 150], dtype=float)
    fc = forecast.holt(y, alpha=0.8, beta=0.4, horizon=2)
    assert fc[0] > 150 and fc[1] > fc[0]


def test_forecast_on_sample_has_horizon_and_mape():
    res = forecast.forecast(clean(), horizon=3)
    assert len(res["forecast"]) == 3
    assert res["holdout_mape_pct"] is not None
    assert all(r["total"] >= 0 for r in res["forecast"])
