# ruff: noqa: E501
"""events_flow-r08: the count of point 5 of the order, how sure the finder is, and the reopening price. No return after a reopening.
Run: python r08_count.py > docs/research/center/departments/events_flow/notes/events_flow-r08_count.txt"""

import gap_load as gl
import numpy as np
import pandas as pd
import r08_find as f
from r08_common import OUT

pd.set_option("display.width", 220, "display.max_rows", 200)
GR = {1: "S&P 500, Nasdaq-100", 2: "S&P 400", 3: "S&P 600"}
SPRING = (pd.Timestamp("2020-02-01"), pd.Timestamp("2020-04-30"))
NEWS_HOURS = 24


def spring(d):
    return d.between(*SPRING)


def pauses():
    h = pd.read_parquet(OUT / "holes.parquet").rename(columns={"empty": "gap"})
    h["size"] = np.where(h.side < 0, -h.dn, h.up)
    h["mw"] = [f.market_wide(d, a, b) for d, a, b in h[["date", "a", "b"]].itertuples(index=False)]
    h["base"] = (h.lively >= .9) & (h.quiet <= 1) & (h["size"] >= f.SHARE * h.band) & ~h.mw & (h.b < 950) & (h.end == 960)
    h["pause"] = h.base & h.gap.between(4, 29)
    return h


def news(c, minute="a"):
    """Known by the minute of the pause: results or another 8-K accepted since the last close (16:00), or results announced for this morning. `late`: an 8-K from then to midnight (not known)."""
    labels = sorted(c.label.unique())
    told, ahead = gl.results_calendar(labels)
    x = pd.concat([gl.filings(labels), told], ignore_index=True)
    c = c.reset_index(drop=True).assign(i=lambda z: np.arange(len(z)))
    days = pd.DatetimeIndex(pd.read_parquet(OUT.parents[2] / "ext/alpaca_minutes/sessions.parquet", columns=["date"]).date)
    prev = days[days.get_indexer(c.date) - 1] + pd.Timedelta(hours=16)
    q = c[["i", "label", "date", minute]].assign(prev=prev).merge(x, on="label")
    at = q.date + pd.to_timedelta(q[minute], unit="m")
    known = q[(q.acc >= q.prev) & (q.acc <= at)]
    late = q[(q.acc > at) & (q.acc < q.date + pd.Timedelta(days=1))]
    morn = c.merge(ahead.assign(m=True), on=["label", "date"], how="left").m.eq(True).to_numpy()
    res = c.i.isin(known[known.res].i).to_numpy() | morn
    return pd.DataFrame({"res": res, "f8k": c.i.isin(known[~known.res].i).to_numpy() & ~res, "late": c.i.isin(late.i).to_numpy()})


def table(p, title):
    q = p[~spring(p.date)]
    print(f"{title:44s} {len(p):6d} on {p.date.nunique():4d} days | without Feb-Apr 2020 {len(q):5d} on {q.date.nunique():4d} days, {q.label.nunique():4d} names")


