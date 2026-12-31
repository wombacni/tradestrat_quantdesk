# ruff: noqa: E501
"""events_flow-r08: scatter, chance to see an effect, cost, money. The way from a reopening to the closing auction is used ONLY after every day was multiplied by one random sign;
no mean, no sign, no split by outcome is printed. Run: python r08_bill.py > docs/research/center/departments/events_flow/notes/events_flow-r08_bill.txt"""

import glob

import gap_common as g
import numpy as np
import pandas as pd
import r08_count as c
from r08_common import LIM, OUT, S
from scipy.stats import norm

BP, SEED = 1e4, 8
RNG = np.random.default_rng(SEED)


def official_close():
    """Largest `6` of the day, else the largest `M` (data sheet alpaca_auctions, final rule); 2017 to 2021."""
    p = pd.concat([pd.read_parquet(f, columns=["label", "date", "p", "s", "c"], filters=[("side", "==", "c"), ("c", "in", ["6", "M"])]) for f in glob.glob(str(S / "ext/alpaca_auctions/raw/*.parquet"))], ignore_index=True)
    p["date"] = pd.to_datetime(p.date).astype("datetime64[ns]")
    assert p.date.max() < LIM
    return p[p.p > 0].assign(six=p.c == "6").sort_values(["six", "s"], ascending=False).drop_duplicates(["label", "date"])[["label", "date", "p", "s"]].rename(columns={"p": "close", "s": "close_size"})


def add_way(x, entry, cl):
    """Way to the official close, at once hidden behind one random sign a day. The honest column never leaves this function."""
    x = x.merge(cl, on=["label", "date"], how="left")
    d = pd.read_parquet(OUT.parent / "ef_r01/day.parquet", columns=["label", "date", "d_close", "d_volume", "auct"])
    x = x.merge(d.assign(date=d.date.astype("datetime64[ns]")), on=["label", "date"], how="left")
    out = x.close.fillna(x.auct).fillna(x.d_close)       # raw daily closes are wrong on some days with a late pause (8 of 281 pauses, up to 19%), so they come last
    days = np.sort(x.date.unique())
    sign = pd.Series(RNG.choice([-1, 1], len(days)), index=days)
    x["hidden"] = (out / x[entry] - 1) * x.date.map(sign)
    return x


def error(x, col="hidden"):
    """Standard error of the pooled mean with days as clusters; and of the mean of the day means."""
    v = x[["date", col]].dropna()
    s = v.groupby("date")[col].agg(["sum", "size", "mean"])
    return np.sqrt((s["sum"] ** 2).sum()) / s["size"].sum() * BP, np.sqrt((s["mean"] ** 2).sum()) / len(s) * BP, len(v), len(s)


def chance(e, se):
    """One-sided 5%."""
    return round(100 * norm.cdf(e / se - 1.645))


