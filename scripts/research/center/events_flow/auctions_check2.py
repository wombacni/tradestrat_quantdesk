# ruff: noqa  (research check; no key, no network)
"""Additions of the head to auctions_check.py: what the soundness rule throws out on days WITHOUT a gap, check 1 as a detector, order days
left by exchange. Sizes and counts only; no opening against any later price. To 2021-12-31."""
import numpy as np
import pandas as pd
from scipy.stats import beta

import auctions_check as a
from data_counts_lib import cases_base

S, END = a.STORE, a.END
T = S / "nl_results/center/ef_r01"
src = S / "ext/alpaca_auctions"
p = pd.concat([pd.read_parquet(f, columns=["label", "date", "side", "t", "x", "p", "s", "c"]) for f in sorted((src / "raw").glob("*.parquet"))], ignore_index=True)
for k in ("label", "date", "side", "t", "x", "c"):
    p[k] = p[k].astype(str)
p["date"] = pd.to_datetime(p.date)
assert p.date.max() <= END
listing = a.listing_exchange(p)
master = pd.read_csv(T / "exchange.csv", index_col=0).iloc[:, 0].map({"NYSE": "N", "NASDAQ": "Q"})
listing["listing"] = listing.listing.fillna(listing.label.map(master))
op = a.official(p, listing, "o")[0]

d, x, days = cases_base()
assert d.date.max() <= END
usd = d.sort_values(["label", "date"])
turn = (usd.d_close * usd.d_volume).groupby(usd.label).transform(lambda s: s.rolling(20, min_periods=10).median().shift(1))
x = x.merge(usd.assign(turn=turn)[["date", "label", "turn"]], on=["date", "label"], how="left")
pre = pd.read_parquet(T / "pre.parquet", columns=["date", "label", "pre_last"])
x = x.merge(pre, on=["date", "label"], how="left").merge(op.drop(columns="listing").rename(columns={"p": "op"}), on=["date", "label"], how="left")
x = x.merge(listing, on=["date", "label"], how="left").reset_index(drop=True)
h = x.dropna(subset=["op"]).copy()
h["own_volume"] = a.own_minute_volume(h)
h = h.join(a.soundness(h))
# the plan's rule with the print taken out of its own minute once (for a tape that counts an auction twice); a sensitivity, not the plan
# a print alone in its minute stays sound
h["and, net"] = ((h.s / (h.own_volume - h.s).where(h.own_volume > h.s) >= .5) | (h.own_volume - h.s).between(-.5, .5)) & h["largest only"]
FORMS = (*a.FORMS, "and, net")
h["exch"] = h.listing.map(a.NAMES).fillna("other")
h["list"] = h.grp.map({1: "500/NDX", 2: "400", 3: "600"})
h["year"] = h.date.dt.year

# ---- is the auction counted twice in the minute volume?
share = h.s / h.own_volume
rows = [{"exchange": e, "year": y, "days": len(g), "print >50.05% of its minute %": a.pct((share[g.index] > .5005).mean()),
         "minute = exactly 2 x print %": a.pct(((h.own_volume[g.index] - 2 * g.s).abs() < .5).mean()),
         "minute = print alone %": a.pct(((h.own_volume[g.index] - g.s).abs() < .5).mean()), "share p50 %": a.pct(share[g.index].median()),
         "share p95 %": a.pct(share[g.index].quantile(.95))} for (e, y), g in h[h.exch.isin(["NYSE", "NASDAQ"])].groupby(["exch", "year"])]
a.save(rows, "double", "print against its own minute's volume, all eligible member-days")

# ---- (1) real auctions thrown out: days without a gap
q = h[(h.turn > 0) & ((h.op / h.prevc - 1).abs() <= .5 * h.atr_rel)].copy()
q["fifth"] = q.groupby("date").turn.transform(lambda s: np.ceil(s.rank(pct=True) * 5)).astype(int).map(lambda i: f"turnover fifth {i}")
rows = []
for by, key in (("all", pd.Series("all", index=q.index)), ("exchange", q.exch), ("list", q.exch + " " + q["list"]), ("turnover", q.exch + " " + q.fifth),
                ("year", q.exch + " " + q.year.astype(str))):
    for k, g in q.groupby(key):
        if k.startswith(("NYSE ", "NASDAQ ", "all", "NYSE", "NASDAQ")) and len(g) > 1000:
            rows.append({"by": by, "set": k, "days": len(g), **{f"{f} %": a.pct(1 - g[f].mean()) for f in FORMS}})
a.save(rows, "calm", "share unsound on days without a gap")
minute = a.ny(q.t).dt.strftime("%H:%M")
rows = []
for e, g in q[q.exch.isin(["NYSE", "NASDAQ"])].groupby("exch"):
    for tag, z in (("kept by and", g[g["and"]]), ("dropped by and", g[~g["and"]])):
        m = minute[z.index]
        rows.append({"exchange": e, "set": tag, "days": len(z), "print shares p50": round(z.s.median()), "USD p50": round((z.s * z.op).median()),
                     "of own minute % p25": a.pct((z.s / z.own_volume).quantile(.25)), "p50": a.pct((z.s / z.own_volume).median()),
                     "p75": a.pct((z.s / z.own_volume).quantile(.75)), "of largest minute % p50": a.pct((z.s / z.big_volume).median()),
                     "stamped 09:30 %": a.pct((m == "09:30").mean()), "own minute is the largest %": a.pct((z.own_volume >= z.big_volume).mean())})
