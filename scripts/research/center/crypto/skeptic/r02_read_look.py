# ruff: noqa: E501
"""Skeptic, crypto-r02, the ordered read: forced closings, best cases, SIREN, funding stamps and the last cases by hand against raw files; and what the result excludes. No other form, group, hold, stop or hedge.

    python r02_read_look.py <scratch folder with read.pkl>
"""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import r02_result_raw as raw
from scipy.stats import t as student

raw.LAST = "2026-11"
D, H, HOME = raw.D, raw.H, raw.STORE / "nl_results/center/crypto/newperp"
own, later, like = pickle.load(open(Path(sys.argv[1]) / "read.pkl", "rb"))
T, T1 = (pd.read_csv(HOME / f"step{i}_cases.csv", parse_dates=["decision", "week"]) for i in (2, 1))


def ends(x):
    return x["day"] + H, x["day"] + 7 * D + H


print("FORCED: level / entry; high and close of the bar / level; bars whose high (close) lies at or above it; step of a 5-minute close near it; dollars of the bar in thousands, of the median bar of the day before; spot's top until then / level")
for x in own:
    if x["forced"] is None:
        continue
    a, b = ends(x)
    f = raw.span(x["sym"], "5m", a, b)
    near = f.close[(f.index > x["forced"] - H) & (f.index <= x["forced"] + H)].pct_change().abs().max()
    s = raw.spot(x["sym"], a, b)
    med = f.quote[(f.index > x["forced"] - D) & (f.index < x["forced"])].median()
    print(f"  {x['sym']:14s} {x['day']:%Y-%m-%d} {x['forced']:%m-%d %H:%M} level {x['level'] / x['entry']:.4f}, funding {x['so far']:+.3f}, high {x['high'] / x['level']:.4f}, close {x['bar_close'] / x['level']:.4f}, bars {x['bars above']} ({x['closes above']}), "
          f"step {near:.1%}, {f.quote[x['forced']] / 1e3:,.0f} ({med / 1e3:,.0f}), ten {x['long']:+.1%}, spot {'none' if s is None else format(s.high[s.index <= x['forced'] + pd.Timedelta(minutes=5)].max() / x['level'], '.3f')}")

print("\nTEN BEST")
for i in T.sort_values("net", ascending=False).index[:10]:
    x = own[i]
    a, b = ends(x)
    h, s = raw.span(x["sym"], "1h", a - H, b), raw.spot(x["sym"], a - H, b)
    c = "none" if s is None or pd.isna(s.close.asof(a)) else f"{1 - s.close.asof(b) / s.close.asof(a):+.3f}"
    print(f"  {x['sym']:16s} {x['day']:%Y-%m-%d} {x['entry']:.6g} -> {h.close.asof(b):.6g} short {x['short']:+.3f} (spot {c}), largest hour {h.close.pct_change().abs().max():.1%}, hours {len(h) - 1}, funding {x['funding']:+.4f}, ten {x['long']:+.3f}")

print("\nSIREN in the ten, over threefold between two hours")
for nm, xs in (("cases", own), ("later", later), ("like", like)):
    for x in xs:
        if x and "SIRENUSDT" in x["legs"]:
            a, b = ends(x)
            h = raw.span("SIRENUSDT", "1h", a - H, b)
            r = h.close / h.close.shift()
            i = r.sub(1).abs().idxmax()
            if max(r.max(), 1 / r.min()) > 3:
                w = (h.index >= i - 4 * H) & (h.index <= i + 4 * H)
                print(f"  {nm}: {x['sym']} {x['day']:%Y-%m-%d}, leg {x['legs']['SIRENUSDT']:+.1%}, hour {i}: closes {h.close[w].round(4).tolist()}, million dollars {(h.quote[w] / 1e6).round(0).tolist()}, silent hours {168 - len(h[h.index > a])}")
m = [x["legs"]["SIRENUSDT"] for x in own if "SIRENUSDT" in x["legs"]]
print("  in the ten of", len(m), "cases of the claim; its part of the mean result", f"{sum(m) / 10 / len(own):+.2%}")

rows = []
for x in own:
    a, b = ends(x)
    h = raw.span(x["sym"], "1h", a, b)
    r = pd.concat([v for k in pd.period_range(a, b, freq="M") if (v := raw.rates(x["sym"], str(k))) is not None])
    r = r[(r.index > a) & (r.index <= b)]
    gap = r.index.to_series().diff().dropna().dt.total_seconds() / 3600
    rows.append((x["sym"], x["day"], len(r), gap.max(), gap.min(), r.abs().max(), 168 - len(h), h.close.pct_change().abs().max(), r.index.duplicated().sum(), ((r.index[0] - a).total_seconds() / 3600), x["short funding"]))
