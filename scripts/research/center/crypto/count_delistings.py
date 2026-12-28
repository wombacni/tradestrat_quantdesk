# ruff: noqa: E501
"""How many coins that Binance took off its spot market still had a perpetual five days before the end? Dates and volumes only, no price is used.

To 31 December 2024: last day with trading from the spot table, perpetuals of Binance (panel) and Bybit. From 2025 on: names and months of the
archive's file list only, no file is opened. ``QUANTDESK_STORE=<main checkout>/data/store python count_delistings.py``.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import pandas as pd

S = Path(os.environ["QUANTDESK_STORE"])
# the coin went on under another name or as a new token: no holder had to leave (from memory and crypto_archive.md, to be checked by hand before a test)
RENAMED = {"MATIC", "FTM", "RNDR", "GAL", "BTT", "LEND", "ERD", "EOS", "AGIX", "OCEAN", "LUNA", "COCOS", "BTCST", "DREP", "SUN", "QUICK", "NANO", "KLAY", "STRAX", "ANT", "TOMO", "STX", "POLY", "KEEP", "NU", "RGT", "TRIBE", "BTG", "CVC", "XZC", "HC", "BCHABC", "BCHSV", "BNX", "PLA", "TVK", "NEBL", "REEF2", "DOCK2", "BTS2"}


def main() -> None:
    q = pd.read_parquet(S / "nl_results/coin_premia/dev/spot_quote.parquet").loc[:"2024-12-31"]
    q = q.loc[:, q.notna().any()]
    last = q.apply(pd.Series.last_valid_index)
    dead = last[last < "2024-12-20"].sort_values()
    pq = pd.read_parquet(S / "nl_results/coin_neutral/panel/h00/quote.parquet").loc[:"2024-12-31"]
    rows = []
    for sym, end in dead.items():
        coin = re.sub("USDT$", "", sym)
        at = end - pd.Timedelta(days=5)
        row = {"coin": coin, "spot ends": end.date(), "renamed": coin in RENAMED}
        for c in pq.columns:
            if re.match(rf"^(10+|1M)?{re.escape(coin)}USDT", c):
                v = pq[c][pq[c] > 0]
                if len(v) and v.index[0] < at - pd.Timedelta(days=30) and v.index[-1] >= at:
                    row |= {"Binance perp ends": v.index[-1].date(), "Binance perp, million a day": round(v.loc[at - pd.Timedelta(days=30) : at - pd.Timedelta(days=10)].median() / 1e6, 1)}
        for f in (S / "ext/bybit_perps").glob("*_day.parquet"):
            if re.match(rf"^(10+|1M)?{re.escape(coin)}USDT_day", f.name):
                v = pd.read_parquet(f, columns=["turnover"]).turnover.loc[:"2024-12-31"]
                v = v[v > 0]
                if len(v) and v.index[0] < at - pd.Timedelta(days=30) and v.index[-1] >= at:
                    row |= {"Bybit perp ends": v.index[-1].date(), "Bybit perp, million a day": round(v.loc[at - pd.Timedelta(days=30) : at - pd.Timedelta(days=10)].median() / 1e6, 1)}
        rows.append(row)
    t = pd.DataFrame(rows).set_index("coin")
    real = t[~t.renamed]
    some = real[real[["Binance perp ends", "Bybit perp ends"]].notna().any(axis=1)]
    print("spot pairs that ended to 20 December 2024:", len(t), "of them renamed or swapped", int(t.renamed.sum()), "| with a perpetual alive five days before:", len(some),
          "Binance", int(real["Binance perp ends"].notna().sum()), "Bybit", int(real["Bybit perp ends"].notna().sum()))
    print(some.drop(columns="renamed").to_string())
    f = pd.read_csv(S / "ext/crypto_archive/plan/files_A.csv.gz", dtype=str)
    f = f[(f.kind == "klines") & (f.interval == "1d")]
    m = f.assign(month=f.date.str[:7]).groupby(["market", "symbol"]).month.max()
    gone = m["spot"][lambda x: (x >= "2025-01") & (x < "2026-12")]
    um = m["um"]
    um.index = um.index.str.replace(r"^(10+|1M)(?=[A-Z])", "", regex=True)
    has = [s for s in gone.index if s in um.index and um[s] >= gone[s]]
    print("2025 and 2026, file names only: spot pairs that ended", len(gone), "| perpetual listed in the same month or longer", len(has))


if __name__ == "__main__":
    main()
