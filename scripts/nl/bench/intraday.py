"""Signals from minute bars seen before the cutoff, filled at the official close of the same day.

The decision of day t may use the bars COMPLETE at the cutoff (scheduled close minus 20 minutes:
15:40 ET, 12:40 on early closes, 17:10 for a 17:30 close) and other data through t-1. In the engine
that is ``lag=0``: the weights row dated t is filled at the close of t. Run :func:`probe` first.

``bars``: one DataFrame with a MultiIndex ``(symbol, time)``, columns open, high, low, close (more
may follow), naive exchange-local timestamps, **regular session only** (data/store is so).
``closes``: Series, session date -> scheduled close as a naive local timestamp, known in advance.
``stamp``: "start" if a bar's time is its first moment (data/store), "end" if it is its last.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pandas as pd

from .panel import DATE_COLUMNS, Panel, date_fields
from .probes import (
    ProbeResult,
    _changed,
    _scramble_values,
    _unknown_at,
    _weights,
    scramble_prices,
)

MIN_MINUTES = 20                      # between the last bar used and the scheduled close
STAMPS = ("start", "end")
KINDS = ("up", "down", "shuffle", "nan", "drop")     # for what is not yet known
MAY_BREAK = ("nan", "drop")                          # honest code may fail on these
SEEN_KINDS = ("last_up", "last_down", "up", "down", "mixed")   # for the visible bars of a day
FIELDS = ("open", "high", "low", "last", "bars", "last_time")


# ------------------------------------------------------------------------------ the rule
def cutoffs(closes: pd.Series, minutes: int = MIN_MINUTES) -> pd.Series:
    """The last moment whose data may be used, per session: scheduled close minus ``minutes``."""
    if minutes < MIN_MINUTES:
        raise ValueError(f"minutes={minutes}: an order for the close needs at least {MIN_MINUTES}")
    if not isinstance(closes, pd.Series) or not isinstance(closes.index, pd.DatetimeIndex):
        raise ValueError("closes: a Series of scheduled closes indexed by session date")
    if isinstance(closes.dtype, pd.DatetimeTZDtype) or closes.index.tz is not None:
        raise ValueError("closes is timezone-aware: give local wall-clock times without tz")
    if not pd.api.types.is_datetime64_dtype(closes.dtype) or closes.isna().any():
        raise ValueError("closes must hold a timestamp for every session")
    days = closes.index
    if not (days.is_unique and days.is_monotonic_increasing and (days == days.normalize()).all()):
        raise ValueError("closes: the index must be sorted, unique session dates")
    cut = closes - pd.Timedelta(minutes=minutes)
    wrong = (closes.dt.normalize() != days) | (cut.dt.normalize() != days)
    if wrong.any():
        raise ValueError(f"closes of {wrong.idxmax().date()} is {closes[wrong].iloc[0]}: not a "
                         "closing time on that date")
    return cut.rename("cutoff")


def _check_bars(bars: pd.DataFrame) -> pd.DataFrame:
    if not isinstance(bars, pd.DataFrame) or list(bars.index.names) != ["symbol", "time"]:
        raise ValueError("bars: a DataFrame with a MultiIndex named (symbol, time)")
    times = bars.index.get_level_values("time")
    if not isinstance(times, pd.DatetimeIndex) or times.hasnans:
        raise ValueError("bars: the 'time' level must hold timestamps, without NaT")
    if times.tz is not None:
        raise ValueError("bars are timezone-aware: give exchange-local wall-clock times without tz")
    missing = {"open", "high", "low", "close"} - set(bars.columns)
    if missing:
        raise ValueError(f"bars: missing column(s) {sorted(missing)}")
    if bars.index.has_duplicates:
        raise ValueError("bars: a (symbol, time) pair appears twice")
    return bars if bars.index.is_monotonic_increasing else bars.sort_index()


def _complete(bars: pd.DataFrame, closes: pd.Series, stamp: str, bar_minutes: int,
              minutes: int) -> tuple[np.ndarray, pd.DatetimeIndex]:
    """For sorted bars: which are complete by their session's cutoff, and each bar's session."""
    if stamp not in STAMPS:
        raise ValueError(f"stamp must be one of {STAMPS}, got {stamp!r}")
    if bar_minutes <= 0:
        raise ValueError("bar_minutes must be positive")
    times = bars.index.get_level_values("time")
    day = times.normalize()
    cut = cutoffs(closes, minutes)
    at = cut.index.get_indexer(day)
    if (at < 0).any():
        unknown = day[at < 0].unique()
        raise ValueError(f"bars on {len(unknown)} day(s) without a scheduled close, first "
                         f"{unknown.min().date()}: give every session, or drop those bars")
    length = pd.Timedelta(minutes=bar_minutes)
    if stamp == "start" and len(times) > 1:
        symbol = bars.index.codes[0]
        inside = (symbol[1:] == symbol[:-1]) & (day[1:] == day[:-1])
        gaps = (times[1:] - times[:-1])[inside]
        if len(gaps) and gaps.min() > length:
            raise ValueError(f"no two bars are closer than {gaps.min()}: they are longer than "
                             f"bar_minutes={bar_minutes}, which would let unfinished bars in")
    done = times + length if stamp == "start" else times
    return np.asarray(done <= pd.DatetimeIndex(cut.to_numpy()[at])), day


def visible(bars: pd.DataFrame, closes: pd.Series, bar_minutes: int = 1, *, stamp: str,
            minutes: int = MIN_MINUTES) -> pd.DataFrame:
    """The bars complete by the cutoff of their session, sorted. "start" stamps: time + bar length
    <= cutoff; "end" stamps: time <= cutoff."""
    bars = _check_bars(bars)
    keep, _ = _complete(bars, closes, stamp, bar_minutes, minutes)
    return bars[keep]


def day_so_far(bars: pd.DataFrame, closes: pd.Series, bar_minutes: int = 1, *, stamp: str,
               minutes: int = MIN_MINUTES) -> pd.DataFrame:
    """Per (symbol, date): first open, high and low so far, last price, number of bars and the
    stamp of the last bar used, from visible bars only. A session without one has no row; a NaN
    in a visible bar stays NaN. ``result["last"].unstack("symbol")`` is date x symbol."""
    bars = _check_bars(bars)
    keep, day = _complete(bars, closes, stamp, bar_minutes, minutes)
    seen, day = bars[keep], day[keep]
    if not len(seen):
        index = pd.MultiIndex.from_arrays([[], pd.DatetimeIndex([])], names=["symbol", "date"])
        return pd.DataFrame(columns=list(FIELDS), index=index)
    price = {c: seen[c].to_numpy(dtype=float) for c in ("open", "high", "low", "close")}
    if any((x <= 0).any() for x in price.values()):
        raise ValueError("bars: a price of zero or below")
    symbol = seen.index.codes[0]
    first = np.flatnonzero(np.r_[True, (symbol[1:] != symbol[:-1]) | (day[1:] != day[:-1])])
    end = np.r_[first[1:], len(seen)]
    names = seen.index.get_level_values("symbol")[first]
    return pd.DataFrame(
        {"open": price["open"][first], "high": np.maximum.reduceat(price["high"], first),
         "low": np.minimum.reduceat(price["low"], first), "last": price["close"][end - 1],
         "bars": end - first, "last_time": seen.index.get_level_values("time")[end - 1]},
        index=pd.MultiIndex.from_arrays([names, day[first]], names=["symbol", "date"]),
    )


# ------------------------------------------------------------------------------- the probe
def _change_bars(bars: pd.DataFrame, mask: np.ndarray, kind: str,
                 rng: np.random.Generator) -> pd.DataFrame:
    """``bars`` with the numbers of the rows in ``mask`` replaced (a whole bar moves together),
    or those rows gone ("drop": what a count of the day's bars would see)."""
    if kind == "drop":
        return bars[~mask]
    numeric = [c for c in bars.columns if pd.api.types.is_numeric_dtype(bars[c].dtype)
               and not pd.api.types.is_bool_dtype(bars[c].dtype)]
    values = bars[numeric].to_numpy(dtype=float, copy=True)
    rows = np.flatnonzero(mask)
    n = len(rows)
    if kind == "nan":
        values[rows] = np.nan
    elif kind == "shuffle":
        values[rows] = values[rows[rng.permutation(n)]]
    else:
        factor = rng.uniform(3.0, 10.0, n)
        if kind in ("down", "last_down"):
            factor = 1.0 / factor
        elif kind == "mixed":
            factor = np.where(rng.random(n) < 0.5, factor, 1.0 / factor)
        values[rows] *= factor[:, None]
    out = bars.copy()
    for j, column in enumerate(numeric):
        out[column] = values[:, j]
    return out


def _change_prices(prices: pd.DataFrame, day: pd.Timestamp, kind: str,
                   rng: np.random.Generator) -> pd.DataFrame:
    """Daily prices of ``day`` and later replaced: the close of t is not known at the cutoff."""
    before = day - pd.Timedelta(days=1)
    kind = "nan" if kind == "drop" else kind  # the panel keeps its dates
    if kind in ("shuffle", "nan"):
        return scramble_prices(prices, before, kind, rng)
    out = prices.copy()
    start = int(prices.index.searchsorted(day))
    factor = rng.uniform(3.0, 10.0, (len(prices) - start, prices.shape[1]))
    out.iloc[start:] = out.iloc[start:].to_numpy() * (factor if kind == "up" else 1.0 / factor)
    return out


def _change_values(column: pd.Series, mask: np.ndarray, kind: str,
                   rng: np.random.Generator) -> pd.Series:
    """One column of a daily extra: pushed far up or down, shuffled or blanked."""
    kind = "nan" if kind == "drop" else kind  # a daily table keeps its rows
    if kind == "nan" or not pd.api.types.is_numeric_dtype(column.dtype):
        return _scramble_values(column, mask, "nan" if kind == "nan" else "shuffle", rng)
    if kind == "shuffle" and mask.sum() > 1:
        return _scramble_values(column, mask, "shuffle", rng)
    if pd.api.types.is_bool_dtype(column.dtype):
        out = column.copy()
        out.iloc[mask] = kind == "up"
        return out
    out = column.astype(float)
    x = out.to_numpy()[mask]
    spread = float(np.nanstd(out.to_numpy())) or 1.0
    factor = rng.uniform(3.0, 10.0, len(x))
    if (out.to_numpy() < 0).any():
        new = (np.abs(x) * factor + 3 * spread) * (-1.0 if kind == "down" else 1.0)
    else:  # stays positive: a level such as the VIX
        new = x / factor if kind == "down" else x * factor + spread
    out.iloc[mask] = new
    return out


def _change_extra(obj, day: pd.Timestamp, kind: str, rng: np.random.Generator, name: str):
    """A daily extra with every row not known before ``day`` replaced (dates stay)."""
    mask = _unknown_at(obj, day - pd.Timedelta(days=1), name)
    if mask is None or not mask.any():
        return obj.copy()
    if isinstance(obj, pd.Series):
        return _change_values(obj, mask, kind, rng)
    out = obj.copy()
    dated = {where for where, _, _ in date_fields(obj, name)}
    for j, column in enumerate(obj.columns):
        if str(column).lower() not in DATE_COLUMNS and f"{name} column {column!r}" not in dated:
            out.isetitem(j, _change_values(obj.iloc[:, j], mask, kind, rng))
    return out


def _is_calendar(obj, closes: pd.Series) -> bool:
    """The scheduled closes themselves, known in advance."""
    return (isinstance(obj, pd.Series) and len(obj) > 0 and obj.index.isin(closes.index).all()
            and obj.equals(closes.loc[obj.index]))


def _pick(days: pd.DatetimeIndex, n: int, rng: np.random.Generator) -> list:
    return [days[i] for i in rng.choice(len(days), min(n, len(days)), replace=False)]


def _choose(weights: pd.DataFrame, sessions: pd.DatetimeIndex, early: pd.DatetimeIndex,
            cuts: int, rng: np.random.Generator) -> list:
    """Shortened sessions, then days on which the weights rise, fall and stay."""
    state = weights.reindex(weights.index.union(sessions)).ffill().reindex(sessions).fillna(0.0)
    step = state.diff()
    step.iloc[0] = state.iloc[0]
    rises, falls = (step > 0).any(axis=1).to_numpy(), (step < 0).any(axis=1).to_numpy()
    chosen = _pick(early, max(2, cuts // 4), rng)
    each = max(1, -(-(cuts - len(chosen)) // 3))
    for group in (sessions[rises], sessions[falls], sessions[~(rises | falls)]):
        chosen += _pick(group, each, rng)
    rest = sessions.difference(pd.DatetimeIndex(chosen))
    chosen += _pick(rest, max(cuts - len(set(chosen)), 0), rng)
    return sorted(set(chosen))


def _check_truth(bars: pd.DataFrame, day: pd.DatetimeIndex, closes: pd.Series, stamp: str,
                 bar_minutes: int) -> list[str]:
    """Do the bars fit what the probe was told? Raises for start stamps declared as "end"."""
    times = bars.index.get_level_values("time")
    last = pd.Series(times, index=day).groupby(level=0).max()  # over all symbols
    close = closes.loc[last.index]
    end = last + pd.Timedelta(minutes=bar_minutes if stamp == "start" else 0)
    short = (close - end) > pd.Timedelta(hours=1)
    if stamp == "end" and len(last) >= 5 and not (last >= close).any() \
            and (last == close - pd.Timedelta(minutes=bar_minutes)).mean() > 0.5:
        raise ValueError("stamp='end', but no session has a bar stamped at its close and most "
                         "end one bar before it: these bars are stamped at their start")
    if not short.any():
        return []
    return [f"on {int(short.sum())} session(s), first {short.idxmax().date()}, the bars end over "
            "an hour before the close in `closes`: if that is an unlisted early close, the whole "
            "day incl. the official close counts as seen, and this probe cannot tell"]


def probe(signal: Callable, panel: Panel, params: dict, *, closes: pd.Series, stamp: str,
          bars: str = "bars", bar_minutes: int = 1, minutes: int = MIN_MINUTES, cuts: int = 12,
          seed: int = 0) -> ProbeResult:
    """Look-ahead probe for a same-day-close rule; bars are ``panel.extra[bars]``.

    For several sessions t it replaces every bar not complete at t's cutoff (that day and later),
    the daily prices of t and later, and the rows of every other extra not known before t. No
    weight row dated <= t may change. ``reacts``: changing the VISIBLE bars of t changes weights;
    without that a pass proves nothing: require ``ok``, which is both. ``closes`` and ``stamp``
    must be the truth about the data, the signal is judged against them. Other extras count as
    daily data (put every intraday series into ``bars``, as further symbols); one equal to
    ``closes`` is the calendar and stays.
    """
    if bars not in panel.extra:
        raise ValueError(f"the panel has no extra {bars!r}")
    rng = np.random.default_rng(seed)
    minute = _check_bars(panel.extra[bars])
    done, day = _complete(minute, closes, stamp, bar_minutes, minutes)
    warnings = _check_truth(minute, day, closes, stamp, bar_minutes)
    daily = {k: v for k, v in panel.extra.items() if k != bars}
    fixed = {k for k, v in daily.items()
             if _is_calendar(v, closes) or _unknown_at(v, panel.prices.index[0], k) is None}

    def run(new_bars=None, prices=None, extra=None):
        other = {k: v.copy() for k, v in daily.items()} if extra is None else extra
        other[bars] = minute if new_bars is None else new_bars
        out = _weights(signal, panel.with_prices(
            panel.prices.copy() if prices is None else prices, other), params)
        if (out.index != out.index.normalize()).any():  # .loc[:t] would miss the row of t
            raise ValueError("weight rows must be dated by session day, without a time of day")
        return out

    base = run()
    if _changed(base, run()) is not None:
        raise ValueError("the signal is not deterministic: two runs on the same data differ")
    sessions = panel.prices.index.intersection(day.unique())
    sessions = sessions[(sessions >= panel.eval_start) & (sessions <= panel.eval_end)]
    if not len(sessions):
        raise ValueError("no session with both bars and daily prices in the evaluation window")
    clock = closes.loc[sessions] - sessions
    early = sessions[(clock < clock.mode().iloc[0]).to_numpy()]
    dates = _choose(base, sessions, early, cuts, rng)

    differences, errors, reacts, late_days = [], [], False, 0
    for t in dates:
        unknown = np.asarray(day > t) | (np.asarray(day == t) & ~done)
        late_days += bool((np.asarray(day == t) & ~done).any())
        for kind in KINDS:
            extra = {k: v.copy() if k in fixed else _change_extra(v, t, kind, rng, k)
                     for k, v in daily.items()}
            try:
                new = run(_change_bars(minute, unknown, kind, rng),
                          _change_prices(panel.prices, t, kind, rng), extra)
            except Exception as exc:  # reported: an unprobed case is not a pass
                errors.append({"cut": str(t.date()), "kind": kind,
                               "error": f"{type(exc).__name__}: {exc}"})
                continue
            past = _changed(base.loc[:t], new.loc[:t])
            if past is not None:
                differences.append({"date": str(past[0].date()), "cut": str(t.date()),
                                    "kind": kind, "max_abs": past[1]})
        seen = np.asarray(day == t) & done
        rows = np.flatnonzero(seen)
        symbol = minute.index.codes[0][rows]
        last = np.zeros(len(minute), dtype=bool)
        last[rows[np.r_[symbol[1:] != symbol[:-1], True]]] = True
        for kind in () if reacts else SEEN_KINDS:
            changed = _change_bars(minute, last if kind.startswith("last") else seen, kind, rng)
            try:
                if _changed(base.loc[:t], run(changed).loc[:t]) is not None:
                    reacts = True
                    break
            except Exception:  # shows nothing either way
                continue

    if not len(early):
        warnings.append("no shortened session in the data: a wrong early-close cutoff would not "
                        "be seen")
    if late_days < len(dates):
        warnings.append(f"{len(dates) - late_days} of {len(dates)} probed sessions have no bar "
                        "after the cutoff: use of late bars cannot be seen there")
    blocking = [e for e in errors if e["kind"] not in MAY_BREAK]
    return ProbeResult(
        passed=not differences and not blocking, reacts=reacts,
        first_difference=min(differences, key=lambda d: (d["date"], d["cut"]), default=None),
        cuts=[str(t.date()) for t in dates], differences=differences, errors=errors,
        reacts_to={"visible bars": reacts}, not_probed=sorted(fixed), warnings=warnings,
    )
