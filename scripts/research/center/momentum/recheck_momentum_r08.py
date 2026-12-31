# ruff: noqa: E501, B023
"""Checker's own recomputation of the one look of momentum-r08 (mo_results_auction_short), written from the plan alone.
Statistics only are printed; tables with prices stay in the scratch folder given as CHECK_DIR. Nothing from 2022 on is read.
Steps: `bars` (minute bars, two processes), `frame` (one table of member days), `figures` (the statistics)."""

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as ds

from quantdesk.store import ticker_to_file

ROOT = Path(__file__).resolve().parents[4]
STORE = Path(os.environ["QUANTDESK_STORE"])
OUT = Path(os.environ["CHECK_DIR"])
sys.path[:0] = [str(ROOT / "scripts/research/search/intraday_stocks"), str(ROOT / "scripts/research/center/events_flow")]

FIRST, LAST = pd.Timestamp("2017-02-01"), pd.Timestamp("2021-12-31")
LIM = pd.Timestamp("2022-01-01")
PLACE = 2500.0
BP = 1e4


def sessions():
    s = pd.read_parquet(STORE / "ext/alpaca_minutes/sessions.parquet", columns=["date"], filters=[("date", "<", LIM)])
    return pd.DatetimeIndex(sorted(s.date))


def member_table():
    f = OUT / "members.parquet"
    if f.exists():
        return pd.read_parquet(f)
    import lib as il

    days = sessions()
    m = il.members(days[(days >= FIRST) & (days <= LAST)]).stack()
    m = m[m > 0].rename("grp").rename_axis(["date", "label"]).reset_index()
    m.to_parquet(f, index=False)
    return m


# ------------------------------------------------------------------ minute bars
def one_label(label):
    folder = STORE / "ext/alpaca_minutes/bars" / ticker_to_file(label)
    files = [str(folder / f"{y}.parquet") for y in range(2016, 2022) if (folder / f"{y}.parquet").exists()]
    if not files:
        return None
    b = ds.dataset(files).to_table(columns=["ts", "open", "high", "low", "close", "volume"], filter=pc.field("ts") < pc.scalar(LIM)).to_pandas()
    if not len(b):
        return None
    b = b.sort_values("ts", kind="stable")
    b["date"] = b.ts.dt.normalize()
    m = b.ts.dt.hour * 60 + b.ts.dt.minute  # minute in which the bar starts
    b["dol"] = b.volume * (b.open + b.high + b.low + b.close) / 4
    usual = b[(m >= 570) & (m <= 969)].groupby("date").dol.sum().rename("dol")
    pre = b[(m >= 240) & (m <= 566)].groupby("date").agg(predol=("dol", "sum"), pre=("close", "last"))
    first = b[(m >= 571) & (m <= 575)].drop_duplicates("date").set_index("date").open.rename("o931")
    r = pd.concat([usual, pre, first], axis=1)
    return r.rename_axis("date").reset_index().assign(label=label)


def bars():
    labels = sorted(member_table().label.unique())
    with ProcessPoolExecutor(2) as ex:
        got = list(ex.map(one_label, labels, chunksize=8))
    have = [x for x in got if x is not None]
    pd.concat(have, ignore_index=True).to_parquet(OUT / "bars.parquet", index=False)
    print("labels", len(labels), "without bars", len(labels) - len(have))


