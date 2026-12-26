# ruff: noqa  (exploratory search code)
"""Reduce Alpaca minute bars ONCE to 5-minute tables, development period only (2016-01-04 to 2021-12-31).

CUT: `END` is passed to the reader, so no bar from 2022 on is ever loaded.
Row = ticker, date, bucket b (0 = 09:30 to 09:34, 77 = 15:55 to 15:59):
  open high low close volume   the regular bars of the bucket (split-adjusted, no dividends)
  pv                           sum of typical price x volume (for the day's average traded price)
  fill                         close of the bucket's FIRST minute: a decision at the bucket's start, taken on the
                               closes up to the bucket before, is filled about one minute later at this price
  up                           share volume of minutes that closed above their open minus the share of those below
Early closes are left out (the clock times mean something else there); days with a missing bucket are kept.
Stocks: the 50 with the highest median daily dollar volume in the FIRST QUARTER of 2016 among the 763 index
members of the archive (dead names included), so stock screens start on 2016-04-01.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from quantdesk import minute_store as ms

START, END = "2016-01-04", "2021-12-31"
OUT = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/intraday")
FUNDS = ("SPY QQQ IWM DIA MDY XLK XLF XLE XLV XLY XLP XLI XLB XLU SMH XBI KRE EEM EFA FXI TLT GLD HYG USO UVXY".split())


def bars5(t, end=END, start=START):
    b = ms.read_bars(t, start, end, source="alpaca")
    assert b.index.max() < pd.Timestamp("2022-01-01")
    ses = ms.sessions(start, end, source="alpaca")
    full = ses.index[~ses["early_close"]]
    date = b.index.normalize()
    b = b[date.isin(full)]
    m = b.index.hour * 60 + b.index.minute - 570
    tp = (b.high + b.low + b.close) / 3
    s = np.sign(b.close - b.open)
    d = pd.DataFrame({"date": b.index.normalize(), "b": (m // 5).astype("int16"), "open": b.open.values,
                      "high": b.high.values, "low": b.low.values, "close": b.close.values,
                      "volume": b.volume.values, "pv": (tp * b.volume).values, "fill": b.close.values,
                      "up": (s * b.volume).values})
    g = d.groupby(["date", "b"], sort=True)
    r = g.agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"),
              volume=("volume", "sum"), pv=("pv", "sum"), fill=("fill", "first"), up=("up", "sum")).reset_index()
    r.insert(0, "ticker", t)
    return r


def pick_stocks(n=50):
    cov = ms.coverage(source="alpaca")
    names = cov.index[cov["group"] == "stock"]
    rows = {}
    for t in names:
        try:
            b = ms.read_bars(t, "2016-01-04", "2016-03-31", source="alpaca")
        except KeyError:
            continue
        if len(b):
            dv = (b.close * b.volume).groupby(b.index.normalize()).sum()
            if len(dv) > 50:
                rows[t] = dv.median()
    return pd.Series(rows).sort_values(ascending=False).head(n)


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "funds":
        pd.concat([bars5(t) for t in FUNDS]).to_parquet(OUT / "funds5.parquet")
    else:
        s = pick_stocks()
        s.to_csv(OUT / "stocks50.csv")
        pd.concat([bars5(t) for t in s.index]).to_parquet(OUT / "stocks5.parquet")
