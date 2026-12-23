"""The slot book: which names are held, in time order, and what that earns.

At each check held names without a signal are sold first, then free slots go to the candidates
of this check in order of strength (tie: ticker). Every trade is one row of a log; all daily
series are sums over that log.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import features

TRADE_COLUMNS = ("day", "name", "side", "k", "entry", "exit", "entry_min", "exit_min", "w")


@dataclass
class Cube:
    dates: pd.DatetimeIndex
    names: list[str]                 # sorted: the tie-break
    minutes: np.ndarray              # session minutes per day
    checks_in_day: np.ndarray
    member: np.ndarray               # day x name
    day: dict                        # field -> day x name
    check: dict                      # field -> day x check x name


def make_cube(days: pd.DataFrame, checks: pd.DataFrame, member: pd.DataFrame,
              calendar: pd.DataFrame) -> Cube:
    """``days``, ``checks``: rows of ``features.build_name`` with a column ``name``; ``member``:
    bool, dates x names; ``calendar``: date -> ``close``."""
    dates = pd.DatetimeIndex(member.index)
    names = sorted(member.columns)
    d_of = dates.get_indexer(days.index)
    n_of = pd.Index(names).get_indexer(days["name"])
    if (d_of < 0).any() or (n_of < 0).any():
        raise ValueError("a day row lies outside the member table")
    day = {}
    for field in features.DAY_COLUMNS:
        flag = field in ("ready", "exit_is_cross")
        arr = np.zeros((len(dates), len(names)), bool) if flag else np.full(
            (len(dates), len(names)), np.nan)
        arr[d_of, n_of] = days[field].to_numpy()
        day[field] = arr
    shape = (len(dates), len(features.CHECKS), len(names))
    di = dates.get_indexer(checks.index)
    ni = pd.Index(names).get_indexer(checks["name"])
    ki = checks["k"].to_numpy(dtype=int)
    cube = {}
    for field in features.CHECK_COLUMNS[1:]:
        if field in ("long", "short", "fresh"):
            arr = np.zeros(shape, bool)
        else:
            arr = np.full(shape, np.nan)
        arr[di, ki, ni] = checks[field].to_numpy()
        cube[field] = arr
    close = pd.DatetimeIndex(calendar.reindex(dates)["close"])
    minutes = np.asarray(close.hour * 60 + close.minute) - features.OPEN
    step = features.RULE["step_minutes"]
    checks_in_day = np.array([(features.CHECKS <= m + features.OPEN - step).sum()
                              for m in minutes])
    return Cube(dates, names, minutes, checks_in_day,
                member.reindex(columns=names).to_numpy(dtype=bool), day, cube)


def run_book(cube: Cube, days_index, slots: int | None, side: str = "long",
             decisions: list | None = None) -> pd.DataFrame:
    """Trade log over ``days_index`` (positions in ``cube.dates``). ``slots`` None: every signal
    is taken and each weighs 1/(number of members of the day). ``side``: "long" or "both".
    ``decisions``: if a list, one (day, check, sold, bought) entry per check is appended.

    An ordered name holds its slot even if its bar has not traded yet: whether one comes is
    not known at the next check. An order that never fills is no trade."""
    c, day = cube.check, cube.day
    out = []
    for d in days_index:
        n_members = int(cube.member[d].sum())
        divisor = slots if slots else max(n_members, 1)
        limit = slots if slots else len(cube.names)
        candidate_day = cube.member[d] & np.isfinite(day["size"][d])
        held: dict[int, tuple] = {}              # name -> (side, k, fill, fill minute, weight)
        for k in range(cube.checks_in_day[d]):
            fresh, long_, short = c["fresh"][d, k], c["long"][d, k], c["short"][d, k]
            sold = []
            for n in sorted(held):
                s, k0, entry, since, w = held[n]
                if not fresh[n] or (long_[n] if s > 0 else short[n]):
                    continue
                price, minute = c["fill"][d, k, n], c["fill_min"][d, k, n]
                if np.isnan(price):
                    price, minute = day["exit"][d, n], cube.minutes[d] + features.OPEN
                out.append((d, n, s, k0, entry, price, since, minute, w))
                del held[n]
                sold.append(n)
            free = limit - len(held)
            bought = []
            if free > 0:
                open_ = candidate_day & fresh
                if held:
                    open_[list(held)] = False
                wanted = [(n, 1, c["strength_long"][d, k, n])
                          for n in np.flatnonzero(open_ & long_)]
                if side == "both":
                    wanted += [(n, -1, c["strength_short"][d, k, n])
                               for n in np.flatnonzero(open_ & short)]
                wanted.sort(key=lambda x: (-x[2], x[0]))
                for n, s, _ in wanted[:free]:
                    w = day["size"][d, n] / divisor
                    held[n] = (s, k, c["fill"][d, k, n], c["fill_min"][d, k, n], w)
                    bought.append((int(n), s, float(w)))
            if decisions is not None:
                decisions.append((d, k, tuple(int(n) for n in sold), tuple(bought)))
        for n in sorted(held):
            s, k0, entry, since, w = held[n]
            if np.isnan(entry):
                continue
            out.append((d, n, s, k0, entry, day["exit"][d, n], since,
                        cube.minutes[d] + features.OPEN, w))
    return pd.DataFrame(out, columns=list(TRADE_COLUMNS))


def with_prices(trades: pd.DataFrame, cube: Cube) -> pd.DataFrame:
    """The log with the day's open, split factor and, per trade, gross, traded value, units
    (all as shares of equity) and exposure."""
    t = trades.copy()
    d, n = t["day"].to_numpy(dtype=int), t["name"].to_numpy(dtype=int)
    t["open"] = cube.day["open"][d, n]
    t["sf"] = cube.day["sf"][d, n]
    t["gross"] = t["side"] * t["w"] * (t["exit"] - t["entry"]) / t["open"]
    t["traded"] = t["w"] * (t["entry"] + t["exit"]) / t["open"]
    t["units"] = 2.0 * t["w"] / (t["open"] * t["sf"])          # per dollar a raw share
    t["exposure"] = t["w"] * (t["exit_min"] - t["entry_min"]) / cube.minutes[d]
    t["minutes_share"] = (t["exit_min"] - t["entry_min"]) / cube.minutes[d]
    return t


def daily(trades: pd.DataFrame, cube: Cube, days_index) -> pd.DataFrame:
    """Daily sums of a priced log on the dates of ``days_index`` (0 on days without a trade)."""
    columns = ["gross", "traded", "units", "exposure", "minutes_share"]
    g = trades.groupby("day")
    out = g[columns].sum()
    out["entries"] = g.size()
    out = out.reindex(days_index, fill_value=0.0)
    out.index = cube.dates[days_index]
    return out.rename(columns={"minutes_share": "positions"})


def whole_shares(trades: pd.DataFrame, cube: Cube, days_index, rf: pd.Series, bps: float,
                 ticket: float, capital: float) -> pd.Series:
    """Daily excess return of the same trades in whole shares at the raw price, each order
    charged ``max(bps of its value, ticket)``."""
    groups = {d: g for d, g in trades.groupby("day")}
    equity, out = float(capital), []
    for d in days_index:
        x = 0.0
        g = groups.get(d)
        if g is not None:
            raw_open = (g["open"] * g["sf"]).to_numpy()
            shares = np.floor(equity * g["w"].to_numpy() / raw_open)
            scale = shares * g["sf"].to_numpy()                  # in adjusted shares
            pnl = g["side"].to_numpy() * scale * (g["exit"] - g["entry"]).to_numpy()
            fees = 0.0
            for price in (g["entry"].to_numpy(), g["exit"].to_numpy()):
                value = scale * price
                fees += np.where(shares > 0, np.maximum(value * bps / 1e4, ticket), 0.0).sum()
            x = float((pnl.sum() - fees) / equity)
        out.append(x)
        equity *= 1.0 + float(rf.iloc[len(out) - 1]) + x
    return pd.Series(out, index=cube.dates[days_index])
