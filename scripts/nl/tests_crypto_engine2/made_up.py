"""Made-up series: random walks, textbook drawings of every pattern, and drawings with one fault.

A drawing is a list of (bar, height in usual bar ranges); closes run on straight lines through it
with a little noise, every bar is about one usual range high. Before it lie 140 quiet bars, so that
the usual range is known.
"""

from __future__ import annotations

import numpy as np

from .detect2 import Series

U = 0.02                                                       # usual bar range of the drawn coin
LEAD = 140


def walk(n: int, seed: int, fat: bool = False) -> Series:
    """A random walk without drift, 24 steps a bar. ``fat``: volatility that comes in spells."""
    rng = np.random.default_rng(seed)
    vol = np.full(n, 0.01)
    if fat:
        x = np.zeros(n)
        for k in range(1, n):
            x[k] = 0.97 * x[k - 1] + 0.15 * rng.normal()
        vol = 0.01 * np.exp(x)
    step = rng.normal(0, 1, (n, 24)) * vol[:, None] / np.sqrt(24)
    path = np.cumsum(step.ravel()).reshape(n, 24)
    o = np.r_[0.0, path[:-1, -1]]
    volume = np.exp(rng.normal(0, 0.5, n))
    return Series.of(o, np.maximum(path.max(axis=1), o), np.minimum(path.min(axis=1), o),
                     path[:, -1], volume, logs=True)


def first(s: Series, n: int) -> Series:
    """The series as it stood after ``n`` bars, everything computed again."""
    return Series.of(*(np.array(x[:n]) for x in (s.open, s.high, s.low, s.close, s.volume)),
                     logs=True)


def other_future(s: Series, t: int) -> Series:
    """The same bars up to t, after it a crash with triple volume."""
    x = [np.array(v) for v in (s.open, s.high, s.low, s.close, s.volume)]
    for v in x[:4]:
        v[t + 1:] = v[t + 1:] * 3 - 0.5
    x[1][t + 1:], x[2][t + 1:] = (f(np.stack([v[t + 1:] for v in x[:4]]), axis=0)
                                  for f in (np.max, np.min))
    x[4][t + 1:] *= 3
    return Series.of(*x, logs=True)


def chart(points: list[tuple[float, float]], seed: int = 0, noise: float = 0.12,
          lead: int = LEAD, drift: float = 0.0) -> Series:
    """Bars along straight lines through the points; the lead ends where the drawing begins."""
    rng = np.random.default_rng(seed)
    k, v = (np.array(x, dtype=float) for x in zip(*points, strict=True))
    n = int(k[-1]) + 1
    c = np.interp(np.arange(n), k, v)
    before = v[0] + drift * np.arange(-lead, 0) + np.where(np.arange(lead) % 6 < 3, 0.3, -0.3)
    c = np.r_[before, c] + rng.normal(0, noise, lead + n)
    c[lead + n - 1] = v[-1]
    o = np.r_[c[0], c[:-1]]
    pad = np.maximum(1 - np.abs(c - o), 0.2) / 2
    volume = np.ones(len(c))
    volume[-1] = 2.0
    return Series.of(o * U, (np.maximum(o, c) + pad) * U, (np.minimum(o, c) - pad) * U, c * U,
                     volume, logs=True)


# as bottoms, broken upward; the twins are the same upside down
SHAPES = {
    "inverse_head_shoulders": [(0, 14), (24, 2), (32, 8), (43, -4), (54, 8), (62, 2), (71, 10)],
    "double_bottom": [(0, 15), (25, 0), (37, 8), (49, 0.2), (60, 10)],
    "triple_bottom": [(0, 15), (25, 0), (36, 7), (47, 0.3), (58, 7), (69, 0), (79, 9)],
    "ascending_triangle": [(0, -4), (15, 8), (24, 0), (33, 8), (41, 3), (48, 8), (54, 5), (59, 10)],
    "symmetrical_triangle": [(0, -4), (15, 10), (24, 0), (33, 8.5), (41, 1.8), (49, 7), (55, 3.4),
                             (62, 8.5)],
    "falling_wedge": [(0, 4), (12, 20), (22, 9.5), (31, 15.6), (40, 6.5), (48, 11.4), (55, 4.7),
                      (62, 9.5)],
    "channel_down": [(0, 6), (12, 20), (20, 12), (28, 17), (37, 8), (45, 13), (54, 4), (62, 9),
                     (69, 0.8), (77, 8)],
    "rectangle": [(0, -6), (14, 6), (22, 0), (30, 6), (38, 0), (46, 6), (54, 0), (62, 8)],
    "flag": [(0, 0), (8, 10), (12, 8), (15, 9.2), (19, 7), (22, 11)],
    "pennant": [(0, 0), (8, 14), (11, 9.5), (14, 13), (17, 10.4), (20, 12.4), (23, 10.9),
                (26, 11.8), (27, 11.5), (28, 14)],
    "cup": [(0, 0), (20, 16), (26, 10), (32, 7.4), (40, 6.4), (48, 6.6), (56, 8), (63, 11),
            (70, 16), (76, 13), (82, 17.5)],
    "rounding_bottom": [(0, 8), (10, 14), (16, 9), (24, 6), (32, 4.6), (40, 4.6), (48, 6),
                        (56, 9), (63, 15.5)],
}

# the audit's four main faults, and the condition that has to say so
FAULTS = {
    # a bigger swing beside the one the lines go through
    "swing skipped, head and shoulders": (
        [(0, 14), (24, 2), (32, 8), (43, -4), (49, 8), (54, -7), (59, 8), (66, 2), (74, 10)],
        "inverse_head_shoulders"),
    "swing skipped, double bottom": (
        [(0, 15), (14, -4), (20, 4), (25, 0), (37, 8), (49, 0.2), (60, 10)], "double_bottom"),
    # unlike shoulders or lows
    "unlike shoulders": (
        [(0, 14), (24, -1.5), (32, 8), (43, -4), (54, 8), (62, 5), (71, 10)],
        "inverse_head_shoulders"),
    "unlike lows": ([(0, 15), (25, 0), (37, 8), (49, 3), (60, 10)], "double_bottom"),
    # no move before it
    "no prior move, double bottom": (
        [(0, -14), (25, 0), (37, 8), (49, 0.2), (60, 10)], "double_bottom"),
    "no prior move, head and shoulders": (
        [(0, -14), (22, 4), (24, 2), (32, 8), (43, -4), (54, 8), (62, 2), (71, 10)],
        "inverse_head_shoulders"),
    # lines that nothing touches: the price crosses the shape once
    "lines not touched, wedge": (
        [(0, 4), (12, 20), (50, 3), (56, 6), (62, 9.5)], "falling_wedge"),
    "lines not touched, channel": (
        [(0, 6), (12, 20), (66, 0), (74, 7)], "channel_down"),
}


def drawn(kind: str, after: int = 0, seed: int = 0, turned: bool = False) -> Series:
    """A textbook drawing, broken on its last bars; ``after``: bars that follow, further up."""
    p = list(SHAPES[kind])
    if after:
        p.append((p[-1][0] + after, p[-1][1] + 0.1 * after))
    if turned:
        p = [(k, -v) for k, v in p]
    return chart(p, seed)
