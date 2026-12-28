# ruff: noqa: E501
"""Second pass, part 3: the small-account book as the calm half; part 4: what a test from 2022 could show."""

from math import erf

import numpy as np
import pandas as pd
from lib import CUT, HERE, SCRATCH, log, monthly, stats
from p2_lib import P2
from p2_small import V21, P, signals, whole

pd.set_option("display.width", 250)
S = pd.read_parquet(SCRATCH / "p2/small_books.parquet")
L = pd.read_parquet(SCRATCH / "p2/long.parquet").loc["1984":]
assert max(S.index.max(), L.index.max()) <= CUT
D = SCRATCH.parent / "portfolio/draft"


def load(n):
    return pd.read_parquet(D / f"{n}.parquet")["net"].loc[:CUT]


def mix(a, b, ix):
    """Half and half, reset at each month end, 5 bp a unit moved (as the first pass's T3)."""
    X = np.column_stack([a.reindex(ix).fillna(0), b.reindex(ix).fillna(0)])
    cur, out, last = np.array([0.5, 0.5]), [], None
    for day, x in zip(ix, X, strict=True):
        c = 0.0
        if last is not None and day.month != last.month:
            c = np.abs(cur - 0.5).sum() * 5e-4
            cur = np.array([0.5, 0.5])
        g = float(cur @ x)
        out.append(g - c)
        cur = cur * (1 + x) / (1 + g)
        last = day
    return pd.Series(out, ix)


CR = {str(k): v for k, v in P2["crash_months"].items()}


def table(label, mom, market, halves, a, rfr):
    ix = mom.loc[a:].index
    mm = monthly(market.loc[a:])
    worst = mm.nsmallest(round(len(mm) / 10)).index
    rows = []
    for name, h in {**halves, "momentum half itself": mom, "US market": market}.items():
        h = h.reindex(ix).fillna(0)
        for form, y in (("alone", h), ("half and half", mix(mom, h, ix))):
            if form != "alone" and name in ("momentum half itself", "US market"):
                continue
            s = stats(y)
            r = {"sample": label, "calm half": name, "form": form, "ret": s["ret"], "vol": s["vol"], "SR": stats(y - rfr.reindex(ix).fillna(0))["sr"], "dd": s["dd"],
                 "corr momentum": monthly(y).corr(monthly(mom.loc[a:])), "corr market": monthly(y).corr(mm), "worst tenth of market months": monthly(y).reindex(worst).mean()}
            r |= {k: ((1 + y.loc[u:v]).prod() - 1 if pd.Timestamp(u) >= ix[0] else np.nan) for k, (u, v) in CR.items()}
            rows.append(r)
            log("P2-3", f"{label} | {name} | {form}", f"{a} to 2021", f"ret {s['ret']:.1%} vol {s['vol']:.1%} SR {r['SR']:.2f} dd {s['dd']:.0%}")
    return rows


rf = L["rf"]
gold = P.R0["GOLD_micro"]
futs = {n: S[f"S3 half and half|{k}"] for n, k in (("carry and trend, 25k", "25k"), ("carry and trend, 50k", "50k"), ("carry and trend, 100k", "100k"), ("carry and trend, 23 markets fractional", "23"), ("carry and trend, 52 markets", "52"))}
futs |= {"carry alone, 50k": S["S1 carry|50k"], "trend alone, 50k": S["S2 trend|50k"]}
tot = {k: (v.reindex(L.index).fillna(0) + rf) for k, v in futs.items()}
simple = {"10-year Treasuries": L["ust10"], "gold": gold.reindex(L.index).fillna(0) + rf, "T-bills": rf}
bill = load("tbill")
mom = load("mom").loc["2008-03-03":]
ix = mom.index
sl = pd.DataFrame({n: load(n).reindex(ix) for n in ("ev20", "ev25", "in42")})
sl["ev20"] = sl["ev20"].fillna(bill.reindex(ix))
W0 = pd.Series({"ev20": 0.25, "ev25": 0.20, "in42": 0.55})
cur, out, last = W0.copy(), [], None
for day, x in sl.fillna(0).iterrows():     # the draft's calm half, reset monthly
    if last is not None and day.month != last.month:
        cost, cur = (cur - W0).abs().sum() * 5e-4, W0.copy()
    else:
        cost = 0.0
    g = float((cur * x).sum())
    out.append(g - cost)
    cur, last = cur * (1 + x) / (1 + g), day
