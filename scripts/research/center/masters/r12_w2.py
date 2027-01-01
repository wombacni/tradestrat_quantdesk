"""masters-r12, links 3 to 5: where the sign of link 1 sits: days, goods, years, need, strain."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r12_lab as lab

NEAR = [
    "HEATOIL",
    "GASOILINE",
    "PLAT",
    "PALLAD",
    "COPPER",
    "OATIES",
    "SOYMEAL",
    "SOYOIL",
    "OJ",
    "MILK",
]
XS = ["q_s", "past_s", "past2_s", "since_s"]


def add(p: pd.DataFrame) -> pd.DataFrame:
    """Conditions known when the order is given. Nothing looks past the day of the print."""
    p = p.copy().sort_index()
    by = p.groupby("good")
    p["near"] = p.good.isin(NEAR)
    week = p.groupby(level=0)
    p["need"] = week.hp52.rank(pct=True) > 0.5  # much hedging among the goods of this week
    p["far"] = by.hp.transform(lambda s: (s - s.rolling(52, min_periods=40).mean()).abs())
    p["far"] = week.far.rank(pct=True) > 0.5  # hedgers far from their usual level
    p["run"] = by.q.transform(lambda s: np.sign(s).rolling(4).sum().abs()) == 4
    loss = -(p.hp * -1) * p.past / 100  # hedgers' gain in the week: net long times price move
    p["loss"] = loss.groupby(p.good).transform(lambda s: s.rolling(4, min_periods=3).sum())
    p["loss"] = p.groupby("good").loss.transform(lambda s: s.expanding(20).rank(pct=True)) > 0.75
    p["wild"] = (p.past_s.abs() > 1.0).astype(bool)
    return p


def panel_slope(p: pd.DataFrame, y: str, xs: list[str]) -> tuple[float, float, int]:
    """All rows at once, week means taken out, error by week: for groups too small week by week."""
    d = p[[y, *xs]].dropna()
    z = d[xs].clip(-4, 4)
    z = z - z.groupby(level=0).transform("mean")
    v = d[y] - d[y].groupby(level=0).transform("mean")
    x = z.to_numpy()
    inv = np.linalg.pinv(x.T @ x)
    b = inv @ x.T @ v.to_numpy()
    e = x * (v.to_numpy() - x @ b)[:, None]
    g = pd.DataFrame(e, index=d.index).groupby(level=0).sum().to_numpy()
    meat = g.T @ g
    for k in (1, 2):
        c = g[k:].T @ g[:-k] * (1 - k / 3)
        meat = meat + c + c.T
    se = np.sqrt(np.diag(inv @ meat @ inv))
    return b[0], b[0] / se[0], len(d)


def show(x: tuple[float, float, int]) -> str:
    return f"{x[0]:+.4f} t {x[1]:+.2f} n {x[2]}"


def main() -> None:
    p = add(lab.prepared(lab.panel()))
    print("slope of the next ten days on the hedgers' change, past prices held equal (panel)")
    for y in ("early_s", "d1_5_s", "d6_10_s", "d11_15_s", "d1_10_s"):
        print(y, show(panel_slope(p, y, XS)))
    print("\ncondition: with / without (d1_10)")
    for c in ("near", "need", "far", "run", "loss", "wild"):
        a, b = (panel_slope(p[p[c] == v], "d1_10_s", XS) for v in (True, False))
        print(f"{c:5s} with {show(a)} | without {show(b)}")
    print("\nby year")
    for y, d in p.groupby(p.index.year):
        other = panel_slope(d, "d1_10_s", ["past_s", "q_s", "past2_s", "since_s"])
        print(y, show(panel_slope(d, "d1_10_s", XS)), "past price", show(other))
    print("\nby good, each alone over time (week means kept)")
    for g, d in p.groupby("good"):
        x = d[["d1_10_s", *XS]].dropna()
        a = np.column_stack([np.ones(len(x)), x[XS].clip(-4, 4)])
        b = np.linalg.lstsq(a, x.d1_10_s, rcond=None)[0]
        print(f"{g:10s} change {b[1]:+.3f}  past {b[2]:+.3f}  n {len(x)}")


if __name__ == "__main__":
    main()
