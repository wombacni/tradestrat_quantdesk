# ruff: noqa: E501
"""Shared bits of the second-look round. Every loader cuts at the end of development before anything is computed."""

import csv
import datetime as dt
import os
import sys
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "2")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SEARCH = HERE.parent
STORE = Path(os.environ["QUANTDESK_STORE"])
EXT = STORE / "ext"
CUT = pd.Timestamp("2021-12-31")  # stocks and funds
COIN_CUT = pd.Timestamp("2024-12-31")
OUT = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/second_looks")
sys.path[:0] = [str(ROOT), str(HERE)]


def log(idea, variant, period, figure):
    path = HERE / "trials.csv"
    new = not path.exists()
    with path.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["idea", "variant", "period", "figure", "date"])
        w.writerow([idea, variant, period, figure, dt.date.today().isoformat()])
    print(f"{idea} | {variant} | {period} | {figure}", flush=True)


def tstat(x, lags=0):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    e = x - x.mean()
    v = e @ e
    for k in range(1, lags + 1):
        v += 2 * (1 - k / (lags + 1)) * (e[k:] @ e[:-k])
    return x.mean() / (np.sqrt(v) / len(x))


def ols(y, X, lags=0):
    """Coefficients and Newey-West t; the first is the constant."""
    X = np.column_stack([np.ones(len(y)), X])
    y = np.asarray(y, float)
    inv = np.linalg.inv(X.T @ X)
    b = inv @ X.T @ y
    u = X * (y - X @ b)[:, None]
    s = u.T @ u
    for k in range(1, lags + 1):
        g = u[k:].T @ u[:-k]
        s += (1 - k / (lags + 1)) * (g + g.T)
    return b, b / np.sqrt(np.diag(inv @ s @ inv))


def line(r, rf=None, n=252):
    r = r.dropna()
    v = (1 + r).cumprod()
    ex = r if rf is None else r - rf.reindex(r.index)
    return {
        "ret": v.iloc[-1] ** (n / len(r)) - 1,
        "vol": r.std() * n**0.5,
        "sr": ex.mean() / ex.std() * n**0.5,
        "dd": (v / v.cummax().clip(lower=1) - 1).min(),
    }


def fmt(s):
    return f"{s['ret']:.1%} vol {s['vol']:.1%} SR {s['sr']:.2f} loss {s['dd']:.0%}"


def funds(tickers):
    d = pd.read_parquet(
        EXT / "etf_daily/clean/daily.parquet",
        columns=["ticker", "adj_close"],
        filters=[("ticker", "in", list(tickers)), ("date", "<=", CUT)],
    ).reset_index()
    p = d.pivot(index="date", columns="ticker", values="adj_close").sort_index()
    assert p.index[-1] <= CUT
    return p


def french(name):
    d = pd.read_parquet(EXT / f"french/clean/{name}.parquet").reset_index()
    d = d[d["date"] <= CUT]
    return d.pivot_table(index="date", columns="series", values="value")


def bills(cal):
    f = french("f-f_research_data_factors_daily__factors_daily")["RF"]
    return f.reindex(f.index.union(cal)).ffill().reindex(cal)
