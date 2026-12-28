"""The market filter and its other forms. Input: daily returns of the signal index. Output: the
share of the book held on each day. Decided on the close of t-1, traded at the close of t, earning
from t+1. ``present`` is ``pf_stagger`` S1 (areas/portfolio.md): out while the index is down over
252 and over 21 sessions, a quarter of the book each on sessions 5, 10, 15 and last of the month.
``ema_a_b`` is the owner's example: the whole book, daily, exponential means with a band.
``page_hinkley``, ``kalman`` and ``vote`` are the trend toolkit's functions, called and not copied:
the whole book, daily. They need the cash return too, so the signal may be a frame (market, cash).

Every form is a set of equal parts that are either in (1) or out (0)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import trend_toolkit
from trend_toolkit.common import frame

SLOW, FAST, DAYS, BAND = 252, 21, (5, 10, 15, 0), 0.005
DESK = ("mix", "partial", "confirmed", "quick_back", "volatility")
TOOLKIT = ("page_hinkley", "kalman", "vote")
OWNER = ("ema_10_50", "ema_20_100", "ema_50_200", "ema_1_100")


def last_of_month(index) -> np.ndarray:
    p = pd.DatetimeIndex(index).to_period("M")
    return np.append(p[1:] != p[:-1], False)


def decision_days(index, days=DAYS) -> list[np.ndarray]:
    """One mask per quarter: the closes at which it may trade."""
    p = pd.Series(pd.DatetimeIndex(index).to_period("M"), index)
    n = p.groupby(p.to_numpy()).cumcount().to_numpy() + 1
    return [last_of_month(index) if k == 0 else n == k for k in days]


def quarters(out: pd.Series, days=DAYS) -> list[pd.Series]:
    """Each quarter follows the signal on its own day only."""
    inside = 1.0 - out.astype(float)
    return [
        inside.shift(1).where(m).ffill().shift(1).fillna(1.0)
        for m in decision_days(out.index, days)
    ]


def down(r: pd.Series, sessions: int) -> pd.Series:
    level = (1 + r).cumprod()
    return level / level.shift(sessions) < 1


def turning_point(r: pd.Series) -> pd.Series:
    return down(r, SLOW) & down(r, FAST)


def under_trend(r: pd.Series) -> pd.Series:
    """Under the mean of today's level and the nine month ends before (``lit.price_under``)."""
    level = (1 + r).cumprod()
    ends = level[last_of_month(level.index)].rolling(9).sum()
    before = ends.reindex(level.index).ffill().shift(1)
    return (level < (before + level) / 10) & before.notna()


def fast_crash(r: pd.Series) -> pd.Series:
    vol = r.rolling(FAST).std()
    return down(r, FAST) & (vol > vol.expanding(252).quantile(0.8).shift(1))


def ema_cross(r: pd.Series, short: int, long: int, band: float = BAND) -> pd.Series:
    """In or out by the day: out below the band, in above it, unchanged between."""
    level = (1 + r).cumprod()
    gap = level.ewm(span=short, adjust=False).mean() / level.ewm(span=long, adjust=False).mean() - 1
    gap.iloc[:long] = np.nan  # the long mean needs its days
    state = pd.Series(np.where(gap < -band, 0.0, np.where(gap > band, 1.0, np.nan)), r.index)
    return state.ffill().shift(2).fillna(1.0)  # known at t-1, traded at t, held at t+1


def confirmed(r: pd.Series) -> list[pd.Series]:
    level = (1 + r).cumprod().to_numpy()
    out, slow, fast = (x.to_numpy() for x in (turning_point(r), down(r, SLOW), down(r, FAST)))
    held = []
    for mask in decision_days(r.index):
        e, inside, exit_level = np.ones(len(r)), True, 0.0
        for t in range(1, len(r) - 1):
            s = t - 1  # what is known: the close before
            if mask[t] and inside and out[s]:
                inside, exit_level = False, level[s]
            elif (
                mask[t] and not inside and (not slow[s] or (not fast[s] and level[s] > exit_level))
            ):
                inside = True
            e[t + 1] = inside
        held.append(pd.Series(e, r.index))
    return held


