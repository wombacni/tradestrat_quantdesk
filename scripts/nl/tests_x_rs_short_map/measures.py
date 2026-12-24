"""The two lines, the leaders and the blocks ("how the lead was earned") of the fourth map.

Everything on row t uses data to the close of t only (``tests`` holds the look-ahead check). A
table is day x stock; NaN means "not measurable on that day".
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .data import K, Panel
from .settings import CONFIG

LINES, BLOCKS = CONFIG["lines"], CONFIG["blocks"]


# ----------------------------------------------------------------------------------- helpers
def others_mean(values: np.ndarray, use: np.ndarray, sector: np.ndarray,
                least: int) -> tuple[np.ndarray, np.ndarray]:
    """Per day: (mean of the other used stocks of the stock's sector, mean of all used stocks of
    the sector). NaN where the stock is not used or the sector has fewer than ``least`` others."""
    other = np.full(values.shape, np.nan)
    whole = np.full(values.shape, np.nan)
    codes = int(sector.max()) + 1 if sector.size else 0
    for t in range(len(values)):
        ok = use[t] & np.isfinite(values[t])
        cols = np.flatnonzero(ok)
        if not len(cols):
            continue
        s = sector[t, cols]
        v = values[t, cols]
        total = np.bincount(s, weights=v, minlength=codes)
        count = np.bincount(s, minlength=codes)
        enough = count[s] - 1 >= least
        with np.errstate(invalid="ignore", divide="ignore"):
            other[t, cols] = np.where(enough, (total[s] - v) / (count[s] - 1), np.nan)
            whole[t, cols] = np.where(enough, total[s] / count[s], np.nan)
    return other, whole


def roll_sum(x: np.ndarray, n: int, least: int | None = None) -> np.ndarray:
    return pd.DataFrame(x).rolling(n, min_periods=least or n).sum().to_numpy()


def roll_mean(x: np.ndarray, n: int, least: int | None = None) -> np.ndarray:
    return pd.DataFrame(x).rolling(n, min_periods=least or n).mean().to_numpy()


def lagged(x: np.ndarray, n: int) -> np.ndarray:
    out = np.full(x.shape, np.nan)
    if n < len(x):
        out[n:] = x[:-n]
    return out


def top_share(values: np.ndarray, use: np.ndarray, share: float, least: int = 3):
    """(top, bottom): per day the ``share`` highest and lowest of the used, finite values."""
    top = np.zeros(values.shape, dtype=bool)
    bottom = np.zeros(values.shape, dtype=bool)
    for t in range(len(values)):
        cols = np.flatnonzero(use[t] & np.isfinite(values[t]))
        if len(cols) < least:
            continue
        n = max(1, int(np.floor(len(cols) * share)))
        order = cols[np.lexsort((cols, values[t, cols]))]
        bottom[t, order[:n]] = True
        top[t, order[-n:]] = True
    return top, bottom


def groups_of(values: np.ndarray, use: np.ndarray, n: int) -> np.ndarray:
    """Per day the n-tile (0 lowest) of the used, finite values; -1 else."""
    out = np.full(values.shape, -1)
    for t in range(len(values)):
        cols = np.flatnonzero(use[t] & np.isfinite(values[t]))
        if len(cols) >= n:
            rank = np.lexsort((cols, values[t, cols])).argsort(kind="stable")
            out[t, cols] = rank * n // len(cols)
    return out


def session_end(panel: Panel) -> np.ndarray:
    """Half-hours each session has: ``K``, or fewer on an early close (7 when the exchange closes
    at 13:00). The last half-hour in which any stock traded."""
    traded = (panel.hv > 0).any(axis=1)
    return np.where(traded.any(axis=1), K - np.argmax(traded[:, ::-1], axis=1), K)


# --------------------------------------------------------------------------------- daily base
@dataclass
class Base:
    """What every window shares. ``rel``: the stock's daily return minus that of the other
    eligible stocks of its sector. ``hrel``: the same per half-hour (day x stock x K), ``srel`` /
    ``nrel``: for the session (first price to close) and the night before it. ``covered``: the
    session has enough half-hours with a bar. Minute tables are None without minute bars."""

    ret: np.ndarray
    rel: np.ndarray
    hrel: np.ndarray | None
    srel: np.ndarray | None
    nrel: np.ndarray | None
    covered: np.ndarray | None
    vol: np.ndarray


def base(panel: Panel) -> Base:
    least = LINES["sector_least"]
    with np.errstate(invalid="ignore", divide="ignore"):
        ret = panel.close / lagged(panel.close, 1) - 1
    other, _ = others_mean(ret, panel.eligible, panel.sector, least)
    rel = ret - other
    v = CONFIG["volatility"]
    vol = pd.DataFrame(ret).rolling(v["sessions"], min_periods=v["least"]).std().to_numpy()
    if panel.hp is None:
        return Base(ret, rel, None, None, None, None, vol)
    covered = panel.hn >= CONFIG["minutes"]["covered_session"]
    hp = panel.hp.astype(float)
    with np.errstate(invalid="ignore", divide="ignore"):
        h = hp[:, :, 1:] / hp[:, :, :-1] - 1
        for t, end in enumerate(session_end(panel)):
            h[t, :, end:] = np.nan                          # after an early close
        sess = hp[:, :, K] / hp[:, :, 0] - 1
        night = (1 + ret) / (1 + sess) - 1
    use = panel.eligible & covered
    hrel = np.full(h.shape, np.nan)
    for k in range(K):
        o, _ = others_mean(h[:, :, k], use, panel.sector, least)
        hrel[:, :, k] = h[:, :, k] - o
    so, _ = others_mean(sess, use, panel.sector, least)
    no, _ = others_mean(night, use, panel.sector, least)
    return Base(ret, rel, hrel, sess - so, night - no, covered, vol)


# -------------------------------------------------------------------------------------- lines
@dataclass
class Lines:
    """Window L: ``own`` the stock's L-session return, ``xs`` stock against sector, ``sm`` sector
    against market, ``leader`` / ``laggard`` top and bottom fifth of xs, ``strong`` / ``weak``
    the stock's sector is in the top or bottom third of sm, ``fifth`` of the own return."""

    window: int
    own: np.ndarray
    xs: np.ndarray
    sm: np.ndarray
    leader: np.ndarray
    laggard: np.ndarray
    strong: np.ndarray
    weak: np.ndarray
    fifth: np.ndarray


