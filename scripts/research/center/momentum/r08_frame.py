# ruff: noqa: E501, E731, UP031, B905
"""momentum-r08, the one look: one row per eligible share and day, 2017 to 2021, with the signal (known by 9:27) and, apart, the prices.

Selection and prices are made by two functions; the first never sees a price of the day after 9:27. No return is computed here.
Output: store/nl_results/center/mo_r08/look_frame.parquet (not for git)."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from r08_build import OUT, S
from r08_cases import il, results
from r08_prices import sharadar

from quantdesk.store import ticker_to_file

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "events_flow"))
START, LIM = pd.Timestamp("2017-02-01"), pd.Timestamp("2022-01-01")
RULE = dict(swings=.75, heavy=.02, price=5., usual=5e6, r201=-.10, dividend=.001)


def signal(pre, pdv, usd, price, close, low, suspect, grp, out_day, idx):
    """Wide tables (day x share) -> long table of eligible share-days. `usd`, `price`, `close`, `low`, `suspect` of day t are used from t+1 on only."""
    sig = (close / close.shift() - 1).reindex(idx).rolling(60, min_periods=42).std().shift(1)
    usual = usd.reindex(idx).rolling(20, min_periods=14).median().shift(1)
    yc = price.reindex(idx).shift(1)
    ok = (grp.reindex(idx) > 0) & (yc >= RULE["price"]) & (usual >= RULE["usual"]) & (sig > 0) & (suspect.reindex(idx).shift(1) == 0) & ~out_day.reindex(idx).astype(bool)
    r201 = (low / close.shift() - 1 <= RULE["r201"] + 1e-9).shift(1, fill_value=False).reindex(idx)
    gap = pre.reindex(idx).where(pre.reindex(idx) > 0) / yc - 1
    r, c = np.nonzero(ok.to_numpy())
    x = pd.DataFrame({"date": idx[r], "label": ok.columns.to_numpy()[c]})
    for k, v in dict(grp=grp.reindex(idx), sig=sig, usual=usual, yc=yc, gap=gap, g=gap / sig, share=pdv.reindex(idx).fillna(0) / usual, r201=r201).items():
        x[k] = v.to_numpy()[r, c]
    x["third"] = np.ceil(x.groupby(["date", "grp"]).sig.rank(pct=True) * 3).astype(int)
    return x


def _bars(label):
    out = []
    for y in range(2017, 2022):
        f = S / "ext/alpaca_minutes/bars" / ticker_to_file(label) / f"{y}.parquet"
        if not f.exists():
            continue
        d = pq.read_table(f, columns=["ts", "open", "close"], filters=[("ts", "<", LIM)]).to_pandas().sort_values("ts")
        d["date"], d["m"] = d.ts.dt.normalize(), d.ts.dt.hour * 60 + d.ts.dt.minute
        d = d[(d.m >= 570) & (d.m < 960)]
        r = pd.DataFrame({"last": d.drop_duplicates("date", keep="last").set_index("date").close, "o0": d.drop_duplicates("date").set_index("date").open})
        q = d[(d.m >= 571) & (d.m < 576)].drop_duplicates("date").set_index("date")
        r["f31"] = q.open
        out.append(r.rename_axis("date").reset_index().assign(label=label))
    return pd.concat(out, ignore_index=True) if out else None


def later_print(a):
    """Exit price: official close; if none, the next official print of the share on a later day."""
    a = a.sort_values(["label", "date"]).copy()
    a["next"] = a.o_px.fillna(a.c_px)
    a["next"] = a.groupby("label").next.transform(lambda v: v.shift(-1).bfill())
    a["exit"], a["late_exit"] = a.c_px.fillna(a.next), a.c_px.isna()
    return a.drop(columns="next")


def main():
    import gap_load as gl

    d = pd.read_parquet(OUT / "pre.parquet", columns=["date", "label", "pre30", "dv30", "pre27", "dv27", "usd"], filters=[("date", "<", LIM)])
    ses = pd.read_parquet(S / "ext/alpaca_minutes/sessions.parquet").set_index("date").early_close.astype(bool)
    ses = ses[ses.index < LIM]
    days, names = ses.index, sorted(d.label.unique())
    P = {}
    for f in ("close", "price", "low", "suspect"):
        t = pd.read_parquet(S / f"ext/us_panel/{f}.parquet", filters=[("date", "<", LIM)])
        P[f] = (t if t.index.name == "date" else t.set_index("date")).reindex(index=days, columns=names).astype("float64")
    wide = lambda c: d.pivot(index="date", columns="label", values=c).reindex(index=days, columns=names)
    grp = il.members(days).reindex(index=days, columns=names, fill_value=0)
    # actions known that morning (plan) and the old filter of P05 (needs the day's close; step 0 only)
    ev, dv = gl.actions(names)
    dv = dv.merge(P["price"].shift(1).stack().rename("yc").rename_axis(["date", "label"]).reset_index(), on=["date", "label"])
    ev = pd.concat([ev, dv[dv.rate > RULE["dividend"] * dv.yc][["label", "date"]]]).drop_duplicates()
    ev = ev[ev.date.isin(days) & ev.label.isin(names)]
    hit = np.zeros((len(days), len(names)), bool)
    hit[days.get_indexer(ev.date), pd.Index(names).get_indexer(ev.label)] = True
    out_new = pd.DataFrame(hit, index=days, columns=names)
    out_old = ~(((1 + P["close"] / P["close"].shift() - 1) / (P["price"] / P["price"].shift()) - 1).abs() <= .001)
    args = (wide("usd"), P["price"], P["close"], P["low"], P["suspect"], grp)
    x = signal(wide("pre27"), wide("dv27"), *args, out_new, days)
    y = signal(wide("pre30"), wide("dv30"), *args, out_old, days[~ses.to_numpy()])
    t, k = results(days)
    t["ontime"] = ~(t.acc > t.date + pd.Timedelta(hours=9, minutes=27))
    m = pd.read_parquet(S / "ext/us_smid_universe/clean/membership.parquet", columns=["label", "cik"]).dropna().drop_duplicates()
    m["cik"] = m.cik.astype(str).str.zfill(10)
    import r08_cases as rc
    i = pd.read_parquet(rc.glob.glob(str(rc.RAW / "ZipLime__security-master/data/issuers/*.parquet"))[0], columns=["cik", "primary_ticker"]).rename(columns={"primary_ticker": "label"}).dropna()
    i["cik"] = i.cik.astype(str).str.zfill(10)
    m = pd.concat([m, i[~i.label.isin(m.label)]]).drop_duplicates()
    known = pd.concat([t[t.ontime][["label", "date"]], k.merge(m, on="cik")[["label", "date"]]]).drop_duplicates().assign(res=True)
    old = t[["label", "date"]].drop_duplicates().assign(res=True)
    x, y = x.merge(known, on=["label", "date"], how="left"), y.merge(old, on=["label", "date"], how="left")
    z = pd.concat([x.assign(form="plan"), y.assign(form="old")], ignore_index=True)
    z["res"] = z.res.eq(True)
    z = z[z.date >= START]
    # ---- prices, joined after the selection is complete
    with ProcessPoolExecutor(2) as pool:
        b = pd.concat([q for q in pool.map(_bars, sorted(z.label.unique()), chunksize=8) if q is not None], ignore_index=True)
    a = later_print(pd.read_parquet(OUT / "auctions.parquet"))
    dc = pd.read_parquet(S / "nl_results/center/ef_r01/day.parquet", columns=["date", "label", "d_close"])
    h = sharadar().rename(columns={"label": "short"})
    raw = pd.read_parquet(S / "ext/sharadar/clean/stocks.parquet", columns=["ticker", "date", "closeunadj"], filters=[("date", ">=", pd.Timestamp("2016-12-01")), ("date", "<", LIM)]).sort_values(["ticker", "date"])
    raw["date"], raw["short"], raw["sh_prev"] = pd.to_datetime(raw.date).astype("datetime64[ns]"), raw.ticker.str.replace(".", "-", regex=False), raw.groupby("ticker").closeunadj.shift(1)
    h = h.merge(raw[["short", "date", "sh_prev"]].drop_duplicates(["short", "date"]), on=["short", "date"], how="left")
    z["short"] = z.label.str.split("@").str[0]
    z = z.merge(b, on=["label", "date"], how="left").merge(a[["label", "date", "o_px", "o_ex", "o_min", "c_px", "exit", "late_exit"]], on=["label", "date"], how="left").merge(dc, on=["label", "date"], how="left")
    z = z.merge(h[h.date < LIM][["short", "date", "sh_open", "sh_prev"]], on=["short", "date"], how="left").drop(columns="short")
    px = P["price"].stack().rename("pp").rename_axis(["date", "label"]).reset_index()
    q = z[z.form == "old"].merge(px, on=["date", "label"])
    off = (q["last"] / q.pp - 1).abs().groupby(q.label).median()
    z = z[~((z.form == "old") & (z.label.isin(off[off > .01].index) | z["last"].isna()))]       # as the old join did
    z["ex"] = np.where(z.o_ex.isna(), "none", np.where(z.o_ex.eq("N").fillna(False), "NYSE", np.where(z.o_ex.isin(["T", "Q"]), "Nasdaq", "other")))
    assert z.date.max() < LIM
    z.drop(columns="o_ex").to_parquet(OUT / "look_frame.parquet", index=False)
    for f, w in z.groupby("form"):
        dn = w[(w.g <= -.75) & w.res]
        hv = dn[dn.share > .02]
        print(f, "eligible", len(w), "| heavy falls with results", len(hv), "days", hv.date.nunique(), "Rule 201", int(hv.r201.sum()), "no opening print", int(hv.o_px.isna().sum()), "no closing print", int(hv.c_px.isna().sum()), "no 9:31", int(hv.f31.isna().sum()),
              "| light falls", int((~dn.r201 & (dn.share <= .02)).sum()), "on", dn[~dn.r201 & (dn.share <= .02)].date.nunique(), "| heavy rises", int(((w.g >= .75) & w.res & (w.share > .02)).sum()))


if __name__ == "__main__":
    # the skeptic's wish: nothing from after an opening of the closed years is left in the working files
    for n in ("pre", "cases"):
        q = pd.read_parquet(OUT / f"{n}.parquet")
        q.loc[q.date >= LIM, "o0"] = np.nan
        q.to_parquet(OUT / f"{n}.parquet", index=False)
    main()
