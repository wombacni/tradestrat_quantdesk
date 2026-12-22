"""Criterion 8 for rb_core and xa_trend: the grid-average book in whole shares, 100,000 USD.

    <python> scripts/nl/finish_t2/whole_shares.py rb_core|xa_trend

Development period, one registered run (purpose "robustness"). The order rows are the saved ones of
the development run (dated F-1, average of all cells). Prices are as traded: the split adjustment
of the source is undone with its own split entries; dividends per share likewise. Saves
``shares_dev_*`` to ``data/store/nl_results/<id>/`` and ``shares.json`` to ``results/<id>/``.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts" / "nl"), str(ROOT / "scripts" / "nl" / "data"), str(ROOT)]

import loaders_xasset as xa  # noqa: E402
import pandas as pd  # noqa: E402
from bench import engine, guard, prereg, shares  # noqa: E402
from finish_t4 import lib  # noqa: E402

from finish_t2 import paths  # noqa: E402

CAPITAL = 100_000.0


def as_traded(bars: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """``close``, ``dividend`` and ``split`` (day x fund) in the units of each day. ``bars``: the
    split-adjusted long table. A split of day d divides the source's earlier prices by its ratio,
    so the price of day t is multiplied by the ratios of all splits after t."""
    wide = {c: bars.pivot(columns="ticker", values=c).sort_index()
            for c in ("close", "dividend", "split")}
    ratio = wide["split"].where(wide["split"] > 0, 1.0).fillna(1.0)
    after = ratio.iloc[::-1].cumprod().iloc[::-1] / ratio
    return {"close": wide["close"] * after,
            "dividend": (wide["dividend"] * after).fillna(0.0), "split": ratio}


def fetch(tickers: list[str], rates):
    """The guard's fetch function: total-return levels, T-bill, and the as-traded tables. The
    adjustment is undone with all splits of the file BEFORE the guard cuts: the result is the price
    that was on the screen that day, it holds no later information."""

    def inner(start, end) -> dict:
        prices = xa.load_etf_panel("adj_close", tickers)[tickers]
        table = as_traded(xa.load_etf_daily(tickers))
        extra = {k: v[tickers] for k, v in table.items()}
        return {"prices": prices, "rf": rates(prices.index), "extra": extra}

    return inner


def main(candidate: str) -> None:
    pre, _ = prereg.require_frozen(candidate)
    saved = paths.load(candidate, "dev")
    orders = saved.orders["average"]
    tickers = list(orders.columns)
    panel = guard.dev_panel(candidate, fetch(tickers, paths.tbill))
    info = engine.RunInfo("T2", candidate, "whole_shares", "robustness",
                          {"grid": dict(pre.grid), "capital": CAPITAL},
                          "average book of all cells in whole shares, criterion 8")
    result = shares.run_shares(
        panel.extra["close"], orders, engine.Costs(**pre.costs), rf=panel.rf, cash=pre.cash,
        capital=CAPITAL, dividends=panel.extra["dividend"], splits=panel.extra["split"],
        panel=panel, info=info)
    reference = saved.daily["average"]["net"]
    gap = (result.fractional["net"] - reference).abs().max()
    folder = paths.daily_dir(candidate)
    result.daily.to_parquet(folder / "shares_dev_daily.parquet")
    result.held.to_parquet(folder / "shares_dev_held.parquet")
    excess = result.daily["excess"]
    lib.write_json(paths.results_dir(candidate) / "shares.json", {
        "capital": CAPITAL, "settings": result.diagnostics["settings"],
        "excess_sharpe": engine.excess_sharpe(excess.to_numpy(), 252),
        "fractional_excess_sharpe": engine.excess_sharpe(
            result.fractional["excess"].to_numpy(), 252),
        "comparison": result.comparison,
        "largest_daily_gap_fractional_to_saved_average": float(gap),
        "largest_daily_gap_whole_to_fractional": float(
            (result.daily["net"] - result.fractional["net"]).abs().max()),
        "note": "the fractional account of this run trades the average book as one account; the "
                "saved average is N equal sub-accounts, so small differences are expected"})
    print((paths.results_dir(candidate) / "shares.json").read_text())


if __name__ == "__main__":
    main(sys.argv[1])
