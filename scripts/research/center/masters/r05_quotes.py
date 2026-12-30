"""masters-r05: quote table of the cost rule, SPY, QQQ, IWM, DIA. No return of a rule.

Reads nl_results/cost_check/full.jsonl (54 sessions 2018 to 2026, five clock times) and, for one
question (are quotes wider on days when the band trades), only the dates of the band's fills.
"""
import json
import os
from pathlib import Path

import pandas as pd

STORE = Path(os.environ["QUANTDESK_STORE"]) / "nl_results"
FUNDS = ["SPY", "QQQ", "IWM", "DIA"]


def quotes() -> pd.DataFrame:
    rows = [json.loads(line) for line in (STORE / "cost_check/full.jsonl").open()]
    d = pd.DataFrame(rows)
    d = d[d.symbol.isin(FUNDS)].copy()
    d["half_cents"] = (d.ask - d.bid) * 50.0
    d["mid"] = (d.ask + d.bid) / 2
    d["year"] = d.day.str[:4].astype(int)
    d["group"] = pd.cut(d.year, [2017, 2020, 2023, 2026], labels=["2018-20", "2021-23", "2024-26"])
    d["part"] = d.time.map(lambda t: "to 11:00" if t in ("09:35", "10:00") else "after")
    return d


if __name__ == "__main__":
    d = quotes()
    keys = ["symbol", "part", "group"]
    print(d.groupby(keys, observed=True)[["half_cents", "half_bp"]].mean().round(3)
          .unstack().to_string())
    print(d.groupby(["symbol", "part"]).half_bp.agg(["count", "mean", "median", "max"]).round(3))
    print("\nstandard error of the mean, days as units")
    day = d.groupby(["symbol", "day"]).half_bp.mean().unstack(0)
    print((day.std() / len(day) ** 0.5).round(3).to_string(), "\ncents, by year")
    print(d.groupby(["symbol", "year"])[["half_cents"]].mean().unstack(0).round(2))
    traded = {}
    for part in ("dev", "locked"):
        x = pd.read_parquet(STORE / f"intraday_band/{part}_decisions.parquet",
                            columns=["date", "fill_time"])
        x = x[x.fill_time.notna()].reset_index()
        for f in ("SPY", "QQQ"):
            traded.setdefault(f, set()).update(
                x[x.book == f"headline|{f}"].date.dt.strftime("%Y-%m-%d"))
    for f in ("SPY", "QQQ"):
        q = d[d.symbol == f]
        on = q.day.isin(traded[f])
        print(f, "days with a fill:", q[on].day.nunique(), "mean", round(q[on].half_bp.mean(), 3),
              "| others:", q[~on].day.nunique(), round(q[~on].half_bp.mean(), 3))