F = pd.DataFrame(rows, columns=["sym", "day", "stamps", "widest", "narrowest", "rate", "silent", "step", "double", "first", "paid"])
print("\nFUNDING STAMPS a case:", F.stamps.value_counts().sort_index().to_dict(), "| widest gap in hours", F.widest.value_counts().to_dict(), "| first stamp later than the widest gap", int((F["first"] > F.widest).sum()), "| double", int(F.double.sum()), "| cases with a stamp in the hour of the fill",
      sum(int((raw.rates(x["sym"], f"{x['day']:%Y-%m}").index == x["day"] + H).any()) for x in own), "| largest rate", F.rate.max(), "| over 2%", int((F.rate > .0201).sum()))
print("largest sums paid by a short held to the end", F.sort_values("paid").head(4)[["sym", "day", "paid", "stamps", "rate"]].to_string(index=False))
print("PRICES: cases with a silent hour", int((F.silent > 0).sum()), "| hourly step over 50%", F[F.step > .5][["sym", "day", "step"]].values.tolist())
z = [(k, f"{x['day']:%Y-%m-%d}", round(v, 2)) for x in own for k, v in x["legs"].items() if abs(np.log1p(v)) > np.log(2)]
print("legs of the ten that more than doubled or halved:", z)
print("\nCASES FROM SEPTEMBER 2026 ON")
for i, x in enumerate(own):
    if x["day"] >= pd.Timestamp("2026-08-25"):
        a, b = ends(x)
        h, s = raw.span(x["sym"], "1h", a - D - H, b), raw.spot(x["sym"], a, b)
        print(f"  {x['sym']:14s} {x['day']:%Y-%m-%d} dollars of the first day {h.quote[h.index <= x['day']].sum() / 1e6:.0f} million, {x['entry']:.6g} -> {h.close.asof(b):.6g}, short {x['short']:+.3f}, ten {x['long']:+.3f}, funding {x['funding']:+.4f}, hours {len(h)}, stamps {x['stamps']}, spot {'none' if s is None else 'yes'}, {T['ended by'][i]}")


def stat(d, col="net"):
    x, w = d[col].to_numpy(), d.week.to_numpy()
    g = np.bincount(np.unique(w, return_inverse=True)[1], x - x.mean())
    return x.mean(), float(np.sqrt((g**2).sum() * len(g) / (len(g) - 1)) / len(x)), len(g)


print("\nWHAT IT EXCLUDES")
for nm, d in (("read", T), ("development and read together, NOT BLIND", pd.concat([T1, T]))):
    m, e, g = stat(d, "before costs")
    q = student.ppf(.95, g - 1)
    m2, e2, _ = stat(d)
    print(f"  {nm}: {len(d)} cases, {g} weeks; before costs {m:+.2%}, error {e:.2%}, one-sided 95% at most {m + q * e:+.2%}, at least {m - q * e:+.2%}; net {m2:+.2%}, error {e2:.2%}, t {m2 / e2:.2f}, at most {m2 + q * e2:+.2%}")
    for true in (.039, .0195, .055):
        print(f"     if {true:.2%} were true, a figure this low or lower in {100 * student.cdf((m - true) / e, g - 1):.0f} of 100")
m, e, g = stat(T)
print(f"  stakes to another word: AGAINST {-m * len(T):+.2f}; p 0.10 {(student.ppf(.90, g - 1) * e - m) * len(T):+.1f}; CONFIRMED {(student.ppf(.95, g - 1) * e - m) * len(T):+.1f} of a stake in all")
f2, f1 = T["ended by"] == "forced", T1["ended by"] == "forced"
print(f"\nMEAN AND MEDIAN: 28 forced cases bring {T.net[f2].sum() / len(T):+.2%} of the mean, the other 242 {T.net[~f2].sum() / len(T):+.2%}; development {T1.net[f1].sum() / len(T1):+.2%} and {T1.net[~f1].sum() / len(T1):+.2%}")
A = pd.concat([T.assign(f=f2.astype(float), r=1), T1.assign(f=f1.astype(float), r=0)])
p = A.groupby("r").f.mean()
c = np.where(A.r == 1, 1 / len(T), -1 / len(T1)) * (A.f - A.r.map(p))
s = pd.Series(c.to_numpy()).groupby(A.week.to_numpy()).sum()
se = float(np.sqrt((s**2).sum() * len(s) / (len(s) - 1)))
from scipy.stats import fisher_exact  # noqa: E402

print(f"FORCED {p[1]:.1%} against {p[0]:.1%}: difference {p[1] - p[0]:+.1%}, error by week {se:.1%}, t {(p[1] - p[0]) / se:.2f}, two-sided p {2 * student.sf(abs(p[1] - p[0]) / se, len(s) - 1):.2f}; exact without weeks {fisher_exact([[28, 242], [17, 265]])[1]:.2f}")
n1 = T1.kind == "new"
print(f"   new coins of development {int((f1 & n1).sum())} of {int(n1.sum())}, known {int((f1 & ~n1).sum())} of {int((~n1).sum())}")
lead = (T["before costs"] - T["like day, before costs"]).dropna()
print(f"LIKE DAY: lead {lead.mean():+.2%} over {len(lead)}; the old coins themselves {T['like day, before costs'].mean():+.2%} before costs")
