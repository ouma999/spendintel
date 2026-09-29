"""Data quality profiling and scoring for spend data."""
from __future__ import annotations

import pandas as pd

REQUIRED_COLUMNS = ["transaction_date", "vendor", "category", "amount"]


def profile(df: pd.DataFrame) -> dict:
    """Return per column profile: null share, distinct count, dtype."""
    out = {}
    for col in df.columns:
        s = df[col]
        out[col] = {
            "dtype": str(s.dtype),
            "null_pct": round(float(s.isna().mean()) * 100, 2),
            "distinct": int(s.nunique(dropna=True)),
        }
    return out


def score(df: pd.DataFrame) -> dict:
    """Score a dataset from 0 to 100 on completeness, validity and uniqueness.

    completeness: share of required cells that are not null
    validity: share of rows with a parseable date and a positive amount
    uniqueness: share of rows that are not exact duplicates
    """
    if df.empty:
        return {"score": 0.0, "completeness": 0.0, "validity": 0.0, "uniqueness": 0.0, "rows": 0}

    present = [c for c in REQUIRED_COLUMNS if c in df.columns]
    missing_cols = len(REQUIRED_COLUMNS) - len(present)
    cells = len(df) * len(REQUIRED_COLUMNS)
    non_null = int(df[present].notna().sum().sum()) if present else 0
    completeness = non_null / cells

    empty = pd.Series(index=df.index, dtype="float64")
    dates = pd.to_datetime(df["transaction_date"], errors="coerce") if "transaction_date" in df else empty
    amounts = pd.to_numeric(df["amount"], errors="coerce") if "amount" in df else empty
    valid = dates.notna() & amounts.notna() & (amounts > 0)
    validity = float(valid.mean())

    uniqueness = 1 - float(df.duplicated().mean())

    total = 100 * (0.4 * completeness + 0.4 * validity + 0.2 * uniqueness)
    return {
        "score": round(total, 1),
        "completeness": round(completeness * 100, 1),
        "validity": round(validity * 100, 1),
        "uniqueness": round(uniqueness * 100, 1),
        "rows": int(len(df)),
        "missing_required_columns": missing_cols,
    }