if __name__ == "__main__":
    h = pauses()
    P = h[h.pause]
    D = P[(P.side < 0) & (P["last"] >= 5)]
    print("1. PAUSES FOUND, 2016 to 2021, single shares, reopening before 15:50")
    table(P, "all, both sides, any price")
    table(P[P["last"] >= 5], "price from 5 dollars, both sides")
    table(P[(P.side > 0) & (P["last"] >= 5)], "  after a rise")
    table(D, "  AFTER A FALL")
    first = D.sort_values("a").drop_duplicates(["date", "label"])
    table(first, "  after a fall, first of the share that day")
    for g, n in GR.items():
        table(D[D.grp == g], "    " + n)
    print("\nby year, falls from 5 dollars: pauses / days, inside and outside Feb-Apr 2020")
    print(D.assign(y=D.date.dt.year, sp=spring(D.date)).groupby(["y", "sp"]).agg(n=("label", "size"), days=("date", "nunique"), names=("label", "nunique")).to_string())
    print("\nby year and list, outside spring 2020")
    q = D[~spring(D.date)]
    print(q.groupby([q.date.dt.year, "grp"]).size().unstack(fill_value=0).to_string())
    print("\ntime of day, outside / inside spring 2020")
    b = pd.cut(D.a, [569, 584, 599, 659, 779, 899, 960], labels=["9:30-9:44", "9:45-9:59", "10", "11-12", "13-14", "15"])
    print(pd.crosstab(b, spring(D.date)).to_string())
    n = q.groupby("date").size().sort_values(ascending=False)
    print("\noutside spring 2020: fullest days", n.head(10).to_list(), "share of the ten fullest", round(n.head(10).sum() / n.sum(), 2), "days with one", int((n == 1).sum()))

    print("\n2. HOW SURE: holes by number of empty minutes, same conditions (lively, move of 70% of the band); a pause cannot leave 1 to 3")
    for nme, m in (("falls outside spring 2020", (h.side < 0) & ~spring(h.date)), ("falls, spring 2020", (h.side < 0) & spring(h.date)), ("rises outside spring 2020", (h.side > 0) & ~spring(h.date))):
        v = h[h.base & m & (h["last"] >= 5)].gap.value_counts().sort_index()
        print(f"  {nme:28s}", {int(k): int(x) for k, x in v.items() if k < 45})
    for g, nme in GR.items():
        v = h[h.base & (h.side < 0) & ~spring(h.date) & (h["last"] >= 5) & (h.grp == g)].gap.value_counts().sort_index()
        print(f"  falls outside, {nme:22s}", {int(k): int(x) for k, x in v.items() if k < 30})
    print("  size of the move in bands, falls outside spring 2020, by empty minutes:")
    z = h[h.base & (h.side < 0) & ~spring(h.date) & (h["last"] >= 5)]
    print(z.assign(r=pd.cut(z["size"] / z.band, [.69, .8, .9, 1, 1.2, 1.6, 2, 2.4, 9]), k=z.gap.clip(upper=6)).groupby(["r", "k"], observed=False).size().unstack(fill_value=0).to_string())
    w = h[(h.gap.between(4, 29)) & (h.lively >= .9) & (h.quiet <= 1) & ~h.mw & (h.b < 950)]
    print("  holes of 4 to 29 minutes in lively shares, any move, by size of the move in bands:")
    print(w.assign(r=pd.cut(w["size"] / w.band, [-1, .1, .2, .3, .5, .7, .9, 1.2, 2, 9]), sp=spring(w.date)).groupby(["r", "sp"], observed=False).size().unstack().to_string())
    print("  volume of the reopening bar over the middle minute of the day: pauses outside spring, quantiles 5/25/50/75:", (q.re_vol / q.med_vol).quantile([.05, .25, .5, .75]).round(1).to_list())
    u = h[h.base & (h.gap.between(1, 3)) & (h.side < 0) & ~spring(h.date)]
    print("  the same after holes of 1 to 3 minutes:", (u.re_vol / u.med_vol).quantile([.05, .25, .5, .75]).round(1).to_list())

    print("\n3. KNOWN DAYS")
    r = pd.read_parquet(OUT / "nasdaq_halts.parquet")
    r["m"], r["date"] = r.ts.dt.hour * 60 + r.ts.dt.minute, r.ts.dt.normalize()
    r = r[(r.m > 571) & (r.m < 950)].rename(columns={"sym": "label"})
    r["wide"] = [d in f.WIDE and f.WIDE[d] < a <= f.WIDE[d] + 25 for d, a in r[["date", "m"]].itertuples(index=False)]      # reopenings after a market-wide halt
    x = r.merge(h[h.gap >= 4], left_on=["label", "date", "m"], right_on=["label", "date", "b"], how="left", suffixes=("", "_h"))
    have = pd.read_parquet(OUT.parent / "ef_r01/member_days.parquet")
    have["date"] = pd.to_datetime(have.date).astype("datetime64[ns]")
    r["date"] = r.date.astype("datetime64[ns]")
    x["date"] = x.date.astype("datetime64[ns]")
    x = x.merge(have[["date", "label"]].assign(member=True), on=["date", "label"], how="left")
    x = x[x.member.eq(True)]
    print("  Nasdaq reopening auctions of members of the day:", len(x), "; hole found at the same minute", int(x.b.notna().sum()), "; market-wide", int(x.wide.sum()))
    y = x[~x.wide]
    print("  single shares:", len(y), "; called a pause by the rule", int(y.pause.eq(True).sum()), "; hole of 30 minutes and more", int((y.gap >= 30).sum()))
    miss = y[~y.pause.eq(True)]
    print("  not found:", len(miss), "; no hole in the bars", int(miss.gap.isna().sum()), "; hole of 30 minutes and more", int((miss.gap >= 30).sum()), "; hole but too small a move or too quiet", int((miss.gap < 30).sum()))
    nq = set(r.label) & set(P.label)
    back = P[P.label.isin(nq) & (P.date >= "2018-05-01") & (P.grp == 1)].merge(r[["label", "date", "m", "price", "quantity"]], left_on=["label", "date", "b"], right_on=["label", "date", "m"], how="left")
    print("  the other way: pauses of the rule in names of that feed", len(back), "; in the feed at the same minute", int(back.price.notna().sum()))
    g = h[(h.label == "GME") & (h.date == "2021-01-28") & (h.gap >= 4)]
    print("  GameStop 28 Jan 2021, minutes before the holes:", [f"{v // 60}:{v % 60:02d}{'' if z else '*'}" for v, z in g[["a", "pause"]].itertuples(index=False)], "(* not called a pause)")

    print("\n4. REOPENING PRICE: first price of the reopening bar against Nasdaq's own auction price, bp")
    v = (x.re_open / x.price - 1).dropna() * 1e4
    print("  n", len(v), "equal within 0.1 bp", int((v.abs() < .1).sum()), "largest", round(v.abs().max(), 2), "; auction's share of its bar, middle", round((x.quantity / x.re_vol).median(), 2))
    s = (D.re_open / D["last"] - 1) * 1e4
    print("  step from the last trade to the reopening (known at the reopening), falls, bp, quantiles 5/25/50/75/95: outside", s[~spring(D.date)].quantile([.05, .25, .5, .75, .95]).round(0).to_list(), "inside", s[spring(D.date)].quantile([.05, .25, .5, .75, .95]).round(0).to_list())

    print("\n5. NEWS (filings with their time; from December 2016 on), falls from 5 dollars, first of the day")
    e = first[first.date >= "2017-01-03"].reset_index(drop=True)
    e = pd.concat([e, news(e)], axis=1)
    e["kind"] = np.select([e.res, e.f8k, e.late], ["results known", "other 8-K known", "8-K later that day"], "nothing")
    e["part"] = np.where(spring(e.date), "spring 2020", "outside")
    print(e.groupby(["part", "kind"]).agg(n=("label", "size"), days=("date", "nunique")).to_string())
    n = P[P.side < 0].groupby("date").label.nunique()
    e["same_day"] = e.date.map(n)
    print("  other shares paused after a fall the same day (0, 1-4, 5-19, 20+):", pd.crosstab(pd.cut(e.same_day, [0, 1, 5, 20, 999]), e.part).to_string())

    print("\n6. COMPARISON GROUP: the same move, first of the share that day, from 5 dollars, lively, no hole of four minutes within 25 minutes after")
    c = pd.read_parquet(OUT / "falls.parquet")
    c = c[(c.lively >= .9) & (c.p_then >= 5) & (c.t < 940) & (c.end == 960)]
    c["paused"] = c.hole_after >= 4
    c["sp"] = spring(c.date)
    c["r"] = pd.cut(c["size"] / c.band, [.69, .8, .9, 1, 1.2, 1.6, 9])
    for side, nme in ((-1, "falls"), (1, "rises")):
        k = c[c.side == side]
        print(nme)
        print(k.groupby(["sp", "r", "paused"], observed=False).size().unstack().to_string())
        k = k[~k.paused]
        print("   not paused, days:", {("spring 2020" if a else "outside"): (len(b), b.date.nunique()) for a, b in k.groupby("sp")})
