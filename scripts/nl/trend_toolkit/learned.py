# ruff: noqa: E501
"""Family 11: one learned classifier, built the careful way: past only, a gap before each refit."""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

from .common import ewma_vol, excess, latch, result
from .reversal import nearness


def readings(d) -> pd.DataFrame:
    """Eight readings known at the close of the day."""
    r, c = excess(d), d["close"]
    v = ewma_vol(r, span=60)
    x = {f"ret{n}": r.rolling(n).sum() / (v * n**0.5) for n in (5, 21, 63, 252)}
    x["near"] = nearness(d) - 1
    fast = ewma_vol(r, halflife=5)
    x["shock"] = np.log(fast / v)
    x["level"] = np.log(v / v.expanding(252).median())
    x["mean200"] = np.log(c / c.rolling(200).mean()) / (v * 200**0.5)
    return pd.DataFrame(x).clip(-6, 6)


def logit(d, start=1260, refit=252, ahead=21, C=0.1, out=0.10, back=0.05):
    from sklearn.linear_model import LogisticRegression

    x = readings(d)
    fwd = excess(d).rolling(ahead).sum().shift(-ahead)  # used only for days at least ahead + 2 back
    good = x.notna().all(axis=1).to_numpy()
    p, base = np.full(len(d), np.nan), np.full(len(d), np.nan)
    v, y = x.to_numpy(), (fwd < 0).to_numpy()
    for t in range(start, len(d), refit):
        row = np.flatnonzero(good[: t - ahead - 2])
        if len(row) < 504 or y[row].min() == y[row].max():
            continue
        m, s = v[row].mean(0), v[row].std(0) + 1e-9
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            fit = LogisticRegression(C=C / 21, max_iter=500).fit((v[row] - m) / s, y[row])
        now = np.arange(t, min(t + refit, len(d)))
        now = now[good[now]]
        p[now] = fit.predict_proba((v[now] - m) / s)[:, 1]
        base[t : t + refit] = y[row].mean()
    gap = pd.Series(p - base, d.index)
    return result(latch(gap < back, gap > out), pd.Series(p, d.index))