# ------------------------------------------------------------------ results
def results_flags(m):
    """m: (date, label). True where results were filed or announced by the moment the plan names."""
    import gap_load as gl

    labels = sorted(m.label.unique())
    days = sessions()
    prev = pd.Series(days[:-1], index=days[1:])
    names = pd.DataFrame([(lab, s, a, b) for lab in labels for s, a, b in gl.names_of(lab)], columns=["label", "ticker", "a", "b"])
    cik = gl.company_numbers(labels)

    f = sorted((STORE / "ext/sec_fundamentals/raw/ZipLime__earnings-calendar/data").rglob("*.parquet"))[0]
    e = pd.read_parquet(f, columns=["cik", "ticker", "form", "announced_at", "first_tradeable_session", "session"])
    e["date"] = pd.to_datetime(e.first_tradeable_session).astype("datetime64[ns]")
    e = e[(e.date >= FIRST) & (e.date <= LAST) & e.session.isin(["pre_market", "after_close"])]
    e["at"] = pd.to_datetime(e.announced_at, utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None).astype("datetime64[ns]")
    e = e[e["at"] <= e.date + pd.Timedelta(hours=9, minutes=27)]
    e = e[~e.form.astype(str).str.endswith("/A")]
    e["cik"] = e.cik.astype(str).str.zfill(10)
    byt = e.merge(names, on="ticker")
    byt = byt[(byt.date >= byt.a) & (byt.date < byt.b)][["date", "label"]]
    byc = e[["cik", "date"]].merge(cik, on="cik")[["date", "label"]]

    k = []
    for p in sorted((STORE / "ext/sec_fundamentals/raw/ZipLime__sec-8k-events/data/items").glob("*.parquet")):
        k.append(pd.read_parquet(p, columns=["cik", "item_code", "is_amendment", "accepted_at"]).query("item_code == '2.02'"))
    k = pd.concat(k, ignore_index=True)
    k = k[~k.is_amendment.astype(bool)]
    k["at"] = pd.to_datetime(k.accepted_at, utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None).astype("datetime64[ns]")
    k = k[(k["at"] < LIM) & (k["at"] >= pd.Timestamp("2016-12-01"))]
    k["cik"] = k.cik.astype(str).str.zfill(10)
    k = k.merge(cik, on="cik")
    # the session the filing belongs to: the first whose 9:20 is not before it; it counts if it came from 16:00 of the session before
    at920 = days + pd.Timedelta(hours=9, minutes=20)
    i = at920.searchsorted(k["at"].to_numpy(), side="left")
    k = k[i < len(days)].copy()
    k["date"] = days[i[i < len(days)]]
    k = k[k["at"] >= k.date.map(prev) + pd.Timedelta(hours=16)]
    out = {}
    for name, t in (("cal_ticker", byt), ("cal_cik", byc), ("k8", k[["date", "label"]])):
        t = t.drop_duplicates().assign(**{name: True})
        out[name] = m[["date", "label"]].merge(t, on=["date", "label"], how="left")[name].fillna(False).to_numpy(bool)
    return out["cal_ticker"] | out["cal_cik"] | out["k8"]


# ------------------------------------------------------------------ auctions
def auctions(labels):
    f = (pc.field("date") >= "2017-02-01") & (pc.field("date") <= "2021-12-31") & pc.field("label").isin(labels)
    a = ds.dataset(STORE / "ext/alpaca_auctions/raw").to_table(columns=["label", "date", "side", "t", "x", "p", "s", "c"], filter=f).to_pandas()
    a = a.drop_duplicates()
    res = {}
    for side, main, other, key in (("o", "O", "Q", "op"), ("c", "6", "M", "cl")):
        q = a[(a.side == side) & a.c.isin([main, other]) & (a.p > 0)].copy()
        q["rank"] = (q.c == other).astype(int)
        q = q.sort_values(["label", "date", "rank", "s", "t"], ascending=[True, True, True, False, True]).drop_duplicates(["label", "date"])
        q["date"] = pd.to_datetime(q.date).astype("datetime64[ns]")
        res[key] = q[["label", "date", "p", "x"]].rename(columns={"p": key, "x": key + "_x"})
    return res["op"], res["cl"]


# ------------------------------------------------------------------ the frame
def panel(field, labels):
    have = set(ds.dataset(STORE / f"ext/us_panel/{field}.parquet").schema.names)
    cols = [x for x in labels if x in have]
    t = pd.read_parquet(STORE / f"ext/us_panel/{field}.parquet", columns=[*cols, "date"], filters=[("date", "<", LIM)])
    t = t if t.index.name == "date" else t.set_index("date")
    assert t.index.max() < LIM
    return t[cols].astype("float64").sort_index()


def long(wide, name):
    return wide.rename_axis(index="date", columns="label").stack().rename(name).reset_index()


