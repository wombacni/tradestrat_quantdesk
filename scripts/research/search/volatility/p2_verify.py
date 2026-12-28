# ruff: noqa: E501
"""Checks of the code: no look-ahead in the signals, the gate against portfolio/stagger.py, the bleed of the cover."""

import sys

import numpy as np
import p2_lib as p
import pandas as pd
from p2_main import ONE, A, b, g, on

if len(sys.argv) > 1:  # exposure path written by stagger.exposure(SPY, "S1")
    e = pd.read_parquet(sys.argv[1])["e"]
    x = pd.concat([e, g.shift()], axis=1, sort=True).loc[A:].dropna()
    print(
        "gate: days that differ from stagger S1",
        int((x.iloc[:, 0] - x.iloc[:, 1]).abs().gt(1e-9).sum()),
        "of",
        len(x),
    )
keep = p.X.copy(), p.SPY.copy(), p.F.copy()
rng = np.random.default_rng(0)
bad = 0
for t in rng.choice(np.arange(3500, len(p.DAYS) - 5), 60, replace=False):
    p.X = keep[0].copy()
    p.X.iloc[t:] = rng.uniform(5, 80, p.X.iloc[t:].shape)
    p.SPY = keep[1].copy()
    p.SPY.iloc[t:] = rng.normal(0, 0.05, len(p.SPY) - t)
    # targets at the close of t may use t-1 at most
    bad += int((p.signal().iloc[: t + 1] != on.iloc[: t + 1]).any()) + int(
        (p.gate().iloc[: t + 1] != g.iloc[: t + 1]).any()
    )
p.X, p.SPY, _ = keep
print("signals changed by later data:", bad, "of 120")
r, less = b(0.9 * ONE, 0.1 * on), b(0.9 * ONE, 0 * ONE)
h = pd.concat([r.loc[:"2011-01-06"], p.fund_book(0.1 * on, "2011-01-07")])
for tag, q in (("contracts", r), ("contracts, then fund", h)):
    d = np.log1p(q) - np.log1p(less)
    c = d.cumsum()
    u = c - c.cummax()
    print(
        tag,
        "longest bleed against less",
        f"{np.expm1(u.min()):.1%}",
        c.loc[: u.idxmin()].idxmax().date(),
        u.idxmin().date(),
        "by year",
        (d.groupby(d.index.year).sum() * 100).round(1).to_dict(),
    )
    held = on.shift().loc[A:].fillna(0)
    ep = [(a.date(), float(d.loc[a:z].sum())) for a, z in p.spells(held, 21)]
    s = sorted(ep, key=lambda t: t[1])
    print(
        "  episodes gained",
        sum(v > 0 for _, v in ep),
        "of",
        len(ep),
        "worst",
        s[:3],
        "best",
        s[-4:],
    )
e = p.book(0.9 * ONE, 0.1 * ONE, A)[0]
print(
    "permanent cover a year against less",
    round(float((np.log1p(e) - np.log1p(less)).mean() * 252), 4),
)
