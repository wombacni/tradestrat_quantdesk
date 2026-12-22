"""Data of the two forms of the rule, as ``fetch`` functions for ``bench.guard``.

ETFs: total-return levels (``adj_close``) of ext/etf_daily on SPY sessions and the daily T-bill
return (DTB3 by observation date, ``tbill_daily``): the store's series, continued after its end by
the copy in ext/fx_rates, which must be equal on every common date.

Futures (ext/futures_proxies, carver_multiple): the reference calendar is the calendar market's
dates without weekends. The signal level is chained from same-contract returns over each market's
own dates, so a move on a date outside the calendar is booked on the next calendar day with a
price; a calendar day without a price has return 0; a roll that cannot be linked has return 0.
These are excess returns, so ``rf`` is 0.

The ``preflight_`` functions try everything a loader needs BEFORE ``bench.guard`` logs a one-time
read: a crash after that would waste it. Nothing here computes a performance figure.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path

import common
import loaders_xasset
import numpy as np
import pandas as pd
from bench import futures
from bench.panel import synthetic_panel

from quantdesk import store
from quantdesk.strategies.momentum_rotation import tbill_daily

from . import sessions
from .settings import NyseRules

MAX_STALE_RATE_DAYS = 5   # the T-bill series may end this long before the prices (a weekend
                          # plus a day without an observation)
MAX_STALE_PRICE_DAYS = 14  # a futures market may end this long before the period does
MAX_STALE_CALENDAR_DAYS = 5  # and the reference calendar itself this long
Reader = Callable[[str], pd.DataFrame]


# ----------------------------------------------------------------------------------- ETFs
def check_no_gaps(prices: pd.DataFrame) -> None:
    """Raise if a fund has no price on a day after its first one."""
    for name in prices.columns:
        first = prices[name].first_valid_index()
        if first is None:
            raise ValueError(f"{name}: no price at all")
        holes = prices.index[(prices.index >= first) & prices[name].isna()]
        if len(holes):
            raise ValueError(f"{name}: no price on {len(holes)} day(s), first {holes[0].date()}")


def merge_rates(stored: pd.Series, newer: pd.Series) -> pd.Series:
    """``stored`` plus the days of ``newer`` after its end. Both are DTB3 in percent a year by
    observation date; on every common date they must be equal."""
    both = stored.index.intersection(newer.index)
    if stored.empty or both.empty:
        raise ValueError("the two copies of DTB3 have no common date")
    differ = both[stored[both].to_numpy() != newer[both].to_numpy()]
    if len(differ):
        raise ValueError(f"the two copies of DTB3 differ on {len(differ)} date(s), first "
                         f"{differ[0].date()}")
    return pd.concat([stored, newer[newer.index > stored.index[-1]]])


def tbill_rates() -> pd.Series:
    """DTB3 of the store (QUANTDESK_STORE), completed after its end from ext/fx_rates."""
    newer = loaders_xasset.load_fred("DTB3", as_of_available=False)["DTB3"].dropna()
    return merge_rates(store.read_rates(), newer)


def check_rates(rates: pd.Series, index: pd.DatetimeIndex) -> None:
    """Raise unless the T-bill series spans the price dates (its end may lag a little)."""
    if rates.empty or rates.index[0] >= index[0]:
        raise ValueError("the T-bill series does not reach back to the first price date")
    if (index[-1] - rates.index[-1]).days > MAX_STALE_RATE_DAYS:
        raise ValueError(f"the T-bill series ends {rates.index[-1].date()}, prices go to "
                         f"{index[-1].date()}")


def etf_fetch(markets: Sequence[str]) -> Callable:
    """``fetch(start, end)`` for the guard: all history of ``markets`` up to ``end``."""

    def fetch(start, end):
        prices = loaders_xasset.load_etf_panel("adj_close", list(markets), end=end)
        prices = prices[list(markets)]
        check_no_gaps(prices)
        rates = tbill_rates()
        check_rates(rates, prices.index)
        return {"prices": prices, "rf": tbill_daily(rates, prices.index)}

    return fetch


def check_panel_data(data: dict) -> None:
    """The bench's own checks of prices and rf, on a copy under made-up names."""
    synthetic_panel(data["prices"].rename(columns=lambda c: f"SYN{c}"), data["rf"])


def preflight_etf(fetch: Callable, markets: Sequence[str], end, nyse: NyseRules) -> None:
    """The loader up to ``end``: files, T-bill, no gaps, a column per market, a rate on every
    price date, dates equal to the NYSE sessions up to the last one of the period."""
    data = fetch(None, pd.Timestamp(end))
    prices, rf = data["prices"], data["rf"]
    if list(prices.columns) != list(markets):
        raise ValueError("the loader does not give one column per market")
    sessions.calendar_for(prices.index, "etf", nyse)  # raises on any difference
    end = pd.Timestamp(end)
    last = sessions.nyse_sessions(end - sessions.AHEAD, end, nyse)[-1]
    if prices.index[-1] != last:
        raise ValueError(f"prices end {prices.index[-1].date()}, the period ends {last.date()}")
    if not np.isfinite(rf.reindex(prices.index)).all():
        raise ValueError("no T-bill return on some price date")
    check_panel_data(data)


# -------------------------------------------------------------------------------- futures
def read_market(market: str) -> pd.DataFrame:
    """Contract-level file of one market (price, carry, forward and their contracts)."""
    return loaders_xasset.load_futures_contracts(market)


def reference_calendar(frame: pd.DataFrame) -> pd.DatetimeIndex:
    """The dates of the calendar market's file without Saturdays and Sundays."""
    return frame.index[frame.index.day_of_week < 5]