def frame():
    import gap_load as gl

    m = member_table()
    labels = sorted(m.label.unique())
    days = sessions()
    prev = pd.Series(days[:-1], index=days[1:])
    m["prevdate"] = m.date.map(prev)

    close, low, suspect = panel("close", labels), panel("low", labels), panel("suspect", labels)
    ret = close / close.shift(1) - 1
    swing = ret.rolling(60, min_periods=42).std().shift(1)
    fell = (low / close.shift(1) - 1 <= -0.10).astype(float).shift(1)
    sus = suspect.shift(1)
    closefall = (ret <= -0.10).astype(float).shift(1)
    for w, n in ((swing, "swing"), (fell, "fell10"), (sus, "suspect"), (closefall, "closefall10")):
        m = m.merge(long(w, n), on=["date", "label"], how="left")

    b = pd.read_parquet(OUT / "bars.parquet")
    dol = b.pivot(index="date", columns="label", values="dol").reindex(days)
    usual = dol.rolling(20, min_periods=14).median().shift(1)
    m = m.merge(long(usual, "usual"), on=["date", "label"], how="left")
    m = m.merge(b[["date", "label", "pre", "predol", "o931"]], on=["date", "label"], how="left")

    d = pd.read_parquet(STORE / "nl_results/center/ef_r01/day.parquet", columns=["date", "label", "d_close"], filters=[("date", "<", LIM)])
    d = d.drop_duplicates(["date", "label"])
    m = m.merge(d.rename(columns={"date": "prevdate", "d_close": "rawprev"}), on=["prevdate", "label"], how="left")
    m = m.merge(d, on=["date", "label"], how="left")

    ev, dv = gl.actions(labels)
    m = m.merge(ev.drop_duplicates().assign(ev=True), on=["date", "label"], how="left")
    m = m.merge(dv, on=["date", "label"], how="left")
    m["ex"] = m.ev.notna() | (m.rate / m.rawprev > 0.001)

    m["eligible"] = (m.rawprev >= 5) & (m.usual >= 5e6) & (m.swing > 0) & ~(m.suspect == 1) & ~m.ex
    m["results"] = results_flags(m)

    op, cl = auctions(labels)
    m = m.merge(op, on=["date", "label"], how="left").merge(cl, on=["date", "label"], how="left")
    # next official closing print for a day that has none
    cl2 = cl[["label", "date", "cl"]].rename(columns={"date": "cl_date", "cl": "cl_next"}).astype({"label": object}).sort_values("cl_date")
    late = m.loc[m.cl.isna(), ["label", "date"]].assign(k=lambda x: x.index).astype({"label": object}).sort_values("date")
    nx = pd.merge_asof(late, cl2, left_on="date", right_on="cl_date", by="label", direction="forward")
    m["cl_next"] = np.nan
    m.loc[nx.k.to_numpy(), "cl_next"] = nx.cl_next.to_numpy()

    # bought opening, only where the bought raw close of the day before is within 2% of ours
    m["tk"] = m.label.str.split("@").str[0].str.replace("-", ".", regex=False)
    f = pc.field("ticker").isin(sorted(m.tk.unique())) & (pc.field("date") >= pd.Timestamp("2017-01-01").date()) & (pc.field("date") <= LAST.date())
    s = ds.dataset(STORE / "ext/sharadar/clean/stocks.parquet").to_table(columns=["ticker", "date", "open", "close", "closeunadj"], filter=f).to_pandas()
    s["date"] = pd.to_datetime(s.date).astype("datetime64[ns]")
    s = s.rename(columns={"ticker": "tk"}).drop_duplicates(["tk", "date"])
    s["bopen"] = s.open * s.closeunadj / s.close
    m = m.merge(s[["tk", "date", "bopen"]], on=["tk", "date"], how="left")
    m = m.merge(s[["tk", "date", "closeunadj"]].rename(columns={"date": "prevdate", "closeunadj": "bprev"}), on=["tk", "prevdate"], how="left")
    m.loc[~((m.bprev / m.rawprev - 1).abs() <= 0.02), "bopen"] = np.nan
    assert m.date.max() <= LAST
    m.to_parquet(OUT / "frame.parquet", index=False)
    print("member days", len(m), "eligible", int(m.eligible.sum()))


# ------------------------------------------------------------------ statistics
def cost(usual, place=PLACE):
    return np.maximum(7.0, 1 + 50 * np.sqrt(100 * place / usual))


def mean_se(x, date, how):
    """how: 'cases' = every case once, error by day; 'days' = each day's mean once."""
    x = np.asarray(x, float)
    if how == "cases":
        mu = x.mean()
        u = pd.Series(x - mu).groupby(np.asarray(date)).sum()
        return float(mu), float(np.sqrt((u**2).sum()) / len(x))
    d = pd.Series(x).groupby(np.asarray(date)).mean()
    return float(d.mean()), float(d.std() / np.sqrt(len(d)))


def both(x, date):
    x = np.asarray(x, float)
    ok = np.isfinite(x)
    x, date = x[ok], np.asarray(date)[ok]
    out = {"n": int(len(x)), "days": int(len(np.unique(date)))}
    for how in ("cases", "days"):
        out[how], out[how + "_se"] = mean_se(x, date, how)
    return out


