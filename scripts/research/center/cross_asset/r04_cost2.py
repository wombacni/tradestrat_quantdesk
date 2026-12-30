# ruff: noqa: E501
"""Round cross_asset-r04, gate 2: what a change of the series costs. Three estimates of the spread on days on the list
(count years to 2021, no return): Abdi and Ranaldo 2017 (close against the middle of two days' ranges), Corwin and Schultz
2012 (range of two days against two single ones), Roll 1984 on the line against its sisters. Negative values stay in the
mean, so that calm lines are not pushed up. Then the same on days on which the rule could buy (line cheap against its own
mean), and how much trades. A change is half the spread of the line sold and half of the line bought: one spread.

    python r04_cost2.py <scratch folder>
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from r04_list import panel
from r04_preferreds import load


def main(out: Path) -> None:
    t, z = panel(out)
    _, by = load(out, clean=False)
    on = pd.concat({n: o.on for n, o in z.items()}, axis=1, sort=True).fillna(False).astype(bool)
    tr = pd.concat({n: o.tr for n, o in z.items()}, axis=1, sort=True).where(on)
    cik = pd.Series({n: t.cik[n] for n in tr})
    k = 4 * np.log(2) - 0
    rows = []
    for _, g in cik.groupby(cik):
        ns = list(g.index)
        if len(ns) < 2:
            continue
        sub = tr[ns]
        two = on[ns].sum(axis=1) >= 2
        for n in ns:
            others = sub.drop(columns=n).mean(axis=1)
            rel = (sub[n] - others).where(two)
            dev = rel - rel.rolling(126, min_periods=60).mean()
            x = by[n]
            d = pd.DataFrame({"on": (on[n] & two), "dev": dev, "rel": rel.diff()}).reindex(x.index)
            h, lo, c = np.log(x.high), np.log(x.low), np.log(x.close)
            m = (h + lo) / 2
            traded = x.volume > 0
            d["ar"] = 4 * (c - m) * (c - m.shift(-1))
            d["ar"] = d.ar.where(traded & traded.shift(-1, fill_value=False))
            # Corwin and Schultz, the second day's range moved by the night's gap
            up = (lo.shift(-1) - c).clip(lower=0) + (h.shift(-1) - c).clip(upper=0)
            h2, l2 = h.shift(-1) - up, lo.shift(-1) - up
            beta = (h - lo) ** 2 + (h2 - l2) ** 2
            gamma = (np.maximum(h, h2) - np.minimum(lo, l2)) ** 2
            q = 3 - 2 * np.sqrt(2)
            alpha = (np.sqrt(2 * beta) - np.sqrt(beta)) / q - np.sqrt(gamma / q)
            d["cs"] = (2 * (np.exp(alpha) - 1) / (1 + np.exp(alpha))).where(traded & traded.shift(-1, fill_value=False) & (h > lo))
            d["roll"] = -d.rel * d.rel.shift(-1)
            d["roll"] = d.roll.where(d.rel.abs().lt(.1) & d.rel.shift(-1).abs().lt(.1))
            d["usd"], d["vol"], d["n"], d["y"] = x.close * x.volume, x.volume, n, x.index.year
            d["ends"] = ((x.close - x.low).abs() < .005) | ((x.high - x.close).abs() < .005)
            rows.append(d[d.on.fillna(False).astype(bool) & (d.index >= "2015-01-01")])
    d = pd.concat(rows)
    _ = k

    def est(g: pd.DataFrame) -> pd.Series:
        """Per line and year first, then the middle and the mean over the lines."""
        u = g.groupby(["n", "y"]).agg(ar=("ar", "mean"), cs=("cs", "mean"), roll=("roll", "mean"), c=("ar", "count"))
        u = u[u.c >= 20]
        sg = lambda v: np.sign(v) * np.sqrt(np.abs(v))  # noqa: E731
        ar, cs, ro = 100 * sg(u.ar), 100 * u.cs, 200 * sg(u.roll)
        pooled = 100 * sg(u.ar.mean())
        return pd.Series({"lines": len(u), "AR middle": ar.median(), "AR 75th": ar.quantile(.75), "AR pooled": pooled, "CS middle": cs.median(), "CS 75th": cs.quantile(.75), "Roll middle": ro.median(), "Roll 75th": ro.quantile(.75)})

    print("spread in % of the price; a change costs one spread. By year")
    print(pd.DataFrame({y: est(g) for y, g in d.groupby("y")}).T.round(2).to_string())
    a, b = d[d.y <= 2018], d[d.y >= 2019]
    lines = {"2015 to 2018, all days": a, "  cheap against own mean by 1.5%": a[a.dev < -.015], "  dear by 1.5%": a[a.dev > .015], "  100k to 300k a day": a[a.usd.groupby(a.n).transform("median").between(1e5, 3e5)],
             "  over 300k a day": a[a.usd.groupby(a.n).transform("median") > 3e5], "2019 to 2021, all days": b, "  without February to May 2020": b[~((b.index >= "2020-02-20") & (b.index <= "2020-05-31"))]}
    small = {k_: est(g.assign(y=0)) for k_, g in lines.items()}
    print("\n" + pd.DataFrame(small).T.round(2).to_string())
    print("\nhow much trades, share of line-days on the list")
    for name, g in (("2015 to 2018", a), ("2019 to 2021", b), ("2015 to 2018, cheap by 1.5%", a[a.dev < -.015])):
        print(f"{name}: no trade {(g.vol == 0).mean():.2%}; under 5,000 dollars {(g.usd < 5e3).mean():.1%}; under 20,000 {(g.usd < 2e4).mean():.1%}; under 50,000 {(g.usd < 5e4).mean():.1%}; middle {g.usd.median():,.0f}; last price at the day's high or low {g.ends.mean():.0%}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
