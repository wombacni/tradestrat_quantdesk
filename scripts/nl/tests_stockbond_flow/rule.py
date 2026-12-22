"""The frozen rule of stockbond_flow (prereg/stockbond_flow.md, rulings C6), as pure functions.

Index i of every array is one session of the trading calendar of the pair; index 0 is the start of
the recursions (w = 0.6, no return used). ``thr[i]`` and ``cal[i]`` use returns up to day i only.

Timing (lag 1, the headline). The weights row is dated d = F-1, computed from data through d, and
filled at the close of the fill day F (the next session), earning from the session after F. So
    threshold leg  A(F) = -Thr(F-1) / 0.015
    calendar leg   B(F) = sign(-Cal(F-1)) if F is one of the sessions tau-4 .. tau of its month,
                          sign(Cal(F-4))  if F is the first session of its month, else 0.
F's place in the month comes from a calendar known in advance, never from where the data ends.
At lag 0 (upper bound only, not tradable) the same calendar legs are used with data through F and
the fill at F itself: A(F) = -Thr(F) / 0.015, B(F) = sign(-Cal(F)) in the window.

Band, drifted weights and their timing: see :func:`band_orders`.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import data

START = pd.Timestamp("2002-07-30")  # first IEF and TLT bar: w = 0.6 there
W0 = 0.6
D_GRID = np.arange(26) / 1000.0     # thresholds 0, 0.1%, ..., 2.5%
A_SCALE = 0.015
CLIP = 1.0
LAST_OFFSET = 4                     # window tau-4 .. tau: at most 4 sessions of the month after F
FIRST_LOOKBACK = 4                  # first session of the month: sign(Cal(F-4))
BAND = 0.05
TOL = 1e-12                         # "more than 0.05": a rounding difference is not "more"
BOND_RATIO = {"IEF": 1.0, "TLT": 0.5}  # bond position = -ratio x stock position
TARGET_VOL = 0.10                   # futures replication only
VOL_WINDOW = 252
MIN_SD = 1e-9
LEGS = ("threshold", "calendar", "both")


# ------------------------------------------------------------------------------ recursions
def returns_of(prices: pd.DataFrame) -> np.ndarray:
    """Daily returns (day x instrument). A day without a price returns 0 (position held) and the
    move is booked on the next price, as the bench engine does; row 0 is 0."""
    filled = prices.ffill()
    r = filled / filled.shift(1) - 1.0
    return r.where(prices.notna(), 0.0).fillna(0.0).to_numpy(dtype=float)


def drift(w, r_s: float, r_b: float):
    """The paper's drift of a stock/bond mix with stock share ``w``."""
    stock = w * (1.0 + r_s)
    return stock / (stock + (1.0 - w) * (1.0 + r_b))


def threshold_signal(r_s: np.ndarray, r_b: np.ndarray, d_grid: np.ndarray = D_GRID
                     ) -> tuple[np.ndarray, np.ndarray]:
    """``(Thr, Sig)``: Sig[i, d] = drift(w(i-1)) - 0.6, then w(i) = 0.6 if |w(i-1) - 0.6| >= d,
    else drift(w(i-1)). Thr = mean of Sig over the thresholds. NaN at index 0."""
    sig = np.full((len(r_s), len(d_grid)), np.nan)
    w = np.full(len(d_grid), W0)
    for i in range(1, len(r_s)):
        drifted = drift(w, r_s[i], r_b[i])
        sig[i] = drifted - W0
        w = np.where(np.abs(w - W0) >= d_grid, W0, drifted)  # the test is on yesterday's weight
    return sig.mean(axis=1), sig


def calendar_signal(r_s: np.ndarray, r_b: np.ndarray, month: np.ndarray) -> np.ndarray:
    """Cal(i) = drift(w(i-1)) - 0.6, then w(i) = 0.6 if day i-1 is the last session of a month
    (the month of day i differs: known at i), else drift(w(i-1)). NaN at index 0."""
    cal = np.full(len(r_s), np.nan)
    w = W0
    for i in range(1, len(r_s)):
        drifted = drift(w, r_s[i], r_b[i])
        cal[i] = drifted - W0
        w = W0 if month[i] != month[i - 1] else drifted
    return cal


def month_ids(dates: pd.DatetimeIndex) -> np.ndarray:
    return np.asarray(dates.year * 12 + dates.month)


# ------------------------------------------------------------------------------------ legs
def sign0(x: float) -> float:
    """sign with sign(0) = 0; an undefined value (before the recursion) gives 0."""
    return 0.0 if not np.isfinite(x) else float(np.sign(x))


def leg_a(thr: np.ndarray) -> np.ndarray:
    """-Thr / 0.015 clipped to [-1, 1]; 0 where Thr is undefined."""
    return np.nan_to_num(np.clip(-thr / A_SCALE, -CLIP, CLIP), nan=0.0) + 0.0