if __name__ == "__main__":
    h = c.pauses()
    D = h[h.pause & (h.side < 0) & (h["last"] >= 5)].copy()
    D["date"] = D.date.astype("datetime64[ns]")
    D = D.sort_values(["date", "a"])
    cl = official_close()
    D = add_way(D, "re_open", cl)
    D["first"] = ~D.duplicated(["label", "date"])
    D["spring"] = c.spring(D.date)
    D["res"] = False
    k = D[D["first"] & (D.date >= "2017-01-03")]
    nw = c.news(k)
    D.loc[k.index, "res"] = (nw.res | nw.f8k).to_numpy()
    f = pd.read_parquet(OUT / "falls.parquet")
    f = f[(f.side < 0) & (f.lively >= .9) & (f.p_then >= 5) & (f.t < 940) & (f.end == 960) & (f.hole_after < 4)].copy()
    f["date"] = f.date.astype("datetime64[ns]")
    f = add_way(f, "p_five", cl)
    f["spring"] = c.spring(f.date)
    print("prices of the way out found:", round(D.hidden.notna().mean(), 3), "of the pauses,", round(f.hidden.notna().mean(), 3), "of the comparison")

    print("\n1. SCATTER to the closing auction (random sign a day), error of the mean by day, chance in 100 to see 25 / 50 / 100 / 200 bp after costs (one-sided 5%)")
    sets = {"all, first of the day": D["first"], "outside Feb-Apr 2020, first": D["first"] & ~D.spring, "  of these no filing known": D["first"] & ~D.spring & ~D.res, "  of these filing known": D["first"] & ~D.spring & D.res,
            "outside, S&P 500 and Nasdaq-100": D["first"] & ~D.spring & (D.grp == 1), "outside, S&P 400 and 600": D["first"] & ~D.spring & (D.grp > 1), "outside, every pause": ~D.spring}
    for nme, m in sets.items():
        x = D[m]
        if len(x) < 5:
            print(f"  {nme:34s} n {len(x)}")
            continue
        a, b, n, d = error(x)
        print(f"  {nme:34s} n {n:5d} days {d:4d}  swing of a case {np.sqrt((x.hidden**2).mean()) * BP:5.0f} bp, middle size {x.hidden.abs().median() * BP:4.0f}; error by case {a:5.0f}, by day {b:5.0f}; chance by case", [chance(e, a) for e in (25, 50, 100, 200)], "by day", [chance(e, b) for e in (25, 50, 100, 200)])
    for nme, m in (("comparison outside", ~f.spring), ("comparison spring 2020", f.spring)):
        a, b, n, d = error(f[m])
        print(f"  {nme:34s} n {n:5d} days {d:4d}  swing {np.sqrt((f[m].hidden**2).mean()) * BP:5.0f} bp; error by case {a:5.0f}, by day {b:5.0f}")

    print("\n2. COST there and back, bp, model of ef_gap_auction (floor 7), and the order against the reopening")
    d = pd.read_parquet(OUT.parent / "ef_r01/day.parquet", columns=["label", "date", "d_close", "d_volume"]).sort_values(["label", "date"])
    d["adv"] = (d.d_close * d.d_volume).groupby(d.label).transform(lambda v: v.rolling(20, min_periods=10).median().shift(1))
    x = D[D["first"] & ~D.spring].drop(columns=["d_close", "d_volume", "auct"]).merge(d[["label", "date", "adv"]].assign(date=d.date.astype("datetime64[ns]")), on=["label", "date"], how="left")
    print("  usual trade a day, million dollars, 10/50/90%:", (x.adv / 1e6).quantile([.1, .5, .9]).round(0).to_list(), "; dollars in the reopening bar, thousand, 5/25/50%:", (x.re_vol * x.re_open / 1e3).quantile([.05, .25, .5]).round(0).to_list())
    for usd in (2500, 5000):
        z = g.cost_bp(usd, x.adv.dropna())
        print(f"  {usd}: once {z.mean():.1f}, twice {2 * z.mean():.1f}; order as part of the reopening bar, middle {(usd / (x.re_vol * x.re_open)).median():.2%}, 95th {(usd / (x.re_vol * x.re_open)).quantile(.95):.1%}")

    print("\n3. MONEY on 25,000 dollars, fully paid, out the same evening")
    yrs = 5.0
    for places, usd in ((5, 5000), (10, 2500)):
        for nme, m in (("with spring 2020", D["first"]), ("without", D["first"] & ~D.spring)):
            t = D[m & (D.date >= "2017-02-01")].groupby("date").cumcount() < places
            n = int(t.sum())
            print(f"  {places} places of {usd}, {nme:17s}: {n / yrs:6.1f} trades a year; % of the account a year at 25 / 50 / 100 / 200 bp a case after costs:", [round(n / yrs * usd * e / BP / 25000 * 100, 2) for e in (25, 50, 100, 200)])

    print("\n4. LARGEST LOSS to expect if nothing is earned but the swing is as seen: 2,000 paths with new random signs a day, % of the account, middle and 95th of the paths")
    for places, usd in ((5, 5000), (10, 2500)):
        t = D[D["first"]].dropna(subset=["hidden"])
        t = t[t.groupby("date").cumcount() < places]
        p = (t.hidden * usd / 25000).groupby(t.date).sum().to_numpy()
        paths = (RNG.choice([-1, 1], (2000, len(p))) * p).cumsum(1)
        dd = (np.maximum.accumulate(np.maximum(paths, 0), 1) - paths).max(1)
        print(f"  {places} places of {usd}: {np.median(dd):.1%}, {np.quantile(dd, .95):.1%}; largest single day (either way) {np.abs(p).max():.1%}")

    print("\n5. COULD ANY SAMPLE DECIDE IT? arithmetic from the error by day outside spring 2020 (first of the share that day)")
    x = D[D["first"] & ~D.spring]
    _, e, _, d = error(x)
    for nme, k in (("2016 to 2021 as counted", d), ("with 2022 to 2026 (114 days more, any price)", d + 114)):
        print(f"  {nme:46s} {k:4d} days, error {e * np.sqrt(d / k):4.0f} bp, chance for 25 / 50 / 100 / 200 bp", [chance(b, e * np.sqrt(d / k)) for b in (25, 50, 100, 200)])
    for b in (50, 100, 200):
        print(f"  days needed for 60 chances in 100 at {b} bp: {d * (e / (b / (1.645 + norm.ppf(.6)))) ** 2:,.0f}; there are about {d / 6:.0f} a year")
