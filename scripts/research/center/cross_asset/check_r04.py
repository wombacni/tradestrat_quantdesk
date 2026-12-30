# ruff: noqa: E501
"""Independent recount of cross_asset-r04 (preferred sisters), from the written definitions only.

Prints statistics only (licence): no names, symbols, prices or histories. No day after 2021-12-31
is read; the gap is described to 2018-12-31. Usage: check_r04.py load|list|gap|repair|cost|reconcile (reconcile: after the comparison, causes of gaps)
"""
import json
import os
import re
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

STORE = Path(os.environ["QUANTDESK_STORE"]) / "ext/sharadar/clean"
SCRATCH = Path("/private/tmp/claude-501/s/873273256953/scratchpad/cross_asset")
OUT = SCRATCH / "checker"
END, GAP0, GAP1 = pd.Timestamp("2021-12-31"), pd.Timestamp("2015-01-01"), pd.Timestamp("2018-12-31")
HS = [1, 2, 3, 5, 10, 21, 42, 63, 126, 250]
YEARS = range(2015, 2022)


def lines_table():
    t = pd.read_parquet(STORE / "tickers.parquet")
    t = t[(t["table"] == "stocks") & t["category"].str.contains("Preferred", na=False)].copy()
    t["cik"] = t["secfilings"].str.extract(r"CIK=0*(\d+)", flags=re.I)[0]
    return t[["ticker", "cik", "isdelisted", "category"]]


def load():
    t = lines_table()
    print("preferred lines", len(t), "without CIK", int(t.cik.isna().sum()), "duplicate symbols",
          int(t.ticker.duplicated().sum()))
    t = t.dropna(subset=["cik"])
    want = pa.array(sorted(t.ticker))
    f = pq.ParquetFile(STORE / "stocks.parquet")
    parts = []
    for i in range(f.num_row_groups):
        g = f.read_row_group(i, columns=["ticker", "date", "high", "low", "close", "volume", "closeunadj"])
        g = g.filter(pc.is_in(g["ticker"], value_set=want))
        if g.num_rows:
            parts.append(g.to_pandas())
    s = pd.concat(parts, ignore_index=True)
    s["date"] = pd.to_datetime(s["date"])
    s = s[s.date <= END].sort_values(["ticker", "date"]).reset_index(drop=True)
    n = s.groupby("ticker").size()
    keep = n[n >= 63].index
    s = s[s.ticker.isin(keep)].reset_index(drop=True)
    t = t[t.ticker.isin(keep)]
    s.to_parquet(OUT / "stocks.parquet")
    t.to_parquet(OUT / "lines.parquet")
    print("lines used", len(t), "issuers", t.cik.nunique(), "with 2+ lines", int((t.groupby("cik").size() >= 2).sum()),
          "rows", len(s))
    bad = (~(s.closeunadj > 0)).sum()
    print("rows closeunadj<=0 or missing", int(bad), "duplicated (ticker,date)", int(s.duplicated(["ticker", "date"]).sum()),
          "high<low", int((s.high < s.low).sum()), "zero volume share %.1f%%" % (100 * (s.volume == 0).mean()),
          "close!=closeunadj share %.2f%%" % (100 * ((s.close / s.closeunadj - 1).abs() > 0.001).mean()))
    cal = np.sort(s.date.unique())
    miss = 0
    for _, g in s.groupby("ticker"):
        a, b = np.searchsorted(cal, [g.date.iloc[0].to_datetime64(), g.date.iloc[-1].to_datetime64()])
        miss += (b - a + 1) - len(g)
    print("sessions missing inside a line's life", int(miss))


def dividends(which, tickers):
    if which == "F":
        a = pd.read_parquet(STORE / "actions.parquet", columns=["date", "action", "ticker", "value"])
        a = a[(a.action == "dividend")]
    else:
        a = pd.read_parquet(SCRATCH / "r04_dividends.parquet")
        if which == "C":  # the table plus the on-file dividends of lines it has no row for at all
            f = dividends("F", set(tickers) - set(a.ticker))
            a = pd.concat([a[["ticker", "date", "value"]], f[["ticker", "date", "value"]]], ignore_index=True)
    a = a.assign(date=pd.to_datetime(a["date"]))
    a = a[a.ticker.isin(tickers) & (a.date <= END) & (a.value > 0)]
    return a


