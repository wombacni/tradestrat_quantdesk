# ruff: noqa  (exploratory research code)
"""events_flow-r07: shares that index funds must sell in one closing auction (they leave an index the next day). Counts and past swing only; no return after that auction.

Dates: first session out of the list, from the daily lists of the S&P 500 and Nasdaq-100 (`quantdesk.universes`). The S&P 400 and 600 lists in the store are quarterly, their
days of change are not known: shown as such, not counted as cases. Run: python r07_leavers.py > .../notes/events_flow-r07_leavers.txt"""

import numpy as np
import pandas as pd
from r07_build import LIM, OUT, S
from scipy.stats import norm

from quantdesk import universes

c = pd.read_parquet(OUT / "close.parquet")
cal = pd.DatetimeIndex(np.sort(c.date.unique()))
px = pd.read_parquet(S / "ext/us_panel/price.parquet", filters=[("date", "<", LIM), ("date", ">=", pd.Timestamp("2016-06-01"))]); px = px if px.index.name == "date" else px.set_index("date")
op, cl = (pd.read_parquet(S / f"ext/us_panel/{f}.parquet", filters=[("date", "<", LIM), ("date", ">=", pd.Timestamp("2016-06-01"))]) for f in ("open", "close"))
op, cl = (x if x.index.name == "date" else x.set_index("date") for x in (op, cl))
night = (op.astype("float64") / cl.astype("float64").shift(1) - 1).clip(-.3, .3)          # dated by the morning
night = night.sub(night.mean(axis=1), axis=0)
rows = []
for nm in ("sp500", "ndx100"):
    m = universes.interval_mask(universes.intervals(nm), cal)
    out = (m.shift(1, fill_value=False) & ~m).stack(); inn = (~m.shift(1, fill_value=True) & m).stack()
    for side, q in (("leaves", out), ("enters", inn)):
        for d, lab in q[q].index:
            if d <= pd.Timestamp("2017-01-31"): continue
            k = cal.get_loc(d); eve = cal[k - 1]
            alive = lab in px and px[lab].loc[d:].notna().iloc[:20].sum() >= 15                       # still trades: no takeover, no end
            past = night[lab].loc[:eve].tail(60) if lab in night else pd.Series(dtype=float)
            a = c[(c.label == lab) & (c.date == eve)]
            rows.append(dict(list=nm, side=side, eve=eve, label=lab, alive=alive, sd=past.std() * 1e4, auction=len(a) > 0, big=(a.auc_size.iloc[0] / c[(c.label == lab) & (c.date < eve)].auc_size.tail(20).median()) if len(a) else np.nan, usd=(a.auc.iloc[0] * a.auc_size.iloc[0] / 1e6) if len(a) else np.nan))
t = pd.DataFrame(rows); t["year"] = t.eve.dt.year
print("cases by list, side, year: all / still trading 15 of the next 20 days / separate evenings of these")
for (l, s), q in t.groupby(["list", "side"]):
    a = q[q.alive]; print(f"  {l} {s}:", {int(y): (len(z), int(z.alive.sum()), z[z.alive].eve.nunique()) for y, z in q.groupby("year")}, "sum", len(q), len(a), a.eve.nunique(), f"| auction against the usual one, median {a.big.median():.0f} times, {a.usd.median():.0f} m dollars; a night's scatter before the event, median {a.sd.median():.0f} bp, root of the mean square {np.sqrt((a.sd ** 2).mean()):.0f}")
print("error of the mean of the leavers and chance in 100 (one-sided 5%), scatter of the 60 nights before, less the market; 60 bp is the seller's own figure (Dimensional, 63 bp, 2019 to 2023), and the same at 1.5 times the scatter")
for nm, q in (("sp500", t[(t.list == "sp500") & (t.side == "leaves") & t.alive]), ("both lists", t[(t.side == "leaves") & t.alive]), ("leavers and joiners", t[t.alive])):
    q = q[q.sd.notna()]; v = (q.sd ** 2).groupby(q.eve).sum().sum(); se = np.sqrt(v) / len(q)
    print(f"  {nm}: {len(q)} cases, {q.eve.nunique()} evenings, error {se:.0f} bp", {e: (round(norm.cdf(e / se - 1.645) * 100), round(norm.cdf(e / se / 1.5 - 1.645) * 100)) for e in (15, 30, 60)}, "a year", round(len(q) / 4.9, 1))

