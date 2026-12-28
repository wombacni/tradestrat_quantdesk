# ruff: noqa: E501
"""Family 6: change points. Has the drift of the market changed, and since when?"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.special import gammaln, stdtr

from .common import by_odds, result, scaled


def cusum_limit(k, arl) -> float:
    """Limit of a one-sided CUSUM with allowance k for a mean time of `arl` days to a false alarm

    on standard normal days without drift (Siegmund's approximation).
    """

    def gap(h):
        b = 2 * k * (h + 1.166)
        return (np.exp(b) - b - 1) / (2 * k**2) - arl

    return brentq(gap, 1e-6, 500)


def _two_sided(x, k, h, centre):
    """Out at a downward alarm, back at an upward one; both sums start again after an alarm.

    `centre` (Page-Hinkley): the days are measured from their own mean since the last alarm, if that
    mean agrees with the present position, so that a fading trend is noticed sooner.
    """
    s = np.ones(len(x))
    cur, up, down, total, n = 1.0, 0.0, 0.0, 0.0, 0
    for i, v in enumerate(x):
        if centre:
            n += 1
            total += v
            v -= max(total / n, 0.0) if cur else min(total / n, 0.0)
        up, down = max(0.0, up + v - k), max(0.0, down - v - k)
        if down > h:
            cur, up, down, total, n = 0.0, 0.0, 0.0, 0.0, 0
        elif up > h:
            cur, up, down, total, n = 1.0, 0.0, 0.0, 0.0, 0
        s[i] = cur
    return s


def cusum(d, shift=0.2, arl=504, vol=60):
    h = cusum_limit(shift / 2, arl)
    s = _two_sided(scaled(d, vol).to_numpy(), shift / 2, h, False)
    return result(pd.Series(s, d.index))


def page_hinkley(d, shift=0.2, arl=504, vol=60):
    h = cusum_limit(shift / 2, arl)
    s = _two_sided(scaled(d, vol).to_numpy(), shift / 2, h, True)
    return result(pd.Series(s, d.index))


def bocpd_up(x, hazard=250, longest=1000) -> np.ndarray:
    """P(mean of the present stretch > 0) under Bayesian online change-point detection.

    Normal days with unknown mean and variance; prior: mean 0 with the weight of one day, variance 1.
    """
    n = len(x)
    r = np.arange(longest + 1)
    a = 1.0 + r / 2
    kap = 1.0 + r
    const = gammaln(a + 0.5) - gammaln(a) - 0.5 * np.log(np.pi)
    haz = 1.0 / hazard
    p = np.array([1.0])
    m, b = np.array([0.0]), np.array([1.0])
    out = np.empty(n)
    for t in range(n):
        k = len(p)
        ka, al = kap[:k], a[:k]
        w = 2 * b * (ka + 1) / ka  # 2 alpha times the squared scale of the predictive t
        e = x[t] - m
        lp = const[:k] - 0.5 * np.log(w) - (al + 0.5) * np.log1p(e * e / w)
        g = p * np.exp(lp - lp.max())
        new = np.empty(k + 1)
        new[1:] = g * (1 - haz)
        new[0] = g.sum() * haz
        m2 = np.empty(k + 1)
        b2 = np.empty(k + 1)
        m2[0], b2[0] = 0.0, 1.0
        m2[1:] = m + e / (ka + 1)
        b2[1:] = b + 0.5 * ka * e * e / (ka + 1)
        if k == longest + 1:  # the two longest stretches are kept as one
            new[-2] += new[-1]
            new, m2, b2 = new[:-1], m2[:-1], b2[:-1]
        p = new / new.sum()
        m, b = m2, b2
        q = len(p)
        out[t] = p @ stdtr(2 * a[:q], m * np.sqrt(kap[:q] * a[:q] / b))
    return out


def bocpd(d, hazard=250, longest=1000, vol=60, out=0.30, back=0.50):
    p = pd.Series(bocpd_up(scaled(d, vol).to_numpy(), hazard, int(longest)), d.index)
    return result(by_odds(p, out, back), p)
