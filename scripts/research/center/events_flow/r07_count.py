# ruff: noqa  (exploratory research code)
"""events_flow-r07: how often a limit order in the closing auction would be filled, and by what. Counts only, no return after the auction.
Run: python r07_count.py > docs/research/center/departments/events_flow/notes/events_flow-r07_count.txt"""

import numpy as np
import pandas as pd
from r07_build import OUT

pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 40)
r = pd.read_parquet(OUT / "frame.parquet")
assert r.date.max() < pd.Timestamp("2022-01-01")
BP = 1e4
DIST = (.0025, .005, .01, .015, .02, .03)
r["way"] = r.auc / r.p1545 - 1                      # from the price seen to the auction
r["drift"] = r.p1600 / r.p1545 - 1                  # up to the last trade before 16:00
r["push"] = r.auc / r.p1600 - 1                     # the auction against that last trade
r["push_vw"] = r.auc / r.vw1600 - 1                 # the same against the mean price of the last minute (less bounce)
r["usd"] = r.auc * r.auc_size
r["ex2"] = np.where(r.ex.isin(["T", "Q"]), "Nasdaq", np.where(r.ex == "N", "NYSE", "other"))
r["year"] = r.date.dt.year
r["crash"] = (r.date >= "2020-02-20") & (r.date <= "2020-04-30")
r["in_bar"] = (r.auc >= r.b_lo * (1 - 2e-4)) & (r.auc <= r.b_hi * (1 + 2e-4)) & (r.b_vol >= .99 * r.auc_size)
r["daily_ok"] = (r.auc / r.d_close - 1).abs() < 1e-3
r["vendor_ok"] = np.where(r.closeunadj.notna(), (r.auc / r.closeunadj - 1).abs() < 1e-3, True)
r["cross_ok"] = np.where(r.close_cross.notna(), (r.auc / r.close_cross - 1).abs() < 1e-3, True)
r["fresh"] = (r.age1545 <= 5) & (r.age1600 <= 2)
r["sound"] = r.in_bar & r.daily_ok & r.vendor_ok & r.cross_ok & r.fresh
r["gname"] = r.grp.map({1: "S&P 500, Nasdaq-100", 2: "S&P 400", 3: "S&P 600"})
NDAY = r.date.nunique()


def top10(d):
    v = d.value_counts()
    return v.head(10).sum() / max(v.sum(), 1) * 100


def fills(q, limit, sign=1):
    """Filled orders of a frame: auction strictly under the limit (sign 1, purchase) or over it (-1, short sale)."""
    w, p = sign * q.way, sign * q.push
    f = q[w < -limit].copy()
    f["pushed"] = p[f.index] <= .5 * w[f.index]
    return f


def row(q, f):
    c = f[f.pushed]
    return dict(orders=len(q), filled=len(f), per_10000=round(len(f) / len(q) * 1e4, 1), days=f.date.nunique(), pushed=len(c), pushed_days=c.date.nunique(), pushed_pct=round(len(c) / max(len(f), 1) * 100, 1),
                top10_pct=round(top10(f.date), 1), top10_pushed=round(top10(c.date), 1), crash_pct=round(f.crash.mean() * 100, 1), crash_pushed=round(c.crash.mean() * 100, 1),
                way=round(f.way.mean() * BP, 0), drift=round(f.drift.mean() * BP, 0), push=round(f.push.mean() * BP, 0), push_med=round(f.push.median() * BP, 0), push_of_pushed=round(c.push.mean() * BP, 0))


def table(q, limits, sign=1):
    return pd.DataFrame([dict(limit=lim, **row(q, fills(q, lim, sign))) for lim in limits]).to_string(index=False)


print(f"events_flow-r07, count of 31 December 2026. {len(r)} share-days, {NDAY} days, {r.label.nunique()} names, {r.date.min():%Y-%m-%d} to {r.date.max():%Y-%m-%d}. No return after the auction.")
print("way = drift + push; pushed = at least half of the way came in the auction. bp. top10 = share of the ten fullest days, %. crash = 20 Feb to 30 Apr 2020.\n")

