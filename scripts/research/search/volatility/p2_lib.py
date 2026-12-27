# ruff: noqa: E501
"""Second pass of VO03 (see p2_plan.yaml): the cover on real VX contracts, books and measures.

All prices are cut at 2021-12-31 while reading. Weights are targets at the close of a day and earn from the next one.
"""

import csv
import datetime as dt
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "scripts/nl/data"))
import lib as v  # noqa: E402
import loaders_vol as lv  # noqa: E402

CUT = v.CUT
CAL = {"trading_days", "monthly_expiries"}  # dates only


def _read(dataset, name):
    p = v.EXT / dataset / "clean" / f"{name}.parquet"
    if name in CAL:
        return pd.read_parquet(p)
    key = {"contracts": "trade_date"}[name]
    d = pd.read_parquet(p, filters=[(key, "<=", CUT)])
    d = d.set_index(key) if key in d.columns else d
    assert d.index.max() <= CUT
    return d


lv.read_clean = _read

R = v.funds()
X = v.indices(R.index)
RF = v.rf(R.index)
SPY = R.SPY
DAYS = R.index


def curve():
    """Settles on the SPY calendar (day x expiry) and dollar shares of the two contracts, set at the close."""
    m = lv.vx_price_matrix()
    cal, exp = lv.vx_calendar()
    w = lv.roll_weights(cal, exp, 1, 2)
    w = w[(w.index >= m.index[0]) & (w.index <= CUT)]
    k = pd.DataFrame(0.0, index=w.index, columns=m.columns)
    m1, m2 = {}, {}
    for t, x in w.iterrows():
        a = m.at[t, x.e1] if x.e1 in m and t in m.index else np.nan
        b = m.at[t, x.e2] if x.e2 in m and t in m.index else np.nan
        m1[t], m2[t] = a, b
        p, q = (x.w1 * a if x.w1 > 0 else 0.0), x.w2 * b
        k.loc[t] = 0.0
        if np.isnan(p + q):
            k.loc[t] = np.nan
            continue
        if x.w1 > 0:
            k.at[t, x.e1] = p / (p + q)
        k.at[t, x.e2] = q / (p + q)
    f = pd.DataFrame({"m1": m1, "m2": m2})
    return m.reindex(DAYS), k.reindex(DAYS), f.reindex(DAYS)


M, K, F = curve()
FR = M.pct_change(fill_method=None)
COVER = (K.shift() * FR).sum(axis=1).where(K.shift().notna().all(axis=1))  # futures only, gross
TICK = 0.0525


def signal(line=1.0, delay=0):
    """1 on the days whose return the cover earns; decided two closes earlier (three with delay=1)."""
    on = (X.VIX / X.VIX3M > line).astype(float)
    return on.shift(1 + delay).fillna(0.0)  # target at the close of that day; earns the day after


def signal_futures():
    return (F.m1 / F.m2 > 1).astype(float).shift(1).fillna(0.0)


def gate():
    """Turning-point filter on SPY, quarters on sessions 5, 10, 15 and the last (as portfolio/stagger.py, S1)."""
    lev = (1 + SPY.fillna(0)).cumprod()
    s = 1.0 - ((lev / lev.shift(252) < 1) & (lev / lev.shift(21) < 1)).astype(float)
    per = DAYS.to_period("M")
    n = pd.Series(1, DAYS).groupby(per).cumsum()
    last = pd.Series(np.append(per[1:] != per[:-1], False), DAYS)
    parts = [s.shift(1).where(n == k).ffill().fillna(1.0) for k in (5, 10, 15)]
    parts.append(s.shift(1).where(last).ffill().fillna(1.0))
    return sum(parts) / 4  # target at the close of the day