a.save(rows, "calm_dropped", "what the dropped prints of calm days look like")

# ---- (2) check 1 as a detector: Nasdaq-100 without a gap
from quantdesk import minute_store as ms
cx = ms.read_crosses(start="2018-05-01", end=END, adjusted=False, official_only=True, store=S)
assert cx.date.max() <= END
cx["label"] = cx.ticker.replace({"MYL": "VTRS"})
base = d[(d.grp > 0) & (d.date >= "2018-05-01") & ~d.early_close & ~d.split_day & (d.prevc > 0) & (d.atr_rel > 0)]
j = cx[["date", "label", "open_cross"]].merge(base[["date", "label", "prevc", "atr_rel", "big_volume"]], on=["date", "label"]).dropna(subset=["open_cross"])
j = j[(j.open_cross / j.prevc - 1).abs() <= .5 * j.atr_rel].merge(op[["date", "label", "p", "s", "t"]], on=["date", "label"], how="inner").reset_index(drop=True)
j["own_volume"] = a.own_minute_volume(j)
j = j.join(a.soundness(j))
j["err"] = (j.p / j.open_cross - 1).abs() * 1e4
rows = []
for name, g in [("all", j)] + [(str(y), g) for y, g in j.groupby(j.date.dt.year)]:
    for bp in (.5, 5, 20, 50):
        bad = g[g.err > bp]
        n, k = len(g), len(bad)
        rows.append({"year": name, "off by more than bp": bp, "days": n, "differing": k, "share %": round(k / n * 100, 4),
                     "upper 95% %": round(beta.ppf(.95, k + 1, n - k) * 100, 4), "of them unsound (and)": int((~bad["and"]).sum()),
                     "unsound (largest only)": int((~bad["largest only"]).sum())})
a.save(rows, "detector", "Nasdaq-100 no-gap days: official opening against the Databento cross")

# ---- (3) order days left after soundness "and", listing = largest closing trade of 20 days; the plan's M of D-1 beside it
m = p[(p.side == "c") & (p.c == "M")].assign(e=lambda f: f.x.map(a.EXCHANGE)).dropna(subset=["e"])
top = m.sort_values("s").drop_duplicates(["label", "date"], keep="last")[["label", "date", "e"]]
cal = pd.DatetimeIndex(sorted(d.date.unique()))
top = top[top.date.isin(cal)]
top["date"] = [cal[i + 1] if i + 1 < len(cal) else pd.NaT for i in cal.get_indexer(top.date)]
lit = listing.merge(top.rename(columns={"e": "m_listing"}), on=["label", "date"], how="left")
lit["m_listing"] = lit.m_listing.fillna(lit.label.map(master))
c = lit[lit.label.isin(d.label)].dropna(subset=["m_listing"])
print("\n## listing exchange: M print of D-1 against the largest closing trade of 20 days (rows: the latter)")
print(pd.crosstab(c.listing.map(a.NAMES), c.m_listing.map(a.NAMES)).to_string())
gap = x.pre_last / x.prevc - 1
od = x[(x.turn >= 5e6) & (x.atr_rel >= .01) & (gap.abs() >= .75 * .75 * x.atr_rel) & (gap.abs() <= .40)].copy()
od["leg"] = np.where(gap[od.index] < 0, "buy", "short")
od["list"] = od.grp.map({1: "500/NDX", 2: "400", 3: "600"})
od["exch"] = od.listing.map({"N": "NYSE", "Q": "NASDAQ"}).fillna("others")
ix = pd.MultiIndex.from_frame(od[["label", "date"]])
for f in ("and", "and, net"):
    od[f] = h.set_index(["label", "date"])[f].reindex(ix).fillna(False).to_numpy().astype(bool)
od["print"] = od.op.notna()
rows = []
for (e, leg, l), g in od.groupby(["exch", "leg", "list"]):
    rows.append({"exchange": e, "leg": leg, "list": l, "order days": len(g), "with official print": int(g["print"].sum()), "left after and": int(g["and"].sum()),
                 "left after and, net": int(g["and, net"].sum())})
t = pd.DataFrame(rows)
tot = t.groupby(["exchange", "leg"]).sum(numeric_only=True).reset_index().assign(list="all")
tt = t.groupby("exchange").sum(numeric_only=True).reset_index().assign(leg="both", list="all")
a.save(pd.concat([t, tot, tt]).to_dict("records"), "left", "order days left (ATR from 1%)")
print("order days", len(od), "; days with a case", od.date.nunique(), "; NASDAQ days with an order day", od[od.exch == "NASDAQ"].date.nunique())

mr = od.merge(lit[["label", "date", "m_listing"]], on=["label", "date"], how="left")
mr["m_listing"] = mr.m_listing.fillna(mr.label.map(master))
pl = mr.m_listing.map({"N": "NYSE", "Q": "NASDAQ"}).fillna("others")
print("order days by exchange under the plan's M-of-D-1 rule:", pl.value_counts().to_dict(), "; another exchange than under the 20-day rule:", int((pl.to_numpy() != mr.exch.to_numpy()).sum()))
