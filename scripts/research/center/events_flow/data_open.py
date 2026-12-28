# ruff: noqa  (exploratory research code)
"""Task 1 and 2: errors of one price source against another at the open and the close. To 2021-12-31. No return after an event."""
import glob
import os
from pathlib import Path

import numpy as np
import pandas as pd

from quantdesk import minute_store as ms
from quantdesk import universes

STORE = Path(os.environ["QUANTDESK_STORE"])
OUT = STORE / "nl_results/center/ef_r01"
END = pd.Timestamp("2021-12-31")
pd.set_option("display.width", 250)


def load():
    d = pd.read_parquet(OUT / "day.parquet")
    assert d.date.max() <= END
    nd = universes.interval_mask(universes.intervals("ndx100"), pd.DatetimeIndex(sorted(d.date.unique()))).stack()
    nd = nd[nd].rename("ndx").rename_axis(["date", "label"]).reset_index()
    d = d.merge(nd, on=["date", "label"], how="left")
    d["ndx"] = d.ndx.notna()
    d["gapok"] = (d.prevc > 0) & (d.atr_rel > 0) & ~d.split_day & ~d.early_close & ((d.date - d.prevdate).dt.days <= 5)
    return d


def stats(x, ref, name, by=None):
    e = ((x / ref - 1) * 1e4).dropna()
    if not len(e):
        return {"set": name, "n": 0}
    q = e.quantile([.05, .25, .75, .95])
    return {"set": name, "n": len(e), "median": round(e.median(), 1), "mean": round(e.mean(), 1), "p05": round(q[.05], 1), "p25": round(q[.25], 1),
            "p75": round(q[.75], 1), "p95": round(q[.95], 1), ">5bp%": round((e.abs() > 5).mean() * 100, 1), ">20bp%": round((e.abs() > 20).mean() * 100, 1),
            ">50bp%": round((e.abs() > 50).mean() * 100, 2), "equal%": round((e.abs() < .05).mean() * 100, 1)}


def show(rows, title, save=None):
    t = pd.DataFrame(rows)
    print("\n##", title)
    print(t.to_string(index=False))
    if save:
        t.to_csv(OUT / save, index=False)


def limit(d, k):
    return d.prevc * (1 - k * d.atr_rel)


