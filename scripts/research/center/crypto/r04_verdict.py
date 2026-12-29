# ruff: noqa: E501
"""Round crypto-r04, question 2 in figures: releases seen by the supply figure, drawn steps explained, and what the growth of a ranked choice is made of. No return."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).parent)]
from r04_count import D, panel  # noqa: E402
from r04_releases import PRIVATE, N, supply  # noqa: E402

S, _ = supply()
m = pd.read_csv(D / "ticker_map.csv")
of = {s.removesuffix("USDT").lstrip("0123456789"): a for s, a in zip(m.symbol, m.asset, strict=True) if isinstance(a, str)} | {"1INCH": "1inch"}
r = pd.read_csv(N / "crypto-r04_releases.csv")
r = r[(r.kind == "release") & r.confidence.isin(["sure", "likely"]) & (r.date < "2025")]
r["n"] = pd.to_numeric(r.tokens, errors="coerce")
rows = []
for _, e in r[r.n > 0].iterrows():
    a, t = of.get(e.ticker, str(e.ticker).lower()), pd.Timestamp(e.date)
    if a not in S or S[a].loc[t - pd.Timedelta(days=11):t].notna().sum() == 0:
        rows.append((e.ticker, e.date, np.nan))
        continue
    s = S[a].ffill(limit=5)
    rows.append((e.ticker, e.date, (s.asof(t + pd.Timedelta(days=30)) - s.asof(t - pd.Timedelta(days=11))) / e.n))
v = pd.DataFrame(rows, columns=["coin", "date", "share"])
v["seen"] = pd.cut(v.share, [-9, .2, .6, 99], labels=["missed (<20%)", "partly", "seen (60%+)"]).astype(object).fillna("no figure")
print("sure and likely releases with a count, share of the tokens in S after 30 days\n", v.groupby([v.date.str[:4], "seen"]).size().unstack(fill_value=0), "\n", v.groupby("seen").coin.agg(lambda x: " ".join(x)).to_dict())
e = pd.read_csv(PRIVATE / "crypto-r04_steps.csv")
print("\n36 steps drawn by lot, causes by year\n", e.groupby([e.day.str[:4], "cause"]).size().unstack(fill_value=0))
print("steps of 50% or more:", e[e.size_pct >= 50][["coin", "day", "size_pct", "cause", "confidence"]].to_string())
P = panel()
ok, X = P["ok"], P["S"].reindex(columns=P["close"].columns)
g = np.log(X / X.shift(91))
top1 = np.log(X / X.shift(1)).rolling(91, min_periods=60).max()
wk = X.index[(X.index.day_of_week == 0) & (X.index >= "2021-04-05")]
c = (ok & (np.expm1(g) >= .10)).loc[wk]
share = (top1 / g).loc[wk].where(c).stack().dropna()
y = share.index.get_level_values(0).year
print("\nranked choice (up 10% in 91 days), share of cases in which ONE day makes half or more of the growth:", {k: f"{x:.0%}" for k, x in (share >= .5).groupby(y).mean().items()}, f"all {(share >= .5).mean():.0%}")
creep = (c & (top1.loc[wk] < .05)).sum(axis=1)
print("cases a week that grew without any day above 5%:", {k: round(x, 1) for k, x in creep.groupby(creep.index.year).mean().items()}, "| all cases a week:", {k: round(x, 1) for k, x in c.sum(axis=1).groupby(wk.year).mean().items()})
