import importlib

from fastapi.testclient import TestClient


def make_client(tmp_path, monkeypatch):
    monkeypatch.setenv("SPENDINTEL_DB", str(tmp_path / "test.duckdb"))
    import app.main as main
    importlib.reload(main)
    return TestClient(main.app)


def test_health(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    assert client.get("/health").json()["status"] == "ok"


def test_ingest_then_kpis(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    with open("data/sample_spend.csv", "rb") as f:
        r = client.post("/ingest", files={"file": ("sample_spend.csv", f, "text/csv")})
    assert r.status_code == 200
    body = r.json()
    assert body["rows_loaded"] > 0
    assert 0 < body["quality"]["score"] <= 100

    k = client.get("/kpis").json()
    assert k["transactions"] == body["rows_loaded"]
    assert k["total_spend"] > 0
    assert len(k["spend_by_category"]) >= 1
    assert len(client.get("/runs").json()) == 1


def test_rejects_non_csv(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    r = client.post("/ingest", files={"file": ("notes.txt", b"hello", "text/plain")})
    assert r.status_code == 400
