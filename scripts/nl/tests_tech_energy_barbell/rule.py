"""tech_energy_barbell, the frozen rule and its comparison books as pure functions
(docs/research/next-level/prereg/tech_energy_barbell.md).

Every function returns a weights frame for the bench engine: one row per decision date t, from
data through the close of t, as fractions of NAV. With lag 1 the engine fills a row at the close
of the next session. Without a row the weights drift.

Rows of a book that is reset in month m:
    the first session on which all its funds have a price (so the first fill is the second), and
    every last session of the month before m (January: the last session of December).

Daily data: the last session of a month comes from the NYSE holiday rules, which are known in
advance, not from where the data ends. Monthly data (ppy 12, the French set): every row is a
month end.
"""

from __future__ import annotations

import itertools
from collections.abc import Mapping, Sequence
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from quantdesk.feeds import calendar as exchange

CONFIG = yaml.safe_load(
    (Path(__file__).resolve().parents[3] / "config" / "research" / "tech_energy_barbell.yaml")
    .read_text())
PAIR = tuple(CONFIG["funds"]["pair"])
SECTORS = tuple(CONFIG["funds"]["sectors"])
BENCHMARK, SHOWN = CONFIG["funds"]["benchmark"], CONFIG["funds"]["shown"]
JANUARY = int(CONFIG["january"])
LOOKBACK = int(CONFIG["past_pair"]["lookback"])
FIRST_YEAR = int(CONFIG["past_pair"]["first_year"])


# ------------------------------------------------------------------------------- calendar
def nyse_following(dates: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """The first NYSE session after each date, by the holiday rules (special closures such as
    days of mourning are not in the rules)."""
    years = range(dates.min().year, dates.max().year + 2)
    holidays = sorted(day for year in years for day in exchange.holidays("XNYS", year))
    following = np.busday_offset(dates.to_numpy().astype("datetime64[D]"), 1, roll="backward",
                                 holidays=np.array(holidays, dtype="datetime64[D]"))
    return pd.DatetimeIndex(following.astype("datetime64[ns]"))


def ends_month(dates: pd.DatetimeIndex, ppy: int = 252) -> np.ndarray:
    """True where a date is the last session of its month."""
    if ppy == 12:
        return np.ones(len(dates), dtype=bool)
    return np.asarray(nyse_following(dates).to_period("M") != dates.to_period("M"))


def reset_days(dates: pd.DatetimeIndex, month: int, ppy: int = 252) -> pd.DatetimeIndex:
    """The decision dates of the resets of ``month``: the last session of the month before."""
    if month not in range(1, 13):
        raise ValueError(f"rebalance_month must be 1 to 12, got {month!r}")
    if not len(dates):
        return dates
    before = 12 if month == 1 else month - 1
    return dates[ends_month(dates, ppy) & (dates.month == before)]


# ---------------------------------------------------------------------------------- books
def first_day(prices: pd.DataFrame, names: Sequence[str]) -> pd.Timestamp:
    """The first date on which every one of ``names`` has a price."""
    has = prices[list(names)].notna().all(axis=1)
    if not has.any():
        raise ValueError(f"no date on which all of {list(names)} have a price")
    return has.idxmax()


def book(prices: pd.DataFrame, weights: Mapping[str, float], month: int | None,
         ppy: int = 252) -> pd.DataFrame:
    """``weights`` on the first day all its funds have a price and at every reset of ``month``;
    ``month=None``: on the first day only (bought once, never reset)."""
    days = prices.index[prices.index >= first_day(prices, list(weights))]
    rows = days[:1]
    if month is not None:
        rows = rows.union(reset_days(days, month, ppy))
    return pd.DataFrame({name: float(w) for name, w in weights.items()}, index=rows)


def halves(pair: Sequence[str]) -> dict[str, float]:
    a, b = pair
    if a == b:
        raise ValueError("a pair needs two different funds")
    return {a: 0.5, b: 0.5}


def signal(panel, rebalance_month: int, pair: Sequence[str] = PAIR) -> pd.DataFrame:
    """The rule: 50% in each fund of the pair, reset once a year in ``rebalance_month``."""
    return book(panel.prices, halves(pair), rebalance_month, panel.ppy)


def never_reset(panel, pair: Sequence[str] = PAIR) -> pd.DataFrame:
    """Comparison 4: the pair bought 50/50 on the first day and left alone."""
    return book(panel.prices, halves(pair), None, panel.ppy)


def hold(panel, name: str) -> pd.DataFrame:
    """One fund bought on its first day and held (SPY, QQQ, each part of the pair)."""
    return book(panel.prices, {name: 1.0}, None, panel.ppy)


def equal_weight(panel, names: Sequence[str] = SECTORS,
                 rebalance_month: int = JANUARY) -> pd.DataFrame:
    """Comparison 2: equal weight of all funds, reset once a year."""
    return book(panel.prices, {n: 1.0 / len(names) for n in names}, rebalance_month, panel.ppy)


def all_pairs(names: Sequence[str] = SECTORS) -> list[str]:
    """Every pair of ``names`` as "A+B", in the order of ``names`` (9 funds: 36 pairs)."""
    return [f"{a}+{b}" for a, b in itertools.combinations(names, 2)]


def pair_name(pair: Sequence[str], names: Sequence[str] = SECTORS) -> str:
    """The name :func:`all_pairs` gives to ``pair``."""
    a, b = sorted(pair, key=list(names).index)
    return f"{a}+{b}"


def pair_signal(panel, pair: str, rebalance_month: int = JANUARY) -> pd.DataFrame:
    """Comparison 3: one cell of the grid of pairs; ``pair`` as "A+B"."""
    return signal(panel, rebalance_month, pair.split("+"))


def lowest_pair(returns: pd.DataFrame) -> tuple[str, str]:
    """The two columns with the lowest correlation (the first such pair in column order)."""
    corr = np.corrcoef(returns.to_numpy(dtype=float), rowvar=False)
    rows, cols = np.triu_indices(returns.shape[1], k=1)
    best = int(np.argmin(corr[rows, cols]))
    return returns.columns[rows[best]], returns.columns[cols[best]]


def past_pair(panel, names: Sequence[str] = SECTORS, rebalance_month: int = JANUARY,
              lookback: int = LOOKBACK, first_year: int = FIRST_YEAR) -> pd.DataFrame:
    """Comparison 5: at each reset from the year end of ``first_year``, 50% in each of the two
    funds whose daily returns had the lowest correlation over the past ``lookback`` sessions
    (through the decision day); everything else is sold. A fund counts only if it has a return on
    every one of those sessions. In T-bills before the first choice."""
    prices = panel.prices[list(names)]
    returns = prices.pct_change(fill_method=None)
    rows = {}
    for day in reset_days(prices.index, rebalance_month, panel.ppy):
        window = returns.loc[:day].iloc[-lookback:].dropna(axis=1)
        if day.year < first_year or len(window) < lookback or window.shape[1] < 2:
            continue
        rows[day] = dict.fromkeys(names, 0.0) | halves(lowest_pair(window))
    return pd.DataFrame.from_dict(rows, orient="index", columns=list(names), dtype=float)


def chosen_pairs(weights: pd.DataFrame) -> dict[str, str]:
    """{decision date: "A+B"} of a :func:`past_pair` frame."""
    return {str(day.date()): "+".join(row.index[row > 0]) for day, row in weights.iterrows()}
