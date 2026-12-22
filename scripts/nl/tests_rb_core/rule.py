"""rb_core, the frozen rule as pure functions (prereg/rb_core.md, clarification C2.1).

Timing: a weights row is dated F-1, the session before the first session F of a month. It uses
daily total returns through the close of F-1 only and is filled by the engine at the close of F
(lag 1). Without a row the weights drift. Weights are fractions of NAV.

A row's instruments are "roles" (stock, bond, gold, commodity); a :class:`Universe` names the
instrument of each role in one data set.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass

import numpy as np
import pandas as pd

from quantdesk.feeds import calendar as exchange

WINDOWS = {"sd_63": 63, "sd_252": 252, "sd_756": 756}
#: "use the longest available history of at least 252 until 756 exist"; "DBC ... when it has 252"
MIN_RETURNS = 252
ASSET_SETS = {"three": ("stock", "bond", "gold"), "four": ("stock", "bond", "gold", "commodity")}
WITHOUT_GOLD = {"three": ("stock", "bond"), "four": ("stock", "bond", "commodity")}
#: the one leg that may be left out while it has fewer than MIN_RETURNS returns
LATE_LEG = "commodity"
BENCH_60_40 = {"stock": 0.6, "bond": 0.4}
#: the other 40% is cash: it earns T-bills on the ETF panels, nothing where all legs are excess
BENCH_60_BILLS = {"stock": 0.6}


@dataclass(frozen=True)
class Universe:
    """Instrument names of one data set and the calendar that fixes its month ends.

    ``calendar``: "nyse" = NYSE sessions by the holiday rules; "reference" = the dates of the
    panel (the pre-registered reference calendar of the UK set).
    """

    stock: str
    bond: str
    gold: str
    commodity: str | None
    calendar: str

    def instrument(self, role: str) -> str:
        name = getattr(self, role)
        if name is None:
            raise ValueError(f"this data set has no {role}")
        return name

    def instruments(self) -> list[str]:
        return [n for n in (self.stock, self.bond, self.gold, self.commodity) if n is not None]


ETF = Universe("SPY", "IEF", "GLD", "DBC", "nyse")
US_BEFORE_ETFS = Universe("MKT", "BOND", "GOLD", None, "nyse")
UK = Universe("FTSE100", "GILT", "GOLD", None, "reference")


def nyse_following(dates: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """The first NYSE session after each date, from the holiday rules, which are known in advance.

    One-off closures (Hurricane Sandy, days of mourning) are not in the rules.
    """
    years = range(dates.min().year, dates.max().year + 2)
    holidays = sorted(day for year in years for day in exchange.holidays("XNYS", year))
    following = np.busday_offset(dates.to_numpy().astype("datetime64[D]"), 1, roll="backward",
                                 holidays=np.array(holidays, dtype="datetime64[D]"))
    return pd.DatetimeIndex(following.astype("datetime64[ns]"))


def following_sessions(dates: pd.DatetimeIndex, calendar: str) -> pd.DatetimeIndex:
    """For each date the next session of ``calendar``, known at the close of that date.

    "reference": the next date of the panel (only its date, no value), and after the last date the
    next NYSE session.
    """
    if calendar == "nyse":
        return nyse_following(dates)
    if calendar == "reference":
        return dates[1:].append(nyse_following(dates[-1:]))
    raise ValueError(f"unknown calendar {calendar!r}")


def month_end_fills(dates: pd.DatetimeIndex, first_fill, calendar: str) -> pd.Series:
    """Index: the decision dates F-1 among ``dates``; value: the fill day F, the first session of
    a month. Only months with F >= ``first_fill``. The last date gets its row too if the calendar
    says it ends a month."""
    following = following_sessions(dates, calendar)
    keep = np.asarray((following.to_period("M") != dates.to_period("M"))
                      & (following >= pd.Timestamp(first_fill)))
    return pd.Series(following[keep], index=dates[keep], name="fill")


def sample_sd(history: np.ndarray, window: int) -> float:
    """Sample standard deviation (ddof 1) of the last min(window, available) daily returns;
    ``history``: one asset's own returns through F-1, without NaN. Needs MIN_RETURNS."""
    if len(history) < MIN_RETURNS:
        raise ValueError(f"{len(history)} returns, {MIN_RETURNS} needed")
    sd = float(history[-window:].std(ddof=1))
    if not sd > 0:
        raise ValueError("a constant series has no inverse volatility")
    return sd