def leg_b(cal: np.ndarray, after: np.ndarray, first: np.ndarray, lag: int) -> np.ndarray:
    """B for every decision day i. ``after[i]``: sessions after the fill day F in F's month;
    ``first[i]``: F is its month's first session. F = i + lag, so Cal(F-4) is index i + lag - 4."""
    out = np.zeros(len(cal))
    for i in range(len(cal)):
        if after[i] <= LAST_OFFSET:
            out[i] = -sign0(cal[i])
        elif first[i]:
            j = i + lag - FIRST_LOOKBACK
            out[i] = sign0(cal[j]) if j >= 1 else 0.0
    return out + 0.0


def cell_weight(leg: str, a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """threshold: A; calendar: B; both: (A + B) / 2 (A and B clipped before)."""
    if leg == "threshold":
        return a.copy()
    if leg == "calendar":
        return b.copy()
    if leg == "both":
        return (a + b) / 2.0
    raise ValueError(f"leg must be one of {LEGS}, got {leg!r}")


# ------------------------------------------------------------------------------ band rule
def drift_book(w: np.ndarray, r: np.ndarray) -> np.ndarray:
    """Weights after one day: w(1+r) / (1 + sum(w r)). Costs and interest are ignored."""
    return w * (1.0 + r) / (1.0 + float(np.dot(w, r)))


@dataclass(frozen=True)
class Orders:
    ordered: np.ndarray   # (n,) an order is decided at the close of day i
    target: np.ndarray    # (n, 2) stock and bond target of day i (used where ordered)
    book: np.ndarray      # (n, 2) the drifted book at the close of day i, before that order


def band_orders(stock_target: np.ndarray, ratio: float, returns: np.ndarray, lag: int,
                band: float = BAND) -> Orders:
    """Both legs are ordered when |target stock - drifted stock weight| > ``band``, or when the
    target is 0 and something is held; otherwise no row.

    The drifted weight is computed by the signal itself from its last ordered row, costs ignored.
    Timing at lag 1: a row dated d fills at the close of d+1, so the returns up to and including
    d+1 do not move the new book; it drifts with returns from d+2 on. At decision day F-1 the drift
    is known only through F-1, although the new order fills at F.

    Worked example (bond ratio 1): day 0 (Monday) the stock target is +0.40, held 0: order.
    Tuesday: the order fills at the close; Tuesday's own return came before the fill. Decision at
    Tuesday's close: the book is exactly (0.40, -0.40). Wednesday: stock +1%, bond -0.5%, so at
    Wednesday's close stock = 0.40 x 1.01 / (1 + 0.40 x 0.01 + (-0.40) x (-0.005))
    = 0.404 / 1.006 = 0.40159. A target of 0.45 computed at that close differs by 0.048: no row.
    A target of 0.46 differs by 0.058: row, filled at Thursday's close; Thursday's return is not
    known at the decision.
    """
    n = len(stock_target)
    want = np.column_stack([stock_target, -ratio * stock_target]) + 0.0
    ordered, book = np.zeros(n, dtype=bool), np.zeros((n, 2))
    held, fill_at, filling = np.zeros(2), -1, np.zeros(2)
    for i in range(n):
        if i:
            held = drift_book(held, returns[i])  # day i moves the book held since close i-1
        if i == fill_at:
            held = filling.copy()                # the order of day i - lag fills at this close
        book[i] = held
        target = stock_target[i]
        if abs(target - held[0]) > band + TOL or (target == 0 and np.any(held != 0)):
            ordered[i] = True
            if lag == 0:
                held = want[i].copy()
            else:
                fill_at, filling = i + lag, want[i]
    return Orders(ordered=ordered, target=want, book=book)


# ------------------------------------------------------------------------- ETF main test
def column(panel, asset: str) -> str:
    """The panel's name of ``asset``: synthetic panels must prefix names with "SYN"."""
    return asset if asset in panel.prices.columns else f"SYN{asset}"


@dataclass(frozen=True)
class Parts:
    """Everything the cells of one stock/bond pair share, on the pair's calendar."""

    dates: pd.DatetimeIndex
    returns: np.ndarray   # (n, 2) stock, bond
    thr: np.ndarray
    cal: np.ndarray
    a: np.ndarray
    b: np.ndarray


def _parts(px: pd.DataFrame, positions, lag: int) -> Parts:
    r = returns_of(px)
    thr, _ = threshold_signal(r[:, 0], r[:, 1])
    cal = calendar_signal(r[:, 0], r[:, 1], month_ids(px.index))
    after, first = positions(px.index, lag)
    return Parts(px.index, r, thr, cal, leg_a(thr), leg_b(cal, after, first, lag))


def etf_parts(panel, bond: str, lag: int = 1) -> Parts:
    """Recursions and legs of SPY against ``bond`` from the first day from 2002-07-30 on which
    both have a price (on the real data that is 2002-07-30 itself)."""
    px = panel.prices[[column(panel, "SPY"), column(panel, bond)]]
    both = px.notna().all(axis=1) & (px.index >= START)
    if not both.any():
        raise ValueError("no day with a stock and a bond price")
    return _parts(px.loc[both.idxmax():], data.nyse_positions, lag)


def etf_orders(parts: Parts, leg: str, bond: str, lag: int) -> Orders:
    return band_orders(cell_weight(leg, parts.a, parts.b), BOND_RATIO[bond], parts.returns, lag)


def signal(panel, leg: str, bond: str, lag: int = 1) -> pd.DataFrame:
    """The bench signal of one cell: rows only on order days, columns SPY and the bond ETF, the
    full book as fractions of NAV. ``lag`` must be the engine's lag."""
    parts = etf_parts(panel, bond, lag)
    orders = etf_orders(parts, leg, bond, lag)
    return pd.DataFrame(orders.target[orders.ordered], index=parts.dates[orders.ordered],
                        columns=[column(panel, "SPY"), column(panel, bond)])


def average_book(panel, cells: list[dict], lag: int = 1) -> pd.DataFrame:
    """One book holding the mean of all cells' positions (for the whole-share run): on every day
    on which any cell orders, the row is the mean over cells of the cell's new target, or of its
    drifted book where it does not order. SPY, IEF and TLT net across cells."""
    names = [column(panel, a) for a in data.ETFS]
    parts = {bond: etf_parts(panel, bond, lag) for bond in {c["bond"] for c in cells}}
    dates = next(iter(parts.values())).dates
    if any(not p.dates.equals(dates) for p in parts.values()):
        raise ValueError("the pairs do not share a calendar")
    total = pd.DataFrame(0.0, index=dates, columns=names)
    any_order = np.zeros(len(dates), dtype=bool)
    for cell in cells:
        orders = etf_orders(parts[cell["bond"]], cell["leg"], cell["bond"], lag)
        now = np.where(orders.ordered[:, None], orders.target, orders.book)
        total[[column(panel, "SPY"), column(panel, cell["bond"])]] += now
        any_order |= orders.ordered
    return total[any_order] / len(cells)


# ------------------------------------------------------------------- futures replication
def multiplier(returns: np.ndarray) -> np.ndarray:
    """0.10 / (sqrt(252) x sd of the last 252 daily returns of stock minus bond, through day i).
    NaN until there are 252 returns (index 0 has none)."""
    spread = pd.Series(returns[:, 0] - returns[:, 1])
    spread.iloc[0] = np.nan
    sd = spread.rolling(VOL_WINDOW, min_periods=VOL_WINDOW).std(ddof=1)
    sd = sd.where(sd > MIN_SD)  # a flat year (made-up data only) gives no position, not infinity
    return (TARGET_VOL / (np.sqrt(252.0) * sd)).to_numpy()


def futures_parts(prices: pd.DataFrame, lag: int = 1) -> Parts:
    """``prices``: excess-return levels [stock, bond] of one country on its common dates. The
    recursions start with w = 0.6 on the first of them."""
    return _parts(prices, data.futures_positions, lag)


def futures_orders(parts: Parts, leg: str, lag: int = 1) -> Orders:
    """Bond leg of equal notional; the multiplier is applied after clipping, with no further cap;
    the band of 0.05 is on the scaled position; nothing is held before there is a multiplier."""
    m = np.nan_to_num(multiplier(parts.returns), nan=0.0)
    target = m * cell_weight(leg, parts.a, parts.b) + 0.0
    return band_orders(target, 1.0, parts.returns, lag)


def first_fill(parts: Parts, lag: int = 1) -> pd.Timestamp | None:
    """The first day on which an order of this country can fill (multiplier there the day before
    at lag 1). From this day on the country counts in an average over countries."""
    have = np.flatnonzero(np.isfinite(multiplier(parts.returns)))
    if not len(have) or have[0] + lag >= len(parts.dates):
        return None
    return parts.dates[have[0] + lag]


def country_prices(panel, stock: str, bond: str) -> pd.DataFrame:
    """The levels of one country on its calendar: the common dates of the pair, which are the
    dates of its table in ``panel.extra`` (without one, the rows that have a price)."""
    px = panel.prices[[stock, bond]]
    table = panel.extra.get(f"fut_{stock}")
    return px.dropna(how="all") if table is None else px.reindex(table.index)


def signal_futures(panel, leg: str, set_name: str, lag: int = 1) -> pd.DataFrame:
    """All countries of a replication set side by side (date x market), for the look-ahead probe:
    NaN where a country has no order. The accounts themselves are run country by country."""
    out = []
    for stock, bond in data.SETS[set_name].values():
        parts = futures_parts(country_prices(panel, stock, bond), lag)
        orders = futures_orders(parts, leg, lag)
        out.append(pd.DataFrame(orders.target[orders.ordered], index=parts.dates[orders.ordered],
                                columns=[stock, bond]))
    return pd.concat(out, axis=1, sort=False).sort_index()
