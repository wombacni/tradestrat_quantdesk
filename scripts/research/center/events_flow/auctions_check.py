# ruff: noqa  (research check; no key, no network)
"""The three checks before any return (plan ef_gap_auction, section 4) and the coverage of ext/alpaca_auctions. To 2021-12-31.

NO figure here relates an opening print to a later price. The opening is compared with the Databento cross of the same auction (only on
days without a gap) and, by SIZE only, with minute volumes. The official print is chosen by what its code means (CTS/UTP: Q = market
center official open, O = opening trade, M = official close, 6 = closing trade) on the listing exchange of the day, never by best fit.
Listing exchange of day D: the exchange whose closing trade (6) was the largest on most of the 20 auction days BEFORE D; if none, of D
itself; if none, the security master. Nasdaq appears as T or Q. Run: python auctions_check.py (tables to nl_results/center/ef_r01/)."""
import json
import os
import sys
from collections import Counter, deque
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(REPO), str(HERE)]
STORE = Path(os.environ.get("QUANTDESK_STORE", "/Users/wombacni/Documents/tradestrat_quantdesk/data/store"))
END = pd.Timestamp("2021-12-31")
SOUND = {"share_of_own_minute": .5, "share_of_largest_minute": .25}     # config/research/ef_gap_auction.yaml
EXCHANGE = {"T": "Q", "Q": "Q", "N": "N", "A": "A", "P": "P", "Z": "Z"}
NAMES = {"N": "NYSE", "Q": "NASDAQ", "A": "NYSE American", "P": "NYSE Arca", "Z": "Cboe BZX"}
CODES = {"o": ("Q", "O"), "c": ("M", "6")}
FORMS = ("own only", "largest only", "or", "and")


def listing_exchange(prints):
    """label, date -> listing exchange letter, from closing trades of earlier days (then of the day)."""
    c = prints[(prints.side == "c") & (prints.c == "6")].assign(e=lambda x: x.x.map(EXCHANGE)).dropna(subset=["e"])
    top = c.sort_values("s").drop_duplicates(["label", "date"], keep="last").set_index(["label", "date"]).e
    days = prints[["label", "date"]].drop_duplicates().sort_values(["label", "date"])
    out, last, seen = [], None, deque(maxlen=20)
    for label, date in days.itertuples(index=False):
        if label != last:
            last, seen = label, deque(maxlen=20)
        today = top.get((label, date))
        out.append(Counter(seen).most_common(1)[0][0] if seen else today)
        if today is not None:
            seen.append(today)
    return days.assign(listing=out)


def official(prints, listing, side):
    """One row per label and date: the listing exchange's official print (first code, else second; two of a kind: the larger)."""
    first, second = CODES[side]
    q = prints[(prints.side == side) & prints.c.isin([first, second])].merge(listing, on=["label", "date"])
    q = q[q.x.map(EXCHANGE) == q.listing]
    q = q.assign(rank=(q.c == second).astype(int))
    two = q.groupby(["label", "date", "c"]).size()
    q = q.sort_values(["label", "date", "rank", "s"], ascending=[True, True, True, False]).drop_duplicates(["label", "date"])
    return q[["label", "date", "listing", "c", "p", "s", "t"]], int((two > 1).sum())


def soundness(f):
    """f: s (print size), own_volume (volume of the print's minute), big_volume (largest minute 9:30-9:44) -> one bool per form."""
    own = f.s / f.own_volume.where(f.own_volume > 0) >= SOUND["share_of_own_minute"]
    big = f.s / f.big_volume.where(f.big_volume > 0) >= SOUND["share_of_largest_minute"]
    return pd.DataFrame({"own only": own, "largest only": big, "or": own | big, "and": own & big}, index=f.index)


def ny(t):
    return pd.to_datetime(t, utc=True, format="ISO8601").dt.tz_convert("America/New_York").dt.tz_localize(None)


