"""models-r12, link 6, the count before any plan: who prints by rule, how much, what could be seen.

Printing = new coins a year over supply, known beforehand: what lockers are paid (rates table) and
what miners are paid (issuance of the last 90 days in Coin Metrics). No price return is formed. The
width of a book comes from ``events_flow-r10``: 3.6% a week on the ACCOUNT, half the money on each
of two sides of 11 coins, so 7.2% for one dollar long and one short (unit mended after the outside
reader). Its funding comes from the pass-through of section 10.
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd
import r12_classes as classes
import r12_door as door
from scipy.stats import norm

EXT = Path(os.environ["QUANTDESK_STORE"]) / "ext"
WEEK_WIDTH, SIDE, LOST = 7.2, 11, 0.48
TRIP = 0.27  # events_flow-r12: a full change of both sides, points of the one-dollar spread


def printing() -> pd.DataFrame:
    """Points a year, rows = quarters, columns = assets, as known at the start of the quarter."""
    r = pd.read_parquet(EXT / "ml_staking_rates/rates.parquet")
    r["quarter"] = pd.PeriodIndex(pd.to_datetime(r["month"]), freq="Q")
    r["rule"] = r.issued_per_year_to_lockers / r.supply * 100
    r["rule"] = r.rule.fillna(r.reward_pct_gross * r.locked_share_pct / 100)
    paid = r.pivot_table(index="quarter", columns="asset", values="rule", aggfunc="mean")
    cols = ["asset", "day", "IssTotNtv", "SplyCur"]
    d = pd.read_parquet(EXT / "cr_coinmetrics/daily.parquet", columns=cols)
    d["day"] = pd.to_datetime(d["day"])
    mined = {}
    for a in ("btc", "bch", "bsv", "ltc", "doge", "etc", "zec", "xmr", "xlm", "dgb", "xvg"):
        x = d[d.asset == a].set_index("day").sort_index()
        g = x.IssTotNtv.rolling(90, min_periods=60).mean() * 365 / x.SplyCur * 100
        mined[a.upper()] = g.groupby(g.index.to_period("Q")).last()
    return pd.concat([paid, pd.DataFrame(mined)], axis=1).shift(1).loc["2021Q1":"2024Q4"]


def chance(size: float, error: float) -> float:
    return float(norm.cdf(size / error - 1.645)) * 100


if __name__ == "__main__":
    g, listed, p = printing(), door.listed(), door.pairs()
    n = listed.groupby(listed.index.to_period("Q")).sum()
    rows = []
    for q in g.index:
        on = {p.asset[x] for x in n.columns[n.loc[q] >= 45]}
        x = g.loc[q].dropna()
        x = x[[a for a in x.index if a in on]].sort_values()
        k = max(len(x) // 3, 1)
        low, high = x.iloc[:k], x.iloc[-k:]
        pays = sum(classes.kind(a, str(q)) == "pays" for a in high.index)
        rows.append((str(q), len(x), k, low.mean(), high.mean(), pays, " ".join(high.index)))
    t = pd.DataFrame(
        rows, columns=["quarter", "coins", "a side", "low", "high", "payers in high", "high names"]
    )
    print(t.round(1).to_string(index=False))
    print("\nprinting by coin, mean of its quarters, points a year")
    print(g.mean().sort_values().round(1).to_dict())
    side, gap = t["a side"].mean(), (t.high - t.low).mean()
    year = WEEK_WIDTH * np.sqrt(52) * np.sqrt(SIDE / side)
    reward = 15.0 * 0.9  # middle reward of the high printers that pay lockers
    lost = LOST * reward * (t["payers in high"] / t["a side"]).mean()
    for name, turns in (("month", 12), ("quarter", 4)):
        cost = TRIP * turns * 0.3  # about a third changes each time at most
        left = gap - lost - cost
        print(f"\nheld a {name}, points a year on one dollar long and one short:")
        print(
            f"  spread of printing {gap:.1f}, funding lost by the short {lost:.1f}, cost {cost:.1f}"
        )
        print(f"  left {left:.1f}, on the account {left / 2:.1f}; ratio {left / year:.2f}")
        for years, what in ((2, "one half of the quarters"), (4, "2021 to 2024")):
            e = year / np.sqrt(years)
            print(f"  {what}: error {e:.0f}; visible from {(1.645 + 0.84) * e:.0f} points;")
            print(
                f"    seen in {chance(gap, e):.0f} of 100 before, {chance(left, e):.0f} after cost"
            )
            source = [round(chance(x, e)) for x in (52.5, 26.2)]
            print(f"    the source's 52.5 points with the other sign, and half of them: {source}")
