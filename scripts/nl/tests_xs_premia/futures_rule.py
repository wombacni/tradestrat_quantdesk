"""The futures replication of prereg/xs_premia.md with CLARIFICATIONS C7: the same rule
(``rule.py``) on excess returns chained from contract prices, traded through ``bench.futures``.

* Calendar: the dates of the SP500 file without Saturdays and Sundays. A move on another date is
  in the level of the next session (C2.7, C7.10).
* Signals: momentum, value, volatility and covariance from the chained index; yield =
  (carry / price - 1) x 12 / (month of the price contract - month of the carry contract), the mean
  of the values of the last 63 sessions. A roll that cannot be linked counts as return 0 (C2.9).
  A market without a price on a session has return 0 that day and takes no order.
* Trading: fractional contracts, tick costs (SpreadCost x 1 tick a side + PerBlock), rf = 0, cash
  zero; the book weights are signed notional as a fraction of NAV (C7.11).
"""

from __future__ import annotations

import sys
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl", ROOT / "scripts" / "nl" / "data", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import common  # noqa: E402  (scripts/nl/data)
import loaders_xasset  # noqa: E402
from bench import engine, futures, validate  # noqa: E402

from tests_xs_premia import rule, sessions  # noqa: E402

SETTINGS = rule.CONFIG["futures"]
MARKETS = tuple(rule.names_of(rule.FUTURES_BUCKETS))


# ------------------------------------------------------------------------ one market's frame
def reference_calendar(frame: pd.DataFrame) -> pd.DatetimeIndex:
    """The reference market's dates without Saturdays and Sundays."""
    return pd.DatetimeIndex(frame.index[frame.index.day_of_week < 5])


def signal_level(frame: pd.DataFrame, calendar: pd.DatetimeIndex) -> pd.Series:
    """The excess-return index of one market on ``calendar``: chained from the same-contract
    returns of all its dates (an unlinkable roll: 0), then read at each session with the last value
    on or before it; NaN before the market's first date."""
    returns = loaders_xasset.roll_safe_returns(frame)
    level = (1.0 + returns.fillna(0.0)).cumprod()
    return level.reindex(level.index.union(calendar)).ffill().reindex(calendar)


def unlinked_dates(frame: pd.DataFrame) -> pd.DatetimeIndex:
    """Dates (after the first) whose return cannot be linked."""
    returns = loaders_xasset.roll_safe_returns(frame)
    return pd.DatetimeIndex(returns.index[1:][returns.iloc[1:].isna()])


def contract_month(codes: pd.Series) -> np.ndarray:
    """year x 12 + month of contracts written "YYYYMM00"; NaN where there is none."""
    text = codes.astype("string")
    year = pd.to_numeric(text.str[:4], errors="coerce").to_numpy(dtype=float)
    month = pd.to_numeric(text.str[4:6], errors="coerce").to_numpy(dtype=float)
    return year * 12.0 + month


def carry_yield(frame: pd.DataFrame) -> pd.Series:
    """Annualised carry of each date from that date's two prices. The carry contract may lie
    before or after the price contract: the month difference carries the sign, so the value is
    positive when the nearer contract is dearer. NaN without both prices or for one month."""
    months = contract_month(frame["price_contract"]) - contract_month(frame["carry_contract"])
    price, carry = frame["price"].to_numpy(float), frame["carry"].to_numpy(float)
    with np.errstate(divide="ignore", invalid="ignore"):
        out = (carry / price - 1.0) * 12.0 / months
    ok = (price > 0) & (carry > 0) & np.isfinite(months) & (months != 0)
    return pd.Series(np.where(ok, out, np.nan), index=frame.index)


def futures_specs(markets, config=None, ticks_per_side=None) -> dict:
    """``bench.futures.Spec`` of every market from the source's configuration (terms only, no
    prices): multiplier = Pointsize, tick_size = SpreadCost, fee = PerBlock."""
    folder = config or common.dataset_dir("futures_proxies") / "raw" / "carver" / "csvconfig"
    ticks = SETTINGS["ticks_per_side"] if ticks_per_side is None else ticks_per_side
    spread = pd.read_csv(folder / "spreadcosts.csv").set_index("Instrument")["SpreadCost"]
    terms = pd.read_csv(folder / "instrumentconfig.csv").set_index("Instrument")
    out = {}
    for market in markets:
        row = terms.loc[market]
        if row["Percentage"] != 0 or row["PerTrade"] != 0:
            raise ValueError(f"{market}: a percentage or per-trade fee is not modelled")
        out[market] = futures.Spec(multiplier=float(row["Pointsize"]),
                                   tick_size=float(spread.loc[market]), ticks_per_side=ticks,
                                   fee=float(row["PerBlock"]))
    return out


