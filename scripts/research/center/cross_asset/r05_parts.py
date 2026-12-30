# ruff: noqa: E501
"""cross_asset-r05: the parts as daily series on calendar days (coins) and New York sessions. Statistics only are printed anywhere.

A row d of the saved coin books is the money made from d, 01:00 UTC (or 07:00, 13:00, 19:00) to the same hour of d+1, so it belongs to
calendar day d. The desk's records put it on d+1; against SPY of the same day that is a day late (Bitcoin moves with SPY at 0.37, 0.32,
0.24 on the same day for the first three parts and at 0.37 a day later for the part of 18:00)."""
import json
import os
from pathlib import Path

import pandas as pd

from quantdesk import store

R = Path(os.environ["QUANTDESK_STORE"]) / "nl_results"
COINS = ["rank", "trend", "america"]


def coins():
    d = pd.read_parquet(R / "center/ml_coin_week_rank_v2/daily_check_and_read.parquet")
    rank = d[d.form == "stakes"].assign(date=lambda x: pd.to_datetime(x.date)).set_index("date").net
    trend = pd.read_parquet(R / "coin_neutral/books.parquet").trend.loc["2021-03-01":"2026-12-21"]
    am = pd.concat([pd.read_parquet(R / "coin_premia/dev/books.parquet").America.loc["2021-04-01":"2024-12-29"],
                    pd.read_parquet(R / "coin_premia/full/books.parquet").America.loc["2025-01-01":"2026-12-21"]])
    out = pd.DataFrame({"rank": rank, "trend": trend, "america": am})
    out.index = pd.to_datetime(out.index).normalize()
    return out


def sessions(daily, days):
    """Money of the calendar days after the last session up to and with this one."""
    slot = pd.DatetimeIndex(days).searchsorted(daily.index)
    ok = slot < len(days)
    g = (1 + daily[ok]).groupby(slot[ok]).prod(min_count=1) - 1
    g.index = pd.DatetimeIndex(days)[g.index]
    return g


def desk(folder, name):
    f = []
    for p in ("dev", "locked"):
        d = pd.read_parquet(R / folder / p / f"daily_{name}.parquet")
        f.append(d[d.cell == "average"] if (d.cell == "average").any() else d)
    d = pd.concat(f)
    return d.assign(date=pd.to_datetime(d.date)).groupby("date")[["excess", "rf"]].mean()


def gold_mix():
    out = []
    for p in ("dev", "locked"):
        d = pd.read_parquet(R / f"ndx_gold_mix/{p}_cells_daily.parquet")
        out.append(d.xs("excess", axis=1, level=1).mean(axis=1))
    return pd.concat(out)


def liquid():
    prem = desk("multi_premium", "grid")
    px = {t: pd.read_parquet(store.daily_path(t)).close for t in ("SPY", "QQQ")}
    px = pd.DataFrame({k: v.set_axis(pd.to_datetime(v.index)) for k, v in px.items()}).loc["2004-11-18":]
    bills = pd.read_csv(Path(os.environ["QUANTDESK_STORE"]) / "meta/rates.csv", parse_dates=["date"]).set_index("date").iloc[:, 0] / 100
    rf = bills.reindex(px.index.union(bills.index)).ffill().reindex(px.index).shift(1) / 252
    ex = px.pct_change(fill_method=None).sub(rf, axis=0)
    ex["ndx_gold"] = gold_mix()
    ex["premia"] = prem.excess
    return ex


def table():
    c, m = coins(), liquid()
    s = sessions(c, m.index)
    return m.join(s), c


if __name__ == "__main__":
    t, c = table()
    print(json.dumps({k: [str(v.dropna().index[0].date()), str(v.dropna().index[-1].date()), int(v.notna().sum())] for k, v in {**t.to_dict("series"), **{f"{k} (calendar)": c[k] for k in c}}.items()}, indent=1))