def depth_cell(q):
    d = np.where(q.depth < 1.5, 0, np.where(q.depth <= 3, 1, 2))
    d = np.where((d == 2) & (q.gap <= -0.10), 3, d)
    return q.grp.astype(str) + "_" + pd.Series(d, index=q.index).astype(str)


def versus(c, k, col):
    """Cases less the control, the control weighted to the cases' list and depth, each way with its own weights."""
    out = {}
    for how in ("cases", "days"):
        def u_of(q):
            if how == "cases":
                return pd.Series(1.0, index=q.index)
            return 1.0 / (q.date.nunique() * q.groupby("date")[col].transform("size"))

        uc, uk = u_of(c), u_of(k)
        cc, ck = depth_cell(c), depth_cell(k)
        share = uc.groupby(cc).sum()
        have = uk.groupby(ck).sum()
        w = uk * ck.map(share / have).fillna(0)
        mc = float((uc * c[col]).sum() / uc.sum())
        mk = float((w * k[col]).sum() / w.sum())
        infl = (uc * (c[col] - mc) / uc.sum()).groupby(c.date).sum().sub((w * (k[col] - mk) / w.sum()).groupby(k.date).sum(), fill_value=0)
        out[how] = {"cases_mean": mc, "control_weighted": mk, "diff": mc - mk, "se": float(np.sqrt((infl**2).sum())),
                    "cells_without_control": int(sum(x not in have.index for x in share.index)), "thinnest": int(ck.value_counts().reindex(share.index).fillna(0).min())}
    return out


