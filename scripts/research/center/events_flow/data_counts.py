# ruff: noqa  (exploratory research code)
"""Tasks 3 to 7: counts of cases, data faults, coverage, 8-K table. Counts and event sizes only; nothing after an event is measured.
Prices to 2021-12-31; from 2022 only names, dates and coverage files."""
import glob
import os

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from data_open import END, OUT, STORE, limit, load, show
from data_build import il  # members of the day

RAW = STORE / "ext/sec_fundamentals/raw"
NY = "America/New_York"
G = {1: "500/NDX", 2: "400", 3: "600"}

# ---------------- filings and results dates
def filings():
    out = []
    for p in sorted(glob.glob(str(RAW / "ZipLime__sec-8k-events/data/items/*.parquet"))):
        t = pq.read_table(p, columns=["accession_no", "cik", "item_code", "is_amendment", "accepted_at", "filing_date"],
                          filters=[("filing_date", ">=", pd.Timestamp("2016-12-01").date()), ("filing_date", "<=", END.date())])
        out.append(t.to_pandas())
    n = pd.concat(out, ignore_index=True)
    n = n[~n.is_amendment.astype(bool)]
    n["acc"] = pd.to_datetime(n.accepted_at, utc=True).dt.tz_convert(NY).dt.tz_localize(None)
    n = n[n.acc < pd.Timestamp("2022-01-01")]
    n["cik"] = n.cik.astype(str).str.zfill(10)
    return n


def cik_map(labels):
    m = pd.read_parquet(STORE / "ext/us_smid_universe/clean/membership.parquet", columns=["label", "cik"]).dropna()
    m = m.assign(cik=m.cik.astype(str).str.zfill(10)).drop_duplicates()
    iss = pd.read_parquet(glob.glob(str(RAW / "ZipLime__security-master/data/issuers/*.parquet"))[0], columns=["cik", "primary_ticker"])
    iss["cik"] = iss.cik.astype(str).str.zfill(10)
    rest = pd.DataFrame({"label": sorted(set(labels) - set(m.label))})
    rest = rest.merge(iss.rename(columns={"primary_ticker": "label"}), on="label")
    return pd.concat([m, rest[["label", "cik"]]], ignore_index=True)



