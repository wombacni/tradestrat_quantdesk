# ruff: noqa  (exploratory search code)
"""Build the two tables of the area: `news` (one row per 8-K and stock, New York time, first session) and `day` (one row per eligible
stock-day: clock prices of `intraday_stocks`, news flags, returns from the close of the day to later closes). CUT 2021-12-31."""
import glob
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

pa.set_cpu_count(2)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "intraday_stocks"))
import lib as il
from quantdesk import us_panel

STORE, CUT = il.STORE, pd.Timestamp("2021-12-31")
OUT = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/news_clock")
RAW = STORE / "ext/sec_fundamentals/raw"
H = (1, 2, 3, 5)


def sessions():
    c = pd.read_parquet(STORE / "ext/alpaca_minutes/sessions.parquet")
    c["date"], c["open"], c["close"] = (pd.to_datetime(c[k]) for k in ("date", "open", "close"))
    return c[(c.date >= "2016-06-01") & (c.date <= CUT)].reset_index(drop=True)


def news():
    keep = ["accession_no", "cik", "item_code", "is_amendment", "accepted_at", "knowledge_date", "knowledge_estimated", "filing_date", "item_text"]
    out = []
    for p in sorted(glob.glob(str(RAW / "ZipLime__sec-8k-events/data/items/*.parquet"))):
        for b in pq.ParquetFile(p).iter_batches(20000, columns=keep, use_threads=False):
            x = b.to_pandas()
            y = x.filing_date.astype(str)
            x = x[(y >= "2016-06-01") & (y <= "2021-12-31") & ~x.is_amendment.astype(bool)]
            if not len(x): continue
            tx = x.item_text.fillna("").str.lower()
            x["hastext"] = tx.str.len() > 40
            x["rep"] = x.item_code.isin(["7.01", "8.01", "1.01"]) & tx.str.contains(r"repurchase program|repurchase plan|buyback|buy-back|repurchase of up to|repurchase up to", regex=True) & tx.str.contains(r"authori|approv|announc", regex=True)
            out.append(x.drop(columns=["item_text", "is_amendment"]))
    n = pd.concat(out, ignore_index=True)
    ny = lambda s: pd.to_datetime(s, utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
    n["kt"], n["acc"] = ny(n.knowledge_date), ny(n.accepted_at)
    n = n[n.kt <= CUT + pd.Timedelta(hours=16)]
    f = n.groupby(["accession_no", "cik"]).agg(kt=("kt", "first"), acc=("acc", "first"), est=("knowledge_estimated", "first"), items=("item_code", lambda s: ",".join(sorted(set(s)))),
                                               rep=("rep", "any"), hastext=("hastext", "any")).reset_index()
    m = pd.read_parquet(STORE / "ext/us_smid_universe/clean/membership.parquet", columns=["label", "cik", "date"]).dropna()
    m = m.assign(cik=m.cik.astype(str).str.zfill(10)).groupby(["cik", "label"]).date.agg(["min", "max"]).reset_index()
    f["cik"] = f.cik.astype(str).str.zfill(10)
    f = f.merge(m, on="cik")
    f = f[(f.kt >= f["min"] - pd.Timedelta(days=200)) & (f.kt <= f["max"] + pd.Timedelta(days=200))].drop(columns=["min", "max"])
    s = sessions()
    i = s.close.searchsorted(f.kt, side="right")                      # first session whose close is after the news
    f = f[i < len(s)]; i = i[i < len(s)]
    f["sess"], f["date"] = i, s.date.to_numpy()[i]
    f["m"] = np.floor((f.kt.to_numpy() - s.open.to_numpy()[i]) / np.timedelta64(1, "m")).astype(int)      # minutes after the open, negative before
    f["earn"] = f["items"].str.contains("2.02", regex=False)
    f["evening"] = f.m < -570                                          # public before midnight of D
    f["prevfri"] = f.evening & (f.acc.dt.dayofweek == 4) & (f.acc.dt.hour >= 16)
    f.to_parquet(OUT / "news.parquet")
    print(len(f), f.label.nunique(), f.groupby("earn").size().to_dict(), "text", f.hastext.mean().round(2), "repurchase", f.rep.sum())
    print(pd.cut(f.m, [-1e6, -570, 0, 360, 390]).value_counts(), f.est.mean())


def forward():
    """Growth from the close of D to the close of D+h, dead companies' last payment included; sessions x label, float32."""
    c = pd.read_parquet(STORE / "ext/us_panel/close.parquet")
    c = c.loc["2016-06-01":CUT]
    p = us_panel.load(["sp400", "sp600", "r1000", "r2000"], start="2016-06-01", end=str(CUT.date()), lookback=0, extra=["SPY"], verify=False)
    pay = p.delisting("by_reason_v1")
    r = c.ffill().pct_change(fill_method=None).fillna(0.0)
    v = r.to_numpy(copy=True); have = c.notna().to_numpy(); cols = {n: j for j, n in enumerate(c.columns)}
    for n, x in pay.items():
        j = cols.get(n)
        if j is None or not have[:, j].any(): continue
        k = np.flatnonzero(have[:, j])[-1] + 1
        if k < len(v): v[k, j] = x if x == x else 0.0
    g = np.cumprod(1 + v, axis=0)
    out = {}
    for h in H + (20,):
        a = np.full_like(g, np.nan); a[:-h] = g[h:] / g[:-h]
        a[~have] = np.nan
        out[h] = pd.DataFrame(a.astype("float32"), index=c.index, columns=c.columns)
    return out


def day():
    key = pd.read_parquet(il.SCR / "key.parquet"); key = key[key.ok & (key.grp > 0)]
    T = ["1000", "1100", "1530"]
    need = ["date", "t", "rawprev", "atr", "dv20", "av14", "prevc", "open", "high", "low", "close", "volume", "R_0935", "next_seg"] + [f"{a}_{t}" for t in T for a in ("P", "F1", "R", "W", "H", "L")]
    out = []
    for p, k in key.groupby("part"):
        x = pd.read_parquet(il.SCR / "parts" / p, columns=need)
        x["n1000"] = np.where(x.t.eq(x.t.shift(-1)) & ~x.next_seg, x.P_1000.shift(-1), np.nan)            # price at 10:00 of the next row
        x = x.iloc[k.row.to_numpy()].reset_index(drop=True); x["grp"] = k.grp.to_numpy()
        out.append(x[x.dv20 >= 5e6].drop(columns="next_seg"))
    d = pd.concat(out, ignore_index=True); del out
    fw = forward()
    di, ci = fw[1].index.get_indexer(d.date), fw[1].columns.get_indexer(d.t)
    ok = (di >= 0) & (ci >= 0); print("no panel column", (~ok).mean())
    for h, a in fw.items():
        v = np.full(len(d), np.nan, "float32"); v[ok] = a.to_numpy()[di[ok], ci[ok]]; d[f"g{h}"] = v
    del fw
    s = sessions(); d["sess"] = pd.Series(s.index, s.date).reindex(d.date).to_numpy()
    n = pd.read_parquet(OUT / "news.parquet").rename(columns={"label": "t"})
    BIG = 9999
    def first(q, name):
        nonlocal d
        d = d.merge(n[q].groupby(["t", "sess"]).m.min().rename(name).reset_index(), on=["t", "sess"], how="left"); d[name] = d[name].fillna(BIG).astype("int32")
    first(n.earn, "m_earn"); first(~n.earn, "m_oth")
    for nm, pat in (("m_101", r"1\.01"), ("m_502", r"5\.02"), ("m_fd", r"7\.01|8\.01")): first(~n.earn & n["items"].str.contains(pat), nm)
    first(n.rep & ~n.earn, "m_rep"); first(~n.earn & n.prevfri, "m_fri"); first(n.evening & ~n.earn, "m_eve")
    # any 8-K on the session before (day of D-1), and distance to the nearest 8-K in sessions
    lab = {t: np.sort(g.sess.unique()) for t, g in n.groupby("t")}
    prev, near = np.zeros(len(d), bool), np.full(len(d), 99, "int16")
    for t, idx in d.groupby("t").indices.items():
        a = lab.get(t)
        if a is None: continue
        ss = d.sess.to_numpy()[idx]; prev[idx] = np.isin(ss - 1, a)
        i = np.searchsorted(a, ss); lo = np.where(i > 0, ss - a[np.maximum(i - 1, 0)], 99); hi = np.where(i < len(a), a[np.minimum(i, len(a) - 1)] - ss, 99)
        near[idx] = np.minimum(lo, hi).clip(0, 99)
    d["prev8k"], d["near8k"], d["nofile"] = prev, near, ~d.t.isin(list(lab))
    d.to_parquet(OUT / "day.parquet")
    print(d.shape, d.memory_usage().sum() / 1e6, d.groupby([d.date.dt.year, "grp"]).size().unstack())
    print("no 8-K at all, share of rows", d.nofile.mean().round(4), "; stock-days with news", (d.m_earn < 390).sum(), (d.m_oth < 390).sum(), "rep", (d.m_rep < 390).sum())


if __name__ == "__main__":
    for f in sys.argv[1:]: globals()[f]()
