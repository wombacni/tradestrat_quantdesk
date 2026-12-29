# ruff: noqa: E501
"""Is the vendor's Nasdaq volume already freed of double counting? Two tests fixed by the lead; statistics only.

    QUANTDESK_STORE=... PYTHONPATH=. python scripts/research/sharadar/panel_volume.py
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import panel
import pyarrow.parquet as pq

SPAN = 60                                                    # sessions on each side
NEEDED = 40                                                  # rows a line needs on each side
RULE_DATES = ["2001-02-01", "2002-01-01", "2004-01-01"]      # NASD changed how Nasdaq trades are reported
CONTROL_DATES = ["2003-01-01", "2003-02-01", "2005-01-01"]   # chosen before the run: no such change
MOVES = [("1998", "2000"), ("2005", "2007")]


def rows(first: str, last: str) -> pd.DataFrame:
    return panel.load(["usd", "exch"], start=first, end=last)


def around(shares: bool = False) -> None:
    """`shares` was ADDED after the dollar table had been seen: dollars move with prices (2001 above all)."""
    lines = pd.read_parquet(panel.folder() / "lines.parquet")
    keep = set(lines.sec[lines.common & ~lines.unit])
    out = []
    for kind, dates in (("rule change", RULE_DATES), ("control", CONTROL_DATES)):
        for d in map(pd.Timestamp, dates):
            lo, hi = (d - pd.Timedelta(days=130)).date(), (d + pd.Timedelta(days=130)).date()
            x = rows(str(lo), str(hi))
            if shares:                                       # split-adjusted shares in the dollars' place
                sym = dict(zip(lines.symbol, lines.sec, strict=True))
                v = pq.read_table(panel.store() / "clean/stocks.parquet", columns=["ticker", "date", "volume"],
                                  filters=[("date", ">=", lo), ("date", "<=", hi)]).to_pandas(date_as_object=False)
                v = v.assign(sec=v.ticker.map(sym)).dropna(subset=["sec"])[["sec", "date", "volume"]]
                x = x.merge(v, on=["sec", "date"]).drop(columns="usd").rename(columns={"volume": "usd"})
            cal = np.sort(x.date.unique())
            k = np.searchsorted(cal, np.datetime64(d))
            x = x[x.sec.isin(keep) & (x.date >= cal[k - SPAN]) & (x.date <= cal[k + SPAN - 1])]
            x = x.assign(after=x.date >= d)
            one = x.groupby("sec").exch.agg(["first", "nunique"])
            one = one[(one["nunique"] == 1) & one["first"].isin(["NYSE", "NASDAQ"])]["first"]
            g = x[x.sec.isin(one.index)].groupby(["sec", "after"]).usd.agg(["median", "size"]).unstack()
            g = g[(g["size"] >= NEEDED).all(axis=1) & (g["median"] > 0).all(axis=1)]
            med, ex = g["median"], one.reindex(g.index)
            level = med.groupby(ex).median()
            change = (med[True] / med[False]).groupby(ex).median()
            out.append({"kind": kind, "date": str(d.date()), "NYSE lines": int((ex == "NYSE").sum()), "Nasdaq lines": int((ex == "NASDAQ").sum()),
                        "N/Y before": level.loc["NASDAQ", False] / level.loc["NYSE", False], "N/Y after": level.loc["NASDAQ", True] / level.loc["NYSE", True],
                        "line's after/before NYSE": change["NYSE"], "line's after/before Nasdaq": change["NASDAQ"]})
    t = pd.DataFrame(out)
    t["ratio moved (after/before)"] = t["N/Y after"] / t["N/Y before"]
    t["Nasdaq line vs NYSE line"] = t["line's after/before Nasdaq"] / t["line's after/before NYSE"]
    what = "SHARES (added afterwards)" if shares else "DOLLARS"
    print(f"\n== MEDIAN {what} A DAY, NASDAQ AGAINST NYSE, 60 sessions before and after (same lines both sides)")
    print(t.round(3).to_string(index=False))


def moves() -> None:
    ev = panel.exchange_events(pd.read_parquet(panel.store() / "clean/actions.parquet"))
    lines = pd.read_parquet(panel.folder() / "lines.parquet")
    syms = set(lines.symbol[lines.common & ~lines.unit])
    found = [(s, day, a, b) for s, v in ev.items() if s in syms for day, a, b in v
             if {a, b} == {"NYSE", "NASDAQ"} and any(lo <= str(day)[:4] <= hi for lo, hi in MOVES)]
    x = pq.read_table(panel.store() / "clean/stocks.parquet", columns=["ticker", "date", "close", "volume"],
                      filters=[("ticker", "in", sorted({f[0] for f in found})), ("date", "<=", pd.Timestamp("2008-12-31").date())]).to_pandas(date_as_object=False)
    by = {k: v.sort_values("date") for k, v in x.groupby("ticker")}
    out = []
    for s, day, a, _ in found:
        v = by[s]
        k = int(v.date.searchsorted(pd.Timestamp(day)))
        before, after = v.iloc[max(k - SPAN, 0):k], v.iloc[k + 1:k + 1 + SPAN]   # the day of the move left out
        if len(before) < NEEDED or len(after) < NEEDED or before.volume.median() <= 0 or after.volume.median() <= 0:
            continue
        out.append({"period": next(f"{lo}-{hi}" for lo, hi in MOVES if lo <= str(day)[:4] <= hi), "way": f"{a} left",
                    "shares": after.volume.median() / before.volume.median(),
                    "dollars": (after.close * after.volume).median() / (before.close * before.volume).median()})
    t = pd.DataFrame(out)
    g = t.groupby(["way", "period"])
    print("\n== LINES THAT CHANGED EXCHANGE: median daily volume of the 60 sessions after over the 60 before")
    print(pd.DataFrame({"lines": g.size(), "shares, median": g.shares.median(), "shares, 25%": g.shares.quantile(.25),
                        "shares, 75%": g.shares.quantile(.75), "dollars, median": g.dollars.median()}).round(3).to_string())


if __name__ == "__main__":
    around()
    moves()
    around(shares=True)