def quick_back(r: pd.Series) -> list[pd.Series]:
    out = turning_point(r).to_numpy()
    masks = decision_days(r.index)
    any_day = np.logical_or.reduce(masks)
    held = []
    for mask in masks:
        e, inside = np.ones(len(r)), True
        for t in range(1, len(r) - 1):
            if mask[t] and out[t - 1]:
                inside = False
            elif any_day[t] and not out[t - 1]:
                inside = True
            e[t + 1] = inside
        held.append(pd.Series(e, r.index))
    return held


def toolkit(r: pd.Series, cash: pd.Series, form: str) -> pd.Series:
    """Share held by a form of ``scripts/nl/trend_toolkit``: known at t-1, traded at t."""
    d = frame((1 + r).cumprod(), ret=r.to_numpy(), rf=cash.to_numpy())
    return trend_toolkit.exposure(form, d)


def parts(signal, form: str = "present", days=DAYS) -> pd.DataFrame:
    """The equal parts of the book, one column each, 1 in and 0 out. ``signal``: the index's daily
    returns, or a frame with ``market`` and ``cash``."""
    whole = isinstance(signal, pd.DataFrame)
    r = signal["market"] if whole else signal
    if r.isna().any() or (whole and signal["cash"].isna().any()):
        raise ValueError("the signal index has holes")
    if form in TOOLKIT:
        if not whole:
            raise ValueError(f"{form} needs the cash return beside the index")
        return toolkit(r, signal["cash"], form).to_frame()
    if form.startswith("ema_"):
        return ema_cross(r, *(int(x) for x in form.split("_")[1:])).to_frame()
    if form == "present":
        out = quarters(turning_point(r), days)
    elif form == "trend":  # a yardstick, not a candidate
        out = quarters(under_trend(r), days)
    elif form == "mix":
        out = quarters(turning_point(r), days) + quarters(under_trend(r), days)
    elif form == "partial":
        out = quarters(turning_point(r), days) + quarters(down(r, SLOW), days)
    elif form == "volatility":
        out = quarters(turning_point(r) | fast_crash(r), days)
    else:
        out = {"confirmed": confirmed, "quick_back": quick_back}[form](r)
    return pd.concat(out, axis=1, keys=range(len(out)))


def exposure(signal, form: str = "present", days=DAYS) -> pd.Series:
    return parts(signal, form, days).mean(axis=1)


def spells(part: pd.DataFrame, fund: pd.Series, cash: pd.Series) -> pd.DataFrame:
    """Every time a part was out: first and last day out, what the fund did meanwhile and what the
    cash did (log), weight of the part. A spell open at the end or at the start is marked."""
    f, c, rows = np.log1p(fund).cumsum(), np.log1p(cash).cumsum(), []
    for k in part:
        x = part[k].loc[fund.index].to_numpy()
        edge = np.flatnonzero(np.diff(np.concatenate([[1.0], x, [1.0]])))
        for a, b in zip(edge[::2], edge[1::2], strict=True):
            before = (f.iloc[a - 1], c.iloc[a - 1]) if a else (0.0, 0.0)
            rows.append(
                {
                    "part": k,
                    "first": fund.index[a],
                    "last": fund.index[b - 1],
                    "fund": f.iloc[b - 1] - before[0],
                    "cash": c.iloc[b - 1] - before[1],
                    "weight": 1 / part.shape[1],
                    "open": a == 0 or b == len(x),
                }
            )
    return pd.DataFrame(rows, columns=["part", "first", "last", "fund", "cash", "weight", "open"])


def book(fund, cash, held, bps: float) -> pd.Series:
    """Daily net return: the held share in the fund, the rest in cash, cost on every unit moved."""
    moved = held.diff().abs().fillna(0.0)
    return held * fund + (1 - held) * cash - moved * bps / 1e4


def years(index) -> float:
    """Calendar years: the published series has 261 days a year, the funds 253."""
    return ((index[-1] - index[0]).days + 1) / 365.25


def cagr(r: pd.Series) -> float:
    return float(np.exp(np.log1p(r).sum() / years(r.index)) - 1)


def largest_loss(r) -> float:
    w = np.cumprod(1 + np.asarray(r))
    return float((w / np.maximum.accumulate(np.maximum(w, 1.0)) - 1).min())


def loss_dates(r: pd.Series):
    w = (1 + r).cumprod()
    low = (w / w.cummax().clip(lower=1.0) - 1).idxmin()
    return w.loc[:low].idxmax(), low