def main():
    n = filings()
    d = load()
    d = d[(d.date >= "2016-02-01") & (d.grp > 0)].copy()
    cm = cik_map(d.label.unique())
    d["mapped"] = d.label.isin(set(cm.label))
    nl = n[["cik", "acc", "item_code"]].merge(cm, on="cik")
    nl["res"] = nl.item_code == "2.02"
    days = pd.DatetimeIndex(sorted(d.date.unique()))
    # first session whose 09:28 is at or after the acceptance; a filing belongs to it if accepted after the close (16:00) before
    i = (days + pd.Timedelta("09:28:00")).searchsorted(nl.acc, side="left")
    ok = (i > 0) & (i < len(days))
    nl, i = nl[ok].copy(), i[ok]
    nl["date"] = days[i]
    nl = nl[nl.acc >= days[i - 1] + pd.Timedelta("16:00:00")]
    fl = nl.groupby(["label", "date"]).res.max().reset_index().rename(columns={"res": "f_res"})
    e = pd.read_parquet(sorted((RAW / "ZipLime__earnings-calendar/data").rglob("*.parquet"))[0], columns=["ticker", "first_tradeable_session", "session"],
                        filters=None)
    e["date"] = pd.to_datetime(e.first_tradeable_session)
    e = e[(e.date <= END) & e.session.isin(["pre_market", "after_close"])]
    e = e.assign(label=e.ticker, cal=True)[["label", "date", "cal"]].drop_duplicates()
    d = d.merge(fl, on=["label", "date"], how="left").merge(e, on=["label", "date"], how="left")
    res = (d.f_res == True) | d.cal.notna()
    d["news"] = np.select([res, d.f_res.notna(), ~d.mapped], ["results", "other 8-K", "no company match"], "no filing")

    # ---------------- eligible
    d = d[d.date >= "2017-02-01"]
    nyears = len(days[(days >= "2017-02-01")]) / 252
    alld = days[days >= "2017-02-01"]
    el = d[d.gapok & (d.prevc >= 5) & d.d_open.notna()].copy()
    print("member-days with bars", len(d), "eligible", len(el), "years", round(nyears, 2), "unmapped share %", round((~d.mapped).mean() * 100, 2))
    el["gap"] = el.d_open / el.prevc - 1
    el["gapmed"] = el.groupby(["date", "grp"]).gap.transform("median")


    def row(q, grp, k, extra):
        per = q.groupby("date").size().reindex(alld, fill_value=0)
        top = per.sort_values(ascending=False)
        r = {"group": grp, "k": k, "per year": round(len(q) / nyears), "days/yr": round((per > 0).sum() / nyears), "median/day": per.median(),
             "p90/day": per.quantile(.9), "max/day": per.max(), "median on case days": per[per > 0].median(), "top10 days %": round(top.iloc[:10].sum() / max(len(q), 1) * 100, 1)}
        for s in ("results", "other 8-K", "no filing", "no company match"):
            r[s + " /yr"] = round((q.news == s).sum() / nyears)
        r.update(extra)
        return r


    groups = [("500/NDX", [1]), ("400", [2]), ("600", [3]), ("all", [1, 2, 3])]
    rows, own, vanish = [], [], []
    ends = pd.read_parquet(STORE / "ext/us_panel/ends.parquet", columns=["label", "last", "reason"])
    gone = ends[ends.reason != "renamed"].set_index("label").reason
    for gn, gs in groups:
        y = el[el.grp.isin(gs)]
        for k in (.5, 1, 1.5, 2, 3):
            q = y[y.d_open <= np.floor(limit(y, k) * 100 + 1e-6) / 100]
            rows.append(row(q, gn, k, {}))
            q2 = y[(y.gap - y.gapmed) <= -k * y.atr_rel]
            own.append(row(q2, gn, k, {}))
            if k == 1:
                why = q.label.map(gone)
                vanish.append({"set": "A k=1", "group": gn, "cases": len(q), "vanished %": round(why.notna().mean() * 100, 1),
                               "of which distress/unknown %": round(why.isin(["distress", "unknown", "worthless"]).mean() * 100, 1),
                               "all eligible vanished %": round(y.label.map(gone).notna().mean() * 100, 1)})
    show(rows, "A: open <= limit", "t3_a.csv")
    show(own, "A with own gap (less the group's median gap of the day)", "t3_a_own.csv")

    rows, tod = [], []
    for gn, gs in groups:
        y = el[el.grp.isin(gs)]
        for k in (1, 1.5, 2, 3, 4):
            nm = str(k).replace(".", "")
            lim = np.floor(limit(y, k) * 100 + 1e-6) / 100
            q = y[(y.d_open > lim) & y["b_m" + nm].notna()]
            dv = q["b_dv" + nm]
            rows.append(row(q, gn, k, {"traded through before 9:35 %": round(q["b_early" + nm].astype(bool).mean() * 100, 1),
                                       "fillbar $ p10": round(dv.quantile(.1)), "p25": round(dv.quantile(.25)), "p50": round(dv.median())}))
            h = pd.cut(q["b_m" + nm], [4, 29, 89, 149, 269, 360], labels=["9:35-10:00", "10-11", "11-12", "12-14", "14-15:30"])
            tod.append({"group": gn, "k": k, **(h.value_counts(normalize=True, sort=False) * 100).round(1).to_dict()})
            if k == 1:
                why = q.label.map(gone)
                vanish.append({"set": "B k=1", "group": gn, "cases": len(q), "vanished %": round(why.notna().mean() * 100, 1),
                               "of which distress/unknown %": round(why.isin(["distress", "unknown", "worthless"]).mean() * 100, 1),
                               "all eligible vanished %": round(y.label.map(gone).notna().mean() * 100, 1)})
    show(rows, "B: open > limit, low 9:35-15:30 through it", "t4_b.csv")
    show(tod, "B: time of first fill, %", "t4_b_time.csv")
    show(vanish, "share of cases in companies that later vanished", "t6_vanished.csv")

    # ---------------- task 5: faults
    w = {}
    for f in ("open", "close"):
        have = set(pq.ParquetFile(STORE / f"daily_wide/{f}.parquet").schema_arrow.names)
        x = pd.read_parquet(STORE / f"daily_wide/{f}.parquet", columns=[c for c in d.label.unique() if c in have] + ["date"], filters=[("date", "<=", END)])
        w[f] = x.set_index("date") if "date" in x.columns else x
        assert w[f].index.max() <= END
    s = (w["open"] / w["close"].shift(1) - 1).stack().rename("s_gap").rename_axis(["date", "label"]).reset_index()
    a = d[d.d_open.notna() & (d.prevc > 0)].merge(s, on=["date", "label"], how="left")
    a["gap"] = a.d_open / a.prevc - 1
    a["fall"] = a.lo / a.d_open - 1
    a["dis"] = (a.d_close / a["last"] - 1).abs()
    a["bardis"] = (a.d_open / a.f_open - 1).abs()
    flags = {"|gap|>40%": a.gap.abs() > .4, "intraday fall >40%": a.fall < -.4, "daily close vs last bar >5%": a.dis > .05,
             "daily open vs first bar >5%": a.bardis > .05, "gap differs from second source by >15 points": (a.gap - a.s_gap).abs() > .15}
    ev = pd.read_parquet(STORE / "ext/alpaca_minutes/events.parquet")
    ev = ev[ev.date <= END]
    big = []
    for name, f in flags.items():
        q = a[f]
        big.append({"flag": name, "stock-days": len(q), "split/spin day in list": int(q.split_day.sum()), "early close": int(q.early_close.sum()),
                    "second source has it": int(q.s_gap.notna().sum()), "second source agrees on gap (5pt)": int(((q.gap - q.s_gap).abs() < .05).sum()),
                    "results": int((q.news == "results").sum()), "labels": q.label.nunique()})
    show(big, "faults among member-days Feb 2017 to 2021", "t5_flags.csv")
    bad = a[(flags["|gap|>40%"] | flags["gap differs from second source by >15 points"] | flags["daily close vs last bar >5%"] | flags["intraday fall >40%"])]
    bad[["date", "label", "gap", "s_gap", "fall", "dis", "split_day", "news"]].to_csv(OUT / "t5_cases.csv", index=False)
    print(bad[["date", "label", "gap", "s_gap", "fall", "dis", "split_day", "news"]].assign(gap=lambda x: x.gap.round(3)).sort_values(["label", "date"]).to_string(index=False))

    # exclusion steps, counted in order
    x = d.copy().merge(s, on=["date", "label"], how="left")
    x["gap"] = x.d_open / x.prevc - 1
    steps = [("no daily open or no earlier close/ATR", x.d_open.isna() | ~(x.prevc > 0) | ~(x.atr_rel > 0)),
             ("split or spin-off ex-date (published before)", x.split_day),
             ("early close (calendar)", x.early_close),
             ("earlier row more than 5 days old", (x.date - x.prevdate).dt.days > 5),
             ("price under 5 USD at the last close", x.prevc < 5),
             ("repair: gap differs from second source by >15 points", (x.gap - x.s_gap).abs() > .15),
             ("repair: no second source and |gap|>40% without results", x.s_gap.isna() & (x.gap.abs() > .4) & (x.news != "results"))]
    left = x
    out = []
    case = {k: left.d_open <= limit(left, k) for k in (1, 2)}
    for name, f in steps:
        f = f.reindex(left.index).fillna(False).astype(bool)
        out.append({"step": name, "dropped": int(f.sum()), "of them A k=1 cases": int((f & (left.d_open <= limit(left, 1))).sum()),
                    "A k=2": int((f & (left.d_open <= limit(left, 2))).sum())})
        left = left[~f]
    out.append({"step": "left", "dropped": len(left), "of them A k=1 cases": int((left.d_open <= limit(left, 1)).sum()), "A k=2": int((left.d_open <= limit(left, 2)).sum())})
    show(out, "exclusion rule", "t5_rule.csv")

    # ---------------- task 6: coverage
    mem = pd.read_parquet(OUT / "member_days.parquet")
    have = d if False else load()[["date", "label", "f_m"]]
    m = mem[mem.date >= "2017-01-01"].merge(have, on=["date", "label"], how="left")
    m = m[~((m.grp == 2) & (m.date < "2017-02-01"))]
    cov = (m.f_m.notna().groupby([m.date.dt.year, m.grp]).mean() * 100).round(2).unstack().rename(columns=G)
    print("\n## coverage 2017-2021, % of member-days with minute bars\n", cov.to_string())
    cov.to_csv(OUT / "t6_cov.csv")
    # 2022-2026: names and dates only (manifest first/last against membership)
    cal = pd.read_parquet(STORE / "ext/alpaca_minutes/sessions.parquet", columns=["date"])
    later = pd.DatetimeIndex(pd.to_datetime(cal.date))
    later = later[(later >= "2022-01-01") & (later <= "2026-12-23")]
    mm = il.members(later)
    q = mm.stack()
    q = q[q > 0].rename("grp").rename_axis(["date", "label"]).reset_index()
    man = pd.read_csv(STORE / "ext/alpaca_minutes/manifest.csv", usecols=["label", "group", "first", "last"], parse_dates=["first", "last"])
    man = man[man.group != "etf"].drop(columns="group")
    q = q.merge(man, on="label", how="left")
    q["has"] = (q.date >= q["first"]) & (q.date <= q["last"])
    cov2 = (q.has.groupby([q.date.dt.year, q.grp]).mean() * 100).round(2).unstack().rename(columns=G)
    print("\n## coverage 2022-2026 from manifest first/last (holes inside not seen)\n", cov2.to_string())
    cov2.to_csv(OUT / "t6_cov_late.csv")

    # ---------------- task 7: non-earnings 8-K among members of the day 2017-2021
    k = n.groupby(["accession_no", "cik"]).agg(acc=("acc", "first"), items=("item_code", lambda s: ",".join(sorted(set(s))))).reset_index()
    k = k[(k.acc >= "2017-01-01") & ~k["items"].str.contains("2.02", regex=False)]
    k = k.merge(cm, on="cik")
    allm = mem[["date", "label"]]
    md = pd.DatetimeIndex(sorted(mem.date.unique()))
    j = md.searchsorted(k.acc.dt.normalize(), side="left")
    k = k[j < len(md)].copy()
    k["date"] = md[j[j < len(md)]]
    k = k.merge(allm, on=["date", "label"]).drop_duplicates("accession_no")
    mins = k.acc.dt.hour * 60 + k.acc.dt.minute
    sess = k.acc.dt.normalize().isin(md)
    k["when"] = np.select([~sess, mins < 570, mins < 960, mins < 1050], ["non-session day", "before 9:30", "9:30-16:00", "16:00-17:30"], "after 17:30")
    print("\nnon-earnings 8-K, members of the day 2017-2021:", len(k), "; in session", int((k.when == "9:30-16:00").sum()))
    it = k.assign(item=k["items"].str.split(",")).explode("item")
    tab = pd.crosstab(it["item"], it.when, margins=True)
    tab = tab[tab.All >= 300]
    print(tab.to_string())
    tab.to_csv(OUT / "t7_items.csv")
    h = k.acc.dt.hour.value_counts().sort_index()
    print("by hour", h.to_dict())
    h.to_csv(OUT / "t7_hours.csv")


if __name__ == "__main__":
    main()