def build(which):
    """Per line-day frame with price/dollar condition (base), dividend condition (div), value, mid value."""
    s = pd.read_parquet(OUT / "stocks.parquet")
    t = pd.read_parquet(OUT / "lines.parquet")
    d = dividends(which, set(t.ticker))
    d = d.groupby(["ticker", "date"], as_index=False).value.sum().sort_values(["ticker", "date"])
    dmap = {k: (g.date.values, g.value.values) for k, g in d.groupby("ticker")}
    out = []
    for tk, g in s.groupby("ticker", sort=True):
        dates = g.date.values
        n = len(g)
        P = g.closeunadj.values
        dol = pd.Series(g.close.values * g.volume.values).rolling(63, min_periods=21).median().values
        base = (P >= 10 - 1e-9) & (P <= 35 + 1e-9) & (dol >= 100_000)
        dd, dv = dmap.get(tk, (np.array([], "datetime64[ns]"), np.array([])))
        # state after k dividends: steady or not
        ok = np.zeros(len(dv) + 1, bool)
        for k in range(1, len(dv) + 1):
            rest = dv[1:k]
            if len(rest) == 0:
                ok[k] = True
            else:
                med = np.median(rest)
                off = int((np.abs(rest / med - 1) > 0.02 + 1e-9).sum())
                ok[k] = off <= (0 if len(rest) < 4 else 1)
        k = np.searchsorted(dd, dates, side="right")
        if len(dd):
            age = (dates - dd[np.maximum(k - 1, 0)]) / np.timedelta64(1, "D")
            div = ok[k] & (k > 0) & (age <= 100)
        else:
            div = np.zeros(n, bool)
        pay = np.zeros(n)
        if len(dd):
            pos = np.searchsorted(dates, dd, side="left")
            m = (dd >= dates[0]) & (pos < n)
            np.add.at(pay, pos[m], dv[m])
        mid = (g.high.values + g.low.values) / 2 * P / g.close.values
        r = np.zeros(n)
        rm = np.zeros(n)
        r[1:] = np.log((P[1:] + pay[1:]) / P[:-1])
        rm[1:] = np.log((mid[1:] + pay[1:]) / mid[:-1])
        traded = g.volume.values > 0
        tr2 = traded & np.r_[False, traded[:-1]]
        # wrong print: move above 3% on t, more than half taken back on t+1 (price with dividend)
        simple = np.expm1(r)
        nxt = np.r_[simple[1:], 0.0]
        wrong = (np.abs(simple) > 0.03) & (simple * nxt < 0) & (np.abs((1 + simple) * nxt) > 0.5 * np.abs(simple))
        wrong &= dates < GAP1.to_datetime64()  # the next day must lie inside the gap window
        out.append(pd.DataFrame({"ticker": tk, "date": dates, "base": base, "div": div, "V": np.cumsum(r),
                                 "Vm": np.cumsum(rm), "dol": dol, "clean": tr2 & ~wrong, "wrong": wrong}))
    x = pd.concat(out, ignore_index=True)
    x["on"] = x.base & x["div"]
    x = x.merge(t[["ticker", "cik", "isdelisted"]], on="ticker")
    return x.sort_values(["ticker", "date"]).reset_index(drop=True)


