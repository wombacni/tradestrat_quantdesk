# ruff: noqa: E501
"""Count for events_flow-r02: cases by year and scatter, from stand-in windows of the same companies. No mean is computed for printing.

Every excess return is centred within its calendar year before its spread is taken; no data after 2021 is loaded.
    QUANTDESK_STORE=... python scripts/research_center.py run -- python scripts/research/center/events_flow/r02_count.py
"""
import os
from math import erf, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

from quantdesk import us_panel

EXT = Path(os.environ["QUANTDESK_STORE"]) / "ext"
END = pd.Timestamp("2021-12-31")


def chance(effect, se):
    """Chance in 100 to pass a one-sided 5% test."""
    return 50 * (1 + erf((effect / se - 1.645) / sqrt(2)))


def error(e, key):
    """Error of the mean case with cases of one key counted as one cluster; the year's mean is out."""
    e = e.dropna(subset=["x"])
    x = e.x - e.groupby(e.day.dt.year).x.transform("mean")
    s = x.groupby(e[key]).sum()
    return sqrt((s**2).sum() * len(s) / max(len(s) - 1, 1)) / len(e), x.std(), len(e), len(s)


def show(name, sets, sizes, key="week"):
    r = [error(s, key) for s in sets if len(s) > 10]
    se, sd = np.mean([a[0] for a in r]), np.mean([a[1] for a in r])
    print(f"{name:62s} cases {np.mean([a[2] for a in r]):5.0f} clusters {np.mean([a[3] for a in r]):4.0f} | scatter of a case {sd:6.1%} | error {se:6.2%} (from {min(a[0] for a in r):.2%} to {max(a[0] for a in r):.2%}) | 80 of 100 see {2.487 * se:5.1%} | "
          + "; ".join(f"at {x:.1%}: {chance(x, se):.0f}, half {chance(x / 2, se):.0f}" for x in sizes))


class Windows:
    def __init__(self, p, bench):
        self.p, self.cal = p, p.close.index
        self.c = p.close.ffill(limit=5).to_numpy()
        self.b = p.close[bench].to_numpy() if isinstance(bench, str) else bench.to_numpy()
        self.col = {k: i for i, k in enumerate(p.close.columns)}

    def run(self, rows, a, b):
        """rows: (label, day index). Excess return from close i+a to close i+b; nothing past the end."""
        out = []
        for lab, i in rows:
            s, e = i + a, i + b
            if s < 0 or e >= len(self.cal):
                continue
            j = self.col[lab]
            x = self.c[e, j] / self.c[s, j] - 1 - (self.b[e] / self.b[s] - 1)
            out.append((lab, self.cal[i], x))
        d = pd.DataFrame(out, columns=["label", "day", "x"])
        d["week"] = d.day.dt.strftime("%G-%V")
        d["month"] = d.day.dt.strftime("%Y-%m")
        return d


def listings(members):
    m = pd.read_csv(EXT / "alpaca_daily/manifest.csv")
    m["first"] = pd.to_datetime(m["first"])
    g = members.groupby("label").agg(fm=("date", "min"), cik=("cik", "first"))
    n = m[(m["first"] >= "2016-02-01") & (m["first"] <= END)].merge(g, left_on="label", right_index=True)
    # a company number that had another label before is a rename or a second share class
    lab = m.merge(g, left_on="label", right_index=True)
    old = lab.groupby("cik")["first"].min()
    n = n[n["first"] <= n.cik.map(old).fillna(n["first"]) + pd.Timedelta(days=5)]
    act = pd.read_parquet(EXT / "alpaca_daily/corporate_actions.parquet", columns=["type", "new_symbol", "ex_date", "process_date"])
    spun = set(act[act.type.isin(["spin_offs", "name_changes"])].new_symbol.dropna())
    n["spun"] = n["symbol"].isin(spun)
    n["gap"] = (n.fm - n["first"]).dt.days
    return n


