"""SpendIntel API."""
from __future__ import annotations

import os

import duckdb
from fastapi import FastAPI, File, HTTPException, UploadFile

from app import etl

DB_PATH = os.getenv("SPENDINTEL_DB", "data/spendintel.duckdb")

app = FastAPI(title="SpendIntel", version="0.1.0")


def get_con() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(DB_PATH)
    etl.init_db(con)
    return con


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "version": app.version}


@app.post("/ingest")
async def ingest(file: UploadFile = File(...)) -> dict:
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported")
    data = await file.read()
    con = get_con()
    try:
        return etl.run_pipeline(con, data, source_name=file.filename)
    except KeyError as exc:
        raise HTTPException(status_code=422, detail=f"Missing required column: {exc}") from exc
    finally:
        con.close()


@app.get("/kpis")
def kpis() -> dict:
    con = get_con()
    try:
        total, count, vendors = con.execute(
            f"SELECT COALESCE(SUM(amount),0), COUNT(*), COUNT(DISTINCT vendor) FROM {etl.TABLE}"
        ).fetchall()[0]
        by_cat = con.execute(
            f"SELECT category, ROUND(SUM(amount),2) AS spend FROM {etl.TABLE} "
            "GROUP BY category ORDER BY spend DESC"
        ).fetchall()
        return {
            "total_spend": round(total, 2),
            "transactions": count,
            "vendors": vendors,
            "spend_by_category": [{"category": c, "spend": s} for c, s in by_cat],
        }
    finally:
        con.close()


@app.get("/runs")
def runs() -> list[dict]:
    con = get_con()
    try:
        rows = con.execute(f"SELECT * FROM {etl.RUNS} ORDER BY run_id").fetchall()
        cols = ["run_id", "started_at", "source", "rows_in", "rows_loaded", "quality_score"]
        return [dict(zip(cols, [str(v) if i == 1 else v for i, v in enumerate(r)])) for r in rows]
    finally:
        con.close()
