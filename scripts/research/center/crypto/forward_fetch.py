# ruff: noqa: E501
"""Coinbase candles for a look of `coin_america_forward`. ``python forward_fetch.py PANEL FROM TO_EXCLUSIVE OUT``.

Every coin that was ever among the 65 largest of the panel by 30-day median volume (volumes of Binance only) is asked for; OUT must be new. Coins
without a candle file are printed with their coin-days in the universe. Terms: cleared by the
owner on 28 December 2026 for private research; nothing is committed. Limit for a verdict: see the plan, section 2.
"""

from __future__ import annotations

import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "scripts/research/coin_premia"), str(ROOT / "scripts/research/neutral")]
from crypto_signals import load, signals  # noqa: E402
from fetch_regions import DAY, coinbase  # noqa: E402


def coin(name: str) -> str:
    return re.sub(r"^(1M|10+)(?=[A-Z])", "", re.sub(r"USDT.*$", "", name))


def main() -> None:
    panel, a, b, out = Path(sys.argv[1]), pd.Timestamp(sys.argv[2]), pd.Timestamp(sys.argv[3]), Path(sys.argv[4])
    out.mkdir(parents=True, exist_ok=False)
    P = load(panel, b)
    _, ok, _, _, _ = signals(P)
    m = P["quote"].rolling(30, min_periods=30).median()
    top = (m >= 1e7) & (m.rank(axis=1, ascending=False) <= 65)
    names = sorted({coin(n) for n in top.columns[top.any() | ok.any()]})

    def one(c: str) -> tuple[str, int]:
        d = coinbase(c, a, b)
        if len(d):
            d.index = pd.to_datetime(d.pop("day")) + DAY
            d[~d.index.duplicated()].sort_index().loc[a:b].astype(float).to_parquet(out / f"{c}.parquet")
        return c, len(d)

    with ThreadPoolExecutor(3) as pool:
        got = dict(pool.map(one, names))
    none = {c for c, n in got.items() if not n}
    held = ok.sum()
    lost = held[[coin(n) in none for n in held.index]]
    print("asked", len(got), "found", len(got) - len(none), "without candles:", {n: int(v) for n, v in lost[lost > 0].items()}, "share of coin-days", round(lost.sum() / held.sum(), 3))


if __name__ == "__main__":
    main()
