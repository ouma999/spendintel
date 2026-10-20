"""Anomaly detection: flag unusual transactions with a reason for each flag."""
from __future__ import annotations

import numpy as np
import pandas as pd

Z_THRESHOLD = 3.5  # standard cutoff for the modified z score
MIN_REL_DEVIATION = 0.5  # also require 50% away from the typical amount, so steady vendors are not flagged for small changes


def robust_z(values: pd.Series) -> pd.Series:
    """Modified z score using the median and median absolute deviation (MAD).

    Unlike the mean and standard deviation, the median and MAD are not pulled
    by the outliers we are trying to find.
    """
    med = values.median()
    mad = (values - med).abs().median()
    if mad == 0 or np.isnan(mad):
        return pd.Series(0.0, index=values.index)
    return 0.6745 * (values - med) / mad


def detect(df: pd.DataFrame, min_group: int = 5) -> list[dict]:
    """Flag transactions that are extreme for their vendor or, for small vendors, their category.

    Also flags exact duplicate payments (same vendor, date and amount).
    """
    if df.empty:
        return []
    df = df.copy().reset_index(drop=True)
    df["z"] = 0.0
    df["basis"] = ""
    df["typical"] = np.nan
    for key in ("vendor", "category"):
        for _, grp in df.groupby(key):
            todo = grp.index[df.loc[grp.index, "basis"] == ""]
            if len(grp) < min_group or len(todo) == 0:
                continue
            z = robust_z(np.log1p(grp["amount"]))  # spend is right skewed, so score on a log scale
            df.loc[todo, "z"] = z.loc[todo].values
            df.loc[todo, "basis"] = key
            df.loc[todo, "typical"] = grp["amount"].median()
    flags = []
    for i, r in df.iterrows():
        rel = abs(r["amount"] - r["typical"]) / r["typical"] if r["typical"] else 0
        if abs(r["z"]) >= Z_THRESHOLD and rel >= MIN_REL_DEVIATION:
            flags.append({
                "transaction_date": str(pd.to_datetime(r["transaction_date"]).date()),
                "vendor": r["vendor"], "category": r["category"],
                "amount": round(float(r["amount"]), 2),
                "score": round(float(r["z"]), 2),
                "typical_amount": round(float(r["typical"]), 2),
                "reason": f"Amount is unusually {'high' if r['z'] > 0 else 'low'} for this {r['basis']}",
            })
    dup = df[df.duplicated(subset=["transaction_date", "vendor", "amount"], keep="first")]
    for _, r in dup.iterrows():
        flags.append({
            "transaction_date": str(pd.to_datetime(r["transaction_date"]).date()),
            "vendor": r["vendor"], "category": r["category"],
            "amount": round(float(r["amount"]), 2), "score": None,
            "reason": "Possible duplicate payment (same vendor, date and amount)",
        })
    return sorted(flags, key=lambda f: abs(f["score"] or 0), reverse=True)
