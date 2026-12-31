# ruff: noqa  (exploratory research code)
"""events_flow-r07: the eligible share-days with their flags, for the counts. No price after the auction's own minute is used, no return after it.
Writes $QUANTDESK_STORE/nl_results/center/ef_r07/frame.parquet (not for git)."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gap_load as gl
from r07_build import LIM, OUT, S

FIRST = pd.Timestamp("2017-02-01")


def sharadar(r):
    """Second vendor's unadjusted close by ticker; kept only for names whose closes agree on most days (same company behind the ticker)."""
    d = pd.read_parquet(S / "ext/sharadar/clean/stocks.parquet", columns=["ticker", "date", "closeunadj"], filters=[("date", ">=", FIRST), ("date", "<", LIM)])
    d["date"] = pd.to_datetime(d.date).astype("datetime64[ns]")
    d["label"] = d.ticker.str.replace("-", ".", regex=False)
    m = r[["label", "date", "auc"]].merge(d[["label", "date", "closeunadj"]], on=["label", "date"])
    same = ((m.closeunadj / m.auc - 1).abs() < 2e-3).groupby(m.label).mean()
    return m[m.label.isin(same[same > .5].index)][["label", "date", "closeunadj"]].drop_duplicates(["label", "date"])


def evening(labels, days):
    """res: results released from 16:00 of the day to 9:20 of the next session (or announced for the next morning); f8k: another 8-K in these hours."""
    told, ahead = gl.results_calendar(labels)
    f = gl.flags_of_filings(pd.concat([gl.filings(labels), told], ignore_index=True), ahead, days)
    i = days.get_indexer(f.date)
    f = f[i > 0].assign(date=days[i[i > 0] - 1])
    return f.rename(columns={"res_known": "res", "other_8k": "f8k"})[["label", "date", "res", "f8k"]]


def forced(days):
    """Known ahead: month end; third Friday (from the calendar of expiries), quarterly third Friday; Russell day (fourth Friday of June); MSCI (month end of 2, 5, 8, 11)."""
    e = pd.read_parquet(S / "ext/calendars/clean/expiries.parquet")
    third = set(pd.to_datetime(e[e.kind == "MONTHLY_OPTIONS"].date))
    r = pd.DataFrame({"date": days})
    r["month_end"] = r.date.dt.month != r.date.shift(-1).dt.month
    r.loc[r.index[-1], "month_end"] = True
    r["third_fri"] = r.date.isin(third)
    r["quarter_fri"] = r.third_fri & r.date.dt.month.isin([3, 6, 9, 12])
    jun = r[(r.date.dt.month == 6) & (r.date.dt.dayofweek == 4)]
    last = jun.groupby(jun.date.dt.year).date.max()
    r["russell"] = r.date.isin(set(last))                                          # last Friday of June; corrected below for years ending on 29 or 30 June
    fix = [d - pd.Timedelta(days=7) for d in last if d.day >= 29]
    r["russell"] = (r.russell & ~(r.date.dt.day >= 29)) | r.date.isin(fix)
    r["msci"] = r.month_end & r.date.dt.month.isin([2, 5, 8, 11])
    r["forced"] = r.month_end | r.third_fri | r.russell
    return r


if __name__ == "__main__":
    r = pd.read_parquet(OUT / "close.parquet")
    assert r.date.max() < LIM
    days = pd.DatetimeIndex(np.sort(r.date.unique()))
    r = r.sort_values(["label", "date"])
    r["usual"] = r.groupby("label").auc_size.transform(lambda v: v.rolling(20, min_periods=10).median().shift(1))
    n0 = len(r)
    r = r[(r.date >= FIRST) & (r.grp > 0)]
    print("rows", n0, "members of the day", len(r))
    steps = {"no half day": ~r.early_close.astype(bool), "price seen": r.p1545.notna() & r.p1600.notna(), "5 dollars": r.p1545 >= 5, "5 m a day": r.adv >= 5e6, "swing known": r.sig > 0}
    ok = pd.Series(True, index=r.index)
    for k, v in steps.items():
        ok &= v
        print(k, int(ok.sum()))
    r = r[ok]
    r = r.merge(evening(sorted(r.label.unique()), days), on=["label", "date"], how="left").merge(forced(days), on="date")
    r["res"], r["f8k"] = r.res.eq(True), r.f8k.eq(True)
    r = r.merge(sharadar(r), on=["label", "date"], how="left")
    k = pd.read_parquet(S / "ext/databento/crosses.parquet", columns=["date", "ticker", "close_cross", "official"], filters=[("date", "<", LIM)])
    k = k[k.official].assign(label=k.ticker.replace({"MYL": "VTRS"})).drop_duplicates(["label", "date"])
    r = r.merge(k[["label", "date", "close_cross"]], on=["label", "date"], how="left")
    r.to_parquet(OUT / "frame.parquet", index=False)
    print(len(r), "share-days", r.date.nunique(), "days", r.label.nunique(), "names; results that evening", int(r.res.sum()), "second vendor on", round(r.closeunadj.notna().mean(), 3), "cross on", round(r.close_cross.notna().mean(), 3))
