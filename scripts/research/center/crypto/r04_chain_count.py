# ruff: noqa: E501
"""Round crypto-r04: how many coins with a liquid perpetual have free chain measures (addresses, transfers, fees), by year. No return."""
import sys
from pathlib import Path

import pandas as pd

sys.path[:0] = [str(Path(__file__).parent)]
from r04_count import D, panel  # noqa: E402

P = panel()
ok = P["ok"]
of = dict(pd.read_csv(D / "ticker_map.csv")[["symbol", "asset"]].itertuples(index=False))
d = pd.read_parquet(D / "daily.parquet", columns=["asset", "day", "AdrActCnt", "TxTfrCnt", "TxCnt", "FeeTotNtv", "IssTotNtv", "SplyCur", "FlowInExUSD"])
for k in d.columns[2:]:
    w = d.pivot(index="day", columns="asset", values=k)
    x = pd.DataFrame({c: w[of[c]] if isinstance(of.get(c), str) and of[c] in w else float("nan") for c in ok.columns}).reindex(ok.index)
    n = (x.notna() & ok).sum(axis=1)
    print(f"{k:12s} liquid perpetuals with it, mean a day", {y: round(v) for y, v in n.groupby(n.index.year).mean().items() if y > 2020})
    if k == "AdrActCnt":
        print("   ended by 2024 among them:", int((x.notna().any() & ok.any() & P["close"].iloc[-1].isna()).sum()), "| 2024:", ", ".join(c.removesuffix("USDT") for c in x.columns[(x.notna() & ok).loc["2024"].any()]))
