# ruff: noqa: E501
"""events_flow-r08: finds trading pauses of single shares in one-minute bars. Definition: round page events_flow-r08, written before the count.

`holes(day)` looks at one share on one day. Nothing after the reopening bar's opening price and volume is returned."""

import numpy as np
import pandas as pd

OPEN, CLOSE = 570, 960
CUTBACK = pd.Timestamp("2020-02-24")                     # Amendment 18: the doubling after the opening ended (Cboe FAQ of 21 Feb 2020)
WIDE = {pd.Timestamp("2020-03-09"): 574, pd.Timestamp("2020-03-12"): 575, pd.Timestamp("2020-03-16"): 570, pd.Timestamp("2020-03-18"): 776}   # market-wide halts, minute they began
SHARE, MIN_EMPTY = .7, 4


def double(date, minute):
    """Is the band doubled in this minute (Tier 1, over 3 dollars)?"""
    return bool((minute < 585 and date < CUTBACK) or minute >= 935)


def reference(m, vw, op, i, start):
    """Mean of the five minutes before bar i, not reaching back over the last reopening (bar `start`); without any, the opening price of bar i."""
    j = i - 1
    v = []
    while j >= start and m[j] >= m[i] - 5:
        v.append(vw[j])
        j -= 1
    return float(np.mean(v)) if v else float(op[i])


def moves(m, op, hi, lo, vw):
    """For every bar: lowest and highest price of this and the last minute against the reference of this minute; reference starts anew after every hole of four or more."""
    n = len(m)
    dn, up, start = np.zeros(n), np.zeros(n), 0
    for i in range(n):
        if i and m[i] - m[i - 1] - 1 >= MIN_EMPTY:
            start = i
        r = reference(m, vw, op, i, start)
        k = i - 1 if i > start and m[i - 1] == m[i] - 1 else i
        dn[i], up[i] = min(lo[k:i + 1]) / r - 1, max(hi[k:i + 1]) / r - 1
    return dn, up


def holes(date, m, op, hi, lo, cl, vo, vw, end=CLOSE, least=1):
    """All holes with at least `least` empty minutes of one share on one day. m: minutes since midnight with a trade, ascending, regular session only."""
    m = np.asarray(m, int)
    if len(m) < 3:
        return []
    e = np.diff(m) - 1
    big = e >= MIN_EMPTY
    if not (e >= least).any():
        return []
    dn, up = moves(m, op, hi, lo, vw)
    lively = len(m) / (end - OPEN - e[big].sum())
    out = []
    for i in np.flatnonzero(e >= least):
        lo10 = max(OPEN, m[i] - 9)
        prev = np.flatnonzero(big[:i])
        if len(prev):
            lo10 = max(lo10, m[prev[-1] + 1])             # minutes of an earlier pause do not count as quiet
        near = ((m >= lo10) & (m <= m[i])).sum()
        band = .10 if double(date, m[i]) else .05
        side = -1 if -dn[i] >= up[i] else 1
        out.append(dict(date=date, a=int(m[i]), b=int(m[i + 1]), empty=int(e[i]), lively=lively, quiet=int(m[i] - lo10 + 1 - near), dn=dn[i], up=up[i], side=side, band=band,
                        last=float(cl[i]), re_open=float(op[i + 1]), re_vol=int(vo[i + 1]), med_vol=float(np.median(vo)), nth=int(big[:i].sum()) + 1))
    return out


def market_wide(date, a, b):
    """Does the hole belong to one of the four market-wide halts?"""
    t = WIDE.get(pd.Timestamp(date))
    return t is not None and a <= t + 1 and b > t + 1


def is_pause(h, share=SHARE, band=None):
    """The rule of the round page, on a dict or a row of the table."""
    size = -h["dn"] if h["side"] < 0 else h["up"]
    return (4 <= h["empty"] <= 29 and h["lively"] >= .9 and h["quiet"] <= 1 and size >= share * (band or h["band"]) and not market_wide(h["date"], h["a"], h["b"]) and h["b"] < 950)
