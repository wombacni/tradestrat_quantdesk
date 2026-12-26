"""US32, momentum inside sound companies, written after round four: a: 12-1 momentum among the calm
and more cash-profitable half (both within sector); b: mean rank of cash profit and momentum among
the calm half."""

from __future__ import annotations

import warnings

import numpy as np
from engine import Sample, mean_of, screen
from signals import Signals

warnings.filterwarnings("ignore")


def score(s):
    g = Signals(s)
    calm = g.w(s.vol) <= 0.5
    c = g.w(g.cbop)
    return (np.where(calm & (c >= 0.5) & s.ok, g.mom, np.nan),
            np.where(calm, mean_of(c, g.w(g.mom), least=2), np.nan), np.where(calm, c, np.nan))


if __name__ == "__main__":
    for tag in ("L", "S", "R"):
        s = Sample(tag)
        a, b, _ = score(s)
        screen(s, "US32", "a", s.top(a))
        screen(s, "US32", "b", s.top(b))