def main():
    d = load()
    # ---------- Nasdaq-100 against the official cross
    c = ms.read_crosses(start="2018-05-01", end=END, adjusted=False, official_only=True)
    assert c.date.max() <= END
    c["label"] = c.ticker.replace({"MYL": "VTRS"})
    x = d[d.ndx & (d.date >= "2018-05-01") & ~d.early_close].merge(c[["date", "label", "open_cross", "close_cross", "official"]], on=["date", "label"], how="left")
    print("ndx member-days", len(x), "with official open cross", x.open_cross.notna().sum(), "labels missing in crosses", sorted(x[x.official.isna()].label.unique())[:12])
    x = x[x.open_cross.notna()]
    x["d_vs"] = x.d_open
    src = {"a daily open": "d_open", "b first bar open": "f_open", "c first bar low": "f_low", "c first bar close": "f_close", "big bar vwap": "big_vwap", "max(daily open, first bar close)": None}
    x["mx"] = np.maximum(x.d_open, x.f_close)
    src["max(daily open, first bar close)"] = "mx"
    rows = []
    for n, col in src.items():
        rows.append(stats(x[col], x.open_cross, n + " | all"))
        for k in (.5, 1, 2):
            g = x[x.gapok & (x.open_cross <= limit(x, k))]
            rows.append(stats(g[col], g.open_cross, n + f" | cross<=c-{k}ATR"))
            g = x[x.gapok & (x[col] <= limit(x, k))]
            rows.append(stats(g[col], g.open_cross, n + f" | source<=c-{k}ATR"))
    show(rows, "open: source minus official cross, bp of the cross, NDX members from 2018-05", "t1_ndx_cross.csv")
    rows = []
    for n, col in src.items():
        for k in (.5, 1, 2):
            g = x[x.gapok]
            t, s = g.open_cross <= limit(g, k), g[col] <= limit(g, k)
            rows.append({"source": n, "k": k, "true fills": int(t.sum()), "source fills": int(s.sum()), "false (source yes, cross no)": int((s & ~t).sum()), "missed": int((t & ~s).sum())})
    show(rows, "fill decision", "t1_ndx_fills.csv")
    print("first bar minute NDX", (x.f_m.clip(upper=6).value_counts(normalize=True).sort_index() * 100).round(2).to_dict())
    print("years a: share >20bp", ((x.d_open / x.open_cross - 1).abs() > 2e-3).groupby(x.date.dt.year).mean().round(4).to_dict())
    # closing auction
    rows = [stats(x.d_close, x.close_cross, "daily close"), stats(x["last"], x.close_cross, "last regular bar close"), stats(x.auct, x.close_cross, "largest bar 16:00-16:04 vwap"), stats(x.bar1600_open, x.close_cross, "16:00 bar open")]
    show(rows, "close: source minus official closing cross, NDX", "t2_ndx.csv")

    # ---------- S&P 400 / 600 (and the rest) from Feb 2017
    # exchange: security master (latest known), by cik of the membership lists, else by ticker
    iss = pd.read_parquet(glob.glob(str(STORE / "ext/sec_fundamentals/raw/ZipLime__security-master/data/issuers/*.parquet"))[0], columns=["cik", "primary_ticker", "exchange"])
    iss["cik"] = iss.cik.astype(str).str.zfill(10)
    mem = pd.read_parquet(STORE / "ext/us_smid_universe/clean/membership.parquet", columns=["label", "cik"]).dropna().drop_duplicates("label", keep="last")
    mem["cik"] = mem.cik.astype(str).str.zfill(10)
    exm = iss.dropna(subset=["exchange"]).drop_duplicates("cik").set_index("cik").exchange
    byt = iss.dropna(subset=["exchange"]).drop_duplicates("primary_ticker").set_index("primary_ticker").exchange
    lab = pd.Series(d.label.unique())
    ex = lab.map(mem.set_index("label").cik).map(exm).fillna(lab.map(byt))
    EX = dict(zip(lab, ex.fillna("unknown")))
    d["ex"] = d.label.map(EX)
    pd.Series(EX).to_csv(OUT / "exchange.csv")
    m = x[["label", "official"]].drop_duplicates("label")
    print("\nexchange check: labels with official Nasdaq cross by master exchange", m.label.map(EX).value_counts().to_dict())
    off = c.groupby("label").official.mean()
    print("labels never official (not Nasdaq-listed) by master exchange", pd.Series(off[off == 0].index).map(EX).value_counts().to_dict())

    s = d[(d.date >= "2017-02-01") & (d.grp > 0) & ~d.early_close].copy()
    NAMES = {1: "500/NDX", 2: "400", 3: "600"}
    rows = []
    for g, gn in ((1, "500/NDX"), (2, "400"), (3, "600")):
        for e in ("NYSE", "NASDAQ", "unknown", "all"):
            y = s[(s.grp == g) & ((s.ex == e) if e != "all" else True)]
            rows.append(stats(y.d_open, y.f_open, f"{gn} {e} | all"))
            for k in (1, 2):
                z = y[y.gapok & (y.d_open <= limit(y, k))]
                rows.append(stats(z.d_open, z.f_open, f"{gn} {e} | daily<=c-{k}ATR"))
                z = y[y.gapok & (y.f_open <= limit(y, k))]
                rows.append(stats(z.d_open, z.f_open, f"{gn} {e} | bar<=c-{k}ATR"))
    show(rows, "daily open minus first bar open, bp of the bar open", "t1_daily_vs_bar.csv")

    rows = []
    for g, gn in NAMES.items():
        for e in ("NYSE", "NASDAQ", "unknown"):
            y = s[(s.grp == g) & (s.ex == e)]
            for tag, z in (("all", y), ("gap1", y[y.gapok & (y.d_open <= limit(y, 1))])):
                m_ = z.f_m
                out = np.maximum(z.d_open / z.f_high - 1, 1 - z.d_open / z.f_low).clip(lower=0) * 1e4
                inbig = (z.d_open <= z.big_high * 1.00005) & (z.d_open >= z.big_low * .99995)
                rows.append({"set": f"{gn} {e} {tag}", "n": len(z), "9:30%": round((m_ == 0).mean() * 100, 1), "9:31%": round((m_ == 1).mean() * 100, 1),
                             "9:32-35%": round(m_.between(2, 5).mean() * 100, 1), "later%": round((m_ > 5).mean() * 100, 2),
                             "1st min vol/day% p50": round((z.f_volume / z.d_volume).median() * 100, 2), "p10": round((z.f_volume / z.d_volume).quantile(.1) * 100, 2),
                             "daily open outside 1st bar >1bp%": round((out > 1).mean() * 100, 1), ">20bp%": round((out > 20).mean() * 100, 2),
                             "big min at 9:30%": round((z.big_m == 0).mean() * 100, 1), "big later than 1st%": round((z.big_m > z.f_m).mean() * 100, 1),
                             "daily open in big bar%": round(inbig.mean() * 100, 1),
                             "daily open = 1st bar open%": round(((z.d_open / z.f_open - 1).abs() < 5e-6).mean() * 100, 1),
                             "daily open = big bar open%": round(((z.d_open / z.big_open - 1).abs() < 5e-6).mean() * 100, 1)})
    show(rows, "first minute by index and exchange", "t1_first_minute.csv")

    # when the big print comes after the first bar: which of the two does the daily open follow
    y = s[(s.ex == "NYSE") & (s.big_m > s.f_m) & s.gapok]
    print("\nNYSE days where the largest of the first 15 minutes is after the first bar:", len(y))
    show([stats(y.d_open, y.f_open, "daily vs 1st bar open"), stats(y.d_open, y.big_open, "daily vs big-bar open"), stats(y.d_open, y.big_vwap, "daily vs big-bar vwap"),
          stats(y.f_open, y.big_vwap, "1st bar open vs big-bar vwap")], "NYSE late opening")
    rows = []
    for gn, y in (("NYSE 400/600", s[(s.grp > 1) & (s.ex == "NYSE")]), ("NASDAQ 400/600", s[(s.grp > 1) & (s.ex == "NASDAQ")])):
        for k in (1, 2):
            y2 = y[y.gapok]
            a = y2.d_open <= limit(y2, k)
            for other in ("f_open", "f_close", "big_vwap"):
                b = y2[other] <= limit(y2, k)
                rows.append({"set": gn, "k": k, "vs": other, "daily fills": int(a.sum()), "daily yes other no": int((a & ~b).sum()), "other yes daily no": int((~a & b).sum())})
            z = y2[a]
            for other in ("f_close", "big_vwap"):
                st = stats(z.d_open, z[other], f"{gn} k={k}: daily open vs {other}")
                print(st)
    show(rows, "fill decision agreement", "t1_smid_fills.csv")
    # close
    rows = []
    for g, gn in ((2, "400"), (3, "600")):
        y = s[s.grp == g]
        rows += [stats(y.d_close, y.auct, f"{gn} daily close vs auction bar"), stats(y.d_close, y["last"], f"{gn} daily close vs last regular bar"), stats(y["last"], y.auct, f"{gn} last regular vs auction bar")]
    show(rows, "close 400/600", "t2_smid.csv")


if __name__ == "__main__":
    main()
