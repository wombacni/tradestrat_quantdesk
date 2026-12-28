# ruff: noqa: E501
"""Skeptic: from the seen cell (+5.4% without five collapses) to the main form, one difference at a time. Two days, four days held, 2022 to 2024. Description, no new rule."""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "falls"))
import build  # noqa: E402
import report  # noqa: E402

S = Path(os.environ["QUANTDESK_STORE"])
PAN = S / "nl_results/coin_neutral/panel/h00"
c, q, f = (pd.read_parquet(PAN / f"{k}.parquet").loc[:"2024-12-31"] for k in ("close", "quote", "fill_last"))
lr = np.log(c).diff()
old = c.notna().cumsum() >= 60
med, sd = q.rolling(30, min_periods=25).median(), lr.rolling(30, min_periods=25).std()
alive = old & c.notna() & (q > 0)
rel = {}
for n in (1, 2, 3):
    r = c / c.shift(n)
    rel[n] = r.div(r.where(alive & (med.shift(n) >= 1e6)).median(axis=1), axis=0) - 1
calm = (rel[1] >= -.1) & (rel[2] >= -.1) & (rel[3] >= -.1)
can = alive & (med.shift(2) >= 1e6) & sd.shift(2).notna()
can[["BTCUSDT", "ETHUSDT"]] = False
two = np.log(c / c.shift(2))
rows = []
seen = pd.read_pickle(Path(os.environ["TMPDIR"]) / "placebo.pkl")
near_notice = {(x.day, x.coin) for x in seen.itertuples()}
deep = can & (np.log(1 + rel[2]) < -.3)
last: dict = {}
for t in deep.loc["2022-01-01":"2024-12-24"].index:
    for x in deep.columns[deep.loc[t]]:
        first = x not in last or (t - last[x]).days > 5
        if first:
            last[x] = t
        cols = list(can.columns[can.loc[t]])
        X = np.column_stack([np.log(med.shift(2).loc[t, cols]), two.loc[t, cols], np.log(sd.shift(2).loc[t, cols])]).astype(float)
        i = cols.index(x)
        u = ((X - X[i]) / X.std(axis=0, ddof=1)) ** 2
        a, b = u.sum(axis=1), u[:, [0, 2]].sum(axis=1)
        a[i] = np.inf
        b[~calm.loc[t, cols].to_numpy()] = np.inf
        b[i] = np.inf
        F = f.shift(-4).loc[t] / f.loc[t] - 1
        rows.append((t, x, first, (t, x) in near_notice, rel[2].at[t, x], F[[cols[k] for k in np.argsort(a)[:5]]].mean() - F[x], F[[cols[k] for k in np.argsort(b)[:5]]].mean() - F[x]))
o = pd.DataFrame(rows, columns=["day", "coin", "first", "far from a notice", "fall", "like", "calm"])
o["five"] = o.coin.str.contains("LUNA|FTT|SRM|ANC|RAY")


def say(name, g, k):
    m = lambda v: f"{100 * v.groupby(v.index.get_level_values(0)).mean().mean():+.1f}% ({len(v)})"  # noqa: E731
    v = g.set_index(["day", "coin"])
    print(f"{name:75s} all {m(v[k])} | without the five {m(v[~v.five][k])} | by year without the five", {int(y): m(w[k]) for y, w in v[~v.five].groupby(v[~v.five].index.get_level_values(0).year)})


say("1 as seen: every day, over 26%, matches alike in the fall, no notice near", o[o["far from a notice"]], "like")
say("2 notices not left out", o, "like")
say("3 and matches that have not fallen", o, "calm")
say("4 and first day only", o[o["first"]], "calm")
say("5 and over 30% in ordinary per cent", o[o["first"] & (o.fall <= -.3)], "calm")
M = build.load(*build.STEPS["step1"]["tables"])
P = report.Period(M, "2022-01-01", "2024-12-31", "2024-12-31")
for nm, kw in (("6 the program's own cell (2, 30%, 4): with stop, before costs and funding", {"costs": False, "funding": False}), ("7 net", {})):
    t = P.main.cases.assign(v=P.main.by_case(**kw), five=P.main.cases.base.isin(report.FIVE))
    say(nm, t[(t.n == 2) & (t.depth == .3) & (t.hold == 4)], "v")
t = P.main.cases.assign(v=P.main.by_case(costs=False, funding=False), five=P.main.cases.base.isin(report.FIVE))
for d in (.2, .3):
    say(f"8 mean of the nine settings of {d:.0%}, before costs", t[t.depth == d], "v")