def lines(panel: Panel, window: int, close: np.ndarray | None = None) -> Lines:
    """``close``: another level for row t (the 15:30 form); earlier rows always use the close."""
    now = panel.close if close is None else close
    with np.errstate(invalid="ignore", divide="ignore"):
        own = now / lagged(panel.close, window) - 1
    other, whole = others_mean(own, panel.eligible, panel.sector, LINES["sector_least"])
    xs = own - other
    use = panel.eligible & np.isfinite(xs)
    market = np.full(own.shape, np.nan)
    for t in range(len(own)):
        every = panel.eligible[t] & np.isfinite(own[t])
        if every.any():
            market[t, use[t]] = own[t, every].mean()
    sm = whole - market
    leader, laggard = top_share(xs, use, LINES["leader"])
    strong = np.zeros(own.shape, dtype=bool)
    weak = np.zeros(own.shape, dtype=bool)
    for t in range(len(own)):
        cols = np.flatnonzero(use[t])
        if not len(cols):
            continue
        codes, first = np.unique(panel.sector[t, cols], return_index=True)
        value = sm[t, cols[first]]
        if len(codes) < 3:
            continue
        n = max(1, int(np.floor(len(codes) * LINES["sector_share"])))
        order = codes[np.lexsort((codes, value))]
        strong[t, cols] = np.isin(panel.sector[t, cols], order[-n:])
        weak[t, cols] = np.isin(panel.sector[t, cols], order[:n])
    return Lines(window, own, xs, sm, leader, laggard, strong, weak, groups_of(own, use, 5))