print("0. SOUNDNESS OF THE PRINT, %. Rows: all share-days; auction 0.5% or more off the last trade; 1%; 2%")
for nm, q in (("all", r), *((f"push at least {x:.1%}", r[r.push.abs() >= x]) for x in (.005, .01, .02))):
    print(f"  {nm:22s} n {len(q):8d} in its own bar {q.in_bar.mean() * 100:6.2f}  daily close {q.daily_ok.mean() * 100:6.2f}  second vendor {(q.vendor_ok[q.closeunadj.notna()]).mean() * 100:6.2f} (has {q.closeunadj.notna().mean() * 100:.0f})  cross {(q.cross_ok[q.close_cross.notna()]).mean() * 100:6.2f} (n {int(q.close_cross.notna().sum())})  fresh {q.fresh.mean() * 100:6.2f}  rival print {(q.rivals > 0).mean() * 100:5.2f}  all sound {q.sound.mean() * 100:6.2f}")
print("  by exchange, all sound, push at least 1%:", (r[r.push.abs() >= .01].groupby("ex2").sound.agg(["size", "mean"])).round(3).to_dict("index"))
print("  by year:", (r[r.push.abs() >= .01].groupby("year").sound.agg(["size", "mean"])).round(3).to_dict("index"))
bad = r[~r.sound]
s = r[r.sound].copy()
print("  kept", len(s), "\n")

print("1. PURCHASES, limit under the last trade before 15:45, all sizes"); print(table(s, DIST), "\n")
print("   the same without the soundness rules"); print(table(r, DIST), "\n")
print("   SHORT SALES, limit over it"); print(table(s, DIST, -1), "\n")
s["wsig"] = s.way / s.sig
print("   limit in daily swings of the share (60 days before)")
for k in (.25, .5, 1.):
    f = s[s.wsig < -k].copy(); f["pushed"] = f.push <= .5 * f.way
    print("  ", k, row(s, f))
at = {lim: int(((s.auc / (s.p1545 * (1 - lim)) - 1).abs() < 5e-5).sum()) for lim in DIST}
print("   at the limit to the hundredth of a per cent, not counted as filled:", at, "\n")

print("2. BY SIZE OF SHARE (purchases)")
for g, q in s.groupby("gname"):
    print(g); print(table(q, (.005, .01, .02)))
print("\n3. BY YEAR (purchases): filled / pushed / pushed days")
for lim in (.005, .01, .02):
    f = fills(s, lim); print(lim, {int(y): (len(x), int(x.pushed.sum()), x[x.pushed].date.nunique()) for y, x in f.groupby("year")})
print("\n   BY EXCHANGE"); 
for lim in (.005, .01, .02):
    f = fills(s, lim); print(lim, {y: (len(x), int(x.pushed.sum()), x[x.pushed].date.nunique()) for y, x in f.groupby("ex2")})

print("\n4. RESULTS THAT EVENING OR NEXT MORNING, other 8-K that evening: share of the filled, of the pushed, of all orders, %")
for lim in (.005, .01, .02):
    f = fills(s, lim); c = f[f.pushed]
    print(lim, "results", [round(x.res.mean() * 100, 2) for x in (f, c, s)], "other 8-K", [round(x.f8k.mean() * 100, 2) for x in (f, c, s)])

print("\n5. KNOWN FORCED DAYS: filled and pushed per 10,000 orders; days; share of all pushed cases, %")
for nm, m in (("other days", ~s.forced), ("month end", s.month_end), ("third Friday", s.third_fri), ("quarter's third Friday", s.quarter_fri), ("Russell day", s.russell), ("MSCI month end", s.msci), ("any forced", s.forced)):
    q = s[m]; o = []
    for lim in (.005, .01, .02):
        f = fills(q, lim); c = f[f.pushed]; al = fills(s, lim); al = al[al.pushed]
        o.append((round(len(f) / len(q) * 1e4, 1), round(len(c) / len(q) * 1e4, 1), c.date.nunique(), round(len(c) / max(len(al), 1) * 100, 1)))
    print(f"  {nm:24s} days {q.date.nunique():5d}", o)

