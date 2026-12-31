"""Return and risk measures, and the deck-number check. Pure functions."""
from __future__ import annotations

from decimal import Decimal

import numpy as np
import pandas as pd


def metrics(px: pd.Series, rf: float, days_per_year: int) -> dict:
    """Total and annualized return, annualized volatility, maximum drawdown and Sharpe ratio from daily closes."""
    r = px.pct_change().dropna()
    days = (px.index[-1] - px.index[0]).days
    total = px.iloc[-1] / px.iloc[0] - 1
    ann = (1 + total) ** (days_per_year / days) - 1
    vol = r.std() * np.sqrt(days_per_year)
    dd = px / px.cummax() - 1
    return {"start": px.index[0].date().isoformat(), "end": px.index[-1].date().isoformat(), "n": int(len(px)),
            "total": float(total), "ann": float(ann), "vol": float(vol), "mdd": float(dd.min()),
            "mdd_date": dd.idxmin().date().isoformat(), "sharpe": float((ann - rf) / vol)}


def beta(a: pd.Series, b: pd.Series) -> float:
    return float(a.cov(b) / b.var())


def bootstrap_beta(a: pd.Series, b: pd.Series, n: int, seed: int, block: int = 1) -> np.ndarray:
    """Paired bootstrap of daily returns; block > 1 resamples consecutive runs (moving blocks)."""
    rng = np.random.default_rng(seed)
    x, y = a.to_numpy(), b.to_numpy()
    T = len(x)
    out = np.empty(n)
    for i in range(n):
        starts = rng.integers(0, T - block + 1, size=int(np.ceil(T / block)))
        idx = (starts[:, None] + np.arange(block)).ravel()[:T]
        xs, ys = x[idx], y[idx]
        out[i] = np.cov(xs, ys)[0, 1] / ys.var(ddof=1)
    return out


def half_unit(deck: str) -> float:
    return 0.5 * 10.0 ** Decimal(deck.replace(",", "")).as_tuple().exponent


def verdict(deck: str, value: float, eps: float = 1e-9) -> str:
    return "matches" if abs(float(deck) - value) <= half_unit(deck) + eps else "differs"