def do_list():
    cal = pd.Series(np.sort(pd.read_parquet(OUT / "stocks.parquet", columns=["date"]).date.unique()))
    res = {}
    for which in "FR":
        x = build(which)
        x.to_parquet(OUT / f"days_{which}.parquet")
        x["year"] = x.date.dt.year
        r = {}
        for y in YEARS:
            c = cal[cal.dt.year == y].reset_index(drop=True)
            mid = c[len(c) // 2]
            row = {"day": str(mid.date())}
            for lab, day in [("mid", mid), ("jun30", c[c <= pd.Timestamp(y, 6, 30)].iloc[-1])]:
                z = x[(x.date == day) & x.on].groupby("cik").size()
                row[lab] = (int((z >= 2).sum()), int(z[z >= 2].sum()), int(z.sum()))
            for flag, lab in [("N", "listed"), ("Y", "ended")]:
                z = x[(x.year == y) & x.base & (x.isdelisted == flag)]
                row["stay_" + lab] = (round(100 * z["div"].mean(), 1), int(len(z)))
            z = x[(x.year == y) & x.base]
            row["stay_all"] = round(100 * z["div"].mean(), 1)
            r[y] = row
            print(which, y, row)
        res[which] = r
    json.dump(res, open(OUT / "res_list.json", "w"))


def pair_data(x, on_col="on"):
    x = x[x.date <= GAP1]
    out = {}
    for cik, g in x.groupby("cik"):
        ls = {tk: z.set_index("date") for tk, z in g.groupby("ticker") if z.on.any()}
        if len(ls) < 2:
            continue
        ps = []
        for a, b in combinations(sorted(ls), 2):
            A, B = ls[a], ls[b]
            idx = A.index.intersection(B.index)
            if len(idx) < 2:
                continue
            A, B = A.loc[idx], B.loc[idx]
            p = {"date": idx.values, "gap": A.V.values - B.V.values, "gapm": A.Vm.values - B.Vm.values,
                 "on": A.on.values & B.on.values, "clean": A["clean"].values & B["clean"].values,
                 "liq": (A.dol.values > 300_000) & (B.dol.values > 300_000)}
            if p["on"].any():
                ps.append(p)
        if ps:
            out[cik] = ps
    return out


def figures(pairs, col="gap", lo=GAP0, hi=GAP1, need=None, start_only=False, common40=False, pairmean=False):
    """{h: Series cik -> mean squared change}. need: extra flag required at both ends."""
    res = {h: {} for h in HS}
    npairs = {h: 0 for h in HS}
    lo, hi = lo.to_datetime64(), hi.to_datetime64()
    for cik, ps in pairs.items():
        acc = {h: [] for h in HS}
        for p in ps:
            ok = p["on"] & (p["date"] >= lo) & (p["date"] <= hi)
            if need:
                ok = ok & p[need]
            if common40 and ok.sum() < 40:
                continue
            end = p["on"] | True if start_only else ok
            end = end & (p["date"] >= lo) & (p["date"] <= hi)
            g = p[col]
            for h in HS:
                if len(g) <= h:
                    continue
                m = ok[:-h] & end[h:]
                c = int(m.sum())
                if c < (1 if common40 else 40):
                    continue
                ch = np.clip(g[h:][m] - g[:-h][m], -0.5, 0.5)
                acc[h].append((float((ch**2).sum()), c))
        for h in HS:
            if acc[h]:
                npairs[h] += len(acc[h])
                if pairmean:
                    res[h][cik] = np.mean([s / c for s, c in acc[h]])
                else:
                    res[h][cik] = sum(s for s, _ in acc[h]) / sum(c for _, c in acc[h])
    return {h: pd.Series(v, dtype=float) for h, v in res.items()}, npairs


def table(figs):
    f, npairs = figs
    med = {h: float(f[h].median()) for h in HS}
    return {"rms": {h: round(100 * np.sqrt(med[h]), 3) for h in HS},
            "issuers": {h: int(len(f[h])) for h in HS}, "pairs": npairs}


def ratios(figs):
    f, _ = figs
    med = {h: float(f[h].median()) for h in HS}
    a = med[250] / (250 * med[1])
    b = (med[63] / 63) / (med[5] / 5)
    ia = (f[250] / (250 * f[1].reindex(f[250].index))).median()
    ib = ((f[63] / 63) / (f[5].reindex(f[63].index) / 5)).median()
    com = f[250].index
    for h in (1, 5, 63):
        com = com.intersection(f[h].index)
    cm = {h: float(f[h].loc[com].median()) for h in (1, 5, 63, 250)}
    return {"r250_1": round(a, 3), "r63_5": round(b, 3), "issuer_r250_1": round(float(ia), 3),
            "issuer_r63_5": round(float(ib), 3), "same_issuers_r250_1": round(cm[250] / (250 * cm[1]), 3),
            "same_issuers_r63_5": round((cm[63] / 63) / (cm[5] / 5), 3), "n_common": int(len(com)),
            "n250": int(len(f[250])), "n63": int(len(f[63]))}


def fmt(t):
    return " ".join(f"{h}:{t['rms'][h]}({t['issuers'][h]})" for h in HS)


def do_gap():
    res = {}
    for which in "RF":
        x = pd.read_parquet(OUT / f"days_{which}.parquet")
        pairs = pair_data(x)
        for col in ["gap", "gapm"]:
            key = f"{which}_{col}"
            fg = figures(pairs, col)
            res[key] = {"table": table(fg), "ratios": ratios(fg)}
            print(key, fmt(res[key]["table"]), "\n   pairs", res[key]["table"]["pairs"], "\n  ", res[key]["ratios"])
            for lab, kw in [("common40", {"common40": True}), ("pairmean", {"pairmean": True})]:
                alt = figures(pairs, col, **kw)
                res[f"{key}_{lab}"] = {"table": table(alt), "ratios": ratios(alt)}
                print("  alt reading", lab, fmt(res[f"{key}_{lab}"]["table"]), "\n  ", res[f"{key}_{lab}"]["ratios"])
        if which == "R":
            for y in range(2015, 2019):
                for col in ["gap", "gapm"]:
                    fg = figures(pairs, col, pd.Timestamp(y, 1, 1), pd.Timestamp(y, 12, 31))
                    res[f"R_{col}_{y}"] = {"table": table(fg), "ratios": ratios(fg)}
                    print("R", col, y, fmt(res[f"R_{col}_{y}"]["table"]), res[f"R_{col}_{y}"]["ratios"])
        # attacks
        base = figures(pairs)
        top = set(base[0][21].sort_values(ascending=False).head(10).index)
        sub = {k: v for k, v in pairs.items() if k not in top}
        variants = {"a_clean": figures(pairs, need="clean"), "a_clean_mid": figures(pairs, "gapm", need="clean"),
                    "b_no_top10": figures(sub), "c_liq300": figures(pairs, need="liq"),
                    "d_start_only": figures(pairs, start_only=True),
                    "e_all_three": figures(sub, "gapm", need="clean")}
        for k, v in variants.items():
            res[f"{which}_{k}"] = {"table": table(v), "ratios": ratios(v)}
            print(which, k, fmt(res[f"{which}_{k}"]["table"]), "\n  ", res[f"{which}_{k}"]["ratios"])
        x = x[(x.date >= GAP0) & (x.date <= GAP1) & x.on]
        print(which, "on-list line-days 2015-18", len(x), "not clean %.1f%%" % (100 * (~x["clean"]).mean()),
              "wrong-print %.2f%%" % (100 * x.wrong.mean()), "over 300k %.1f%%" % (100 * (x.dol > 300_000).mean()))
        json.dump(res, open(OUT / "res_gap.json", "w"))


def do_repair():
    s = pd.read_parquet(OUT / "stocks.parquet", columns=["ticker", "date", "closeunadj", "volume"])
    r = pd.read_parquet(SCRATCH / "r04_dividends.parquet")
    r["date"] = pd.to_datetime(r.date)
    r = r[r.date <= END]
    fdiv = dividends("F", set(s.ticker))
    t = pd.read_parquet(OUT / "lines.parquet")
    print("R entries by how", r.how.value_counts().to_dict(), "on lines not in my list", int((~r.ticker.isin(set(s.ticker))).sum()))
    key = lambda z: set(zip(z.ticker, z.date, strict=True))  # noqa: E731
    rf = r[r.how == "file"]
    print("F entries", len(key(fdiv)), "R 'file'", len(key(rf)), "F not in R", len(key(fdiv) - key(r)),
          "R file not in F", len(key(rf) - key(fdiv)), "found/hole that are on file", len(key(r[r.how != "file"]) & key(fdiv)))
    P = s.pivot(index="date", columns="ticker", values="closeunadj")
    V = s.pivot(index="date", columns="ticker", values="volume")
    cal = P.index
    ret = np.log(P / P.shift(1))
    paid = pd.DataFrame(False, index=cal, columns=P.columns)
    for src in (r, fdiv):
        for tk, d in zip(src.ticker, src.date, strict=True):
            if tk in paid.columns:
                i = cal.searchsorted(d)
                for j in (i - 1, i, i + 1):
                    if 0 <= j < len(cal):
                        paid.iat[j, paid.columns.get_loc(tk)] = True
    ref_ret = ret.where(~paid & (V > 0))
    ref_all = ref_ret.median(axis=1)
    cik = dict(zip(t.ticker, t.cik, strict=True))
    found = r[(r.how == "found") & r.ticker.isin(set(s.ticker))]
    lots = sorted(found.ticker.unique())
    rng = np.random.default_rng(20261230)
    draw = list(rng.choice(lots, size=min(30, len(lots)), replace=False))
    print("lines with a found entry", len(lots), "drawn", len(draw))

    def falls(entries, shift, ref):
        out = []
        for tk, d, val in zip(entries.ticker, entries.date, entries.value, strict=True):
            i = cal.searchsorted(d) + shift
            if not (1 <= i < len(cal)) or not np.isfinite(ret[tk].iat[i]):
                continue
            if ref == "sisters":
                sis = [c for c in P.columns if c != tk and cik[c] == cik[tk]]
                z = ref_ret.iloc[i][sis].dropna() if sis else []
                if len(z) == 0:
                    continue
                base = float(np.median(z))
            else:
                base = float(ref_all.iat[i])
            fall = P[tk].iat[i - 1] * np.exp(base) - P[tk].iat[i]
            out.append((tk, fall / val, V[tk].iat[i] > 0))
        return pd.DataFrame(out, columns=["ticker", "share", "traded"])

    res = {}
    for how in ["found", "hole", "file"]:
        e = r[(r.how == how) & r.ticker.isin(draw)]
        for ref in ["sisters", "all"]:
            for shift in [0, -31, 31]:
                f = falls(e, shift, ref)
                if not len(f):
                    continue
                q = dict(n=len(f), lines=f.ticker.nunique(), mean=round(float(f.share.mean()), 3),
                         median=round(float(f.share.median()), 3),
                         mean_of_lines=round(float(f.groupby("ticker").share.mean().mean()), 3))
                res[f"{how}_{ref}_{shift}"] = q
                print(how, ref, shift, q)
    # a check that does not use the line's own price: do found days sit on dates a sister has on file?
    fd = {k: g.date.values for k, g in fdiv.groupby("ticker")}

    def hit(entries, shift):
        n = h = 0
        for tk, d in zip(entries.ticker, entries.date, strict=True):
            sis = [c for c in fd if c != tk and cik.get(c) == cik[tk]]
            d0 = d + pd.Timedelta(days=shift)
            # sisters that were paying around that time
            near = [c for c in sis if (np.abs((fd[c] - d0.to_datetime64()) / np.timedelta64(1, "D")) <= 100).any()]
            if not near:
                continue
            n += 1
            h += any((np.abs((fd[c] - d0.to_datetime64()) / np.timedelta64(1, "D")) <= 3).any() for c in near)
        return n, round(100 * h / n, 1) if n else None

    for lab, e in [("drawn", r[(r.how == "found") & r.ticker.isin(draw)]), ("all found", found),
                   ("all hole", r[r.how == "hole"])]:
        res[f"sister_dates_{lab}"] = {sh: hit(e, sh) for sh in (0, -45, 45)}
        print("sister on-file ex-date within 3 days,", lab, res[f"sister_dates_{lab}"])
    json.dump(res, open(OUT / "res_repair.json", "w"))


def list_counts(x):
    """Issuers and lines on the middle session of each year, and as the median of the daily counts."""
    z = x[x.on & (x.date >= GAP0)].groupby(["date", "cik"]).size()
    z = z[z >= 2].groupby(level="date").agg(["size", "sum"])
    cal = pd.Series(np.sort(x.date.unique()))
    mids = [c.iloc[len(c) // 2] for y, c in cal[cal.dt.year >= 2015].groupby(cal.dt.year)]
    med = z.groupby(z.index.year).median().astype(int)
    return {"mid_day": [(int(z.loc[d, "size"]), int(z.loc[d, "sum"])) for d in mids],
            "median_of_days": [(int(a), int(b)) for a, b in zip(med["size"], med["sum"], strict=True)]}


def stays(x):
    z = x[x.base & (x.date >= GAP0)]
    return (100 * z.groupby([z.isdelisted, z.date.dt.year])["div"].mean()).round(1).unstack().to_dict("index")


def do_reconcile():
    r = pd.read_parquet(OUT / "days_R.parquet")
    table_rows = pd.read_parquet(SCRATCH / "r04_dividends.parquet")
    found = set(table_rows[table_rows.how == "found"].ticker)
    print("R list", list_counts(r))
    fg = figures(pair_data(r[~r.ticker.isin(found)]), common40=True)
    print("R without lines that have a found entry, 40 days a pair:", fmt(table(fg)), ratios(fg))
    c = build("C")
    print("C (table + all on-file) list", list_counts(c))
    print("C stays", stays(c))
    pairs = pair_data(c)
    for lab, col, kw in [("close", "gap", {}), ("close40", "gap", {"common40": True}), ("mid40", "gapm", {"common40": True})]:
        fg = figures(pairs, col, **kw)
        print("C gap", lab, fmt(table(fg)), ratios(fg))
    # cost as the first person counts it: only days with a sister on the list, a negative mean keeps its sign
    s = pd.read_parquet(OUT / "stocks.parquet", columns=["ticker", "date", "high", "low", "close", "volume"])
    s = s.sort_values(["ticker", "date"])
    lc, m = np.log(s.close), (np.log(s.high) + np.log(s.low)) / 2
    traded = s.volume > 0
    s["ar"] = ((lc - m) * (lc - m.groupby(s.ticker).shift(-1))).where(traded & (traded.groupby(s.ticker).shift(-1) == True))  # noqa: E712
    d = s.merge(r[["ticker", "date", "cik", "on"]], on=["ticker", "date"])
    d = d[d.on & (d.date >= GAP0)]
    two = d[d.groupby(["cik", "date"]).ticker.transform("size") >= 2]
    for lab, z in [("sister needed", two), ("no sister needed", d)]:
        z = z[z.date <= GAP1]
        for per, keys in [("by year", ["ticker", "year"]), ("2015-18 per line", ["ticker"])]:
            a = z.assign(year=z.date.dt.year).groupby(keys).ar.agg(["mean", "count"])
            a = a[a["count"] >= 20]
            sp = 100 * np.sign(a["mean"]) * np.sqrt(4 * a["mean"].abs())
            if len(keys) == 2:
                g = sp.groupby(level="year")
                out = {int(y): (len(v), round(float(v.median()), 2), round(float(v.quantile(0.75)), 2)) for y, v in g}
            else:
                out = (len(sp), round(float(sp.median()), 2), round(float(sp.quantile(0.75)), 2))
            print("cost", lab, per, out)


def do_cost():
    s = pd.read_parquet(OUT / "stocks.parquet", columns=["ticker", "date", "high", "low", "close", "volume"])
    s = s[(s.date >= GAP0) & (s.date <= GAP1)].copy()
    res = {}
    for which in "RF":
        on = pd.read_parquet(OUT / f"days_{which}.parquet", columns=["ticker", "date", "on"])
        z = s.merge(on, on=["ticker", "date"]).sort_values(["ticker", "date"])
        c = np.log(z.close)
        m = (np.log(z.high) + np.log(z.low)) / 2
        g = z.ticker
        m1 = m.groupby(g).shift(-1)
        c1 = c.groupby(g).shift(-1)
        tr1 = z.volume.groupby(g).shift(-1) > 0
        z = z.assign(orig=(c - m) * (c - m1), other=(c - m) * (c1 - m1), both=(z.volume > 0) & tr1, has=m1.notna(),
                     year=z.date.dt.year)
        for col in ["orig", "other"]:
            for lab, mask in [("traded", z.on & z.has & z.both), ("all", z.on & z.has)]:
                a = z[mask].groupby(["ticker", "year"])[col].agg(["mean", "size"])
                for mn in [1, 20, 60]:
                    b = a[a["size"] >= mn]
                    sp = 100 * np.sqrt(np.maximum(4 * b["mean"], 0))
                    q = dict(n=len(sp), p50=round(float(sp.median()), 3), p75=round(float(sp.quantile(0.75)), 3),
                             zero=round(100 * float((sp == 0).mean()), 1))
                    res[f"{which}_{col}_{lab}_{mn}"] = q
                    print(which, col, lab, "min days", mn, q)
                    if mn == 20 and lab == "traded":
                        print("   by year", {int(y): (len(v), round(float(v.median()), 3), round(float(v.quantile(0.75)), 3))
                                             for y, v in sp.groupby(level="year")})
    json.dump(res, open(OUT / "res_cost.json", "w"))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    {"load": load, "list": do_list, "gap": do_gap, "repair": do_repair, "cost": do_cost,
     "reconcile": do_reconcile}[sys.argv[1]]()