calm = pd.Series(out, ix)
rows = table("2008-03 to 2021, draft momentum", mom, L["market"], {"existing calm half": calm, **tot, **simple}, "2008-03", rf)
rows += table("1984 to 2021, published winners", L["winners"], L["market"], {**tot, **simple}, "1984", rf)
d = pd.DataFrame(rows)
d.round(4).to_csv(HERE / "p2_calm.csv", index=False)
print(d.round(3).drop(columns="sample").to_string())

print("\nrounding luck: S3 with 41 account sizes from 80 to 120% of the size, Sharpe 2009-21")
p = P.book(signals(P)["S3 half and half"])[1].fillna(0)
for acc in P2["accounts_usd"]:
    z = pd.Series([stats(whole(p, acc * f)[0].loc["2009":])["sr"] for f in np.linspace(0.8, 1.2, 41)])
    z0 = pd.Series([stats(whole(p, acc * f)[0].loc["1984":"2008"])["sr"] for f in np.linspace(0.8, 1.2, 41)])
    txt = f"Sharpe 2009-21 min {z.min():.2f}, median {z.median():.2f}, max {z.max():.2f}; 1984-2008 median {z0.median():.2f}"
    print(acc, txt)
    log("P2-2", f"S3, {acc // 1000}k, account size varied 80 to 120%", "2009-2021", txt)

print("\nworst days of the 50k and fractional book")
r50 = S["S3 half and half|50k"]
n = whole(p, 5e4)[1]
for day in r50.nsmallest(4).index:
    c = (n.loc[day] * V21 * P.R0.loc[day]).sort_values()
    print(day.date(), f"{r50[day]:.1%}", "fractional", f"{S['S3 half and half|23'][day]:.1%}", "52 markets", f"{S['S3 half and half|52'].get(day, np.nan):.1%}", {k: (round(float(v)), float(n.loc[day, k]), round(float(P.R0.loc[day, k]), 3)) for k, v in c.head(2).items()})

print("\nyears of the 50k book and equity direction")
yr = (1 + r50).groupby(r50.index.year).prod() - 1
print(yr.round(2).to_dict())
b = r50.loc["2009":]
print("without 2014", round(stats(b[b.index.year != 2014])["sr"], 2), "52 without 2014", round(stats(S["S3 half and half|52"].loc["2009":][lambda x: x.index.year != 2014])["sr"], 2))

print("\nlongest time below an old high since 2009 (still open at the end of 2021 counts), and 2016-2021")
for k in ("25k", "50k", "100k", "23", "52"):
    r = S[f"S3 half and half|{k}"].loc["2009":].fillna(0)
    v = (1 + r).cumprod()
    hi = [*v.index[v >= v.cummax()], v.index[-1]]
    gap, start = max((y - x, x) for x, y in zip(hi[:-1], hi[1:], strict=True))
    s = stats(r.loc["2016":])
    txt = f"longest time below the old high {gap.days / 365.25:.1f} years from {start.date()}; 2016-21 excess ret {s['ret']:.1%} SR {s['sr']:.2f}"
    print(k, txt)
    log("P2-2", f"S3, {k}, time under water and 2016-21", "2009-2021", txt)

print("\n\nwhat a test could show")
for name, mo in (("2022-01 to 2024-03 (file with stated terms)", 27), ("2022-01 to 2026-12 (needs new data)", 60)):
    for sr in (0.2, 0.3, 0.4, 0.6, 0.8):
        t = sr * (mo / 12) ** 0.5
        power = 0.5 * (1 - erf((1.96 - t) / 2**0.5))
        print(name, "true Sharpe", sr, "expected t", round(t, 2), "chance of t above 1.96", f"{power:.0%}", "chance of a loss over the period", f"{0.5 * (1 - erf(t / 2**0.5)):.0%}")
