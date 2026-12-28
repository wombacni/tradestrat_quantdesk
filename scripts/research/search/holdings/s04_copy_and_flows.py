# ruff: noqa: E501
"""HO12 (copying large new positions the day after the filing) and HO11 (fund flows from N-PORT). Variants fixed in the
head of `build_features.py`.

    <python> scripts/research/search/holdings/s04_copy_and_flows.py copy | reduce | flows

HO12: class C is judged from the manager's own report, known on his filing day. Size-group benchmark, costs and book of the
`events` area (`evlib.book`: price from USD 3, dollar volume from USD 5M, slots of 1/20 at least).
HO11: a fund report counts from the later of its filing day and 60 days after the report date. Flow = three months of net
sales / net assets before them. a: holdings-weighted flow of the owners (inflows x 0.62, Lou's scaling), 50 highest.
b: shares sold by funds with a flow below -5% / shares held by all funds a report earlier, 50 highest. Signals on the first session
62 days after the quarter end, from March 2020 on, 8 rebalances: too few for a verdict, looked at once."""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from hlib import (
    CUT,
    OUT,
    STORE,
    columns,
    eligible,
    log,
    quarter_of,
    raw_quarter,
    screen,
    signal_rows,
    stocks,
)
from s03_screens import top

NP = STORE / "ext/sec_nport_holdings/raw/data"
QS = ["2019q4"] + [f"{y}q{q}" for y in (2020, 2021) for q in (1, 2, 3, 4)]


def copying() -> None:
    from importlib import util
    from pathlib import Path
    spec = util.spec_from_file_location("evlib", Path(__file__).resolve().parents[1] / "events/evlib.py")
    ev = util.module_from_spec(spec)
    spec.loader.exec_module(ev)
    s = stocks()
    o = pd.read_parquet(OUT / "opens.parquet")
    rows = {quarter_of(s["days"][t]): t for t in signal_rows()}
    parts = []
    for q, x in o.groupby("quarter"):
        if q not in rows:
            continue
        r = raw_quarter(q)
        c = columns(r, rows[q])
        r = r[r["mgr"].isin(x["mgr"].unique())]
        r = r.assign(col=r["sec"].map(c)).dropna(subset=["col"])
        parts.append(x.merge(r.groupby(["mgr", "col"], as_index=False)["day"].min(), on=["mgr", "col"]))
    x = pd.concat(parts)
    x["day"] = pd.Timestamp("1970-01-01") + pd.to_timedelta(x["day"], unit="D")
    x["label"] = s["names"][x["col"].astype(int)]
    x["sig"] = ev.sig_index(x["day"])
    lag = (x["day"] - x["quarter"]).dt.days
    print(len(x), "openings, managers", x["mgr"].nunique(), "days after quarter end", lag.describe().round(0).to_dict(),
          "distinct filing sessions a year", round(x["sig"].nunique() / 5.9))
    for name, h in (("a copy openings at 5%, 20 sessions", 20), ("b copy openings at 5%, 60 sessions", 60)):
        tr, d = ev.book(x[["label", "sig"]], h)
        z = ev.summary(tr, d)
        fig = (f"events {z['events']}, names {z['names']}; per event vs size group {z['ev_bp']} bp (t {z['ev_t']}), large, small {z['bigsplit']}; net {z['ret']}% vol {z['vol']}% "
               f"Sharpe {z['sharpe']} loss {z['dd']}%; vs group {z['rel']}% a year (t {z['rel_t']}), 2x cost {z['rel2']}%, alpha {z['alpha']}% (t {z['alpha_t']}); years {z['years']}")
        print("HO12", name, fig)
        log("HO12", name, f"{d.index[0].date()} to {d.index[-1].date()}", fig)


def reduce_funds() -> None:
    """N-PORT holdings of panel stocks as small numbers, one file per source quarter, read one row group at a time."""
    from hlib import book, link
    c = pd.read_parquet(OUT / "cusips.parquet").set_index("cusip")["sec"]
    s = stocks()
    t = signal_rows()[-1]
    col = pd.concat([columns(book(quarter_of(s["days"][t]), s["days"][t]), t), link().set_index("sec")["col"]])
    to = c.map(col[~col.index.duplicated()]).dropna().astype(np.int32)
    ids: dict[str, int] = {}
    fl = []
    (OUT / "np").mkdir(exist_ok=True)
    for q in QS:
        f = pq.read_table(NP / f"filings/kind={q}/part-00000.parquet", columns=["accession_number", "series_id", "report_date", "filed_date", "net_assets"]).to_pandas()
        g = pq.read_table(NP / f"flows/kind={q}/part-00000.parquet", columns=["accession_number", "net_flow"]).to_pandas()
        f["flow"] = f["accession_number"].map(g.groupby("accession_number")["net_flow"].sum(min_count=1))
        f = f.drop(columns="accession_number").dropna(subset=["series_id"])
        f["series_id"] = [ids.setdefault(x, len(ids)) for x in f["series_id"]]
        fl.append(f)
        p = pq.ParquetFile(NP / f"pit/knowledge_quarter={q}/part-00000.parquet")
        out = []
        for i in range(p.num_row_groups):
            x = p.read_row_group(i, columns=["cusip", "series_id", "event_date", "balance", "payoff_profile", "asset_category", "knowledge_date"]).to_pandas()
            x["col"] = x["cusip"].map(to)
            x = x[x["col"].notna() & x["series_id"].notna() & (x["asset_category"] == "EC") & (x["balance"] > 0) & (x["payoff_profile"].fillna("Long") != "Short")]
            out.append(pd.DataFrame({"series_id": np.array([ids.setdefault(k, len(ids)) for k in x["series_id"]], np.int32), "col": x["col"].to_numpy(np.int32),
                                     "r": pd.to_datetime(x["event_date"]).to_numpy(), "k": x["knowledge_date"].dt.tz_localize(None).to_numpy(), "balance": x["balance"].to_numpy(np.float64)}))
        z = pd.concat(out)
        z = z[z["k"] == z.groupby(["series_id", "r"])["k"].transform("min")]        # the first report, not an amendment on top of it
        z.groupby(["series_id", "col", "r"], as_index=False)["balance"].sum().to_parquet(OUT / "np" / f"{q}.parquet")
    pd.concat(fl).to_parquet(OUT / "np_funds.parquet")


