"""What the book needs from a sleeve, and the assembly of the guard's ``fetch`` dict.

A :class:`SleeveInput` holds, for one frozen sleeve or overlay, per cell its order rows (dated t,
known at the close of t) and its weights AFTER the close of t, the net return of the grid average
from the sleeve's own start, and the prices of its instruments. :func:`assemble` turns several of
them into ``{"prices", "rf", "extra", "static"}``; everything but the delisting map is dated, so the
guard and the look-ahead probe can cut and scramble it.

The bench engine's ``held[t]`` is the weights at the START of day t. :func:`after_close` turns that
into the weights after the close of t (C17.3), the last day included, without data that is not
there.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from bench import engine, series, sleeves, validate

from tests_multi_premium import PARAMS

CRYPTO = PARAMS["crypto"]["instrument"]
#: two sources of one ticker must agree to this relative difference
PRICE_TOLERANCE = 1e-9
TRADED = ("close", "dividend", "split")  # as traded, for the whole-share run
_NOTHING = {"dividend": 0.0, "split": 1.0}


# -------------------------------------------------------------------------------- one sleeve
@dataclass(frozen=True)
class SleeveInput:
    """``orders``, ``held``: one frame per cell, instruments as columns. ``held`` is on the dates
    of ``prices`` (weights after each close); ``orders`` holds order days only. ``net``, ``net_2x``:
    the grid average's daily net return from the sleeve's start to the last date, no gap.
    ``prices``: total-return levels on the sleeve's calendar. ``delisting``: as for the engine.
    ``close``, ``dividend``, ``split``: prices as traded, only for the whole-share run."""

    orders: Sequence[pd.DataFrame]
    held: Sequence[pd.DataFrame]
    net: pd.Series
    net_2x: pd.Series
    prices: pd.DataFrame
    delisting: Mapping[str, float] = field(default_factory=dict)
    close: pd.DataFrame | None = None
    dividend: pd.DataFrame | None = None
    split: pd.DataFrame | None = None

    def __post_init__(self):
        days, names = self.prices.index, list(self.prices.columns)
        if not (isinstance(days, pd.DatetimeIndex) and len(days) and days.is_unique
                and days.is_monotonic_increasing and self.prices.columns.is_unique):
            raise ValueError("prices need sorted unique dates and unique instruments")
        if not self.held or len(self.orders) != len(self.held):
            raise ValueError("one orders frame and one held frame per cell")
        orders, held = [], []
        for own, weights in zip(self.orders, self.held, strict=True):
            unknown = (set(own.columns) | set(weights.columns)) - set(names)
            if unknown:
                raise ValueError(f"weights of instruments without prices: {sorted(unknown)[:5]}")
            if not weights.index.equals(days):
                raise ValueError("held must be on exactly the dates of the sleeve's prices")
            weights = weights.reindex(columns=names, fill_value=0.0).astype(float)
            if not np.isfinite(weights.to_numpy()).all():
                raise ValueError("held has a missing or infinite weight")
            own = own.astype(float).dropna(how="all")
            if own.isna().to_numpy().any():
                raise ValueError("an order row holds numbers and NaN: write 0 for none")
            if len(own) and not (own.index.isin(days).all() and own.index.is_unique
                                 and own.index.is_monotonic_increasing):
                raise ValueError("order rows must be on dates of the sleeve, sorted and unique")
            own = own.reindex(columns=names, fill_value=0.0)
            if not len(own):
                own = pd.DataFrame(np.zeros((0, len(names))), index=pd.DatetimeIndex([]),
                                   columns=names)
            orders.append(own)
            held.append(weights)
        for name, returns in (("net", self.net), ("net_2x", self.net_2x)):
            if not len(returns) or not returns.index.equals(days[days >= returns.index[0]]):
                raise ValueError(f"{name}: a hole, a date off the calendar or an early end; the "
                                 "returns run without a gap to the sleeve's last date")
            if not np.isfinite(returns.to_numpy(dtype=float)).all():
                raise ValueError(f"{name}: a hole (NaN) or an infinite value")
        if not self.net.index.equals(self.net_2x.index):
            raise ValueError("net and net_2x need the same dates")
        object.__setattr__(self, "orders", tuple(orders))
        object.__setattr__(self, "held", tuple(held))


# -------------------------------------------------------------- the sleeve's own engine run
@dataclass(frozen=True)
class CellRun:
    held: pd.DataFrame  # weights after the close of each day
    net: pd.Series
    net_2x: pd.Series


def after_close(prices: pd.DataFrame, rf: pd.Series, frames: Sequence[pd.DataFrame],
                costs: engine.Costs, *, cash: str = "tbill", missing: str = "error",
                delisting: Mapping[str, float] | None = None) -> list[CellRun]:
    """Run order rows (lag 1) through the bench's own day loop, without a registry row.

    The weights after the close of t are the engine's start-of-day weights of t+1. For the last day
    the loop gets one padded day whose numbers do not enter them: the last known prices (none for an
    instrument that the run delists, so that the delisting rule decides the same), rf 0, and no
    order (rows dated on the last day fill after the data).
    """
    names, last = list(prices.columns), prices.index[-1]
    gone, _ = engine.delisting_table(prices.to_numpy(dtype=float), names, delisting)
    pad = prices.ffill().iloc[-1].where(pd.Series(gone < 0, index=names))
    padded = pd.concat([prices, pad.to_frame(last + pd.offsets.BDay(1)).T]).astype(float)
    rates = np.append(rf.reindex(prices.index).to_numpy(dtype=float), 0.0)
    if not np.isfinite(rates).all():
        raise ValueError("rf must have a value on every price date")
    rows = [frame[frame.index < last] for frame in frames]
    _, _, cols, held, _, _ = engine.simulate_cells(
        padded, rates, rows, costs, cash=cash, lag=1, missing=missing, delisting=delisting,
        start=0, end=len(padded) - 1, ppy=int(PARAMS["days_per_year"]))
    out = []
    for k in range(len(frames)):
        one = engine.finish_columns({name: values[:-1, k] for name, values in cols.items()})
        out.append(CellRun(pd.DataFrame(held[1:, k], index=prices.index, columns=names),
                           pd.Series(one["net"], index=prices.index),
                           pd.Series(one["net_2x"], index=prices.index)))
    return out


def from_engine(prices: pd.DataFrame, rf: pd.Series, frames: Sequence[pd.DataFrame],
                costs: engine.Costs, *, start, cash: str = "tbill", missing: str = "error",
                delisting: Mapping[str, float] | None = None, **traded) -> SleeveInput:
    """A sleeve from the order rows of its cells and its engine options; the returns of the grid
    average count from ``start`` (the sleeve's own dev_start)."""
    runs = after_close(prices, rf, frames, costs, cash=cash, missing=missing, delisting=delisting)
    net, net_2x = (sum(getattr(r, what) for r in runs) / len(runs) for what in ("net", "net_2x"))
    return SleeveInput(orders=frames, held=[r.held for r in runs], net=net.loc[start:],
                       net_2x=net_2x.loc[start:], prices=prices, delisting=dict(delisting or {}),
                       **traded)


def check_net(sleeve: SleeveInput, saved: pd.Series, tolerance: float = 1e-9) -> None:
    """C15: the rebuilt net returns must give the sleeve's saved path, else the read stops."""
    ours = sleeve.net.reindex(saved.index)
    gap = (ours - saved).abs()
    if ours.isna().any() or not (gap <= tolerance).all():
        raise ValueError(f"the rebuilt returns differ from the saved path: {int(ours.isna().sum())}"
                         f" date(s) missing, largest difference {gap.max():.3g}")


def crypto_input(path: validate.Headline, sessions: pd.DatetimeIndex,
                 instrument: str = CRYPTO) -> SleeveInput:
    """K4 as one instrument. ``path``: the crypto sleeve's grid average on calendar days,
    compounded onto ``sessions`` by ``validate.onto_sessions`` (a day counts toward the next
    session on or after it, days after the last session are left out). The instrument's level is
    chained from that net return, its weight inside the sleeve is 1.0 and it has no orders."""
    daily = validate.onto_sessions(path, sessions).daily
    first = sessions.get_loc(daily.index[0])
    if first == 0:
        raise ValueError("the sessions need one date before the first crypto return")
    days = sessions[first - 1 : sessions.get_loc(daily.index[-1]) + 1]
    level = series.levels(daily["net"].reindex(days)).rename(instrument).to_frame()
    return SleeveInput(
        orders=[pd.DataFrame(columns=[instrument], index=pd.DatetimeIndex([]), dtype=float)],
        held=[pd.DataFrame(1.0, index=days, columns=[instrument])],
        net=daily["net"], net_2x=daily["net_2x"], prices=level, close=level)


# ---------------------------------------------------------------------------------- assembly
def _merge(frames: Mapping[str, pd.DataFrame], calendar: pd.DatetimeIndex,
           what: str) -> pd.DataFrame:
    """One column per ticker. Sources of one ticker must agree wherever both cover a date."""
    out, source = {}, {}
    for name, frame in frames.items():
        wide = frame.reindex(calendar)
        for ticker in wide.columns:
            new = wide[ticker].astype(float)
            if ticker not in out:
                out[ticker], source[ticker] = new, name
                continue
            old = out[ticker]
            scale = np.maximum(old.abs(), new.abs())
            differ = (old - new).abs() > PRICE_TOLERANCE * scale
            both_cover = np.ones(len(calendar), dtype=bool)
            for one in (old, new):
                both_cover &= np.asarray(one.ffill().notna() & one.bfill().notna())
            differ |= (old.isna() != new.isna()) & both_cover
            if differ.any():
                raise ValueError(f"{ticker}: {source[ticker]} and {name} give different {what}, "
                                 f"first on {calendar[differ.to_numpy().argmax()].date()}")
            out[ticker] = old.fillna(new)
    return pd.DataFrame(out, index=calendar)


def assemble(inputs: Mapping[str, SleeveInput], rf: pd.Series, end) -> dict:
    """The dict a guard ``fetch`` returns. Refuses: data after ``end``, a sleeve on another
    calendar than the others, gaps in net returns (:class:`SleeveInput`), one ticker with two
    different prices, two different delisting returns for one name."""
    end = pd.Timestamp(end)
    if not inputs or any("|" in name for name in inputs):
        raise ValueError("inputs: at least one, names without '|'")
    calendar = pd.DatetimeIndex([])
    for one in inputs.values():
        calendar = calendar.union(one.prices.index)
    if calendar[-1] > end or rf.index.max() > end:
        raise ValueError(f"data after the requested end {end.date()}")
    for name, one in inputs.items():
        days = one.prices.index
        if not days.equals(calendar[calendar >= days[0]]):
            raise ValueError(f"{name} is on another calendar: it starts {days[0].date()}, ends "
                             f"{days[-1].date()} and misses dates of the other sleeves")
    rates = rf.reindex(calendar)
    if rates.isna().any():
        raise ValueError("rf must have a value on every date of the sleeves")
    delisting: dict[str, float] = {}
    for name, one in inputs.items():
        for ticker, value in one.delisting.items():
            if delisting.setdefault(ticker, float(value)) != float(value):
                raise ValueError(f"{name}: delisting return of {ticker!r} differs from another's")
    prices = _merge({n: one.prices for n, one in inputs.items()}, calendar, "prices")
    extra = {
        "net": sleeves.net_table({n: one.net for n, one in inputs.items()}, calendar),
        "net_2x": sleeves.net_table({n: one.net_2x for n, one in inputs.items()}, calendar),
    }
    for name, one in inputs.items():
        for k, (own, held) in enumerate(zip(one.orders, one.held, strict=True)):
            extra[f"orders|{name}|{k}"] = own
            extra[f"held|{name}|{k}"] = held.reindex(calendar, fill_value=0.0)
    if all(one.close is not None for one in inputs.values()):
        for what in TRADED:
            frames = {}
            for name, one in inputs.items():
                frame = getattr(one, what)
                if frame is None:
                    frame = pd.DataFrame(_NOTHING[what], index=one.close.index,
                                         columns=one.close.columns)
                frames[name] = frame
            extra[what] = _merge(frames, calendar, what)
    static = []
    if delisting:
        extra["delisting"], static = pd.Series(delisting, dtype=float), ["delisting"]
    return {"prices": prices, "rf": rates, "extra": extra, "static": static}


def delisting_of(panel) -> dict[str, float]:
    """The delisting map for the engine run of the book."""
    return {k: float(v) for k, v in panel.extra.get("delisting", {}).items()}


Adapter = Callable[[pd.Timestamp], SleeveInput]


def fetch_of(adapters: Mapping[str, Adapter],
             rf_of: Callable[[pd.DatetimeIndex], pd.Series]) -> Callable:
    """The ``fetch(start, end)`` for ``bench.guard``: all sleeves through ``end`` (``start`` is
    always None: the whole history is warm-up). ``rf_of``: T-bill return on given sessions."""
    def fetch(start, end) -> dict:
        end = pd.Timestamp(end)
        inputs = {name: adapter(end) for name, adapter in adapters.items()}
        calendar = pd.DatetimeIndex([])
        for one in inputs.values():
            calendar = calendar.union(one.prices.index)
        return assemble(inputs, rf_of(calendar), end)

    return fetch


# The adapters of the real sleeves (adapter(end) -> SleeveInput) are in adapters.py.
