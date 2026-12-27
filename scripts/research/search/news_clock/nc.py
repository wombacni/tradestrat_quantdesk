# ruff: noqa  (exploratory search code)
"""Shared statistics of the area `news_clock`. All returns in bp; 'ex' = less the mean of the same trade in all eligible stocks of the same list and day."""
import csv
import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd

from build import OUT
import lib as il

HERE = Path(__file__).resolve().parent
YEARS = 1238 / 252
HS = (0, 1, 2, 3, 5)
K = {"1000": 31, "1530": 361}


def load():
    d = pd.read_parquet(OUT / "day.parquet")
    a = d.atr
    d["gap"] = (d.open - d.prevc) / a
    for t in ("1000", "1530"):
        d["e" + t] = (d["P_" + t] - d.prevc) / a
        d["pos" + t] = (d["P_" + t] - d["L_" + t]) / (d["H_" + t] - d["L_" + t]).replace(0, np.nan)
        for h in HS:
            d[f"r{t}_{h}"] = ((d.close / d["F1_" + t] * (1 if h == 0 else d[f"g{h}"])) - 1).astype("float32") * 1e4
    d["hr1000"] = (d.P_1100 / d.F1_1000 - 1) * 1e4
    d["hr1530"] = (d.n1000 / d.F1_1530 - 1) * 1e4 * np.where(d.g1.notna(), 1, np.nan)
    c = [f"r{t}_{h}" for t in K for h in HS] + ["hr1000", "hr1530"]
    m = d.groupby(["date", "grp"])[c].transform("mean")
    for x in c: d["x" + x] = (d[x] - m[x]).astype("float32")
    return d.drop(columns=["volume", "av14", "high", "low"])


def ct(x, by):
    x, by = np.asarray(x, float), np.asarray(by); ok = np.isfinite(x); x, by = x[ok], by[ok]
    if len(x) < 5: return np.nan, np.nan
    u = pd.Series(x - x.mean()).groupby(by).sum()
    return float(x.mean()), float(x.mean() / (np.sqrt((u**2).sum()) / len(x)))


def placebo(d, x, col, draws=5, seed=11):
    """Mean of `col` for the same stock on random sessions within 60 without an 8-K within three sessions; index of x."""
    rng = np.random.default_rng(seed)
    q = d[(d.near8k > 3) & ~d.nofile & d[col].notna()][["t", "sess", col]].sort_values(["t", "sess"])
    g = {t: (i.sess.to_numpy(), i[col].to_numpy()) for t, i in q.groupby("t")}
    out = np.full(len(x), np.nan)
    for i, (t, s) in enumerate(zip(x.t, x.sess)):
        if t not in g: continue
        a, v = g[t]; lo, hi = np.searchsorted(a, s - 60), np.searchsorted(a, s + 60, side="right")
        if hi - lo >= 5: out[i] = v[rng.integers(lo, hi, draws)].mean()
    return pd.Series(out, x.index)


def cost(x, k_in):
    k = np.broadcast_to(k_in, len(x)).astype(float)
    return il.half(x, k) + il.half(x, 385) + 2 * .0035 / x.rawprev.to_numpy() * 1e4


def write(idea, var, o, note=""):
    p = HERE / "trials.csv"; new = not p.exists()
    with open(p, "a", newline="") as f:
        w = csv.writer(f)
        if new: w.writerow(["idea", "variant", "period", "figure", "note", "date"])
        w.writerow([idea, var, "2017-02..2021-12", "; ".join(f"{k}={v}" for k, v in o.items()) if isinstance(o, dict) else o, note, dt.datetime.now().strftime("%Y-%m-%d %H:%M")])


def study(d, idea, var, q, clock="1530", h=3, note="", log=True, show=True, full=True, sign=1):
    """q: boolean rows of d. Long only (sign=-1 shows the mirror)."""
    x = d[q & ~d.nofile & d[f"r{clock}_{h}"].notna()]
    if len(x) < 30:
        print(idea, var, "only", len(x)); write(idea, var, f"only {len(x)} events", note) if log else None; return None
    return stats(d, idea, var, x, {k: x[f"xr{clock}_{k}"] * sign for k in HS}, x[f"r{clock}_{h}"] * sign, cost(x, K[clock]), h, x["xhr" + clock] * sign, f"xr{clock}_{h}", note, log, show, full, sign)


def stats(d, idea, var, x, ex, raw, c, h, hr, plcol, note="", log=True, show=True, full=True, sign=1):
    e = ex[h]; ok = (e.notna() & np.isfinite(c)).to_numpy(); x, e, raw, c, hr = x[ok], e[ok], raw[ok], c[ok], hr[ok]
    wk = x.date.dt.to_period("W").astype(str)
    n = e - c
    m, t = ct(e, x.date); mn, tn = ct(n, x.date); _, tw = ct(e, wk)
    cut = np.quantile(e, .99); by = lambda k, z=n: "/".join("nan" if v != v else str(round(v)) for v in z.groupby(k).mean())
    o = dict(n_year=round(len(x) / YEARS), days=x.date.nunique(), gross=round(ct(raw, x.date)[0], 1), ex=round(m, 1), t=round(t, 1), t_week=round(tw, 1), cost=round(float(np.mean(c)), 1), net=round(mn, 1), t_net=round(tn, 1),
             net2x=round(float((e - 2 * c).mean()), 1), median=round(float(e.median()), 1), win=round(float((e > 0).mean()), 2), no_top1=round(float(n[e < cut].mean()), 1),
             path="/".join(str(round(float(ex[k][ok].mean()), 1)) for k in HS), first_hour=round(float(hr.mean()), 1), detect=round(2.8 * abs(m / t), 0) if t else np.nan)
    if full:
        p = placebo(d, x, plcol) * sign; o["placebo"] = round(float(p.mean()), 1); o["over_placebo_t"] = round(ct(e - p, x.date)[1], 1)
    o["net_by_year"] = "/".join(str(round(v)) if v == v else "-" for v in n.groupby(x.date.dt.year).mean().reindex(range(2017, 2022)))
    o["net_by_list"] = "/".join(f"{v:.0f}({k})" if v == v else "-" for v, k in zip(n.groupby(x.grp).mean().reindex([1, 2, 3]), x.grp.value_counts().reindex([1, 2, 3])))
    if log: write(idea, var, o, note)
    if show: print(f"{idea} {var} {note}\n    ", "; ".join(f"{k}={v}" for k, v in o.items()), flush=True)
    return o, x, e, n