# -------------------------------------------------------------------------------- the loader
class FuturesData:
    """The ``fetch`` of the replication set, for ``guard.replication_panel``. The specs are read
    when it is made (before any read). A call cuts every market at ``end``, gives the guard the
    index levels and carry yields and keeps the contract frames that ``run_futures`` trades."""

    def __init__(self, buckets=rule.FUTURES_BUCKETS, *, load=None, specs=None,
                 reference: str | None = None):
        self.markets = rule.names_of(buckets)
        self.load = load or loaders_xasset.load_futures_contracts
        self.specs = futures_specs(self.markets) if specs is None else dict(specs)
        self.reference = reference or SETTINGS["calendar_market"]
        self.contracts = self.held = self.unlinked = None

    def __call__(self, start, end) -> dict:
        end = pd.Timestamp(end)

        def cut(market):
            frame = self.load(market).sort_index()
            return frame.loc[frame.index <= end]

        calendar = reference_calendar(cut(self.reference))
        if start is not None:
            calendar = calendar[calendar >= pd.Timestamp(start)]
        levels, carries = {}, {}
        self.contracts, self.held, self.unlinked = {}, {}, []
        for market in self.markets:
            frame = cut(market)
            levels[market] = signal_level(frame, calendar)
            carries[market] = carry_yield(frame).reindex(calendar)
            on = frame.loc[frame.index.isin(calendar)]
            if len(on):
                self.contracts[market], self.held[market] = futures.contracts_from_multiple(on)
            else:  # no date of the period: nothing to trade
                self.contracts[market] = pd.DataFrame(index=on.index)
                self.held[market] = pd.Series(index=on.index, dtype=object)
            self.unlinked += [{"market": market, "date": str(d.date())}
                              for d in unlinked_dates(frame)]
        prices = pd.DataFrame(levels, index=calendar)[self.markets]
        carry = pd.DataFrame(carries, index=calendar)[self.markets]
        prices.index.name = carry.index.name = "date"
        return {"prices": prices, "rf": pd.Series(0.0, index=calendar, name="rf"),
                "extra": {"carry_yield": carry}}


# ------------------------------------------------------------------------------- the signal
def futures_inputs(panel, sessions_of_yield: int | None = None) -> rule.Inputs:
    """Momentum, value and risk from the chained index; yield = mean of the available carry
    yields of the last 63 sessions (none: missing)."""
    index, names = panel.prices.index, list(panel.prices.columns)
    levels = rule.carried(panel.prices)
    carry = panel.extra["carry_yield"].reindex(index=index, columns=names).to_numpy(dtype=float)
    window = sessions_of_yield or SETTINGS["yield_sessions"]

    def yields(i: int) -> np.ndarray:
        last = carry[max(0, i + 1 - window) : i + 1]
        have = np.isfinite(last)
        count = have.sum(axis=0)
        total = np.where(have, last, 0.0).sum(axis=0)
        return np.where(count > 0, total / np.maximum(count, 1), np.nan)

    return rule.Inputs(index, names, levels, levels, yields)


def futures_book(panel, momentum: str, vol: str, signals: str, buckets=rule.FUTURES_BUCKETS,
                 params: Mapping = rule.RULE) -> rule.Book:
    inputs = futures_inputs(panel)
    calendar = sessions.futures_calendar(inputs.index)
    rows = sessions.fill_rows(inputs.index, calendar, params["fill_sessions"])
    return rule.build(inputs, rows, buckets, momentum, vol, signals, params)


def signal(panel, momentum: str, vol: str, signals: str, buckets=rule.FUTURES_BUCKETS,
           params: Mapping = rule.RULE) -> pd.DataFrame:
    """The order rows of one cell of the futures form."""
    return futures_book(panel, momentum, vol, signals, buckets, params).weights


# --------------------------------------------------------------------------------- the runs
def run_grid(panel, loaded: FuturesData, grid: Mapping, *, signal_fn=signal,
             info: engine.RunInfo | None, on_result=None):
    """Every cell through ``bench.futures.run_futures`` (lag 1, fractional, rf = 0, cash zero,
    missing="hold"), collected like ``engine.run_grid``. A real panel writes a row per cell.
    ``on_result(cell, result)`` is called after each, so that a path can be saved at once."""
    cells = validate.grid_cells(grid)
    results = []
    for cell in cells:
        one = None if info is None else replace(info, params={**info.params, **cell})
        results.append(futures.run_futures(
            loaded.contracts, loaded.held, signal_fn(panel, **cell), loaded.specs, rf=panel.rf,
            cash="zero", capital=float(SETTINGS["capital"]), whole=False, info=one, lag=1,
            missing="hold", panel=panel))
        if on_result is not None:
            on_result(cell, results[-1])
    whole = None if info is None else replace(info, params={**info.params, "grid": dict(grid)})
    return engine.collect(cells, results, whole)
