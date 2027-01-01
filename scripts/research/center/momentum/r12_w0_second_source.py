"""momentum-r12 workshop: is the fall by day a fault of these quotes? The cash index, official
opening to close, beside the contract, same days, learning part only (one look)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from r12_bars import HALVES, STORE
from r12_lab import look
from r12_w0_shares import day


def main() -> None:
    d = pd.read_parquet(STORE / "index_daily/clean/daily.parquet")
    d.index = pd.DatetimeIndex(d.index).normalize()
    d = d[d.index.year.isin(HALVES["years_learning"])]
    out = []
    for name, symbol in (("JPXJPY", "^N225"), ("ETXEUR", "^STOXX50E")):
        x = d[d.symbol == symbol]
        cash = -1e4 * np.log(x.close / x.open)
        both = pd.concat([day(name), cash], axis=1, keys=["contract", "cash"]).dropna()
        gap = both.contract - both.cash
        text = (
            f"{name}: contract {both.contract.mean():.2f}, cash {both.cash.mean():.2f}, "
            f"difference {gap.mean():.2f} (error {gap.std() / np.sqrt(len(gap)):.2f}), "
            f"correlation {both.corr().iloc[0, 1]:.3f}, {len(both)} days"
        )
        print(text)
        out.append(text)
    look("fall by day", "against the cash index, opening to close", "JPX ETX", " | ".join(out))


if __name__ == "__main__":
    main()