def main():
    k = pd.read_parquet(EXT / "us_smid_universe/clean/membership.parquet")
    k = k[k.date <= END]
    p = us_panel.load(["sp400", "sp600", "r1000", "r2000"], start="2017-01-04", end="2021-12-31", extra=["SPY"])
    have = set(p.close.columns)
    bench = "IWM" if "IWM" in have else None
    if bench is None:
        r = p.close.pct_change(fill_method=None).clip(-0.5, 1.0).where(p.member)
        bench = (1 + r.mean(axis=1).fillna(0)).cumprod()
    w = Windows(p, bench)
    cal = p.close.index
    dv = p.dollar_volume.rolling(20, min_periods=10).median()

    print("== Listings (first bar) that reach an index within 165 days, spin-offs and renames known to the feed out")
    n = listings(k)
    n = n[n.label.isin(have)]
    print("  all first bars:", n.groupby(n["first"].dt.year).size().to_dict())
    n = n[(n.gap >= 0) & (n.gap <= 165)]
    print("  in an index within 165 days:", n.groupby(n["first"].dt.year).size().to_dict(), "of them named as spin-off or rename:", int(n.spun.sum()))
    n = n[~n.spun]

    def at(days, floor=5e6):
        rows = []
        for r in n.itertuples():
            i = int(cal.searchsorted(r.first + pd.Timedelta(days=days)))
            if i >= len(cal) or i < 10:
                continue
            j = w.col[r.label]
            if not (p.price.iat[i - 7, j] >= 5 and dv.iat[i - 7, j] >= floor):
                continue
            rows.append((r.label, i))
        return rows

    ev = at(180)
    y = pd.Series([cal[i].year for _, i in ev]).value_counts().sort_index()
    print("  day 180 inside the data, price from 5 dollars, 5 million a day:", y.to_dict(), "weeks:", len({cal[i].strftime('%G-%V') for _, i in ev}))
    big = at(180, 20e6)
    print("  the same with 20 million a day:", pd.Series([cal[i].year for _, i in big]).value_counts().sort_index().to_dict())
    print("  median price move of a day is not shown; median dollar volume a day (million):", round(float(np.median([dv.iat[i - 7, w.col[lab]] for lab, i in ev])) / 1e6, 1))
    stand = (100, 115, 130, 215, 235, 255)
    show("lock-up end, 5 sessions before to 1 after (short)", [w.run(at(d), -6, 1) for d in stand], (0.015, 0.03))
    show("  the same, 20 million a day", [w.run(at(d, 20e6), -6, 1) for d in stand], (0.015, 0.03))
    show("lock-up over, bought 1 session after, 20 sessions (long)", [w.run(at(d), 1, 21) for d in (90, 100, 110, 225, 245)], (0.02, 0.03))
    show("lock-up over, bought 1 session after, 60 sessions (long)", [w.run(at(d), 1, 61) for d in (250, 270, 290)], (0.03, 0.05))
    up = pd.concat([w.run(at(d), -6, 1) for d in stand]).x
    print("  a short over 7 sessions in the stand-in windows, share that rose against the index by 20, 30, 50, 100%:", [f"{(up > t).mean():.2%}" for t in (.2, .3, .5, 1.0)], "worst", f"{up.max():.0%}")
    up = pd.concat([w.run(at(d), 1, 21) for d in (90, 100, 110, 225, 245)]).x
    print("  over 20 sessions:", [f"{(up > t).mean():.2%}" for t in (.2, .3, .5, 1.0)], "worst", f"{up.max():.0%}")

    print("\n== New listings bought by the index funds at a quarter end (last ten sessions before the change)")
    rows = []
    for r in n.itertuples():
        q = r.fm
        d = pd.Timestamp(q.year, q.month, 1) + pd.offsets.MonthEnd(0)
        fri = pd.date_range(d - pd.Timedelta(days=31), d, freq="W-FRI")
        fri = fri[fri.month == d.month]
        eff = fri[-1] if d.month == 6 else fri[2]
        i = int(cal.searchsorted(eff))
        j = w.col[r.label]
        if i - 12 < 0 or i >= len(cal) or pd.isna(p.price.iat[i - 11, j]) or p.price.iat[i - 11, j] < 5:
            continue
        rows.append((r.label, i, d.month))
    t = pd.DataFrame(rows, columns=["label", "i", "m"])
    t["day"] = cal[t.i]
    print("  cases by date:", t.groupby(t.day.dt.strftime("%Y-%m")).size().to_dict())
    base = [(a, b) for a, b in zip(t.label, t.i, strict=True)]
    show("new listings, ten sessions, clusters = dates", [w.run(base, s, s + 10) for s in (15, 25, 35)], (0.02, 0.04), key="day")

    print("\n== Stocks that fall through 5 dollars after a year above it (fund house rules, margin rules)")
    px = p.price
    for lim, tag in ((5, "real"), (6, "stand-in"), (7.5, "stand-in"), (9, "stand-in")):
        above = (px.shift(1).rolling(120, min_periods=120).min() >= lim) & (px < lim) & (dv >= 3e6) & p.member
        ij = np.argwhere(above.to_numpy())
        rows = [(px.columns[j], i) for i, j in ij]
        if tag == "real":
            s = pd.Series([cal[i] for _, i in rows])
            print("  cases by year:", s.dt.year.value_counts().sort_index().to_dict(), "weeks:", s.dt.strftime("%G-%V").nunique(), "in March 2020:", int(((s.dt.year == 2020) & (s.dt.month == 3)).sum()))
        else:
            for h in (20, 60):
                show(f"  first close under {lim}, {h} sessions from the day after", [w.run(rows, 1, 1 + h)], (0.03, 0.05), key="month")

    print("\n== Companies that leave the Russell 2000 at the end of June and are in no other list, still traded")
    r2 = k[k["index"].isin(["Russell 2000", "Russell 1000", "S&P MidCap 400", "S&P SmallCap 600"])]
    by = {d: set(g.label) for d, g in r2.groupby("date")}
    ds = sorted(by)
    out = {}
    for a, b in zip(ds[:-1], ds[1:], strict=True):
        if b.month != 6:
            continue
        i = int(cal.searchsorted(b)) - 1
        gone = [x for x in by[a] - by[b] if x in have and i + 20 < len(cal) and pd.notna(px.iat[min(i + 20, len(cal) - 1), w.col[x]])]
        out[b.year] = (len(gone), sum(1 for x in gone if dv.iat[i, w.col[x]] >= 1e6), round(float(np.nanmedian([dv.iat[i, w.col[x]] for x in gone])) / 1e6, 2) if gone else None)
    print("  year: (all, from 1 million a day, median dollars a day in million):", out)


if __name__ == "__main__":
    main()
