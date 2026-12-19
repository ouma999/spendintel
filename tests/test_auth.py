import importlib

from fastapi.testclient import TestClient

SAMPLE = "data/sample_spend.csv"


def make_client(tmp_path, monkeypatch, key=None):
    monkeypatch.setenv("SPENDINTEL_DB", str(tmp_path / "a.duckdb"))
    if key:
        monkeypatch.setenv("SPENDINTEL_API_KEY", key)
    else:
        monkeypatch.delenv("SPENDINTEL_API_KEY", raising=False)
    import app.main as main
    importlib.reload(main)
    return TestClient(main.app)


def upload(client, headers=None):
    with open(SAMPLE, "rb") as f:
        return client.post("/ingest", files={"file": ("s.csv", f, "text/csv")}, headers=headers or {})


def test_open_when_no_key_configured(tmp_path, monkeypatch):
    assert upload(make_client(tmp_path, monkeypatch)).status_code == 200


def test_ingest_requires_key_when_configured(tmp_path, monkeypatch):
    c = make_client(tmp_path, monkeypatch, key="s3cret")
    assert upload(c).status_code == 401
    assert upload(c, {"X-API-Key": "wrong"}).status_code == 401
    assert upload(c, {"X-API-Key": "s3cret"}).status_code == 200


def test_read_endpoints_stay_open(tmp_path, monkeypatch):
    c = make_client(tmp_path, monkeypatch, key="s3cret")
    assert c.get("/health").status_code == 200
    assert c.get("/kpis").status_code == 200
