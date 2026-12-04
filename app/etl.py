"""ETL engine: extract spend CSVs, clean them, score quality, load into DuckDB."""
from __future__ import annotations

import io
from datetime import datetime, timezone

import duckdb
import pandas as pd

from app import quality

TABLE = "spend_transactions"
RUNS = "etl_runs"


SUPPORTED = (".csv", ".xlsx")


def extract(source: str | bytes | io.IOBase, fmt: str | None = None) -> pd.DataFrame:
    """Read spend data from a path, raw bytes or a file object.

    fmt is "csv" or "xlsx". When it is not given, it is taken from the file
    extension, and raw bytes are treated as CSV.
    """
    if fmt is None:
        fmt = "xlsx" if isinstance(source, str) and source.lower().endswith(".xlsx") else "csv"
    if isinstance(source, bytes):
        source = io.BytesIO(source)
    if fmt == "xlsx":
        return pd.read_excel(source, engine="openpyxl")
    return pd.read_csv(source)


def transform(df: pd.DataFrame) -> pd.DataFrame:
    """Standardize column names, types and text; drop unusable rows and duplicates."""
    df = df.copy()
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    df["transaction_date"] = pd.to_datetime(df["transaction_date"], errors="coerce")
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
    for col in ("vendor", "category"):
        df[col] = df[col].astype("string").str.strip().str.title()
    df = df.dropna(subset=["transaction_date", "amount"])
    df = df[df["amount"] > 0]
    df = df.drop_duplicates()
    df["category"] = df["category"].fillna("Uncategorized")
    return df.reset_index(drop=True)


def _run(con: duckdb.DuckDBPyConnection, sql: str, params=None) -> list:
    """Execute a statement and fully consume its result (required by DuckDB 2.x)."""
    return con.execute(sql, params).fetchall() if params is not None else con.execute(sql).fetchall()


def init_db(con: duckdb.DuckDBPyConnection) -> None:
    _run(con, 
        f"""CREATE TABLE IF NOT EXISTS {TABLE} (
            transaction_date DATE, vendor VARCHAR, category VARCHAR,
            amount DOUBLE, run_id INTEGER)"""
    )
    _run(con, 
        f"""CREATE TABLE IF NOT EXISTS {RUNS} (
            run_id INTEGER, started_at TIMESTAMP, source VARCHAR,
            rows_in INTEGER, rows_loaded INTEGER, quality_score DOUBLE)"""
    )


def load(con: duckdb.DuckDBPyConnection, df: pd.DataFrame, run_id: int) -> int:
    staged = df[["transaction_date", "vendor", "category", "amount"]].copy()
    staged["run_id"] = run_id
    con.register("staged", staged)
    _run(con, f"INSERT INTO {TABLE} SELECT * FROM staged")
    con.unregister("staged")
    return len(staged)


def run_pipeline(con: duckdb.DuckDBPyConnection, source, source_name: str = "upload", fmt: str | None = None) -> dict:
    """Run extract, quality scoring, transform and load. Records lineage in etl_runs."""
    init_db(con)
    if fmt is None and source_name.lower().endswith(".xlsx"):
        fmt = "xlsx"
    raw = extract(source, fmt)
    raw.columns = [c.strip().lower().replace(" ", "_") for c in raw.columns]
    missing = [c for c in quality.REQUIRED_COLUMNS if c not in raw.columns]
    if missing:
        raise KeyError(", ".join(missing))
    q = quality.score(raw)
    clean = transform(raw)
    run_id = _run(con, f"SELECT COALESCE(MAX(run_id), 0) + 1 FROM {RUNS}")[0][0]
    loaded = load(con, clean, run_id)
    _run(
        con,
        f"INSERT INTO {RUNS} VALUES (?, ?, ?, ?, ?, ?)",
        [run_id, datetime.now(timezone.utc).replace(tzinfo=None), source_name, len(raw), loaded, q["score"]],
    )
    return {"run_id": run_id, "rows_in": len(raw), "rows_loaded": loaded, "quality": q}
