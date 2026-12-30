# ruff: noqa: E501, I001
"""masters-r04: cost of a round trip in three readings, share of the swing, chances, stocks, last weeks.

No return of a rule: sizes of moves, prices, costs, and correlation of near less far with the S&P 500.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

sys.path.insert(0, str(Path(__file__).resolve().parent))
from r04_count import COST, FEE, common, eia_panel, pair_moves, wide  # noqa: E402

import loaders_xasset as lx  # noqa: E402

FILE = {"corn": "CORN", "beans": "SOYBEAN", "wheat": "WHEAT", "live": "LIVECOW", "hogs": "LEANHOG", "meal": "SOYMEAL",
        "soyoil": "SOYOIL", "feeder": "FEEDCOW", "crude": "CRUDE_W", "brent": "BRENT_W", "heat": "HEATOIL",
        "gasoline": "GASOILINE", "gas": "GAS_US", "gold": "GOLD", "silver": "SILVER", "copper": "COPPER",
        "sugar": "SUGAR11", "cotton": "COTTON2", "cocoa": "COCOA", "coffee": "COFFEE", "canola": "CANOLA"}


def main(panel_file: str, moves_file: str) -> None:
    lg = pd.read_parquet(panel_file)
    eia = eia_panel()
    raw = common.STORE if hasattr(common, "STORE") else Path(__import__("os").environ["QUANTDESK_STORE"])
    sc = pd.read_csv(Path(raw) / "ext/futures_proxies/raw/carver/csvconfig/spreadcosts.csv").set_index("Instrument").SpreadCost
    rows = []
    for g, f in FILE.items():
        w = eia[g] if g in ("crude", "heat", "gas") else wide(lg, g)
        q = pair_moves(w, 5)
        tick, usd, ticks, src = COST[g]
        for era, x in (("to 2005", q["1990":"2005"]), ("2006-21", q["2006":])):
            if len(x) < 100:
                continue
            val = usd / tick * x.pf.median()
            rolls = (x.n.diff() != 0).sum() / ((x.index[-1] - x.index[0]).days / 365)
            sw = x.x.std() * 52 ** .5
            one = (usd + 4 * FEE) / val
            mine = (ticks * usd + 4 * FEE) / val
            legs = (4 * sc[f] / tick * usd + 4 * FEE) / val
            rows.append({"good": g, "era": era, "contract $": val, "swing $ a year": val * sw, "rolls": rolls, "swing": sw,
                         "rt bp, 1 tick": one * 1e4, "rt bp, used": mine * 1e4, "rt bp, two legs": legs * 1e4,
                         "drag 1 tick": one * (rolls + 1) / sw, "drag used": mine * (rolls + 1) / sw, "drag legs": legs * (rolls + 1) / sw})
    t = pd.DataFrame(rows).set_index(["era", "good"])
    print("COST as a listed spread at one tick, as used, and as two legs at the source's half spread; drag in units of a year's swing")
    print(t.round(3).to_string())
    sel = [g for g in FILE if ("to 2005", g) in t.index and t.loc[("to 2005", g), "drag used"] < .15]
    print("goods with drag under 0.15 by the years to 2005 alone:", len(sel), sel)
    k = pd.read_parquet(moves_file)
    for era, lo, hi in (("to 2005", "1990", "2005"), ("2006-21", "2006", "2021")):
        s = [g for g in sel if (era, g) in t.index]
        r = k.loc[lo:hi, ["cal " + g for g in s]].corr(min_periods=100).fillna(0).to_numpy()
        n = len(s)
        up = n / np.sqrt(r.sum())  # mean ratio of a good times this = ratio of the book at equal risk
        d = t.loc[era].loc[s, ["drag 1 tick", "drag used", "drag legs"]].mean() * up
        print(f"  {era}: factor from the mean good to the book {up:.2f}; cost takes from the book's Sharpe ratio: "
              f"{d.iloc[0]:.2f} (1 tick), {d.iloc[1]:.2f} (used), {d.iloc[2]:.2f} (two legs)")
    print("  one contract a good, swing of the account of 100,000 dollars with these goods, years 2006-21: "
          f"{np.sqrt((t.loc['2006-21'].loc[[g for g in sel if ('2006-21', g) in t.index], 'swing $ a year'] ** 2).sum()):,.0f} dollars")

    print("\nCHANCE in 100 to see a true Sharpe ratio after costs in 16 years, one-sided 5%; and to measure 0.75 or more")
    for s in (0, .1, .2, .3, .4, .5, .6, .75, 1.0):
        print(f"  {s:.2f}: seen {100 * norm.cdf(4 * s - 1.645):3.0f}, measured 0.75 or more {100 * norm.cdf(4 * (s - .75)):3.0f}")

    spx = lx.load_index_daily(["^GSPC"])
    col = "close" if "close" in spx else spx.columns[0]
    sp = spx[col].astype(float).resample("W-WED").last().pct_change(fill_method=None).shift(-1)
    a = k.join(sp.rename("spx"), how="inner")
    c = a.corr(min_periods=100)["spx"].drop("spx")
    c2 = a.loc["2006":"2021"].corr(min_periods=100)["spx"].drop("spx")
    print("\nCORRELATION of the weekly move of the gap with the S&P 500, all years to 2021 and 2006-21")
    print(pd.concat([c, c2], axis=1).round(2).T.to_string())

    print("\nLAST WEEKS of the near contract: share of delivery months with at least 12 of the 15 sessions before the")
    print("end of the month before delivery, near and next both quoted")
    for g in FILE:
        w = eia[g] if g in ("crude", "heat", "gas") else wide(lg, g)
        have = tot = 0
        for m in w.columns:
            y, mo = divmod(int(m) - 1, 12)
            if y < 1990:
                continue
            end = pd.Timestamp(y, mo + 1, 1) - pd.offsets.BDay(1)
            x = w[(w.index <= end) & (w.index > end - pd.offsets.BDay(15))]
            if len(x) < 10:
                continue
            tot += 1
            later = x[[c for c in w.columns if c > m]].notna().any(axis=1)
            have += (x[m].notna() & later).sum() >= 12
        print(f"  {g}: {have} of {tot}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
