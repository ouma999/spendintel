"""Monthly spend forecasting with Holt's linear exponential smoothing."""
from __future__ import annotations

import numpy as np
import pandas as pd


def monthly_series(df: pd.DataFrame, category: str | None = None) -> pd.Series:
    d = df if category is None else df[df["category"] == category]
    if d.empty:
        return pd.Series(dtype=float)
    s = (d.assign(month=pd.to_datetime(d["transaction_date"]).dt.to_period("M"))
          .groupby("month")["amount"].sum().sort_index())
    full = pd.period_range(s.index.min(), s.index.max(), freq="M")
    return s.reindex(full, fill_value=0.0)


def holt(y: np.ndarray, alpha: float = 0.5, beta: float = 0.2, horizon: int = 3) -> np.ndarray:
    """Holt's method: a smoothed level plus a smoothed trend, projected forward."""
    level, trend = y[0], (y[1] - y[0]) if len(y) > 1 else 0.0
    for t in range(1, len(y)):
        prev_level = level
        level = alpha * y[t] + (1 - alpha) * (level + trend)
        trend = beta * (level - prev_level) + (1 - beta) * trend
    return np.array([max(level + (h + 1) * trend, 0.0) for h in range(horizon)])


def mape(actual: np.ndarray, pred: np.ndarray) -> float | None:
    mask = actual != 0
    if not mask.any():
        return None
    return float(np.mean(np.abs((actual[mask] - pred[mask]) / actual[mask])) * 100)


def fit_params(y: np.ndarray) -> tuple[float, float]:
    """Pick alpha and beta by one step ahead error on the history (small grid search)."""
    best, best_err = (0.5, 0.2), np.inf
    if len(y) < 4:
        return best
    for a in (0.2, 0.4, 0.6, 0.8):
        for b in (0.1, 0.2, 0.4):
            errs = [abs(y[t] - holt(y[:t], a, b, 1)[0]) for t in range(3, len(y))]
            err = float(np.mean(errs))
            if err < best_err:
                best, best_err = (a, b), err
    return best


def forecast(df: pd.DataFrame, category: str | None = None, horizon: int = 3, holdout: int = 3) -> dict:
    """Forecast the next `horizon` months and report holdout MAPE on the last `holdout` months."""
    s = monthly_series(df, category)
    if len(s) < 4:
        return {"category": category or "All", "error": "Need at least 4 months of data"}
    y = s.values.astype(float)
    result = {"category": category or "All", "history": [
        {"month": str(m), "total": round(float(v), 2)} for m, v in s.items()]}
    if len(y) > holdout + 3:
        a, b = fit_params(y[:-holdout])
        pred = holt(y[:-holdout], a, b, holdout)
        err = mape(y[-holdout:], pred)
        result["holdout_mape_pct"] = round(err, 1) if err is not None else None
    a, b = fit_params(y)
    fc = holt(y, a, b, horizon)
    last = s.index[-1]
    result["alpha"], result["beta"] = a, b
    result["forecast"] = [{"month": str(last + h + 1), "total": round(float(v), 2)}
                          for h, v in enumerate(fc)]
    return result
