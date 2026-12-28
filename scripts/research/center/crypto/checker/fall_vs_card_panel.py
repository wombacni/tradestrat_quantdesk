# ruff: noqa: E501, E731, B905, I001, F401
"""Checker, crypto-r01: the card's counts come from another panel (coin_neutral, h00). Which 2022 cases of the
two-day settings differ under the card's reading? Rows to 31 December 2024 only, filtered on reading."""

from __future__ import annotations

import warnings

import pandas as pd
import pyarrow.parquet as pq

from fall_cases import STORE, Data
from fall_vs_card import variant

warnings.simplefilter("ignore")
END = pd.Timestamp("2024-12-31")
P = STORE / "nl_results/coin_neutral/panel/h00"


def read(name):
    path = P / f"{name}.parquet"
    index = pq.read_schema(path).pandas_metadata["index_columns"][0]
    f = pd.read_parquet(path, filters=[(index, "<=", END)])
    assert f.index.max() <= END
    return f


def main():
    d = Data()
    c, q = read("close"), read("quote")
    old, med = c.notna().cumsum() >= 60, q.rolling(30, min_periods=25).median()
    base = old & c.notna() & (q > 0)
    base[["BTCUSDT", "ETHUSDT"]] = False
    r = c / c.shift(2)
    fall = r.div(r.where(base).median(axis=1), axis=0) - 1
    can = base & (med.shift(2) >= 1e6)
    print("panel: first row", c.index[0], "| coins", c.shape[1])
    for dep in (0.2, 0.3):
        hit = can & (fall < -dep)
        new = hit & ~(hit.shift(1).rolling(5, min_periods=1).max().fillna(0).astype(bool))
        card = {(s.split("#")[0], str((t).date())) for t, s in new.loc["2022"].stack()[lambda v: v].index}
        m = variant(d, 2, dep, pop="all60", quiet_case=False, six=False, floor_periods=25)
        mine = set()
        for k, i in zip(*m.nonzero()):
            day = d.date(k)
            if day.year == 2022:
                mine.add((d.um.symbol[i], str(day.date())))
        print(f"2 days {int(dep * 100)}% 2022: card's panel {len(card)}, tables {len(mine)}")
        print("   only in the tables:", sorted(mine - card))
        print("   only in the panel: ", sorted(card - mine))


if __name__ == "__main__":
    main()
