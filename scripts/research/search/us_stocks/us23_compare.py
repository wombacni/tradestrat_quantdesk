# ruff: noqa: E501
"""The rebuild against the first agent's book: daily returns, holdings, inputs, and the reading of the rule
that explains the gap (his cash-profit rank is taken over the whole sector, mine over its calm half)."""

import warnings

import numpy as np
import pandas as pd
from engine import Sample
from signals import Signals
from us23_rebuild import NOT, books
from v2_core import OUT, Panel, line, nw, pick, run

warnings.filterwarnings("ignore")


def as_he_reads(p, least=8):
    """His reading: ranks over all eligible companies of the sector, sectors with fewer than eight left out."""
    out, held = {}, set()
    for t in p.signals:
        x = p.at(t).sort_values("adv", ascending=False).drop_duplicates("cik")
        v = x.groupby("sector")["vol"].rank(pct=True)
        y = x[~x["sector"].isin(NOT)]
        s = (
            y["operating_cash_flow"]
            + y["research_and_development"].fillna(0)
            + y["interest_expense"].fillna(0)
        ) / y["total_assets"]
        s = s.replace([np.inf, -np.inf], np.nan).dropna()
        sec = y["sector"].reindex(s.index)
        n = s.groupby(sec).transform("size")
        r = (s.groupby(sec).rank() - 0.5) / n
        r = r[(n >= least) & (v.reindex(r.index) <= 0.5)]
        h = pick(r, held)
        held = set(h)
        out[t] = {j: 1 / 40 for j in h}
    return out


first = {}
for tag in "SR":
    s = Sample(tag)
    g = Signals(s)
    w = s.top(np.where(g.w(s.vol) <= 0.5, g.w(g.cbop), np.nan))
    a = s.run(w)["r"]
    first[tag] = a
    p = Panel(tag)
    b = books(p)[0]
    mine = pd.read_parquet(OUT / f"us23_{tag}.parquet")["book"]
    his = as_he_reads(p)
    c = run(p, his)
    ov = []
    ov2 = []
    for k, t in enumerate(p.signals):
        assert p.days[t] == s.dates[k]
        one = {s.names[j] for j in np.flatnonzero(w[k])}
        ov.append(len(one & {p.names[j] for j in b[t]}) / 40)
        ov2.append(len(one & {p.names[j] for j in his[t]}) / 40)
    x = pd.concat([a, mine, c], axis=1, keys=["first", "rebuild", "his reading"]).dropna()
    print(
        tag,
        len(x),
        "correlation",
        x.corr().iloc[0, 1:].round(4).to_dict(),
        "yearly return",
        {k: round(line(x[k])["ret"], 4) for k in x},
        "gap a year, t",
        {k: tuple(np.round(nw(x["first"] - x[k])[:2], 3)) for k in ("rebuild", "his reading")},
        "tracking",
        {k: round((x["first"] - x[k]).std() * 252**0.5, 3) for k in ("rebuild", "his reading")},
        "overlap",
        round(np.mean(ov), 2),
        round(np.mean(ov2), 2),
    )
    # inputs side by side for his picks
    miss = []
    f = s.funda.set_index(["date", "cik"])
    for k in range(0, len(p.signals), 6):
        t = p.signals[k]
        at = p.at(t).drop_duplicates("cik").set_index("cik")
        q = f.loc[s.dates[k]]
        z = at.join(
            q[["operating_cash_flow_now", "total_assets_now", "period"]], how="inner", rsuffix="_h"
        )
        d = (z["operating_cash_flow"] - z["operating_cash_flow_now"]).abs() / z["total_assets_now"]
        miss.append(
            [
                len(z),
                (d < 1e-3).mean(),
                (z["period"] == z["period_h"]).mean(),
                z["operating_cash_flow"].isna().mean(),
                z["operating_cash_flow_now"].isna().mean(),
            ]
        )
    print(
        "   inputs: names, same cash flow, same period, missing mine, missing his",
        np.round(np.mean(miss, axis=0), 3),
    )
pd.DataFrame(first).to_parquet(OUT / "first_agent.parquet")