def figures():
    m = pd.read_parquet(OUT / "frame.parquet")
    m["gap"] = m.pre / m.rawprev - 1
    m["depth"] = -m.gap / m.swing
    share = m.predol / m.usual
    move = m.gap.abs() >= 0.75 * m.swing
    heavy = share > 0.02
    signal = move & heavy
    fall = m.gap <= -0.75 * m.swing
    m["gain"] = -(m.cl.fillna(m.cl_next) / m.op - 1) * BP
    m["cost"] = cost(m.usual)
    m["gain931"] = -(m.cl.fillna(m.cl_next) / m.o931 - 1) * BP
    res = {"counts": {}}
    days = sessions()
    days = days[(days >= FIRST) & (days <= LAST)]

    all_cases = m[m.eligible & fall & heavy & m.results]
    cases = all_cases[all_cases.fell10 != 1]
    control = m[m.eligible & fall & ~heavy & m.results & (m.fell10 != 1)]
    res["counts"] = {"cases_with_rule201": int(len(all_cases)), "cases": int(len(cases)), "case_days": int(cases.date.nunique()),
                     "rule201": int((all_cases.fell10 == 1).sum()), "rule201_close_reading": int((all_cases.closefall10 == 1).sum()),
                     "no_opening": int(cases.op.isna().sum()), "no_close_next_used": int((cases.cl.isna() & cases.cl_next.notna() & cases.op.notna()).sum()),
                     "control": int(len(control)), "control_days": int(control.date.nunique()), "max_a_day": int(cases.groupby("date").size().max()),
                     "by_year": all_cases.groupby(all_cases.date.dt.year).size().to_dict(), "by_list": all_cases.groupby("grp").size().to_dict(),
                     "nyse_nasdaq": [int((all_cases.op_x == "N").sum()), int(all_cases.op_x.isin(["T", "Q"]).sum())]}

    for variant, third_by in (("A_third_over_all_eligible", ["date"]), ("B_third_within_list", ["date", "grp"])):
        e = m[m.eligible].copy()
        r = e.groupby(third_by).swing.rank(pct=True, method="first")
        e["third"] = np.ceil(r * 3).clip(1, 3).astype(int)
        e = e[e.third.notna()]
        third = e.third.reindex(m.index)
        # found on comparing: the plan drops like shares without a closing print, this keeps them on the next one (under 0.02 bp); left as run
        pool = e[~signal.reindex(e.index) & ~e.results & e.gain.notna()]
        like = pool.groupby(["date", "grp", "third"]).agg(like=("gain", "mean"), n=("gain", "size"))
        p931 = pool[pool.gain931.notna()].groupby(["date", "grp", "third"]).gain931.mean().rename("like931")
        like = like.join(p931).reset_index()

        def join(q):
            q = q[q.gain.notna()].assign(third=third.reindex(q[q.gain.notna()].index).astype(int))
            q = q.reset_index().merge(like, on=["date", "grp", "third"], how="left").set_index("index")
            return q.assign(lead=q.gain - q["like"], net=q.gain - q["like"] - q.cost)

        c, k = join(cases), join(control)
        o = {"smallest_pool": int(c.n.min()), "traded": int(len(c)), "control_traded": int(len(k))}
        o["1"] = {"lead_before": both(c.lead, c.date), "lead_after": both(c.net, c.date), "plain_after": both(c.gain - c.cost, c.date),
                  "lead_twice": both(c.lead - 2 * c.cost, c.date), "plain_twice": both(c.gain - 2 * c.cost, c.date),
                  "cost_mean": float(c.cost.mean()), "plain_before": both(c.gain, c.date), "like": both(c["like"], c.date)}
        o["2"] = versus(c, k, "lead")
        o["2_alt_after_cost"] = versus(c, k, "net")
        dm = c.groupby("date").net.mean().sort_values(ascending=False)
        rest = c[~c.date.isin(dm.index[:10])]
        o["5_without_ten"] = both(rest.net, rest.date)
        o["5_years"] = {int(y): both(q.net, q.date) for y, q in c.groupby(c.date.dt.year)}
        o["5_lists"] = {int(y): both(q.net, q.date) for y, q in c.groupby("grp")}
        nyse, ndq = c[c.op_x == "N"], c[c.op_x.isin(["T", "Q"])]
        o["5_nyse"], o["5_nasdaq"] = both(nyse.net, nyse.date), both(ndq.net, ndq.date)
        n = c[c.gain931.notna()]
        o["5_931"] = {"like_at_931": both(n.gain931 - n.like931, n.date), "like_at_auction": both(n.gain931 - n["like"], n.date), "auction_same_cases": both(n.lead, n.date)}
        o["shown_fall10"] = {"beyond": both(c.net[c.gap <= -0.10], c.date[c.gap <= -0.10]), "above": both(c.net[c.gap > -0.10], c.date[c.gap > -0.10])}
        res[variant] = o
        if variant.startswith("A"):
            c[["date", "label", "grp", "third", "gap", "depth", "usual", "gain", "like", "lead", "cost", "net", "op", "cl", "o931", "gain931", "op_x", "bopen", "d_close"]].to_parquet(OUT / "cases.parquet", index=False)
            k[["date", "label", "grp", "gap", "depth", "lead", "net"]].to_parquet(OUT / "control.parquet", index=False)

    # bar 3: the stand-ins against the official prints on NYSE cases
    n = cases[(cases.op_x == "N") & cases.gain.notna()]
    stand = -(n.d_close / n.bopen - 1) * BP
    lean = stand - n.gain
    openlean = -(n.cl.fillna(n.cl_next) / n.bopen - 1) * BP - n.gain
    out = {"nyse_cases": int(len(n)), "with_standin": int(lean.notna().sum())}
    for nm, x in (("open_and_close", lean), ("opening_only", openlean), ("close_only", lean - openlean)):
        q = both(x, n.date)
        q["upper_cases"], q["upper_days"] = q["cases"] + 1.645 * q["cases_se"], q["days"] + 1.645 * q["days_se"]
        q["scatter"] = float(x.std())
        out[nm] = q
    res["3"] = out

    # account
    c = cases[cases.gain.notna()]
    res["6"] = {}
    for twice in (1, 2):
        eq, path, per = 25000.0, [], dict(tuple(c.groupby("date")))
        for d in days:
            r = 0.0
            if d in per:
                q = per[d]
                slots = max(10, len(q))
                r = float(((q.gain - twice * cost(q.usual, eq / slots)) / BP).sum() / slots)
            eq *= 1 + r
            path.append(r)
        s = pd.Series(path, index=days)
        v = (1 + s).cumprod()
        peak = np.maximum(v.cummax(), 1.0)
        res["6"]["once" if twice == 1 else "twice"] = {
            "a_year": float(v.iloc[-1] ** (252 / len(s)) - 1), "mean_x252": float(s.mean() * 252), "largest_loss": float((v / peak - 1).min()), "worst_day": float(s.min()),
            "sharpe": float(s.mean() / s.std() * np.sqrt(252)), "years": {int(y): float((1 + q).prod() - 1) for y, q in s.groupby(s.index.year)}, "days": int(len(s))}
    res["6"]["worst_case_bp"] = float((c.gain - c.cost).min())
    (OUT / "figures.json").write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps(res, default=lambda x: round(float(x), 4)))


if __name__ == "__main__":
    {"bars": bars, "frame": frame, "figures": figures}[sys.argv[1]]()
