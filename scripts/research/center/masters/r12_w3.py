"""masters-r12, links 1, 4 and 6: news that stays against hurry that turns; money; trend, curve."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r12_door as door
import r12_lab as lab
from r12_w2 import XS, add, panel_slope

COST = pd.read_csv(door.ROOT / "config/research/ma_positions_costs.csv").set_index("good")
LATER = ["d1_5", "d6_10", "d11_15", "d1_10", "d1_15"]


def months(x: pd.Series) -> pd.Series:
    v = pd.to_numeric(x, errors="coerce")
    return v // 10000 * 12 + v // 100 % 100


def more(p: pd.DataFrame) -> pd.DataFrame:
    """Trend inside the year and slope of the curve, both on the day of the print."""
    parts = []
    for g, d in p.groupby("good"):
        d = d.copy()
        r = np.log1p(door.returns(g))
        t = r.groupby(r.index.year).transform(lambda s: s.rolling(60, min_periods=55).sum())
        c = door.curve(g)
        gap = months(c.carry_contract) - months(c.price_contract)
        slope = ((c.carry / c.price).where((c.price > 0) & (c.carry > 0)).pipe(np.log)) / -gap
        slope = slope.where(gap != 0).ffill(limit=5)
        day = pd.DatetimeIndex(d.available)
        d["trend"] = t.reindex(day, method="ffill", tolerance=pd.Timedelta(days=5)).to_numpy()
        d["curve"] = slope.reindex(day, method="ffill", tolerance=pd.Timedelta(days=5)).to_numpy()
        parts.append(d)
    return pd.concat(parts).sort_index()


def ranks(p: pd.DataFrame, k: str) -> pd.Series:
    by = p.groupby(level=0)[k]
    return (by.rank() - 1) / (by.transform("count") - 1) * 2 - 1


def main() -> None:
    p = more(add(lab.prepared(lab.panel())))
    p["bp"] = p.good.map(COST.round_trip_bp) / 100
    p["thin"] = p.good.map(COST.thin) == 1
    p["rq"], p["rp"] = ranks(p, "q_s"), ranks(p, "past_s")
    p["both"] = p.rq + p.rp
    print(
        "price move in thirds (down) by hedgers' change in thirds (across): next 10 days, per cent"
    )
    cell = p.assign(
        a=pd.cut(p.rp, 3, labels=["fell", "mid", "rose"]),
        b=pd.cut(p.rq, 3, labels=["sold", "mid", "bought"]),
    )
    ex = cell.d1_10 - cell.groupby(level=0).d1_10.transform("mean")
    print(
        ex.groupby([cell.a, cell.b], observed=True)
        .agg(["mean", "count"])
        .unstack()
        .round(2)
        .to_string()
    )
    for by in ("q_s", "past_s", "both"):
        print(f"\ntop less bottom quarter by {by}, per cent; cost of one renewal of both sides")
        t = lab.sorts(p, by, [*LATER, "bp", "trend", "curve"], lags=3).round(3)
        print(t[["mean", "t"]].T.to_string())
    print("\nthe sum of ranks, only goods that are not thin")
    q = p[~p.thin]
    print(lab.sorts(q, "both", LATER, lags=3).round(3)[["mean", "t"]].T.to_string())
    print(lab.sorts(q, "q_s", LATER, lags=3).round(3)[["mean", "t"]].T.to_string())
    for c in (True, False):
        print("thin" if c else "not thin", panel_slope(p[p.thin == c], "d1_10_s", XS))
    print("\nwith trend of 60 days and slope of the curve held equal (weeks from April on)")
    d = p.dropna(subset=["trend", "curve"]).copy()
    d["trend_s"] = d.trend * 100 / d.scale / 12**0.5
    d["curve_s"] = d.curve.clip(-0.05, 0.05) * 100
    print("same rows, without", panel_slope(d, "d1_10_s", XS))
    print("with             ", panel_slope(d, "d1_10_s", [*XS, "trend_s", "curve_s"]))
    for k in ("past_s", "trend_s", "curve_s"):
        o = [x for x in [*XS, "trend_s", "curve_s"] if x != k]
        print(k, panel_slope(d, "d1_10_s", [k, *o]))


if __name__ == "__main__":
    main()