def risk_weights(sds: Mapping[str, float]) -> dict[str, float]:
    """w_i = (1 / sd_i) / sum_j (1 / sd_j)."""
    inverse = {role: 1.0 / sd for role, sd in sds.items()}
    total = sum(inverse.values())
    return {role: value / total for role, value in inverse.items()}


def leg_weights(histories: Mapping[str, np.ndarray], window: int) -> dict[str, float]:
    """Inverse-volatility weights of the roles in ``histories`` (own returns through F-1).
    The late leg is left out until it has MIN_RETURNS; any other short leg is an error."""
    sds = {}
    for role, history in histories.items():
        if role == LATE_LEG and len(history) < MIN_RETURNS:
            continue
        try:
            sds[role] = sample_sd(history, window)
        except ValueError as exc:
            raise ValueError(f"{role}: {exc}") from exc
    return risk_weights(sds)


def _check_columns(universe: Universe, prices: pd.DataFrame) -> None:
    if set(prices.columns) != set(universe.instruments()):
        raise ValueError(f"the panel holds {list(prices.columns)}, the rule needs exactly "
                         f"{universe.instruments()}")


def _rows(universe: Universe, weights: list[dict], days: pd.DatetimeIndex,
          columns: pd.Index) -> pd.DataFrame:
    """Full target rows: every instrument of the panel, 0 where the rule holds nothing."""
    named = [{universe.instrument(role): w for role, w in row.items()} for row in weights]
    frame = pd.DataFrame(named, index=days, columns=columns, dtype=float)
    return frame.fillna(0.0)


def risk_signal(universe: Universe, first_fill, asset_sets: Mapping[str, tuple]
                ) -> Callable[..., pd.DataFrame]:
    """``signal(panel, assets, vol)`` for the bench. ``asset_sets``: ASSET_SETS or WITHOUT_GOLD."""

    def signal(panel, assets: str, vol: str) -> pd.DataFrame:
        roles, window = asset_sets[assets], WINDOWS[vol]
        prices = panel.prices
        _check_columns(universe, prices)
        days = month_end_fills(prices.index, first_fill, universe.calendar).index
        returns = {role: prices[universe.instrument(role)].pct_change(fill_method=None).to_numpy()
                   for role in roles}
        rows = []
        for position in prices.index.get_indexer(days):
            upto = {role: values[: position + 1] for role, values in returns.items()}
            histories = {role: x[~np.isnan(x)] for role, x in upto.items()}
            try:
                rows.append(leg_weights(histories, window))
            except ValueError as exc:
                raise ValueError(f"{prices.index[position].date()}: {exc}") from exc
        return _rows(universe, rows, days, prices.columns)

    return signal


def fixed_signal(universe: Universe, first_fill, weights: Mapping[str, float]
                 ) -> Callable[..., pd.DataFrame]:
    """``signal(panel)`` of a fixed-weight benchmark, ordered on the same days as the rule."""

    def signal(panel) -> pd.DataFrame:
        prices = panel.prices
        _check_columns(universe, prices)
        days = month_end_fills(prices.index, first_fill, universe.calendar).index
        return _rows(universe, [dict(weights)] * len(days), days, prices.columns)

    return signal


def commodity_entry(rows: pd.DataFrame, universe: Universe) -> pd.Timestamp | None:
    """Decision date F-1 of the first order that holds the commodity leg (None: never)."""
    held = rows.index[rows[universe.instrument("commodity")] > 0]
    return held[0] if len(held) else None
