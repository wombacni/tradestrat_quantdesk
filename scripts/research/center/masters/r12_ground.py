"""masters-r12: what the store holds on goods futures and their weekly positions. Counts, no return.

Reads dates, contract months and positions. Of prices only whether one is there and whether it
differs from the day before (a stuck price), never how far it moved.
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[4]
CFG = yaml.safe_load((ROOT / "config/research/ma_positions_ground.yaml").read_text())
CLEAN = Path(os.environ["QUANTDESK_STORE"]) / "ext/futures_proxies/clean"
ERAS = [(1992, 1999), (2000, 2007), (2008, 2014), (2015, 2021)]


def main() -> None:
    p = pd.read_parquet(CLEAN / "carver_multiple.parquet")
    p.index = pd.to_datetime(p.index)
    p = p[(p.index >= "1992-10-01") & (p.index <= "2021-12-31") & (p.index.day_of_week < 5)]
    c = pd.read_parquet(CLEAN / "cot_legacy.parquet").reset_index()
    c["report_date"] = pd.to_datetime(c.report_date)
    c["available"] = pd.to_datetime(c.available)
    weekdays = pd.bdate_range("1992-10-01", "2021-12-31")
    rows, gaps = [], []
    for name, spec in CFG["goods"].items():
        d = p[p.market == name].sort_index()
        d = d[~d.index.duplicated(keep="last")]
        new = d.price_contract != d.price_contract.shift(1)
        linked = (
            ~new | (d.price_contract == d.forward_contract.shift(1)) & d.forward.shift(1).notna()
        )
        stuck = (d.price == d.price.shift(1)) & ~new
        q = c[c.market_code.isin(spec["codes"]) & (c.report_date >= "1992-10-01")]
        both = q.groupby("report_date").market_code.nunique()
        w = q.report_date.drop_duplicates().sort_values()
        w = w[w <= "2021-12-31"]
        row = {
            "good": name,
            "unit": spec["unit"],
            "price from": d.index[0].date(),
            "positions from": w.iloc[0].date(),
            "two codes, weeks": int((both > 1).sum()),
            "report gaps over 9 days": int((w.diff().dt.days > 9).sum()),
        }
        ahead = (
            pd.to_numeric(d.price_contract) // 10000 * 12
            + pd.to_numeric(d.price_contract) // 100 % 100
            - d.index.year * 12
            - d.index.month
        )
        for a, b in ERAS:
            s = d.index.year.isin(range(a, b + 1))
            base = weekdays[(weekdays >= d.index[0]) & weekdays.year.isin(range(a, b + 1))]
            row[f"{a % 100:02d}-{b % 100:02d} days %"] = round(100 * s.sum() / max(len(base), 1))
            row[f"{a % 100:02d}-{b % 100:02d} stuck %"] = (
                round(100 * stuck[s].mean(), 1) if s.any() else None
            )
            row[f"{a % 100:02d}-{b % 100:02d} months ahead"] = ahead[s].median()
        row["rolls not linked"] = int((~linked).sum()) - 1
        hole = d.index.to_series().diff().dt.days
        row["longest hole, days"] = hole.max()
        gaps.append(hole[hole > 10].rename(name))
        rows.append(row)
    t = pd.DataFrame(rows).set_index("good")
    with pd.option_context(
        "display.width", 250, "display.max_columns", 50, "display.max_rows", 300
    ):
        print(t.iloc[:, :5].join(t[["rolls not linked", "longest hole, days"]]).to_string())
        print(t[[x for x in t if "-" in x]].to_string())
        for g in gaps:
            if len(g):
                print(g.name, {str(k.date()): int(v) for k, v in g.items()})
    m = c[c.market_code.isin([k for s in CFG["goods"].values() for k in s["codes"]])]
    m = m[(m.report_date >= "1992-10-01") & (m.report_date <= "2021-12-31")].drop_duplicates(
        "report_date"
    )
    lag = (m.available - m.report_date).dt.days
    print("days from count to print:", lag.value_counts().sort_index().to_dict())
    print("printed more than 7 days after the count:")
    print(m[lag > 7][["report_date", "available", "basis"]].to_string())
    print("weekday of the count:", m.report_date.dt.day_name().value_counts().to_dict())


if __name__ == "__main__":
    main()
