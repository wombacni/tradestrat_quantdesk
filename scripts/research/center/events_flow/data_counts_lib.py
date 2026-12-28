# ruff: noqa  (exploratory research code)
"""The flags of data_counts.py and the exclusion steps of data_faults.py as one function, for data_premarket.py."""
import numpy as np
import pandas as pd

from data_open import END, OUT, STORE, load, show
from data_counts import RAW, cik_map, filings

LIM = pd.Timestamp("2022-01-01")


def cases_base():
    """(all member rows with bars, the eligible rows from Feb 2017 without results since the last close, the sessions)."""
    d = load()
    d = d[(d.date >= "2016-02-01") & (d.grp > 0)].copy()
    days = pd.DatetimeIndex(sorted(d.date.unique()))
    cm = cik_map(d.label.unique())
    nl = filings()[["cik", "acc", "item_code"]].merge(cm, on="cik")
    nl = nl[nl.item_code == "2.02"]
    i = (days + pd.Timedelta("09:28:00")).searchsorted(nl.acc, side="left")
    ok = (i > 0) & (i < len(days))
    nl, i = nl[ok].copy(), i[ok]
    nl["date"] = days[i]
    nl = nl[nl.acc >= days[i - 1] + pd.Timedelta("16:00:00")]
    e = pd.read_parquet(sorted((RAW / "ZipLime__earnings-calendar/data").rglob("*.parquet"))[0], columns=["ticker", "first_tradeable_session", "session"])
    e["date"] = pd.to_datetime(e.first_tradeable_session)
    e = e[(e.date <= END) & e.session.isin(["pre_market", "after_close"])]
    res = pd.concat([nl[["label", "date"]], e.rename(columns={"ticker": "label"})[["label", "date"]]]).drop_duplicates().assign(res=True)

    p = {f: pd.read_parquet(STORE / f"ext/us_panel/{f}.parquet", filters=[("date", "<=", END)]) for f in ("open", "close")}
    assert p["close"].index.max() <= END
    pg = (p["open"] / p["close"].shift(1) - 1).stack().rename("p_gap").rename_axis(["date", "label"]).reset_index()
    pr = (p["close"] / p["close"].shift(1) - 1).stack().rename("p_ret").rename_axis(["date", "label"]).reset_index()
    a = d.merge(pg, on=["date", "label"], how="left").merge(pr, on=["date", "label"], how="left")
    g = a.groupby("label")
    y_close, y_auct, y_date = g.d_close.shift(1), g.auct.shift(1), g.date.shift(1)
    gap = a.d_open / a.prevc - 1
    broken = a[a.split_day & (a.p_ret.abs() > .3)]          # the panel's broken event days (step 3b)
    cal = pd.DatetimeIndex(sorted(a.date.unique()))
    bad = {(r.label, cal[j]) for r in broken.itertuples() for j in range(cal.get_loc(r.date) + 1, min(cal.get_loc(r.date) + 15, len(cal)))}
    drop = (~(a.d_open.notna() & (a.prevc > 0) & (a.atr_rel > 0)) | (a.prevc < 5) | a.split_day | a.early_close | ((gap - a.p_gap).abs() > .03)
            | ((y_date == a.prevdate) & ((y_close / y_auct - 1).abs() > .03)) | ((a.d_open / a.big_vwap - 1).abs() > .15)
            | ((a.date - a.prevdate).dt.days > 5) | pd.Series([(l, t) in bad for l, t in zip(a.label, a.date)], index=a.index))
    x = a[~drop & (a.date >= "2017-02-01")].merge(res, on=["label", "date"], how="left")
    print("eligible after the exclusion steps", len(x), "with results since the last close", int(x.res.notna().sum()))
    x = x[x.res.isna()].drop(columns="res")
    return d, x, cal[cal >= "2017-02-01"]
