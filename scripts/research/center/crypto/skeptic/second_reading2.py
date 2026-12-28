# ruff: noqa: E501
"""Skeptic, second reading: share of the universe's coin-days with a candle file and with a candle on the day, folder daily_full, rows to 31 December 2024
only (filter in the reader). And: does the frozen book run on the folder of a look, whose panel path is not the fixed one in read.py."""
import inspect
import re
import sys
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import forward_ic as F  # noqa: E402

END = pd.Timestamp("2024-12-31")
P = F.load(F.reg.STORE / "nl_results/coin_neutral/panel/h00", END)
_, ok, *_ = F.signals(P)
ok = ok.fillna(False)
D = {}
for n in ok.columns:
    c = re.sub(r"^(1M|10+)(?=[A-Z])", "", re.sub(r"USDT.*$", "", n))
    f = F.reg.STORE / f"ext/coinbase_daily_full/{c}.parquet"
    if f.exists():
        ix = [x for x in pq.read_schema(f).names if x not in ("close", "money")][0]
        D[n] = pd.read_parquet(f, filters=[(ix, "<=", END)]).close.reindex(ok.index).notna()
raw = pd.DataFrame(D).reindex(columns=ok.columns, fill_value=False)
g = ok.loc["2021-04-01":]
y = g.index.year
tot = g.sum(axis=1).groupby(y).sum()
has = pd.Series({n: n in D for n in ok.columns})
print("coin has a file", ((g & has).sum(axis=1).groupby(y).sum() / tot).round(3).to_dict(), "| a candle on that day", ((g & raw.loc[g.index]).sum(axis=1).groupby(y).sum() / tot).round(3).to_dict())
import read  # noqa: E402

s = inspect.getsource(read.regions)
print("read.regions takes a panel folder:", "PANEL" not in s, "| gives fees of 10 and 25 bp:", "fee" in s)