def book(stock, cover, start, end="2021-12-31", mult=1.0, reset=True, gross=False, spread=0.015):
    """Net daily returns. stock, cover: targets at the close (Series). Futures need no money; all of it but the stock
    earns bills. Costs on what is really traded: drift, reset and the daily roll. Returns r and the cover's own part."""
    i0 = DAYS.searchsorted(pd.Timestamp(start))
    i1 = DAYS.searchsorted(pd.Timestamp(end), side="right")
    st, cv = stock.to_numpy(float), cover.to_numpy(float)
    k, fr, m = K.to_numpy(), FR.to_numpy(), M.to_numpy()
    sp, rf = SPY.fillna(0).to_numpy(), RF.to_numpy()
    c = 0.0 if gross else mult
    hs, hk = st[i0 - 1], np.nan_to_num(cv[i0 - 1] * k[i0 - 1])
    out, part = [], []
    for i in range(i0, i1):
        pnl = np.nansum(hk * fr[i])
        r = hs * sp[i] + (1 - hs) * rf[i] - max(hs - 1, 0) * spread / 252 + pnl
        ds, dk = hs * (1 + sp[i]) / (1 + r), hk * (1 + np.nan_to_num(fr[i])) / (1 + r)
        size = cv[i]
        if not reset and cv[i] > 0 and hk.sum() > 0:
            size = dk.sum()
        nk = size * k[i] if size > 0 and not np.isnan(k[i]).any() else np.zeros(k.shape[1])
        ns = st[i]
        cs = abs(ns - ds) * 5e-4 * c
        tr = np.abs(nk - dk)
        ck = float(np.nansum(np.where(tr > 0, tr * TICK / np.where(m[i] > 0, m[i], np.nan), 0))) * c
        out.append(r - cs - ck)
        part.append(pnl - ck)
        hs, hk = ns, nk
    ix = DAYS[i0:i1]
    return pd.Series(out, ix), pd.Series(part, ix)


def fund_book(cover, start, mult=1.0):
    """The same with VIXY in place of the futures: 10 bp a side, funded."""
    w = pd.DataFrame({"SPY": 0.9, "VIXY": cover.shift(1)}, index=DAYS)
    return v.run(w, R[["SPY", "VIXY"]], RF, mult, start)


def growth(r):
    return float(np.exp(np.log1p(r).mean() * 252) - 1)


def dd(r):
    w = np.cumprod(1 + np.asarray(r))
    return w / np.maximum(np.maximum.accumulate(w), 1.0) - 1


def line(r):
    r = r.dropna()
    s = v.stats(r, RF)
    d = pd.Series(dd(r), r.index)
    top = (1 + r).cumprod().loc[: d.idxmin()].idxmax()
    mo = (1 + r).groupby(r.index.to_period("M")).prod() - 1
    return {
        "growth": s["cagr"],
        "vol": s["vol"],
        "sharpe": s["sr"],
        "loss": s["dd"],
        "loss_from": str(top.date()),
        "loss_to": s["dd_date"],
        "worst_month": float(mo.min()),
        "worst_month_date": str(mo.idxmin()),
    }


def month_boot(a, b, n=5000, seed=0):
    """Yearly log growth of a less b: point, 95% interval and share at or below zero, whole months resampled."""
    d = np.log1p(a) - np.log1p(b)
    g = d.groupby(d.index.to_period("M"))
    s, c = g.sum().to_numpy(), g.size().to_numpy()
    ix = np.random.default_rng(seed).integers(0, len(s), (n, len(s)))
    q = s[ix].sum(1) / c[ix].sum(1) * 252
    t = s.mean() / s.std(ddof=1) * len(s) ** 0.5
    lo, hi = np.quantile(q, [0.025, 0.975])
    return {"diff": float(d.mean() * 252), "lo": lo, "hi": hi, "p0": float((q <= 0).mean()), "t": t}


def owner(r, b, n=2000, block=63, seed=0):
    """As portfolio/practice.py: share of paired resamples that meet the owner's measure, and its two halves."""
    rng, T = np.random.default_rng(seed), len(r)
    x, y = np.log1p(r.to_numpy()), np.log1p(b.to_numpy())
    res = []
    for _ in range(n):
        new = rng.random(T) < 1 / block
        new[0] = True
        start = np.where(new, rng.integers(0, T, T), 0)
        last = np.maximum.accumulate(np.where(new, np.arange(T), 0))
        i = (start[last] + np.arange(T) - last) % T
        a, c = np.cumsum(x[i]), np.cumsum(y[i])
        la, lc = (np.exp(q - np.maximum.accumulate(np.maximum(q, 0))).min() - 1 for q in (a, c))
        res.append((a[-1] >= c[-1], la >= lc * 2 / 3))
    q = np.array(res)
    return float(q.all(1).mean()), float(q[:, 0].mean()), float(q[:, 1].mean())


def spells(held, gap=1):
    """Runs of held days (Series 0/1 on days earned); runs with fewer than gap free sessions between are joined."""
    pos = np.flatnonzero(held.to_numpy() > 0)
    out = []
    for p in pos:
        if out and p - out[-1][1] <= gap:
            out[-1][1] = p
        else:
            out.append([p, p])
    return [(held.index[a], held.index[b]) for a, b in out]


def log(variant, period, figure):
    with (HERE / "trials.csv").open("a", newline="") as f:
        csv.writer(f).writerow(["VO03", "p2 " + variant, period, figure, dt.date.today()])
