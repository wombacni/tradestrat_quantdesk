"""Signals of the third map: the first map's lines, states and cells on the new panel, own
volatility, and the yes/no answers of the two contrasts. Causal: row t uses rows up to t only.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np
from tests_x_rs_filter_map.measures import regression
from tests_x_rs_onset_map import core

from .data import Panel
from .settings import CONFIG

BASES = ("A_R_63", "D_63_base", "F_126")


def features(panel: Panel) -> core.Features:
    """The first map's features. Two additions: a suspect close is no fill, and own volatility
    (residual standard deviation on the market line, 252 sessions, as OWNVOL of the second map)
    with its fifths among the day's eligible stocks."""
    f = core.Features(panel.data)
    f.has = f.has & ~panel.suspect
    c = CONFIG["volatility"]
    _, f.own_vol = regression(f.r, f.r_spy, c["sessions"], np.isfinite(f.r), c["least"])
    f.vol_fifth = f.groups(f.own_vol, c["groups"])
    return f


def base_cells(f: core.Features) -> list[core.Cell]:
    """The three cells of the confirmatory part, without computing the other 76."""
    start = (f.year >= core.CONFIG["first_year"])[:, None]
    quiet, wait = core.CONFIG["quiet"]["default"], core.CONFIG["increasing"]["wait"]
    begun = f.onset(f.joint("R", 63), quiet) & f.eligible
    level = np.logical_and(*f.joint("R", 126)) & f.month_end[:, None] & f.eligible & start
    masks = {"A_R_63": ("A", begun & start),
             "D_63_base": ("D", core.lag(begun, wait, False) & f.eligible & start),
             "F_126": ("F", level)}
    return [core.Cell(name, block, *np.nonzero(mask)) for name, (block, mask) in masks.items()]


def all_cells(f: core.Features) -> list[core.Cell]:
    """The first map's 79 cells. Ages (block G) count only from the session on which an age above
    126 can be seen; before it every old spell would look young."""
    out = []
    for cell in core.cells(f):
        if cell.block == "G":
            use = cell.t >= CONFIG["ages_from"]
            cell = replace(cell, t=cell.t[use], i=cell.i[use])
        out.append(cell)
    return out


def answer(name: str | None, panel: Panel, f: core.Features, t, i) -> np.ndarray | None:
    """1 yes, 0 no, NaN unknown, at the events."""
    if name is None:
        return None
    if name == "sales":                  # growth on the year above that of the quarter before
        value = panel.sales_change[t, i]
        return np.where(np.isfinite(value), (value > 0).astype(float), np.nan)
    if name == "slope":                  # 10-day slope of both lines above zero
        return f.condition("SLP_10")[t, i].astype(float)
    raise KeyError(name)


def equal_weight(panel: Panel) -> np.ndarray:
    """Level of the equal-weight mean of the stocks that were members, tradable and not suspect at
    the close before: the second market line."""
    d = panel.data
    filled = _carried(d.close)
    r = np.full(filled.shape, np.nan)
    r[1:] = filled[1:] / filled[:-1] - 1.0
    use = core.lag(d.member, 1, False).astype(bool) & np.isfinite(r)
    n = use.sum(axis=1)
    step = np.where(n > 0, np.where(use, r, 0.0).sum(axis=1) / np.maximum(n, 1), 0.0)
    return 100 * np.cumprod(1 + step)


def suspect_as_market(panel: Panel) -> Panel:
    """The return of a suspect day replaced by the market's: some of the marked falls may be
    spin-offs that no source reports."""
    d = panel.data
    filled = _carried(d.close)
    step = np.ones(filled.shape)
    step[1:] = filled[1:] / filled[:-1]
    market = np.r_[1.0, d.spy[1:] / d.spy[:-1]][:, None]
    step = np.where(panel.suspect & np.isfinite(step), market, step)
    step[~np.isfinite(step)] = 1.0
    close = np.where(np.isfinite(d.close), 100 * np.cumprod(step, axis=0), np.nan)
    return replace(panel, data=replace(d, close=close, seen=close.copy()))


def _carried(close: np.ndarray) -> np.ndarray:
    """The last level inside a series; empty before its first and after its last close."""
    has = np.isfinite(close)
    at = np.arange(len(close))[:, None]
    where = np.maximum.accumulate(np.where(has, at, 0), axis=0)
    level = np.take_along_axis(close, where, axis=0)
    last = np.where(has.any(axis=0), len(close) - 1 - has[::-1].argmax(axis=0), -1)
    level[at > last] = np.nan
    return level
