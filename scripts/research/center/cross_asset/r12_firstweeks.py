# ruff: noqa: E501
"""Round cross_asset-r12, breaking question (a), second half: can a new paper be bought in its first weeks, and at what cost?

Dollars traded, days without trade, two estimates of the spread (Abdi and Ranaldo 2017, Corwin and Schultz 2012, as in
r04_cost2.py), and the width of the day (what the hard fill "worse side of the next day's range" costs), by the age of the
paper in sessions. No return, no level of a price.

    python r12_firstweeks.py <scratch folder>
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

AGES = [(0, 0), (1, 4), (5, 9), (10, 19), (20, 39), (40, 62), (63, 125), (126, 251), (252, 755), (756, 9999)]


def days(out: Path) -> pd.DataFrame:
    """One row a paper and session with age, dollars, and the pieces of the two estimates."""
    t = pd.read_parquet(out / "papers.parquet").set_index("ticker")
    d = pd.read_parquet(out / "days.parquet")
    d = d[d.ticker.isin(t.index[t.par25])].copy()
    d["age"] = d.groupby("ticker").cumcount()
    # papers that were in the file before 2015 are of unknown age; they count as older ones
    old = d.ticker.map(t["new"]).eq(False)
    d.loc[old, "age"] += 756
    d = d[(d.date >= "2015-01-01") & (d.close > 0) & (d.low > 0)]
    h, lo, c = np.log(d.high), np.log(d.low), np.log(d.close)
    g = d.ticker
    nx = lambda s: s.groupby(g).shift(-1)  # noqa: E731
    traded = (d.volume > 0) & (nx(d.volume) > 0)
    m = (h + lo) / 2
    d["ar"] = (4 * (c - m) * (c - nx(m))).where(traded)
    up = (nx(lo) - c).clip(lower=0) + (nx(h) - c).clip(upper=0)
    h2, l2 = nx(h) - up, nx(lo) - up
    beta = (h - lo) ** 2 + (h2 - l2) ** 2
    gamma = (np.maximum(h, h2) - np.minimum(lo, l2)) ** 2
    q = 3 - 2 * np.sqrt(2)
    alpha = (np.sqrt(2 * beta) - np.sqrt(beta)) / q - np.sqrt(gamma / q)
    d["cs"] = (2 * (np.exp(alpha) - 1) / (1 + np.exp(alpha))).where(traded & (h > lo))
    d["width"] = (d.high - d.low) / d.close
    d["hardbuy"] = (d.high - d.close) / d.close
    d["usd"] = d.closeunadj * d.volume * d.close / d.closeunadj
    d["kind"] = d.ticker.map(t.kind)
    d["cik"] = d.ticker.map(t.cik)
    return d


def table(d: pd.DataFrame) -> pd.DataFrame:
    rows = {}
    for lo, hi in AGES:
        x = d[d.age.between(lo, hi)]
        if not len(x):
            continue
        u = x.groupby("ticker").agg(ar=("ar", "mean"), cs=("cs", "mean"), usd=("usd", "median"), width=("width", "mean"), hb=("hardbuy", "mean"))
        sg = lambda v: np.sign(v) * np.sqrt(np.abs(v))  # noqa: E731
        by = x.groupby("ticker").ar.mean().mean()
        rows[f"{lo} to {hi}"] = {
            "papers": x.ticker.nunique(), "dollars a day, lower quarter": u.usd.quantile(.25) / 1e3, "middle (thousand)": u.usd.median() / 1e3, "no trade %": 100 * (x.volume == 0).mean(),
            "under 50k %": 100 * (x.usd < 5e4).mean(), "AR middle %": 100 * sg(u.ar).median(), "AR pooled %": 100 * sg(by), "CS middle %": 100 * u.cs.median(),
            "day's width %": 100 * u.width.median(), "close to high %": 100 * u.hb.median()}
    return pd.DataFrame(rows).T.round(2)


def main(out: Path) -> None:
    d = days(out)
    print("age in sessions since the first price; 2015 to 2021; spread in % of the price, buying and selling once costs one spread\n")
    print(table(d).to_string())
    for name, x in {"preferred shares": d[d.kind == "pfd"], "small bonds": d[d.kind == "etd"], "2015 to 2018": d[d.date < "2019"], "2019 to 2021 without February to May 2020": d[(d.date >= "2019") & ~d.date.between("2020-02-20", "2020-05-31")]}.items():
        print(f"\n{name}\n" + table(x).to_string())
    y = d[d.age.between(20, 62)]
    u = y.groupby("ticker").usd.median()
    print("\npapers whose middle day in sessions 20 to 62 trades more than 50,000 dollars:", f"{(u > 5e4).mean():.0%};", "more than 100,000:", f"{(u > 1e5).mean():.0%};", "more than 300,000:", f"{(u > 3e5).mean():.0%}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
