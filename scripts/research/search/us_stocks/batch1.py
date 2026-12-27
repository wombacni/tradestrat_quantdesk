# ruff: noqa: B023
"""First screens, variants as fixed in areas/us_stocks.md. Usage: batch1.py S L"""

from __future__ import annotations

import sys
import warnings

import numpy as np
import pandas as pd
from engine import Sample, base_line, mean_of, rank, screen
from signals import Signals

warnings.filterwarnings("ignore")

for tag in sys.argv[1:]:
    s = Sample(tag)
    base_line(s)
    g = Signals(s)
    w, ok = g.w, s.ok
    only = lambda x: np.where(ok, x, np.nan)                                    # noqa: E731
    calm = g.vol_rank <= 0.5

    def go(idea, variant, weights, note="", s=s):
        return screen(s, idea, variant, weights, note)

    go("US01", "a", s.top(mean_of(rank(np.where(calm, g.payout, np.nan)),
                                  rank(np.where(calm & ok, g.mom, np.nan)), least=2), mask=calm))
    calm_sec = w(s.vol) <= 0.5
    go("US01", "b", s.top(mean_of(w(np.where(calm_sec, g.payout, np.nan)),
                                  w(np.where(calm_sec, g.mom, np.nan)), least=2), mask=calm_sec))
    go("US16", "a", s.top(-w(s.vol)))
    go("US02", "a", s.top(w(g.cbop)))
    go("US02", "b", s.top(w(g.gp)))
    go("US03", "a", s.top(only(g.payout)))
    go("US03", "b", s.top(only(g.shrink)))
    go("US05", "a", s.top(mean_of(g.quality, g.value, w(g.mom), least=3)))
    go("US05", "b", s.top(mean_of(g.quality, g.value, least=2)))
    go("US06", "a", s.top(g.residual()))
    go("US06", "b", s.top(only(g.mom)))
    go("US07", "a", s.top(g.fmom))
    go("US07", "b", s.top(mean_of(g.fmom, w(g.mom), least=2)))
    go("US10", "a", s.top(g.value))
    cheap = rank(only(g.value)) >= 2 / 3
    go("US10", "b", s.top(np.where(cheap, g.fscore + rank(only(g.value)), np.nan)))
    go("US11", "a", s.top(w(g.accr)))
    go("US11", "b", s.top(w(g.growth)))
    go("US12", "a", s.top(only(g.rdm)))
    # junk flags
    low = lambda x: np.nan_to_num(w(x), nan=0.5) <= 0.2                          # noqa: E731
    flags = sum(low(x).astype(int) for x in (g.shrink, g.growth, g.accr, g.cbop, g.mom, -s.vol))
    clean = ok & (flags < 2)
    go("US04", "a", s.equal(clean), f"wide, keeps {clean.sum() / ok.sum():.0%}")
    go("US04", "b", s.top(np.where(clean, s.dv63[s.rows], np.nan), n=50, keep=75))
    # momentum with protection
    go("US14", "a", s.top(np.where(calm & ok, g.mom, np.nan)))
    ew = (1 + pd.Series(np.nanmean(np.where(s.member, s.ret, np.nan), axis=1)).fillna(0)).cumprod()
    on = (ew > ew.rolling(200, min_periods=150).mean()).to_numpy()[s.rows]
    plain = s.top(only(g.mom))
    go("US14", "b", [x * o for x, o in zip(plain, on, strict=True)], f"invested {on.mean():.0%}")
    go("US14", "c", s.top(np.where((w(g.cbop) >= 0.5) & ok, g.mom, np.nan)))
    small = rank(only(s.mcap)) <= 1 / 3
    if tag == "S":
        go("US17", "a", s.top(np.where(small & (g.cbop > 0), w(g.cbop), np.nan)))
    bought = g.insiders("bought") / s.mcap
    go("US08", "b", s.top(np.where(ok & (bought > 0), bought, np.nan)))
    go("US18", "a", s.equal(ok & (g.shrink > 0.01) & (g.insiders("buyers") >= 1)))
    if tag == "S":
        for v, c in (("a", "breadth"), ("b", "net_new")):
            go("US09", v, s.top(only(g.holders(c))))
