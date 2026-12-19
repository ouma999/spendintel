"""SpendIntel API."""
from __future__ import annotations

import hmac
import os
from pathlib import Path
from typing import Optional

import duckdb
import pandas as pd
from fastapi import Depends, FastAPI, File, Header, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse

from app import anomaly, etl, forecast, stats

DB_PATH = os.getenv("SPENDINTEL_DB", "data/spendintel.duckdb")
BUDGET_PATH = os.getenv("SPENDINTEL_BUDGET", "data/sample_budget.csv")
MAX_UPLOAD_BYTES = int(os.getenv("SPENDINTEL_MAX_UPLOAD_MB", "20")) * 1024 * 1024
STATIC = Path(__file__).parent / "static"

app = FastAPI(title="SpendIntel", version="0.6.0")


def require_api_key(x_api_key: Optional[str] = Header(default=None)) -> None:
    """Protect write endpoints when SPENDINTEL_API_KEY is set.

    Read endpoints stay open so the dashboard works; loading data needs the key.
    The comparison is constant time so the key cannot be guessed by timing.
    """
    expected = os.getenv("SPENDINTEL_API_KEY")
    if not expected:
        return
    if not x_api_key or not hmac.compare_digest(x_api_key.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="Missing or invalid API key")


def get_con() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(DB_PATH)
    etl.init_db(con)
    return con


def spend() -> pd.DataFrame:
    con = get_con()
    try:
        return stats.load_spend(con)
    finally:
        con.close()


@app.get("/", include_in_schema=False)
def dashboard() -> FileResponse:
    return FileResponse(STATIC / "index.html")


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "version": app.version}


@app.post("/ingest", dependencies=[Depends(require_api_key)])
async def ingest(file: UploadFile = File(...)) -> dict:
    if not file.filename or not file.filename.lower().endswith(etl.SUPPORTED):
        raise HTTPException(status_code=400, detail="Only CSV and Excel (.xlsx) files are supported")
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File is larger than the upload limit")
    if not data.strip():
        raise HTTPException(status_code=400, detail="File is empty")
    con = get_con()
    try:
        return etl.run_pipeline(con, data, source_name=Path(file.filename).name)
    except KeyError as exc:
        raise HTTPException(status_code=422, detail=f"Missing required column: {exc}") from exc
    except (ValueError, pd.errors.ParserError, OSError) as exc:
        raise HTTPException(status_code=422, detail="File could not be read as CSV or Excel") from exc
    finally:
        con.close()


@app.get("/kpis")
def kpis() -> dict:
    df = spend()
    by_cat = stats.descriptive(df, "category")
    return {
        "total_spend": round(float(df["amount"].sum()), 2) if not df.empty else 0.0,
        "transactions": int(len(df)),
        "vendors": int(df["vendor"].nunique()) if not df.empty else 0,
        "spend_by_category": [{"category": r["category"], "spend": r["total"]} for r in by_cat],
    }


@app.get("/stats")
def get_stats(by: str = Query("category", pattern="^(category|vendor)$")) -> dict:
    df = spend()
    return {"descriptive": stats.descriptive(df, by), "monthly_trend": stats.monthly_trend(df)}


@app.get("/variance")
def variance() -> list[dict]:
    if not Path(BUDGET_PATH).exists():
        raise HTTPException(status_code=404, detail="Budget file not found")
    return stats.budget_variance(spend(), pd.read_csv(BUDGET_PATH))


@app.get("/anomalies")
def anomalies() -> list[dict]:
    return anomaly.detect(spend())


@app.get("/forecast")
def get_forecast(category: Optional[str] = None, horizon: int = Query(3, ge=1, le=12)) -> dict:
    return forecast.forecast(spend(), category=category, horizon=horizon)


@app.get("/runs")
def runs() -> list[dict]:
    con = get_con()
    try:
        rows = con.execute(f"SELECT * FROM {etl.RUNS} ORDER BY run_id").fetchall()
        cols = ["run_id", "started_at", "source", "rows_in", "rows_loaded", "quality_score"]
        return [dict(zip(cols, [str(v) if i == 1 else v for i, v in enumerate(r)])) for r in rows]
    finally:
        con.close()