def calendar_until(calendar_market: str, end, read: Reader) -> pd.DatetimeIndex:
    """The reference calendar up to and including ``end``."""
    calendar = reference_calendar(read(calendar_market))
    return calendar[calendar <= pd.Timestamp(end)]


def signal_level(frame: pd.DataFrame,
                 calendar: pd.DatetimeIndex) -> tuple[pd.Series, pd.DatetimeIndex]:
    """(level on ``calendar``, own dates whose roll cannot be linked) of one market.

    The level is chained over the market's own dates; a calendar day without a price keeps the
    level of the day before. NaN before the first calendar day with a price.
    """
    returns = loaders_xasset.roll_safe_returns(frame)
    later = returns.iloc[1:]
    unlinked = later.index[later.isna()]
    level = (1.0 + returns.fillna(0.0)).cumprod()
    return level.reindex(calendar).ffill(), unlinked


def futures_fetch(markets: Sequence[str], calendar_market: str, read: Reader) -> Callable:
    """``fetch(start, end)`` for the guard: the signal levels of ``markets`` on the reference
    calendar up to ``end``, and ``rf`` = 0."""

    def fetch(start, end):
        calendar = calendar_until(calendar_market, end, read)
        prices = pd.DataFrame({m: signal_level(read(m), calendar)[0] for m in markets},
                              index=calendar)
        return {"prices": prices, "rf": pd.Series(0.0, index=calendar)}

    return fetch


def preflight_futures(fetch: Callable, markets: Sequence[str], calendar: pd.DatetimeIndex,
                      end) -> None:
    """The signal levels up to ``end``: every market's file, the calendar up to the end of the
    period, and prices of every market close to it."""
    end = pd.Timestamp(end)
    data = fetch(None, end)
    prices = data["prices"]
    if list(prices.columns) != list(markets) or not prices.index.equals(calendar):
        raise ValueError("the loader does not give the markets on the reference calendar")
    if (end - calendar[-1]).days > MAX_STALE_CALENDAR_DAYS:
        raise ValueError(f"the calendar ends {calendar[-1].date()}, the period {end.date()}")
    check_panel_data(data)


def unlinked_rolls(markets: Sequence[str], calendar: pd.DatetimeIndex,
                   read: Reader) -> list[dict]:
    """Every roll inside the calendar's span that cannot be linked (return 0 in the signal)."""
    out = []
    for market in markets:
        _, dates = signal_level(read(market), calendar)
        out += [{"market": market, "date": str(d.date())}
                for d in dates if calendar[0] <= d <= calendar[-1]]
    return out


def contract_frames(markets: Sequence[str], calendar: pd.DatetimeIndex, read: Reader
                    ) -> tuple[dict[str, pd.DataFrame], dict[str, pd.Series]]:
    """``(contracts, held)`` for ``bench.futures.run_futures``.

    The file is cut to ``calendar`` BEFORE ``held`` is derived, so that a roll the source makes on
    a date outside the calendar is made on a calendar day with a price of the new contract.
    """
    contracts, held = {}, {}
    for market in markets:
        frame = read(market)
        frame = frame[frame.index.isin(calendar)]
        if frame.empty:
            raise ValueError(f"{market}: no row on a day of the reference calendar")
        if (calendar[-1] - frame.index[-1]).days > MAX_STALE_PRICE_DAYS:
            raise ValueError(f"{market}: the file ends {frame.index[-1].date()}, the period "
                             f"{calendar[-1].date()}")
        contracts[market], held[market] = futures.contracts_from_multiple(frame)
    return contracts, held


def futures_specs(markets: Sequence[str], config: Path,
                  ticks_per_side: float) -> dict[str, futures.Spec]:
    """Multiplier = Pointsize, tick = SpreadCost, ``ticks_per_side`` of it plus PerBlock per
    contract and side, all in the contract's currency."""
    spread = pd.read_csv(config / "spreadcosts.csv").set_index("Instrument")["SpreadCost"]
    terms = pd.read_csv(config / "instrumentconfig.csv").set_index("Instrument")
    out = {}
    for market in markets:
        row = terms.loc[market]
        if row["Percentage"] != 0 or row["PerTrade"] != 0:
            raise ValueError(f"{market}: the config has a percentage or per-trade fee, which the "
                             "pre-registered cost (ticks plus PerBlock) would leave out")
        out[market] = futures.Spec(multiplier=float(row["Pointsize"]),
                                   tick_size=float(spread.loc[market]),
                                   ticks_per_side=ticks_per_side, fee=float(row["PerBlock"]))
    return out


def carver_config() -> Path:
    return common.dataset_dir("futures_proxies") / "raw" / "carver" / "csvconfig"


def roll_walk(contracts: pd.DataFrame, held: pd.Series,
              calendar: pd.DatetimeIndex) -> dict[str, list]:
    """What the engine's roll logic does to an account that holds the market all the time, from
    the price holes alone (no returns): rolls ``postponed`` (no price of the new contract) and
    ``stale`` (the old contract has none that day and is closed at its last one), and days on
    which the contract owned has no price (``no_price``)."""
    price = contracts.reindex(calendar).to_numpy(dtype=float)
    wanted = contracts.columns.get_indexer(held.reindex(calendar))
    out: dict[str, list] = {"rolls": [], "postponed": [], "stale": [], "no_price": []}
    current = -1
    for i, day in enumerate(calendar):
        new = wanted[i] if wanted[i] >= 0 else current
        if current < 0:
            current = new
            continue
        if price[i, current] != price[i, current]:  # NaN
            out["no_price"].append(str(day.date()))
        if new != current:
            if price[i, new] != price[i, new]:
                out["postponed"].append(str(day.date()))
                new = current
            else:
                out["rolls"].append(str(day.date()))
                if price[i, current] != price[i, current]:
                    out["stale"].append(str(day.date()))
        current = new
    return out
