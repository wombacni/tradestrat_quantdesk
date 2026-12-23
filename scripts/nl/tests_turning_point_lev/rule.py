"""turning_point_lev, the frozen rule and its comparison rows as pure functions
(docs/research/next-level/prereg/turning_point_lev.md).

One instrument on its OWN sessions. ``levels``: its total-return level on those sessions; ``rf``:
the T-bill return earned from the previous own session to this one. At the last close t of each
calendar month:

    e(d)  = level(d) / level(d-1) - 1 - rf(d)
    S12   = sum of e over the 252 sessions ending at t,   S1 = over the 21 sessions ending at t
    Bull: both at least 0.  Correction: S12 at least 0, S1 below.  Rebound: the reverse.
    Bear: both below 0.
    exposure = 1 + scale x (x - 1),  x = 2 / 1 / 1 / 0 (published) or 2 / 1 / 1 / 1 (floor)

Every month end from the first with 252 returns writes a row dated t; the bench engine fills it at
the close of the next session (lag 1) and the exposure drifts in between. Every function here
returns rows dated t from data through t only.

Which session ends a month comes from the series' own list of sessions (the next session lies in
another month). The last session of the data has no next one: it ends a month only if
``exchange`` names a holiday calendar that says so (the funds: XNYS), otherwise it does not.
Its row could not be filled inside the data in either case.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from quantdesk.feeds import calendar as exchange_calendar

CONFIG = yaml.safe_load(
    (Path(__file__).resolve().parents[3] / "config" / "research" / "turning_point_lev.yaml")
    .read_text())
LONG, SHORT = int(CONFIG["lookback_long"]), int(CONFIG["lookback_short"])
AVERAGE_DAYS = int(CONFIG["average_days"])
STATES = ("bull", "correction", "rebound", "bear")
FORMS = tuple(CONFIG["exposure"])
HEADLINE, BESIDE = CONFIG["funds"]["headline"], CONFIG["funds"]["beside"]
FUND_EXCHANGE = CONFIG["funds"]["exchange"]


# ------------------------------------------------------------------------------- calendar
def following_session(day: pd.Timestamp, exchange: str) -> pd.Timestamp:
    """The first session after ``day`` by the holiday rules of ``exchange``."""
    holidays = sorted(d for year in (day.year, day.year + 1)
                      for d in exchange_calendar.holidays(exchange, year))
    nxt = np.busday_offset(np.datetime64(day.date()), 1, roll="backward",
                           holidays=np.array(holidays, dtype="datetime64[D]"))
    return pd.Timestamp(nxt)


def ends_month(sessions: pd.DatetimeIndex, exchange: str | None = None) -> np.ndarray:
    """True where a session is the last of its calendar month (see the module text)."""
    out = np.zeros(len(sessions), dtype=bool)
    if not len(sessions):
        return out
    month = sessions.to_period("M")
    out[:-1] = np.asarray(month[1:] != month[:-1])
    if exchange is not None:
        out[-1] = following_session(sessions[-1], exchange).to_period("M") != month[-1]
    return out


def own_sessions(column: pd.Series, sessions: pd.DatetimeIndex | None = None) -> pd.DatetimeIndex:
    """The instrument's sessions inside a panel column. ``sessions=None``: every panel date from
    its first price (a panel on the instrument's own calendar). Otherwise the given list, which
    must lie in the panel (a panel on the union of several calendars: the dates with a price,
    fixed by the caller before anything is computed)."""
    if sessions is None:
        first = column.first_valid_index()
        if first is None:
            raise ValueError(f"{column.name}: no price")
        return column.index[column.index >= first]
    sessions = pd.DatetimeIndex(sessions)
    if not sessions.isin(column.index).all() or not sessions.is_monotonic_increasing:
        raise ValueError(f"{column.name}: sessions outside the panel, or not sorted")
    return sessions


def own_rf(rf: pd.Series, sessions: pd.DatetimeIndex) -> pd.Series:
    """T-bill return from the previous own session to each own session: the panel's daily
    returns compounded over the panel days in between (the first: that day's own)."""
    places = rf.index.get_indexer(sessions)
    if (places < 0).any():
        raise ValueError("rf misses own sessions")
    if (np.diff(places) == 1).all():           # the panel is on the instrument's own calendar
        return rf.iloc[places].rename("rf")
    growth = (1.0 + rf).cumprod()
    at = growth.iloc[places]
    out = at / at.shift(1) - 1.0
    out.iloc[0] = rf.iloc[places[0]]
    return out.rename("rf")


# --------------------------------------------------------------------------------- states
def excess_returns(levels: pd.Series, rf: pd.Series) -> pd.Series:
    """e(d); NaN on the first session and wherever a level is missing."""
    return levels / levels.shift(1) - 1.0 - rf.reindex(levels.index)


def window_sums(x: pd.Series, n: int) -> pd.Series:
    """Sum of the ``n`` values ending at each date; NaN where fewer exist or one is missing.
    Every window is summed by itself, so no rounding is carried from one date to the next."""
    out = pd.Series(np.nan, index=x.index)
    if len(x) >= n:
        out.iloc[n - 1:] = np.lib.stride_tricks.sliding_window_view(
            x.to_numpy(dtype=float), n).sum(axis=1)
    return out


def state_of(s12: float, s1: float) -> str:
    """The market state of one month end; a sum of exactly zero counts as positive."""
    if s12 >= 0:
        return "bull" if s1 >= 0 else "correction"
    return "rebound" if s1 >= 0 else "bear"


def decisions(levels: pd.Series, rf: pd.Series, exchange: str | None = None) -> pd.DataFrame:
    """One row per decision date (month end with 252 returns): ``s12``, ``s1``, ``state``."""
    e = excess_returns(levels, rf)
    s12, s1 = window_sums(e, LONG), window_sums(e, SHORT)
    keep = ends_month(levels.index, exchange) & s12.notna().to_numpy() & s1.notna().to_numpy()
    out = pd.DataFrame({"s12": s12[keep], "s1": s1[keep]})
    out["state"] = [state_of(a, b) for a, b in zip(out["s12"], out["s1"], strict=True)]
    return out


def state_exposure(form: str, scale: float) -> dict[str, float]:
    """Exposure of a cell after each state: 1 + scale x (x - 1)."""
    if form not in CONFIG["exposure"]:
        raise ValueError(f"form must be one of {FORMS}, got {form!r}")
    if not 0 < float(scale) <= 1:
        raise ValueError(f"scale must lie in (0, 1], got {scale!r}")
    return {s: 1.0 + float(scale) * (float(CONFIG["exposure"][form][s]) - 1.0) for s in STATES}


# ---------------------------------------------------------------------- rows for the engine
def cell_targets(decided: pd.DataFrame, form: str, scale: float) -> pd.Series:
    """The rule: target exposure at every decision date."""
    return decided["state"].map(state_exposure(form, scale)).astype(float).rename("exposure")


def constant_targets(dates: pd.DatetimeIndex, exposure: float) -> pd.Series:
    """Comparisons 2 and 3: the same monthly fills at one fixed exposure."""
    return pd.Series(float(exposure), index=dates, name="exposure")


def index_targets(dates: pd.DatetimeIndex) -> pd.Series:
    """Comparison 1: the index bought at the first fill and held."""
    return pd.Series(1.0, index=dates[:1], name="exposure")


def average_targets(levels: pd.Series, dates: pd.DatetimeIndex, scale: float) -> pd.Series:
    """Comparison 4, the 200-day rule: 2 (scale 0.5: 1.5) if the level at the month end is above
    the mean of its last 200 closes (that close included), else 1."""
    mean = levels.rolling(AVERAGE_DAYS, min_periods=AVERAGE_DAYS).mean()
    side = CONFIG["average_exposure"]
    x = np.where((levels > mean).reindex(dates).to_numpy(), side["above"], side["below"])
    known = mean.reindex(dates).notna().to_numpy()
    out = pd.Series(1.0 + float(scale) * (x - 1.0), index=dates, name="exposure")
    return out[known]


def frame(targets: pd.Series, symbol: str) -> pd.DataFrame:
    """A weights frame of the bench: decision date x the one instrument."""
    return targets.rename(symbol).to_frame()


def market(panel, symbol: str, sessions: pd.DatetimeIndex | None = None
           ) -> tuple[pd.Series, pd.Series]:
    """``(levels, rf)`` of one instrument of a panel, on its own sessions."""
    own = own_sessions(panel.prices[symbol], sessions)
    return panel.prices[symbol].reindex(own), own_rf(panel.rf, own)


def signal(panel, form: str, scale: float, symbol: str = HEADLINE,
           sessions: pd.DatetimeIndex | None = None, exchange: str | None = None
           ) -> pd.DataFrame:
    """The rule as a bench signal: the weights frame of one cell on one instrument."""
    levels, rf = market(panel, symbol, sessions)
    return frame(cell_targets(decisions(levels, rf, exchange), form, scale), symbol)


def average_signal(panel, scale: float, symbol: str = HEADLINE,
                   sessions: pd.DatetimeIndex | None = None, exchange: str | None = None
                   ) -> pd.DataFrame:
    """The 200-day rule as a bench signal, on the rule's decision dates."""
    levels, rf = market(panel, symbol, sessions)
    dates = decisions(levels, rf, exchange).index
    return frame(average_targets(levels, dates, scale), symbol)


def constant_signal(panel, exposure: float, symbol: str = HEADLINE,
                    sessions: pd.DatetimeIndex | None = None, exchange: str | None = None
                    ) -> pd.DataFrame:
    """Constant leverage as a bench signal: ``exposure`` at every decision date of the rule."""
    levels, rf = market(panel, symbol, sessions)
    return frame(constant_targets(decisions(levels, rf, exchange).index, exposure), symbol)


def index_signal(panel, symbol: str = HEADLINE, sessions: pd.DatetimeIndex | None = None,
                 exchange: str | None = None) -> pd.DataFrame:
    """The index at 1 times as a bench signal: bought at the rule's first fill and held."""
    levels, rf = market(panel, symbol, sessions)
    return frame(index_targets(decisions(levels, rf, exchange).index), symbol)
