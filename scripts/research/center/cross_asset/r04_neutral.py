# ruff: noqa: E501
"""Round cross_asset-r04, preferred shares: (1) how closely a basket of all of them follows the fund PFF that could be
sold short against it, 2015 to 2018, swing only; (2) the fund itself to 2021 (a yardstick, no rule); (3) the made-up
market with the soberest shape (busiest lines, middle of the day's range), at more costs.

    python r04_neutral.py <scratch folder>
"""
from __future__ import annotations

import os
import sys
from math import sqrt
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.parquet as pq
from r04_chances import book, chance, market
from r04_preferreds import DESIGN, load

CLEAN = Path(os.environ["QUANTDESK_STORE"]) / "ext/sharadar/clean"
# copied from the fits in r04_chances and r04_cases (lines and days with whole dividends only)
SHAPES = {"middle issuer, all": {"noise": .09, "pull": {2: .036, 5: .325, 10: .846, 160: 5.02}, "stay": 2.2 ** 2 / 252},
          "without the 10 wildest": {"noise": .13, "pull": {2: .24, 10: .372, 20: .94}, "stay": 3.66 ** 2 / 252},
          "busiest, middle of range": {"noise": .0, "pull": {2: .026, 40: 2.31, 80: .81}, "stay": 3.1 ** 2 / 252}}


def main(out: Path) -> None:
    f = pq.ParquetFile(CLEAN / "funds.parquet")
    parts = []
    for g in range(f.num_row_groups):
        x = f.read_row_group(g, columns=["ticker", "date", "closeadj"])
        x = x.filter(pc.and_(pc.is_in(x["ticker"], value_set=pc.unique(__import__("pyarrow").array(["PFF", "SPY", "IEF"]))), pc.less_equal(x["date"], pd.Timestamp("2021-12-31").date())))
        parts.append(x.to_pandas())
    x = pd.concat(parts)
    x["date"] = pd.to_datetime(x.date)
    fund = np.log(x.pivot(index="date", columns="ticker", values="closeadj")).diff()
    p = fund.PFF.dropna()
    for a, b in (("2015-01-01", "2018-12-31"), ("2019-01-01", "2021-12-31"), ("2008-01-01", "2021-12-31")):
        s = p[a:b]
        w = s.cumsum()
        print(f"PFF {a[:4]} to {b[:4]}: {100 * (np.exp(s.mean() * 252) - 1):.1f}% a year, swing {100 * s.std() * sqrt(252):.1f}%, largest loss {100 * (np.exp((w - w.cummax()).min()) - 1):.0f}%; SPY {100 * (np.exp(fund.SPY[a:b].mean() * 252) - 1):.1f}%")
    t, by = load(out)
    r = {}
    for n in t.ticker[t.kind == "pfd"]:
        if n in by:
            v = by[n][by[n].index <= DESIGN]
            ok = ((v.close * v.volume).rolling(63, min_periods=21).median() >= 1e5) & v.closeunadj.between(10, 35)
            r[n] = np.log(v.closeadj).diff().clip(-.3, .3).where(ok)
    b = pd.concat(r, axis=1, sort=True).mean(axis=1)["2015-01-01":]
    z = pd.concat([b.rename("b"), fund], axis=1, join="inner").dropna()
    wk = z.groupby(z.index.to_period("W")).sum()
    beta = np.cov(wk.b, wk.PFF)[0, 1] / wk.PFF.var()
    print(f"basket of all, 2015 to 2018: weekly link with PFF {wk.b.corr(wk.PFF):.2f}, one dollar moves {beta:.2f}; swing a year alone {100 * wk.b.std() * sqrt(52):.1f}%, against PFF {100 * (wk.b - beta * wk.PFF).std() * sqrt(52):.1f}%, against PFF at one dollar {100 * (wk.b - wk.PFF).std() * sqrt(52):.1f}%; link with SPY {wk.b.corr(wk.SPY):.2f}, with IEF {wk.b.corr(wk.IEF):.2f}")
    rng = np.random.default_rng(5)
    issuers = [2] * 32 + [3] * 14 + [4] * 8 + [6] * 6
    print("\nmade-up market, 60 issuers; lead over holding all, % a year; its swing raised by half")
    for name, f_ in SHAPES.items():
        for half in (False, True):
            mk = market(f_, issuers, 16, rng, half)
            for need in (1.0, 1.5, 2.0, 2.5):
                line = []
                for cost in (0.0, 0.3, 0.4, 0.6):
                    d, n = book(mk, 60, need, cost)
                    mu, sd = d.mean() * 252, d.std() * sqrt(252) * 1.5
                    line.append(f"{cost}: {mu:+.2f} ({mu / sd:+.2f}; {chance(mu / sd, 3)}, {chance(mu / sd, 4)}, {chance(mu / sd, 8)})")
                print(f"{name:26s} {'half' if half else 'full'} need {need} {n:4.1f} changes | cost: lead (ratio; chance 3, 4, 8 years) " + " | ".join(line))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
