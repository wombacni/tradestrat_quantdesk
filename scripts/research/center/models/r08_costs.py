# ruff: noqa: E501
"""models-r08: half the spread of funds, 2016 to 2021, from the last trading hour of 24 days a year (minute bars, Abdi and
Ranaldo's estimate from close and middle of high and low), checked against real quotes of 34 funds, and a rule by dollars and price.

    QUANTDESK_STORE=... python scripts/research/center/models/r08_costs.py
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
from r08_base import OUT, S
from r08_set import load

BARS = S / "ext/alpaca_minutes/bars"


def half(b: pd.DataFrame) -> pd.Series:
    """Products of the estimate for one fund and year: (close - mid)(close - next mid), logs, neighbouring minutes only."""
    b = b.sort_index()
    c, m = np.log(b.close), (np.log(b.high) + np.log(b.low)) / 2
    same = (b.index.to_series().diff().shift(-1) == pd.Timedelta(minutes=1)).to_numpy()
    p = ((c - m) * (c - m.shift(-1)))[same]
    return p


def estimate(li, x) -> pd.DataFrame:
    have = {p.name for p in BARS.iterdir()}
    k = li.set_index("ticker").kind
    x = x[x.date.dt.year.between(2016, 2021) & x.ticker.map(k).eq("in") & x.ticker.isin(have)]
    days = pd.DatetimeIndex(sorted(x.date.unique()))
    pick = pd.DatetimeIndex(np.concatenate([g.to_numpy()[np.linspace(5, len(g) - 5, 24).astype(int)] for _, g in days.to_series().groupby(days.year)]))
    rows = []
    for t, g in x.groupby("ticker"):
        for y, h in g.groupby(g.date.dt.year):
            f = BARS / t / f"{y}.parquet"
            if not f.exists() or h.med.median() < 1e6:
                continue
            b = pd.read_parquet(f, columns=["ts", "high", "low", "close"]).set_index("ts")   # New York time
            b = b[b.index.normalize().isin(pick)].between_time("15:00", "15:58")
            if len(b) < 300:
                continue
            p = half(b)
            rows.append((t, y, h.med.median(), h.closeunadj.median(), 1e4 * np.sqrt(max(p.mean(), 0)), len(p)))
    return pd.DataFrame(rows, columns=["ticker", "year", "usd", "price", "half", "n"])


if __name__ == "__main__":
    li, x = load()
    e = estimate(li, x)
    e["tick"] = 1e4 * 0.005 / e.price
    e.to_parquet(OUT / "spread_estimates.parquet")
    q = pd.DataFrame([json.loads(s) for s in open(S / "nl_results/cost_check/full.jsonl")])
    q["year"] = pd.to_datetime(q.day).dt.year
    q = q[(q.time.isin(["15:40", "15:50"])) & q.half_bp.notna()].groupby(["symbol", "year"]).half_bp.median().rename("quote").reset_index()
    z = e.merge(q, left_on=["ticker", "year"], right_on=["symbol", "year"])
    print("against quotes: fund-years", len(z), "| middle: estimate", round(z.half.median(), 2), "quote", round(z.quote.median(), 2), "| rank link", round(z.half.corr(z.quote, method="spearman"), 2),
          "| quarters of estimate less quote", (z.half - z.quote).quantile([.1, .25, .5, .75, .9]).round(2).to_list(), "| half a cent over price", round(z.tick.median(), 2))
    print("fund-years", len(e), "funds", e.ticker.nunique(), "estimate is zero", int((e.half == 0).sum()))
    e["tier"] = pd.cut(e.usd, [1e6, 5e6, 2e7, 1e8, 1e12], labels=["1-5", "5-20", "20-100", "100+"])
    print(e.groupby(["tier", "year"], observed=True).half.describe(percentiles=[.25, .5, .75, .9]).round(2).to_string())
    a = np.column_stack([np.ones(len(e)), np.log(e.usd / 2e7), np.log(e.tick)])
    pos = e.half > 0
    k = np.linalg.lstsq(a[pos], np.log(e.half[pos]), rcond=None)[0]
    fit = np.exp(a @ k)
    print("log half = {:.2f} {:+.2f} log(usd/20m) {:+.2f} log(tick)".format(*tuple(k)), "| R2", round(1 - np.var(np.log(e.half[pos]) - np.log(fit[pos])) / np.var(np.log(e.half[pos])), 2))
    for u in (5e6, 1e7, 2e7, 5e7, 1e8, 1e9):
        g = e[(e.usd / u).between(0.7, 1.4)]
        print("  about", int(u / 1e6), "m a day: n", len(g), "quarters of half spread", g.half.quantile([.25, .5, .75, .9]).round(1).to_list(), "tick", round(g.tick.median(), 1))
    print("half a cent against price, by tier", e.groupby("tier", observed=True).tick.median().round(2).to_dict())