def own_minute_volume(f):
    """Volume of the minute bar that holds the print's time stamp."""
    from quantdesk.store import ticker_to_file

    out = pd.Series(np.nan, index=f.index)
    minute = ny(f.t).dt.floor("min")
    for label, g in f.groupby("label"):
        d = STORE / "ext/alpaca_minutes/bars" / ticker_to_file(label)
        for year, part in g.groupby(g.date.dt.year):
            path = d / f"{year}.parquet"
            if year <= 2021 and path.exists():
                b = pd.read_parquet(path, columns=["ts", "volume"], filters=[("ts", "<", pd.Timestamp("2022-01-01"))]).set_index("ts").volume
                out.loc[part.index] = b.reindex(minute.loc[part.index]).to_numpy()
    return out


def pct(x):
    return round(float(x) * 100, 2) if x == x else np.nan


def save(rows, name, title):
    t = pd.DataFrame(rows)
    print("\n##", title)
    print(t.to_string(index=False))
    t.to_csv(STORE / "nl_results/center/ef_r01" / f"auc_{name}.csv", index=False)


def main():
    from quantdesk import minute_store as ms
    from data_counts_lib import cases_base

    src = STORE / "ext/alpaca_auctions"
    p = pd.concat([pd.read_parquet(f, columns=["label", "date", "side", "t", "x", "p", "s", "c"]) for f in sorted((src / "raw").glob("*.parquet"))],
                  ignore_index=True)
    for k in ("label", "date", "side", "t", "x", "c"):
        p[k] = p[k].astype(str)
    p["date"] = pd.to_datetime(p.date)
    assert p.date.max() <= END
    before = len(p)
    p = p.drop_duplicates(["label", "date", "side", "x", "c", "p", "s", "t"])
    listing = listing_exchange(p)
    master = pd.read_csv(STORE / "nl_results/center/ef_r01/exchange.csv", index_col=0).iloc[:, 0].map({"NYSE": "N", "NASDAQ": "Q"})
    listing["listing"] = listing.listing.fillna(listing.label.map(master))
    op, two_o = official(p, listing, "o")
    cl, two_c = official(p, listing, "c")
    print("prints", before, "exact doubles", before - len(p), "price <= 0:", int((p.p <= 0).sum()), "size <= 0:", int((p.s <= 0).sum()),
          "two of a kind on the listing exchange: open", two_o, "close", two_c)
    hm = ny(op.t).dt.strftime("%H:%M")
    print("official openings", len(op), "stamped before 09:30:", int((hm < "09:30").sum()), "after 15:30:", int((hm > "15:30").sum()),
          "after 09:35:", int((hm > "09:35").sum()))
    save([{"side": s, "code used": c, "listing": NAMES.get(e, e), "label-days": int(n)} for s, f in (("open", op), ("close", cl))
          for (e, c), n in f.groupby(["listing", "c"]).size().items()], "codes", "code that gave the official print")

    d, x, days = cases_base()
    assert d.date.max() <= END
    pre = pd.read_parquet(STORE / "nl_results/center/ef_r01/pre.parquet", columns=["date", "label", "pre_last"])
    usd = d.sort_values(["label", "date"])
    turn = (usd.d_close * usd.d_volume).groupby(usd.label).transform(lambda s: s.rolling(20, min_periods=10).median().shift(1))
    turn = usd.assign(turn=turn)[["date", "label", "turn"]]
    x = x.merge(pre, on=["date", "label"], how="left").merge(turn, on=["date", "label"], how="left")
    gap = x.pre_last / x.prevc - 1
    want = (x.turn >= 5e6) & (x.atr_rel >= .01) & (gap.abs() >= .75 * .75 * x.atr_rel) & (gap.abs() <= .40)
    od = x[want].copy()
    od = od.merge(listing, on=["label", "date"], how="left")
    od["listing"] = od.listing.fillna(od.label.map(master)).fillna("?")
    od = od.merge(op.drop(columns="listing").rename(columns={"p": "op"}), on=["label", "date"], how="left").reset_index(drop=True)
    print("order days", len(od), "with an official opening", int(od.op.notna().sum()))

    # ---- check 1: Nasdaq-100 against the Databento cross, only days whose cross is within half an ATR of the last close
    cx = ms.read_crosses(start="2018-05-01", end=END, adjusted=False, official_only=True, store=STORE)
    assert cx.date.max() <= END
    cx["label"] = cx.ticker.replace({"MYL": "VTRS"})
    base = d[(d.grp > 0) & (d.date >= "2018-05-01") & ~d.early_close & ~d.split_day & (d.prevc > 0) & (d.atr_rel > 0)]
    j = cx[["date", "label", "open_cross", "close_cross"]].merge(base[["date", "label", "prevc", "atr_rel", "d_close"]], on=["date", "label"])
    j = j.merge(op[["date", "label", "p"]], on=["date", "label"], how="left").merge(cl[["date", "label", "p"]].rename(columns={"p": "cp"}), on=["date", "label"], how="left")
    calm = j[j.open_cross.notna() & ((j.open_cross / j.prevc - 1).abs() <= .5 * j.atr_rel)]
    have = calm.dropna(subset=["p"])
    e = (have.p / have.open_cross - 1).abs() * 1e4
    print(f"\n## check 1: no-gap days {len(calm)}, without official opening {len(calm) - len(have)}, within 0.5 bp {pct((e <= .5).mean())}%, "
          f"over 5 bp {pct((e > 5).mean())}%, gap days not compared {int(j.open_cross.notna().sum() - len(calm))}")
    for name, ref in (("Databento closing cross", "close_cross"), ("raw daily close", "d_close")):
        h = j.dropna(subset=["cp", ref])
        e = (h.cp / h[ref] - 1).abs() * 1e4
        print(f"   NDX close vs {name}: n {len(h)}, within 0.5 bp {pct((e <= .5).mean())}%, over 50 bp {pct((e > 50).mean())}%")
    cc = cl.merge(d[d.grp > 0][["date", "label", "d_close", "grp"]], on=["date", "label"]).dropna(subset=["d_close"])
    e = (cc.p / cc.d_close - 1).abs()
    save([{"set": NAMES.get(k, k), "n": len(g), "equal %": pct((g < 5e-5).mean()), "over 50bp %": pct((g > .005).mean()), "over 1% %": pct((g > .01).mean())}
          for k, g in e.groupby(cc.listing)], "close_daily", "official close against the raw daily close, all member-days")

    # ---- checks 2 and 3: soundness on order days
    have = od.dropna(subset=["op"]).copy()
    have["own_volume"] = own_minute_volume(have)
    print("order days with an opening but no minute bar at its stamp:", int(have.own_volume.isna().sum()))
    ok = soundness(have)
    have = have.join(ok)
    have["year"] = have.date.dt.year
    have["list"] = have.grp.map({1: "500/NDX", 2: "400", 3: "600"})
    have["exch"] = have.listing.map(NAMES).fillna("other")
    cuts = [("all", pd.Series("all", index=have.index)), ("exchange", have.exch), ("list", have.exch + " " + have["list"]),
            ("year", have.exch + " " + have.year.astype(str))]
    rows = []
    for by, key in cuts:
        for k, g in have.groupby(key):
            rows.append({"by": by, "set": k, "order days": len(g), **{f"unsound {f} %": pct(1 - g[f].mean()) for f in FORMS}})
    save(rows, "unsound", "share of order days with an unsound official opening")
    usd = have.s * have.op
    share = usd / have.turn
    rows = []
    for ex, g in have.groupby("exch"):
        for f in ("kept by and",) + FORMS:
            sel = g["and"] if f == "kept by and" else ~g[f]
            z = g[sel]
            if len(z):
                rows.append({"exchange": ex, "form": f if f == "kept by and" else f"dropped by {f}", "days": len(z),
                             "print USD p50": round(float((z.s * z.op).median())), "p10": round(float((z.s * z.op).quantile(.1))),
                             "of median turnover % p50": pct((z.s * z.op / z.turn).median()), "p10 ": pct((z.s * z.op / z.turn).quantile(.1)),
                             "of own minute % p50": pct((z.s / z.own_volume).median()), "of largest minute % p50": pct((z.s / z.big_volume).median())})
    save(rows, "dropped", "what each form drops: sizes")
    have.loc[~have["and"], ["date", "label", "exch", "s", "own_volume", "big_volume"]].to_csv(STORE / "nl_results/center/ef_r01/auc_unsound_names.csv", index=False)

    # ---- coverage: no auction data against no auction held
    plan = json.loads((src / "plan.json").read_text())
    missing, empty = [], []
    for u in plan:
        st = src / "state" / f"{u['id']}.json"
        if not st.exists():
            missing += [(lab, u["start"], u["end"]) for lab in u["names"].values()]
        else:
            s = json.loads(st.read_text())
            empty += [(u["names"][sym], u["start"], u["end"]) for sym in s["without_rows"] + s["refused"] if sym in u["names"]]
    print("\nunits not loaded:", sum(not (src / "state" / f"{u['id']}.json").exists() for u in plan), "of", len(plan), "; names without a row", len(empty))
    m = d[(d.grp > 0) & (d.date >= "2017-02-01")][["date", "label", "grp"]]
    m = m.merge(op[["date", "label"]].assign(has=True), on=["date", "label"], how="left")
    m = m.merge(listing[["date", "label"]].assign(any=True), on=["date", "label"], how="left")

    def inside(frame, spans):
        f = pd.Series(False, index=frame.index)
        for lab, a, b in spans:
            f |= (frame.label == lab) & (frame.date >= a) & (frame.date <= b)
        return f

    for frame in (m, od):
        hasrow = frame.get("any") if "any" in frame else frame.merge(listing[["date", "label"]].assign(any=True), on=["date", "label"], how="left")["any"].set_axis(frame.index)
        noprint = hasrow.isna()
        frame["state"] = np.select([noprint & inside(frame, missing), noprint & inside(frame, empty), noprint],
                                   ["no data: unit not loaded", "no data: name without a row", "no data: day absent"], "data")
    m.loc[(m.state == "data") & m.has.isna(), "state"] = "no official opening on the listing exchange"
    m.loc[(m.state == "data") & m.has.notna(), "state"] = "official opening"
    od.loc[(od.state == "data") & od.op.isna(), "state"] = "no official opening on the listing exchange"
    od.loc[(od.state == "data") & od.op.notna(), "state"] = "official opening"
    ends = pd.read_parquet(STORE / "ext/us_panel/ends.parquet", columns=["label", "last", "reason"])
    gone = ends[ends.reason != "renamed"].set_index("label").reason
    ex = pd.read_csv(STORE / "nl_results/center/ef_r01/exchange.csv", index_col=0).iloc[:, 0]
    rows = []
    for name, frame in (("member-days", m), ("order days", od)):
        cut = {"year": frame.date.dt.year.astype(str), "exchange (master)": frame.label.map(ex).fillna("unknown"),
               "company": np.where(frame.label.isin(gone.index), "later vanished", "still there"), "all": pd.Series("all", index=frame.index)}
        for by, key in cut.items():
            t = pd.crosstab(pd.Series(np.asarray(key), index=frame.index), frame.state)
            for k, r in t.iterrows():
                rows.append({"of": name, "by": by, "set": k, "days": int(r.sum()), **{c: int(r[c]) for c in t.columns}})
    save(pd.DataFrame(rows).fillna(0), "coverage", "coverage: days by state")
    e = pd.DataFrame(empty, columns=["label", "start", "end"])
    if len(e):
        e["year"], e["exchange"] = e.start.str[:4], e.label.map(ex).fillna("unknown")
        save(e.groupby(["exchange", "year"]).size().rename("names of units without a row").reset_index(), "empty", "names without a row, by start year")

    # ---- last weeks of a company: order days in the 60 sessions before its last day
    cal = pd.DatetimeIndex(pd.to_datetime(pd.read_parquet(STORE / "ext/alpaca_minutes/sessions.parquet", columns=["date"]).date)).sort_values()
    z = od[["date", "label"]].merge(ends, on="label")
    ahead = cal.searchsorted(pd.to_datetime(z["last"]), side="right") - cal.searchsorted(z.date, side="right")
    z = z[(ahead >= 0) & (ahead < 60)]
    save([{"reason": r, "order days": len(g), "labels": g.label.nunique(), "share of all order days %": pct(len(g) / len(od))}
          for r, g in z.groupby("reason")] + [{"reason": "all", "order days": len(z), "labels": z.label.nunique(), "share of all order days %": pct(len(z) / len(od))}],
         "last60", "order days in the 60 sessions before a company's last day, by reason of the end")
    print("\nFertig: Tabellen in nl_results/center/ef_r01/auc_*.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