# ---- S&P 400 and 600: quarterly lists only. The evening is found by SIZE alone (largest closing auction against the usual one between two lists), never by price.
print("\nS&P 400 AND 600, from the quarterly lists: names that move down (400 to 600) or leave the S&P 1500 between two lists, still trading; the evening = largest closing auction against the usual one in between")
m = pd.read_parquet(S / "ext/us_smid_universe/clean/membership.parquet", columns=["index", "date", "label"]); m = m[m["index"].str.startswith("S&P")]
r5 = universes.interval_mask(universes.intervals("sp500"), cal)
ds_ = sorted(d for d in m.date.unique() if d >= pd.Timestamp("2016-12-01") and d < LIM)
c = c.sort_values(["label", "date"]); c["mult"] = c.auc_size / c.groupby("label").auc_size.transform(lambda v: v.rolling(20, min_periods=10).median().shift(1))
by = {k: v.set_index("date") for k, v in c.groupby("label")}; rows = []
for a, b in zip(ds_[:-1], ds_[1:], strict=True):
    L = {d: {i: set(m[(m.date == d) & (m["index"] == n)].label) for i, n in ((4, "S&P MidCap 400"), (6, "S&P SmallCap 600"))} for d in (a, b)}
    big = set(r5.columns[r5.loc[cal[cal <= b][-1]]])
    for lab in L[a][4] | L[a][6]:
        now = 5 if lab in big else 4 if lab in L[b][4] else 6 if lab in L[b][6] else 0
        was = 4 if lab in L[a][4] else 6
        if now == was or now == 5 or (was == 6 and now == 4): continue
        q = by.get(lab); q = q[(q.index > a) & (q.index <= b)] if q is not None else None
        if q is None or not len(q) or q.mult.notna().sum() == 0: rows.append(dict(kind=f"{was} to {now or 'none'}", eve=pd.NaT, mult=np.nan, alive=False, sd=np.nan)); continue
        e = q.mult.idxmax(); after = cal[cal > e]
        alive = lab in px and px[lab].reindex(after[:20]).notna().sum() >= min(15, len(after[:20])) and len(after) >= 5
        nxt = len(q.index[q.index > e]) > 0
        rows.append(dict(kind=f"{was} to {now or 'none'}", label=lab, eve=e, mult=q.mult[e], usd=q.auc[e] * q.auc_size[e] / 1e6, alive=alive, sd=(night[lab].loc[:e].tail(60).std() * 1e4 if lab in night else np.nan)))
u = pd.DataFrame(rows)
for k, q in u.groupby("kind"):
    z = q[q.alive & (q.mult >= 20)]
    print(f"  {k}: {len(q)} names, still trading {int(q.alive.sum())}, of these with an auction at least 20 times the usual {len(z)} on {z.eve.nunique()} evenings, by year {z.groupby(z.eve.dt.year).size().to_dict()}; the ten fullest evenings hold {z.eve.value_counts().head(10).sum()}; auction {z.usd.median():.0f} m dollars, scatter {z.sd.median():.0f} bp")
z = u[u.alive & (u.mult >= 20) & u.sd.notna()]
al = pd.concat([z[["eve", "sd"]], t[(t.side == "leaves") & t.alive & t.sd.notna()][["eve", "sd"]]])
for nm, q in (("S&P 400 and 600 leavers", z), ("all four lists", al)):
    se = np.sqrt((q.sd ** 2).sum()) / len(q); d = q.groupby("eve").sd.agg(lambda v: np.sqrt((v ** 2).sum()) / len(v)); se2 = np.sqrt((d ** 2).sum()) / len(d)
    print(f"  {nm}: {len(q)} cases, {q.eve.nunique()} evenings, error {se:.0f} bp", {e: (round(norm.cdf(e / se - 1.645) * 100), round(norm.cdf(e / se / 1.5 - 1.645) * 100)) for e in (15, 30, 60)}, f"every evening the same weight {se2:.0f} bp", {e: (round(norm.cdf(e / se2 - 1.645) * 100), round(norm.cdf(e / se2 / 1.5 - 1.645) * 100)) for e in (15, 30, 60)}, "a year", round(len(q) / 4.9, 1))

# ---- are both auctions in the store for the leavers? (yes or no, no price read)
import glob  # noqa: E402

o = pd.concat([pd.read_parquet(f, columns=["label", "date"], filters=[("side", "==", "o")]) for f in glob.glob(str(S / "ext/alpaca_auctions/raw/*.parquet"))]).drop_duplicates()
o = set(zip(o.label, pd.to_datetime(o.date), strict=True)); step = {a: b for a, b in zip(cal[:-1], cal[1:], strict=True)}
for nm, q in (("S&P 500 and Nasdaq-100 leavers", t[(t.side == "leaves") & t.alive]), ("S&P 400 and 600 leavers", u[u.alive & (u.mult >= 20)])):
    print(f"  {nm}: next opening auction in the store for {sum((lab, step.get(e)) in o for lab, e in zip(q.label, q.eve, strict=True))} of {len(q)}")
two = pd.concat([t[(t.side == "leaves") & t.alive][["label", "eve"]], z[["label", "eve"]]]).drop_duplicates()
print("  all leavers without doubles:", len(two), "cases,", two.eve.nunique(), "evenings; most on one evening", two.eve.value_counts().iloc[0], "; by year", two.groupby(two.eve.dt.year).size().to_dict())

