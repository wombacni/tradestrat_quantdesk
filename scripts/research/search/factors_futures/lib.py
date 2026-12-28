# ruff: noqa: E501
"""Shared helpers of the area factors_futures. Every series is cut at CUT before anything is computed."""

import csv
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "scripts/nl/data"))
import loaders_factors as F  # noqa: E402
import loaders_xasset as X  # noqa: E402, F401  (used by the other scripts)

CUT = pd.Timestamp("2021-12-31")
SCRATCH = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/factors_futures")
STORE = Path(os.environ["QUANTDESK_STORE"])


def log(idea, variant, period, figure):
    """One row per look. A rerun replaces the row of the same (idea, variant, period)."""
    path = HERE / "trials.csv"
    rows = []
    if path.exists():
        with path.open() as f:
            rows = [r for r in csv.reader(f)][1:]
    rows = [r for r in rows if r[:3] != [idea, variant, period]]
    rows.append([idea, variant, period, figure, "2026-12-27"])
    with path.open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["idea", "variant", "period", "figure", "date"])
        w.writerows(rows)


def held(signal_fn, daily, freq):
    """Positions per day. Decided on the last trading day of each period (``freq`` 'M' or 'W-WED') from data
    through the day before it, traded at that close, earning from the next day on (lag 1)."""
    days = daily.index
    last = pd.Series(days, index=days).groupby(days.to_period(freq)).max()
    sig = signal_fn()
    w = sig.shift(1).reindex(pd.DatetimeIndex(last.values))
    return w.reindex(days).ffill().shift(1)


def past(daily, n):
    """Return over the past n trading days (compounded)."""
    return np.expm1(np.log1p(daily).rolling(n, min_periods=n).sum())


def monthly(r):
    r = r.dropna()
    return (1 + r).groupby(r.index.to_period("M")).prod() - 1


def stats(r, ppy=252):
    r = r.dropna()
    v = (1 + r).cumprod()
    return {"ret": v.iloc[-1] ** (ppy / len(r)) - 1, "vol": r.std() * ppy**0.5,
            "sr": r.mean() / r.std() * ppy**0.5, "dd": (v / v.cummax().clip(lower=1) - 1).min()}


def nw_alpha(y, x, lags=6):
    """Alpha a year, beta and Newey-West t of the alpha, on monthly returns."""
    d = pd.concat([y, x], axis=1, sort=True).dropna()
    yv, xv = d.iloc[:, 0].to_numpy(), d.iloc[:, 1:].to_numpy()
    z = np.column_stack([np.ones(len(d)), xv])
    b = np.linalg.lstsq(z, yv, rcond=None)[0]
    u = z * (yv - z @ b)[:, None]
    s = u.T @ u
    for k in range(1, lags + 1):
        g = u[k:].T @ u[:-k]
        s += (1 - k / (lags + 1)) * (g + g.T)
    inv = np.linalg.inv(z.T @ z)
    cov = inv @ s @ inv
    return b[0] * 12, b[1], b[0] / cov[0, 0] ** 0.5


def line(r, bench):
    """Figures of r and of r against bench (same days), alpha from monthly returns."""
    d = pd.concat([r, bench], axis=1, sort=True).dropna()
    a, b = stats(d.iloc[:, 0]), stats(d.iloc[:, 1])
    al, beta, t = nw_alpha(monthly(d.iloc[:, 0]), monthly(d.iloc[:, 1]))
    return {**a, "b_ret": b["ret"], "b_vol": b["vol"], "b_sr": b["sr"], "b_dd": b["dd"],
            "alpha": al, "beta": beta, "t": t}


def fmt(x):
    return (f"ret {x['ret']:.1%} vol {x['vol']:.1%} SR {x['sr']:.2f} dd {x['dd']:.0%} | bench {x['b_ret']:.1%} "
            f"SR {x['b_sr']:.2f} dd {x['b_dd']:.0%} | alpha {x['alpha']:.1%} beta {x['beta']:.2f} t {x['t']:.1f}")


def report(idea, variant, r, bench, periods):
    for name, (a, b) in periods.items():
        d = pd.concat([r, bench], axis=1, sort=True).loc[a:b].dropna()
        if len(d) < 200:
            continue
        x = line(d.iloc[:, 0], d.iloc[:, 1])
        print(f"{idea} {variant} {name}: {fmt(x)}")
        log(idea, variant, name, fmt(x))


def jkp(table, **kw):
    return F.load_jkp(table, end=str(CUT.date()), **kw)


def french(name, table=None):
    d = F.load_french(name, table)
    return d.loc[:CUT]


def rf_daily():
    return F.french_us_factors("daily", "ff3")["rf"].loc[:CUT]
