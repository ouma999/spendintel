import importlib
import shutil

import pandas as pd
from fastapi.testclient import TestClient

from app import etl, scheduler


def client_for(tmp_path, monkeypatch):
    monkeypatch.setenv("SPENDINTEL_DB", str(tmp_path / "t.duckdb"))
    monkeypatch.setenv("SPENDINTEL_MAX_UPLOAD_MB", "1")
    import app.main as main
    importlib.reload(main)
    c = TestClient(main.app)
    with open("data/sample_spend.csv", "rb") as f:
        c.post("/ingest", files={"file": ("sample_spend.csv", f, "text/csv")})
    return c


def test_analytics_endpoints(tmp_path, monkeypatch):
    c = client_for(tmp_path, monkeypatch)
    s = c.get("/stats").json()
    assert s["descriptive"] and s["monthly_trend"]
    assert c.get("/stats?by=vendor").status_code == 200
    assert c.get("/stats?by=bogus").status_code == 422
    v = c.get("/variance").json()
    assert {r["category"] for r in v} >= {"Software", "Travel"}
    assert isinstance(c.get("/anomalies").json(), list)
    fc = c.get("/forecast?horizon=2").json()
    assert len(fc["forecast"]) == 2
    assert c.get("/forecast?horizon=99").status_code == 422


def test_dashboard_served(tmp_path, monkeypatch):
    c = client_for(tmp_path, monkeypatch)
    r = c.get("/")
    assert r.status_code == 200 and "SpendIntel" in r.text


def test_upload_limits(tmp_path, monkeypatch):
    c = client_for(tmp_path, monkeypatch)
    big = b"transaction_date,vendor,category,amount\n" + b"2026-01-01,A,B,1\n" * 80000
    assert c.post("/ingest", files={"file": ("big.csv", big, "text/csv")}).status_code == 413
    assert c.post("/ingest", files={"file": ("empty.csv", b"  ", "text/csv")}).status_code == 400
    bad = b"date,who\n1,2\n"
    assert c.post("/ingest", files={"file": ("bad.csv", bad, "text/csv")}).status_code == 422


def test_scheduler_processes_inbox(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "data" / "inbox").mkdir(parents=True)
    df = pd.DataFrame({
        "transaction_date": ["2026-01-01", "bad", "2026-01-03"],
        "vendor": ["A", "B", "C"], "category": ["X", "Y", "Z"], "amount": [10, 20, -5],
    })
    df.to_csv(tmp_path / "data" / "inbox" / "jan.csv", index=False)
    results = scheduler.run_once(str(tmp_path / "s.duckdb"))
    assert results[0]["rows_loaded"] == 1
    assert results[0]["rejected"] == 2
    assert (tmp_path / "data" / "processed" / "jan.csv").exists()
    report = pd.read_csv(tmp_path / "data" / "reports" / "jan_rejected.csv")
    assert set(report["reason"]) == {"Invalid or missing date", "Amount is zero or negative"}
    assert scheduler.run_once(str(tmp_path / "s.duckdb")) == []  # inbox now empty


def test_excel_upload(tmp_path, monkeypatch):
    c = client_for(tmp_path, monkeypatch)
    df = pd.DataFrame({
        "transaction_date": ["2026-01-01", "2026-01-02"],
        "vendor": ["AWS", "Slack"], "category": ["Cloud", "Software"], "amount": [100.0, 50.0],
    })
    path = tmp_path / "spend.xlsx"
    df.to_excel(path, index=False)
    with open(path, "rb") as f:
        r = c.post("/ingest", files={"file": ("spend.xlsx", f, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    assert r.status_code == 200
    assert r.json()["rows_loaded"] == 2
