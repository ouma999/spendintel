"""Statistical analysis engine: descriptive statistics, monthly trend, budget variance."""
from __future__ import annotations

import duckdb
import pandas as pd

from app import etl


def load_spend(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    etl.init_db(con)
    return con.execute(
        f"SELECT transaction_date, vendor, category, amount FROM {etl.TABLE}"
    ).df()


def descriptive(df: pd.DataFrame, by: str = "category") -> list[dict]:
    """Count, total, mean, median, standard deviation, min and max of spend per group."""
    if df.empty:
        return []
    g = df.groupby(by)["amount"].agg(["count", "sum", "mean", "median", "std", "min", "max"])
    g = g.fillna(0).round(2).sort_values("sum", ascending=False)
    g = g.rename(columns={"sum": "total"})
    return [{by: k, **{c: float(v) if c != "count" else int(v) for c, v in row.items()}}
            for k, row in g.iterrows()]


def monthly_trend(df: pd.DataFrame) -> list[dict]:
    """Total spend per month with month over month change in dollars and percent."""
    if df.empty:
        return []
    m = (df.assign(month=pd.to_datetime(df["transaction_date"]).dt.to_period("M"))
           .groupby("month")["amount"].sum().sort_index())
    out = []
    prev = None
    for month, total in m.items():
        change = None if prev is None else round(total - prev, 2)
        pct = None if prev in (None, 0) else round((total - prev) / prev * 100, 1)
        out.append({"month": str(month), "total": round(float(total), 2),
                    "mom_change": change, "mom_change_pct": pct})
        prev = total
    return out


def budget_variance(df: pd.DataFrame, budget: pd.DataFrame, months: int | None = None) -> list[dict]:
    """Actual vs prorated annual budget per category.

    The annual budget is prorated by the number of months covered by the data,
    so a partial year is compared fairly. Positive variance means overspend.
    """
    if df.empty:
        return []
    budget = budget.copy()
    budget.columns = [c.strip().lower() for c in budget.columns]
    budget["category"] = budget["category"].str.strip().str.title()
    if months is None:
        months = pd.to_datetime(df["transaction_date"]).dt.to_period("M").nunique()
    actual = df.groupby("category")["amount"].sum()
    rows = []
    for _, b in budget.iterrows():
        cat = b["category"]
        budget_to_date = float(b["annual_budget"]) * months / 12
        act = float(actual.get(cat, 0.0))
        var = act - budget_to_date
        rows.append({
            "category": cat,
            "actual": round(act, 2),
            "budget_to_date": round(budget_to_date, 2),
            "variance": round(var, 2),
            "variance_pct": round(var / budget_to_date * 100, 1) if budget_to_date else None,
            "status": "Over budget" if var > 0 else "Within budget",
        })
    return sorted(rows, key=lambda r: r["variance"], reverse=True)