def funds() -> pd.DataFrame:
    f = pd.read_parquet(OUT / "np_funds.parquet")
    f["r"], f["filed"] = pd.to_datetime(f["report_date"]), pd.to_datetime(f["filed_date"])
    f = f[f["filed"] <= CUT].sort_values("filed").drop_duplicates(["series_id", "r"], keep="first")
    f["public"] = np.maximum(f["filed"], f["r"] + pd.Timedelta(days=60))
    f["pct"] = (f["flow"] / (f["net_assets"] - f["flow"]).where(lambda v: v > 5e6)).clip(-.5, 1)
    return f.dropna(subset=["pct"])


def held(a: pd.Timestamp, b: pd.Timestamp) -> pd.DataFrame:
    """Holdings with a report date from a to b; an amended report counts once."""
    out = [pq.read_table(OUT / "np" / f"{q}.parquet", filters=[("r", ">=", a), ("r", "<=", b)]).to_pandas() for q in QS]
    return pd.concat(out).drop_duplicates(["series_id", "col", "r"], keep="first")


def flows(save: bool = True) -> dict:
    s = stocks()
    f = funds()
    rows, a, b, c, elig = [], [], [], [], []
    n = len(s["names"])
    for q in pd.date_range("2019-12-31", "2021-09-30", freq="QE"):
        t = int(s["days"].searchsorted(q + pd.Timedelta(days=62)))
        if t + 2 >= len(s["days"]):
            continue
        day = s["days"][t]
        k = f[(f["public"] <= day) & (f["r"] >= day - pd.Timedelta(days=170))].sort_values("r").drop_duplicates("series_id", keep="last")
        h = held(day - pd.Timedelta(days=290), day)
        x = h.merge(k[["series_id", "r", "pct"]], on=["series_id", "r"])
        g = x["pct"].where(x["pct"] < 0, .62 * x["pct"]) * x["balance"]
        owners = x.groupby("col").size().reindex(range(n)).fillna(0).to_numpy()
        fit = (g.groupby(x["col"]).sum() / x.groupby("col")["balance"].sum()).reindex(range(n)).to_numpy()
        k2 = k.assign(r0=k["r"] - pd.offsets.MonthEnd(3))
        k2 = k2.merge(f[f["public"] <= day][["series_id", "r"]].rename(columns={"r": "r0"}), on=["series_id", "r0"])
        old = h.merge(k2[["series_id", "r0", "r", "pct"]].rename(columns={"r": "r1"}), left_on=["series_id", "r"], right_on=["series_id", "r0"])
        now = h.rename(columns={"balance": "b1", "r": "r1"})[["series_id", "col", "r1", "b1"]]
        j = old.merge(now, on=["series_id", "col", "r1"], how="left").fillna({"b1": 0.0})
        split = (j["b1"] / j["balance"])[j["b1"] > 0].groupby(j["col"]).median()
        j["b0"] = j["balance"] * j["col"].map(split.where((split - 1).abs() > .15, 1.0)).fillna(1.0)
        sold = (j["b0"] - j["b1"]).clip(lower=0).where(j["pct"] < -.05, 0.0)
        rest = (j["b0"] - j["b1"]).clip(lower=0).where(j["pct"] >= -.05, 0.0)
        calm_sold = (rest.groupby(j["col"]).sum() / j.groupby("col")["b0"].sum()).reindex(range(n)).to_numpy()
        press = (sold.groupby(j["col"]).sum() / j.groupby("col")["b0"].sum()).reindex(range(n)).to_numpy()
        ok = eligible(t) & (owners >= 10)
        print(day.date(), "funds", len(k), "with flow below -5%", round((k["pct"] < -.05).mean(), 2), "stocks", ok.sum(), "pairs", len(j))
        rows.append(t)
        elig.append(ok)
        a.append(np.where(ok, fit, np.nan))
        b.append(np.where(ok, press, np.nan))
        c.append(np.where(ok, calm_sold, np.nan))
    if save:
        screen("HO11", "a expected flow buying", rows, top(a, elig, rows=rows), elig)
        screen("HO11", "b sold by funds with outflows", rows, top(b, elig, rows=rows), elig)
    return dict(rows=rows, elig=elig, fit=a, press=b, all_sold=c)


if __name__ == "__main__":
    {"copy": copying, "reduce": reduce_funds, "flows": flows}[sys.argv[1]]()
