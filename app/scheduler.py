"""Scheduled ETL: load new CSV or Excel files dropped into an inbox folder.

Run once:          python -m app.scheduler --once
Run every N secs:  python -m app.scheduler --interval 300

Each file is validated, loaded, and moved to data/processed (or data/failed).
Rows that fail validation are written to data/reports/<file>_rejected.csv.
"""
from __future__ import annotations

import argparse
import shutil
import time
from pathlib import Path

import duckdb
import pandas as pd

from app import etl

INBOX = Path("data/inbox")
PROCESSED = Path("data/processed")
FAILED = Path("data/failed")
REPORTS = Path("data/reports")


def rejected_rows(raw: pd.DataFrame) -> pd.DataFrame:
    """Rows that the transform step will drop, with the reason for each."""
    df = raw.copy()
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    dates = pd.to_datetime(df["transaction_date"], errors="coerce")
    amounts = pd.to_numeric(df["amount"], errors="coerce")
    reason = pd.Series("", index=df.index, dtype="object")
    reason[dates.isna()] = "Invalid or missing date"
    reason[(reason == "") & amounts.isna()] = "Invalid or missing amount"
    reason[(reason == "") & (amounts <= 0)] = "Amount is zero or negative"
    reason[(reason == "") & df.duplicated()] = "Duplicate row"
    out = df[reason != ""].copy()
    out["reason"] = reason[reason != ""]
    return out


def process_file(con: duckdb.DuckDBPyConnection, path: Path) -> dict:
    for d in (PROCESSED, FAILED, REPORTS):
        d.mkdir(parents=True, exist_ok=True)
    try:
        raw = etl.extract(str(path))
        rej = rejected_rows(raw)
        if not rej.empty:
            rej.to_csv(REPORTS / f"{path.stem}_rejected.csv", index=False)
        result = etl.run_pipeline(con, str(path), source_name=path.name)
        result["rejected"] = int(len(rej))
        shutil.move(str(path), PROCESSED / path.name)
        return result
    except Exception as exc:  # keep the scheduler running on a bad file
        shutil.move(str(path), FAILED / path.name)
        return {"file": path.name, "error": str(exc)}


def run_once(db_path: str = "data/spendintel.duckdb") -> list[dict]:
    INBOX.mkdir(parents=True, exist_ok=True)
    files = sorted(f for f in INBOX.iterdir() if f.suffix.lower() in etl.SUPPORTED)
    if not files:
        return []
    con = duckdb.connect(db_path)
    try:
        return [process_file(con, f) for f in files]
    finally:
        con.close()


def main() -> None:
    ap = argparse.ArgumentParser(description="SpendIntel scheduled ETL")
    ap.add_argument("--once", action="store_true", help="process the inbox once and exit")
    ap.add_argument("--interval", type=int, default=300, help="seconds between runs")
    args = ap.parse_args()
    while True:
        for r in run_once():
            print(r)
        if args.once:
            break
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