print("\n6. TOGETHER OR ALONE: middle push of all shares that day, bp, where the pushed cases stand")
med = s.groupby("date").push.median() * BP
print("  the days: ", med.quantile([.01, .05, .25, .5, .75, .95, .99]).round(1).to_dict())
for lim in (.005, .01, .02):
    c = fills(s, lim); c = c[c.pushed]; m = c.date.map(med); n = c.groupby("date").size()
    print(lim, f"pushed cases on days with a middle push under -5 bp: {(m < -5).mean() * 100:.1f}% (such days {(med < -5).sum()}); alone or in pairs {(n <= 2).sum()} of {len(n)} days, {n[n <= 2].sum()} of {len(c)} cases; names {c.label.nunique()}, ten names hold {c.label.value_counts().head(10).sum() / len(c) * 100:.0f}%")

print("\n7. THE PUSH ALONE (auction against the last trade), whatever came before: share-days per 10,000, days")
for lim in (.0025, .005, .01, .02):
    d, u, v = s[s.push < -lim], s[s.push > lim], s[s.push_vw < -lim]
    print(lim, f"down {len(d) / len(s) * 1e4:.1f} on {d.date.nunique()} days, up {len(u) / len(s) * 1e4:.1f} on {u.date.nunique()}, down against the last minute's mean {len(v) / len(s) * 1e4:.1f}; by size", {g: round(len(x) / (s.gname == g).sum() * 1e4, 1) for g, x in d.groupby("gname")})

print("\n8. NASDAQ LINE: order by 15:58, limit under the last trade before 15:57")
q = s[(s.ex2 == "Nasdaq") & s.p1557.notna()].copy(); q["way"] = q.auc / q.p1557 - 1
print(table(q, (.0025, .005, .01, .02)))
q = s[(s.ex2 == "Nasdaq") & s.p1557.notna()]; print("   the same shares from 15:45"); print(table(q, (.0025, .005, .01, .02)))

print("\n9. SIZE OF THE CLOSING AUCTION in thousand dollars: 5th, 25th, 50th percentile; pushed cases at 1% beside it; size against the usual one of 20 days, median")
c = fills(s, .01); c = c[c.pushed]
for g in sorted(s.gname.unique()):
    a, b = s[s.gname == g], c[c.gname == g]
    print(f"  {g:22s}", (a.usd.quantile([.05, .25, .5]) / 1e3).round(0).tolist(), (b.usd.quantile([.05, .25, .5]) / 1e3).round(0).tolist(), round((a.auc_size / a.usual).median(), 2), round((b.auc_size / b.usual).median(), 2))

print("\n10. SEEN BEFORE BY P07 B (about): pushed cases in the lowest tenth of push/swing of their size group with an auction twice the usual size")
s["low"] = (s.push / s.sig).groupby([s.date, s.grp]).rank(pct=True) <= .1
for lim in (.005, .01, .02):
    c = fills(s, lim); c = c[c.pushed]; big = c.auc_size >= 2 * c.usual
    print(lim, f"lowest tenth {c.low.mean() * 100:.0f}% (looked at as the plain gap), with the large auction {(c.low & big).mean() * 100:.0f}%")

print("\n11. ORDERS THAT AN ACCOUNT CAN BIND: the N shares of the day with the largest swing (known the evening before); filled a year, pushed a year, days with a fill a year")
s["rk"] = s.groupby("date").sig.rank(ascending=False, method="first")
s["fallrk"] = (s.p1545 / s.groupby("label").d_close.shift(1) - 1).groupby(s.date).rank(method="first")
Y = NDAY / 252
for nm, k in (("largest swing", "rk"), ("largest fall by 15:45", "fallrk")):
    for n in (25, 50, 100, 10_000):
        q = s[s[k] <= n]; o = []
        for lim in (.005, .01, .02):
            f = fills(q, lim); o.append((lim, round(len(f) / Y, 1), round(f.pushed.sum() / Y, 1), round(f.date.nunique() / Y, 1)))
        print(f"  {nm}, {n if n < 10_000 else 'all'} orders a day:", o)
s.to_parquet(OUT / "sound.parquet", index=False)