# ---- what happened UP TO the auction on these evenings (nothing after it), against the middle share of the same evening
f = c.assign(p=lambda d: d.auc / d.p1600 - 1, w=lambda d: d.p1600 / d.p1545 - 1)
f = f.assign(p=f.p - f.groupby("date").p.transform("median"), w=f.w - f.groupby("date").w.transform("median"))
x = two.rename(columns={"eve": "date"}).merge(f[["label", "date", "p", "w", "auc", "auc_size"]], on=["label", "date"])
x["usd"] = x.auc * x.auc_size
print(f"  up to the auction, bp less the middle share: 15:45 to 16:00 mean {x.w.mean() * 1e4:.0f} (median {x.w.median() * 1e4:.0f}); auction against the last trade mean {x.p.mean() * 1e4:.0f} (median {x.p.median() * 1e4:.0f}), under -50 bp in {int((x.p < -.005).sum())}, over +50 in {int((x.p > .005).sum())} of {len(x)}; error by evening {x.groupby('date').p.mean().std() / np.sqrt(x.date.nunique()) * 1e4:.0f} bp")
print("  2018 and before; 2019 to 2021:", [(len(q), round(q.p.mean() * 1e4)) for q in (x[x.date.dt.year <= 2018], x[x.date.dt.year >= 2019])])
print(f"  5,000 dollars as share of the closing auction: 95th percentile {(5000 / x.usd).quantile(.95) * 100:.2f}%")
two.rename(columns={"eve": "date"}).to_parquet(OUT / "leavers.parquet", index=False)

# ---- false leavers: renamings, spin-offs, splits and mergers within five sessions, and evenings without a large auction (names and sizes only)
sys_a = pd.read_parquet(S / "ext/sharadar/clean/actions.parquet", columns=["date", "action", "ticker"])
sys_a["date"] = pd.to_datetime(sys_a.date)
sys_a = sys_a[sys_a.action.isin(["tickerchangefrom", "tickerchangeto", "spinoff", "spunofffrom", "split", "acquisitionby", "mergerto", "bankruptcyliquidation", "regulatorydelisting", "delisted"])]
x = x.merge(c[["label", "date", "mult"]], on=["label", "date"], how="left")
hit = x.merge(sys_a.rename(columns={"ticker": "label", "date": "ad"}), on="label"); hit = hit[(hit.ad - hit.date).abs() <= pd.Timedelta(days=7)]
bad = set(zip(hit.label, hit.date, strict=True)); x["event"] = [(a, b) in bad for a, b in zip(x.label, x.date, strict=True)]
print("  within seven days of a renaming, spin-off, split, merger or delisting:", int(x.event.sum()), hit.action.value_counts().to_dict(), "| auction under 20 times the usual:", int((~(x.mult >= 20)).sum()), "| both clean:", int(((x.mult >= 20) & ~x.event).sum()), "on", x[(x.mult >= 20) & ~x.event].date.nunique(), "evenings")
v = x[(x.mult >= 20) & ~x.event]; e = v.groupby("date").p.mean()
print(f"  clean cases: push mean {v.p.mean() * 1e4:.0f} bp, median {v.p.median() * 1e4:.0f}, under -50 in {int((v.p < -.005).sum())}; by year {v.groupby(v.date.dt.year).size().to_dict()}")
w = v.merge(pd.concat([z[["label", "eve", "sd"]], t[t.side == "leaves"][["label", "eve", "sd"]]]).drop_duplicates(["label", "eve"]).rename(columns={"eve": "date"}), on=["label", "date"]); w = w[w.sd.notna()]
se = np.sqrt((w.sd ** 2).sum()) / len(w); d = w.groupby("date").sd.agg(lambda s: np.sqrt((s ** 2).sum()) / len(s)); se2 = np.sqrt((d ** 2).sum()) / len(d)
print(f"  clean cases: {len(w)} with a swing, error {se:.0f} bp by case, {se2:.0f} by evening; chance in 100 at 15, 20, 30, 40, 60 bp by evening: {[round(norm.cdf(e / se2 - 1.645) * 100) for e in (15, 20, 30, 40, 60)]}, at 1.5 times the scatter {[round(norm.cdf(e / se2 / 1.5 - 1.645) * 100) for e in (15, 20, 30, 40, 60)]}")
n = v.groupby("date").size(); yrs = len(cal[cal >= "2017-02-01"]) / 252
for places, usd in ((10, 2500), (5, 5000)):
    k = n.clip(upper=places).sum() / yrs
    print(f"  account of 25,000, {places} places of {usd}: {k:.0f} cases a year on {len(n) / yrs:.0f} evenings; % of the account a year at 60, 30, 15 bp before costs less 8 (16) bp: {[(round(k * usd * (e - 8) / 1e4 / 25000 * 100, 2), round(k * usd * (e - 16) / 1e4 / 25000 * 100, 2)) for e in (60, 30, 15)]}")
v[["label", "date"]].to_parquet(OUT / "leavers_clean.parquet", index=False)
