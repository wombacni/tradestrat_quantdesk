# ruff: noqa: E501
"""Round cross_asset-r04, gate 1, second half: the list of the screen, day by day, with the repaired dividends, and what
leaves it. Counts to 2021; the gap's moves to 31 Dec 2018 only. No signal, no return of a rule. Statistics only.

A line is on the list on day t, by what is known at t's close: preferred share, 10 to 35 dollars as traded, 100,000
dollars a day (middle of 63 sessions, 21 at least), at least one dividend, the last one not more than 100 days ago, all so far within 2% of their middle (the first and one stub apart), and a sister on the list as well.

    python r04_list.py <scratch folder>
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from r04_chances import fit, show
from r04_classes import LAGS, variogram
from r04_preferreds import DESIGN, load

FLOOR, WAIT = 1e5, 100


def line(x: pd.DataFrame, g: pd.DataFrame | None) -> pd.DataFrame:
    """Total return index (dividend put back on its day), and the reasons to be off the list, known at each close."""
    o = pd.DataFrame(index=x.index)
    c = x.closeunadj
    usd = x.close * x.volume
    o["size"] = usd.rolling(63, min_periods=21).median()
    o["usd"] = usd
    o["price"] = c
    o["mid"] = (x.high + x.low) / 2 * (c / x.close)
    d = pd.Series(0.0, x.index)
    last = pd.Series(pd.NaT, x.index)
    steady = pd.Series(True, x.index)
    if g is not None and len(g):
        g = g.sort_values("date")
        at = np.searchsorted(x.index.to_numpy(), g.date.to_numpy())
        seen: list[float] = []
        for i, (day, v) in zip(at, zip(g.date, g.value, strict=True), strict=True):
            seen.append(v)
            if i < len(x):
                d.iloc[i] += v
                last.iloc[i] = day
                w = seen[1:] if len(seen) > 1 else seen
                m = float(np.median(w))
                off = sum(abs(q / m - 1) > .02 for q in w)
                steady.iloc[i:] = off <= (1 if len(w) >= 4 else 0)
    o["div"] = d
    o["tr"] = np.log((c + d) / c.shift(1)).fillna(0).cumsum()
    o["trmid"] = o.tr + np.log(o.mid / c)
    age = (pd.Series(x.index, x.index) - last.ffill()).dt.days
    o["paid"] = age <= WAIT
    o["steady"] = steady
    o["par"] = c.between(10, 35)
    o["big"] = o["size"] >= FLOOR
    o["on"] = o.par & o.big & o.paid & o.steady
    return o


def panel(out: Path) -> tuple[pd.DataFrame, dict]:
    t, by = load(out, clean=False)
    t = t[t.kind == "pfd"].set_index("ticker")
    p = pd.read_parquet(out / "r04_dividends.parquet")
    g = dict(list(p.groupby("ticker")))
    return t, {n: line(by[n], g.get(n)) for n in t.index if n in by and len(by[n]) >= 63}


def main(out: Path) -> None:
    t, z = panel(out)
    filed = pd.read_parquet(out / "r04_dividends.parquet")
    found = set(filed[filed.how == "found"].ticker)
    gone = t.isdelisted.eq("Y")
    rows = []
    for n, o in z.items():
        q = o[(o.index >= "2015-01-01") & o.par & o.big]
        for y, k in q.groupby(q.index.year):
            rows.append({"n": n, "cik": t.cik[n], "y": y, "gone": bool(gone[n]), "days": len(k), "on": k.on.sum(), "unpaid": (~k.paid).sum(), "changed": (k.paid & ~k.steady).sum(), "found": n in found})
    r = pd.DataFrame(rows)
    print("share of line-days of 10 to 35 dollars and 100,000 dollars a day that stay, and why the others leave")
    e = r.groupby(["y", "gone"])[["days", "on", "unpaid", "changed"]].sum()
    e = e[["on", "unpaid", "changed"]].div(e.days, axis=0).round(2)
    e["lines"] = r.groupby(["y", "gone"]).n.nunique()
    e["never on"] = r.groupby(["y", "gone", "n"]).on.sum().eq(0).groupby(["y", "gone"]).sum()
    e["repaired lines on"] = r[r.found & (r.on > 0)].groupby(["y", "gone"]).n.nunique()
    print(e.fillna(0).unstack().to_string())

    on = pd.concat({n: o.on for n, o in z.items()}, axis=1, sort=True).fillna(False).astype(bool)
    on = on[on.index >= "2015-01-01"]
    cik = pd.Series({n: t.cik[n] for n in on})
    k = on.T.groupby(cik).sum().T
    two = k.where(k >= 2)
    day = pd.DataFrame({"issuers": two.notna().sum(axis=1), "series": two.sum(axis=1)})
    print("\nissuers with two or more on the list, and their series, middle day of the year:")
    print(day.groupby(day.index.year).median().astype(int).T.to_string())
    print("smallest and largest day by year, issuers:", {y: (int(g.min()), int(g.max())) for y, g in day.issuers.groupby(day.index.year)})

    def shape(name: str, col: str, names_ok) -> None:
        tot: dict = {}
        for c, g in cik.groupby(cik):
            ns = [n for n in g.index if names_ok(n)]
            for i in range(len(ns)):
                for j in range(i + 1, len(ns)):
                    x = z[ns[i]].join(z[ns[j]], lsuffix="_a", rsuffix="_b", how="inner")
                    x = x[(x.index >= "2015-01-01") & (x.index <= DESIGN)]
                    ok = x.on_a & x.on_b if len(x) else None
                    if ok is None or ok.sum() < 40:
                        continue
                    u = tot.setdefault(c, {h: [0.0, 0] for h in LAGS})
                    for h, (v, n) in variogram(x[col + "_a"] - x[col + "_b"], ok).items():
                        u[h][0] += v
                        u[h][1] += n
        m = pd.DataFrame([{h: 1e4 * v / n if n else np.nan for h, (v, n) in u.items()} for u in tot.values()])
        v = m.median().to_numpy(float)
        print(f"\n{name}: issuers {len(m)}; middle issuer, root of the mean squared change % " + " ".join(f"{h}:{np.sqrt(q):.2f}" for h, q in zip(LAGS, v, strict=True)))
        if np.isfinite(v).all():
            show("   ", v, fit(v))

    print("\nthe gap on the list, 2015 to 2018")
    shape("all, last price", "tr", lambda n: True)
    shape("all, middle of the day's range", "trmid", lambda n: True)
    shape("only lines with dividends on file", "tr", lambda n: n not in found)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