# ------------------------------------------------------------------------------------- blocks
def blocks(panel: Panel, b: Base, ln: Lines) -> dict[str, np.ndarray]:
    """Block values over the L sessions to t. Yes/no blocks hold 1.0 and 0.0."""
    L, full = ln.window, int(np.ceil(0.8 * ln.window))
    out = {}
    up = np.where(np.isfinite(b.rel), (b.rel > 0).astype(float), np.nan)
    out["steady_d"] = roll_mean(up, L, full)
    total = roll_sum(b.rel, L, full)
    largest = pd.DataFrame(b.rel).rolling(L, min_periods=full).max().to_numpy()
    with np.errstate(invalid="ignore", divide="ignore"):
        out["one_jump"] = np.where(total > 0, largest / total, np.nan)
        usual = lagged(roll_mean(panel.dollars, BLOCKS["base"], BLOCKS["base"] * 2 // 3), L)
        out["traded"] = np.where(usual > 0, roll_mean(panel.dollars, L, full) / usual, np.nan)
    out["news"] = (roll_sum(panel.news.astype(float), L, 1) > 0).astype(float)
    out["strong_sector"] = np.where(ln.strong, 1.0, np.where(ln.weak | np.isfinite(ln.sm), 0.0,
                                                             np.nan))
    if b.hrel is None:
        return out
    share = CONFIG["minutes"]["covered_window"]
    enough = roll_mean(b.covered.astype(float), L, L) >= share
    if "lowest third" in panel.notes:                       # too few minute bars: no part here
        enough &= panel.third != 0
    row, end = np.arange(len(panel.days)), session_end(panel)
    wins = np.nansum(b.hrel > 0, axis=2).astype(float)
    seen = np.isfinite(b.hrel).sum(axis=2).astype(float)
    with np.errstate(invalid="ignore", divide="ignore"):
        steady = roll_sum(wins, L, L) / roll_sum(seen, L, L)
        late = (panel.hv[row, :, end - 1] + panel.hv[row, :, np.maximum(end - 2, 0)]).astype(float)
        whole = panel.hv.sum(axis=2).astype(float)
        now = roll_sum(late, L, L) / roll_sum(whole, L, L)
        before = lagged(roll_sum(late, BLOCKS["base"], BLOCKS["base"])
                        / roll_sum(whole, BLOCKS["base"], BLOCKS["base"]), L)
        out["late_volume"] = np.where(enough & (before > 0), now / before, np.nan)
    out["steady_h"] = np.where(enough, steady, np.nan)
    zero = lambda x: np.where(np.isfinite(x), x, 0.0)  # noqa: E731
    out["session"] = np.where(enough, roll_sum(zero(b.srel), L, L) - roll_sum(zero(b.nrel), L, L),
                              np.nan)
    out["close_30"] = np.where(enough, roll_sum(zero(b.hrel[row, :, end - 1]), L, L), np.nan)
    out["morning_30"] = np.where(enough, roll_sum(zero(b.hrel[:, :, 0]), L, L), np.nan)
    return out


def marks(values: np.ndarray, name: str, leaders: np.ndarray):
    """(yes, no) among the day's leaders: top and bottom third of the value, or 1.0 and 0.0."""
    if name in ("news", "strong_sector"):
        return leaders & (values == 1.0), leaders & (values == 0.0)
    return top_share(values, leaders, BLOCKS["share"], BLOCKS["least_leaders"])


def at_1530(panel: Panel) -> np.ndarray:
    """The total-return level at 15:30 of each day (12:30 on an early close): the close times the
    traded price at 15:30 over the traded close. Nothing after 15:30 is left in it: a later move
    changes both closes alike. NaN without a traded close or where the ratio is absurd."""
    row, end = np.arange(len(panel.days)), session_end(panel)
    with np.errstate(invalid="ignore", divide="ignore"):
        ratio = panel.hp[row, :, end - 1].astype(float) / panel.raw
        return np.where((ratio >= 0.5) & (ratio <= 2), panel.close * ratio, np.nan)
