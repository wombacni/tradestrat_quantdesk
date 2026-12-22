"""Signal of candidate ind_trend (frozen docs/research/next-level/prereg/ind_trend.md).

Trend on industries, long or cash, five rules (the grid) times two sizings. Weights rows are
dated by the signal close d (= F-1, F the fill day); the bench fills them at the close of d+1
(lag 1). A row is written only on days with an order and then carries the whole target book.

``source`` says where the state comes from: ``own`` (the candidate), ``always_on`` (benchmark B1,
s = 1) and ``market`` (benchmark B2, the same rule on the market level for every column). All
three go through the same sizing, band and cost code.

Points that needed a reading. Those marked C4 are ruled in prereg/CLARIFICATIONS.md C4, "text"
follows the frozen wording literally, "developer" is team T4's choice and not ruled. Each sits
in one named place so that it can be changed:

1 held weight and drift ........ C4.2       :func:`book` with :func:`drifted`
2 untriggered columns .......... C4.3       :func:`untriggered_weight`
3 trigger ...................... text       :func:`triggers`
4 rows above 1 ................. text       :func:`scale_to_one`
5 channel state and EMA start .. C4.4       :func:`channel_bands`, :func:`channel_machine`
6 return_signs ................. text       :func:`return_signs_state`
7 average_200 .................. text       :func:`average_state`
8 sd_63 (sample sd, ddof 1) .... developer  :func:`vol_63`, :func:`available_from`
9 days without a return ........ C4.5       :func:`carried_closes` (rolling windows run over
                                             the carried day: developer)

The numbers of the frozen text are in config/research/ind_trend.yaml (not tunable); the grid
comes from the pre-registration.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from numpy.lib.stride_tricks import sliding_window_view

CONFIG_PATH = Path(__file__).resolve().parents[3] / "config" / "research" / "ind_trend.yaml"
CONFIG = yaml.safe_load(CONFIG_PATH.read_text())

RULES = ("channel_20_40", "channel_40_80", "channel_80_160", "return_signs", "average_200")
SIZINGS = ("inverse_vol", "equal")
SOURCES = ("own", "always_on", "market")
MARKET = "market"                       # name of the extra that holds the market level (B2)

CHANNELS = {name: tuple(nm) for name, nm in CONFIG["channels"].items()}
CHANNEL_WIDTH = float(CONFIG["channel_width"])
RETURN_LOOKBACKS = tuple(CONFIG["return_lookbacks"])
AVERAGE_DAYS = int(CONFIG["average_days"])
VOL_DAYS = int(CONFIG["vol_days"])
MIN_RETURNS = int(CONFIG["min_returns"])
BAND = float(CONFIG["band"])
SD_FLOOR = 1e-10                        # numerical: a smaller 63-day sd is a constant series


# ------------------------------------------------------------------ data as the signal sees it
def carried_closes(prices: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """``(closes, has)``: the last known level carried over a day without a price (reading 9).

    ``has`` is false on such a day: it is not counted towards the 260 returns, and the engine
    (missing="hold") neither earns nor fills there. Rolling windows run over sessions, so a
    carried day is a zero change in the EMA, the mean absolute change and sd_63.
    NaN before the first close."""
    return prices.ffill().to_numpy(dtype=float, copy=True), prices.notna().to_numpy()


def daily_returns(closes: np.ndarray) -> np.ndarray:
    """Return of every day on the carried closes, NaN where there is no close the day before."""
    out = np.full_like(closes, np.nan)
    with np.errstate(divide="ignore", invalid="ignore"):
        out[1:] = closes[1:] / closes[:-1] - 1.0
    return out


def _windows(x: np.ndarray, n: int, how) -> np.ndarray:
    """``how`` over the last ``n`` rows of each column: NaN until n numbers exist.

    Computed afresh for every window (no running sums), so nothing from older rows leaks into
    the rounding."""
    out = np.full(x.shape, np.nan)
    if len(x) >= n:
        for j in range(x.shape[1]):
            out[n - 1:, j] = how(sliding_window_view(x[:, j], n))
    return out


def _mean(w):
    return w.mean(axis=1)


# ------------------------------------------------------------------------------ the five rules
def ema(closes: np.ndarray, span: int) -> np.ndarray:
    """EMA with ``adjust=False``, started at the first close of each column (reading 5)."""
    return pd.DataFrame(closes).ewm(span=span, adjust=False).mean().to_numpy()


def channel_bands(closes: np.ndarray, n: int, m: int) -> tuple[np.ndarray, np.ndarray]:
    """``upper(t) = min(max of n closes, EMA_n + 2.8 MAC_n)``,
    ``lower(t) = max(min of m closes, EMA_m - 2.8 MAC_m)``, in price units (reading 5).

    MAC_n is the mean absolute change over n changes (n + 1 closes)."""
    change = np.full_like(closes, np.nan)
    change[1:] = np.abs(closes[1:] - closes[:-1])
    upper = np.minimum(_windows(closes, n, lambda w: w.max(axis=1)),
                       ema(closes, n) + CHANNEL_WIDTH * _windows(change, n, _mean))
    lower = np.maximum(_windows(closes, m, lambda w: w.min(axis=1)),
                       ema(closes, m) - CHANNEL_WIDTH * _windows(change, m, _mean))
    return upper, lower


def channel_machine(closes: np.ndarray, upper: np.ndarray, lower: np.ndarray) -> np.ndarray:
    """State of every day: 1 in, 0 out, NaN before upper(t-1) and lower(t) exist (reading 5).

    Out: enter on t if P(t) >= upper(t-1); no exit check on that day, stop = lower(t).
    In: first leave if P(t) <= stop(t); else stop(t+1) = max(stop(t), lower(t)).
    One change a day: after leaving on t the earliest entry is t+1."""
    defined = np.zeros(closes.shape, dtype=bool)
    defined[1:] = np.isfinite(upper[:-1]) & np.isfinite(lower[1:])
    state = np.full(closes.shape, np.nan)
    inside = np.zeros(closes.shape[1], dtype=bool)
    stop = np.zeros(closes.shape[1])
    for t in range(1, len(closes)):
        ok = defined[t]
        if not ok.any():
            continue
        price, low = closes[t], lower[t]
        leave = inside & (price <= stop)
        enter = ~inside & ok & (price >= upper[t - 1])
        stays = inside & ~leave
        stop = np.where(stays, np.maximum(stop, low), np.where(enter, low, stop))
        inside = stays | enter
        state[t] = np.where(ok, inside, np.nan)
    return state


def return_signs_state(closes: np.ndarray, rf: np.ndarray) -> np.ndarray:
    """Mean of the four flags 1{return over L sessions > T-bill return over the same L}
    (reading 6): 0, 0.25, ..., 1; NaN until all four exist. T-bill: ``rf`` compounded."""
    bills = np.cumprod(1.0 + rf)
    total = np.zeros(closes.shape)
    for look in RETURN_LOOKBACKS:
        flag = np.full(closes.shape, np.nan)
        if len(closes) > look:
            now, then = closes[look:], closes[:-look]
            with np.errstate(divide="ignore", invalid="ignore"):
                up = now / then > (bills[look:] / bills[:-look])[:, None]
            flag[look:] = np.where(np.isfinite(now) & np.isfinite(then), up, np.nan)
        total += flag
    return total / len(RETURN_LOOKBACKS)


def average_state(closes: np.ndarray) -> np.ndarray:
    """1{P(t) > mean of the last 200 closes including t} (reading 7)."""
    mean = _windows(closes, AVERAGE_DAYS, _mean)
    return np.where(np.isfinite(mean), closes > mean, np.nan)


def states_of(rule: str, closes: np.ndarray, rf: np.ndarray) -> np.ndarray:
    """State of every day and column under ``rule`` (NaN where there is none)."""
    if rule in CHANNELS:
        return channel_machine(closes, *channel_bands(closes, *CHANNELS[rule]))
    if rule == "return_signs":
        return return_signs_state(closes, rf)
    if rule == "average_200":
        return average_state(closes)
    raise ValueError(f"unknown rule {rule!r}")


# -------------------------------------------------------------------------------------- sizing
def available_from(has: np.ndarray) -> np.ndarray:
    """True from the day on which a column has 260 returns through that day (reading 8)."""
    return np.cumsum(has, axis=0) - 1 >= MIN_RETURNS


def vol_63(returns: np.ndarray) -> np.ndarray:
    """Sample sd (ddof 1) of the last 63 daily returns through d (reading 8)."""
    return _windows(returns, VOL_DAYS, lambda w: w.std(axis=1, ddof=1))


def sizes(sizing: str, available: np.ndarray, sd: np.ndarray | None) -> np.ndarray:
    """Weight of a column in the on-state: ``equal`` 1/N, ``inverse_vol`` (1/sd) / sum(1/sd),
    N and the sum over all available columns. A column with a constant series (sd below
    ``SD_FLOOR``) has no inverse volatility and gets 0."""
    if sizing == "equal":
        base = available.astype(float)
    elif sizing == "inverse_vol":
        base = np.zeros(available.shape)
        np.divide(1.0, sd, out=base, where=available & (sd > SD_FLOOR))
    else:
        raise ValueError(f"unknown sizing {sizing!r}")
    total = base.sum(axis=1, keepdims=True)
    return np.divide(base, total, out=np.zeros(base.shape), where=total > 0)


# --------------------------------------------------------------------------------- the orders
def drifted(held: np.ndarray, returns: np.ndarray) -> np.ndarray:
    """w (1 + r) / (1 + sum(w r)): no T-bill income, no costs (reading 1)."""
    return held * (1.0 + returns) / (1.0 + float(held @ returns))


def triggers(target: np.ndarray, held: np.ndarray, changed: np.ndarray) -> np.ndarray:
    """Columns that trade: the state changed since the day before, or |target - held| >
    0.2 x target. Nothing happens where target and held weight are both 0 (reading 3)."""
    wanted = changed | (np.abs(target - held) > BAND * target)
    return wanted & ((target != 0) | (held != 0))


def untriggered_weight(held: np.ndarray) -> np.ndarray:
    """What the row carries for a column that does not trade: its drifted weight at the signal
    close d, literally (reading 2). The row is filled at d+1, so this undoes one day of drift."""
    return held


def scale_to_one(row: np.ndarray) -> np.ndarray:
    """A row that sums to more than 1 is scaled to 1, whole (reading 4)."""
    total = row.sum()
    return row / total if total > 1.0 else row


def book(target: np.ndarray, changed: np.ndarray, returns: np.ndarray,
         has: np.ndarray) -> tuple[list[int], np.ndarray, np.ndarray]:
    """``(days with a row, rows, held)``. ``held[d]``: self-computed weights at the close of d.

    A row dated d-1 is filled at the close of d, so held[d] is that row (reading 1): older
    weights are not drifted over it. A column without a price on the fill day is not filled
    (as in the engine with missing="hold") and keeps its drifted weight; the band orders it
    again later. Otherwise held[d] is held[d-1] drifted with the returns of day d."""
    n_days, n = target.shape
    held = np.zeros((n_days, n))
    now = np.zeros(n)
    pending = None
    days: list[int] = []
    rows: list[np.ndarray] = []
    for d in range(n_days):
        if d:
            drift = drifted(now, returns[d])
            now = drift if pending is None else np.where(has[d], pending, drift)
        held[d] = now
        trade = triggers(target[d], now, changed[d])
        if trade.any():
            pending = scale_to_one(np.where(trade, target[d], untriggered_weight(now)))
            days.append(d)
            rows.append(pending)
        else:
            pending = None
    return days, np.array(rows).reshape(len(rows), n), held


@dataclass(frozen=True)
class Book:
    weights: pd.DataFrame    # rows dated by the signal close d
    held: pd.DataFrame       # self-computed weights at the close of every day
    state: pd.DataFrame      # 0 to 1, NaN where there is none
    target: pd.DataFrame
    available: pd.DataFrame


def _market_closes(panel, prices: pd.DataFrame) -> np.ndarray:
    level = panel.extra[MARKET]
    missing = prices.index.difference(level.index)
    if len(missing):
        raise ValueError(f"the market level misses {len(missing)} price date(s), "
                         f"first {missing[0].date()}")
    return carried_closes(level.reindex(prices.index).to_frame())[0]


def build(panel, rule: str | None = None, sizing: str = "equal", source: str = "own") -> Book:
    """Everything the signal computes on ``panel`` (``rule`` is ignored for ``always_on``)."""
    if source not in SOURCES:
        raise ValueError(f"source must be one of {SOURCES}, got {source!r}")
    prices = panel.prices
    rf = panel.rf.to_numpy(dtype=float)
    closes, has = carried_closes(prices)
    returns = daily_returns(closes)
    available = available_from(has)
    if source == "always_on":
        state = np.ones(closes.shape)
    elif source == "market":
        one = states_of(rule, _market_closes(panel, prices), rf)
        state = np.repeat(one, closes.shape[1], axis=1)
    else:
        state = states_of(rule, closes, rf)
    sd = vol_63(returns) if sizing == "inverse_vol" else None
    target = np.where(available, np.nan_to_num(state), 0.0) * sizes(sizing, available, sd)
    changed = np.zeros(closes.shape, dtype=bool)
    changed[1:] = (state[1:] != state[:-1]) & np.isfinite(state[1:]) & np.isfinite(state[:-1])
    days, rows, held = book(target, changed, np.nan_to_num(returns), has)

    def frame(values, index=prices.index):
        return pd.DataFrame(values, index=index, columns=prices.columns)

    return Book(weights=frame(rows, prices.index[days]), held=frame(held), state=frame(state),
                target=frame(target), available=frame(available))


def signal(panel, rule: str | None = None, sizing: str = "equal",
           source: str = "own") -> pd.DataFrame:
    """The weights frame the bench runs: a row per day with an order, dated by the signal close."""
    return build(panel, rule, sizing, source).weights
