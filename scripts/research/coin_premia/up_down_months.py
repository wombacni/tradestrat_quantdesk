# ruff: noqa: E501
"""Book `America` by month, split by whether the mean coin (or Bitcoin) rose or fell. Description after the read, for the owner's question of 28 Dec 2026.

One look at the saved books of the test (both periods read before); no rule, no variant, nothing chosen from it. A month is the sum of
daily returns after costs and funding. ``QUANTDESK_STORE=<main checkout>/data/store python up_down_months.py``.
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd

NL = Path(os.environ["QUANTDESK_STORE"]) / "nl_results"
SPAN = {"2021-24": ("2021-04", "2024-12"), "2025-26": ("2025-01", "2026-12")}


def main() -> None:
    book = pd.concat([pd.read_parquet(NL / f"coin_premia/{p}/books.parquet").America for p in ("dev", "full")]).dropna()
    coin = pd.read_parquet(NL / "coin_neutral/books.parquet").market.reindex(book.index)
    btc = pd.read_parquet(NL / "coin_neutral/panel/h00/close.parquet").BTCUSDT
    btc.index = btc.index.normalize()
    m = pd.DataFrame({"book": book.resample("ME").sum(), "mean coin": coin.resample("ME").sum(), "bitcoin": btc.resample("ME").last().pct_change()}).dropna()
    for span, (a, b) in SPAN.items():
        x = m.loc[a:b]
        for by in ("mean coin", "bitcoin"):
            for name, r in (("up", x[x[by] > 0].book), ("down", x[x[by] <= 0].book)):
                print(f"{span} {by:9s} {name:4s} months {len(r):2d}, mean {r.mean():+.2%}, positive {(r > 0).sum():2d}, t {r.mean() / r.std() * len(r) ** 0.5:+.1f}")


if __name__ == "__main__":
    main()
