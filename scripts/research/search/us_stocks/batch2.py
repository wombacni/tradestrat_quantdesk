"""Second round, written after the first (so: chosen with sight of it). Usage: batch2.py S L L05

US12 b: R&D / market value among companies with positive operating cash flow; c: ranked within
sector. US22 a: cash profit, low accruals and R&D / market value in one sector-neutral score;
b: the same without R&D. US23 a: barbell, half the calmest within sector (US16), half US12 b;
b: half US16, half US02 a. US24 a: plain momentum held only as large as its own active risk allows
(4% a year over 126 days), the rest in the equal-weight universe; b: the same mix fixed at the
average share of a. Price-only rules again from 2005 on the large companies (L05).
"""

from __future__ import annotations

import sys
import warnings

import numpy as np
import pandas as pd
from engine import Sample, base_line, mean_of, screen
from signals import Signals

warnings.filterwarnings("ignore")

for tag in sys.argv[1:]:
    s = Sample(tag)
    base_line(s)
    g = Signals(s)
    w, ok = g.w, s.ok
    only = lambda x: np.where(ok, x, np.nan)                                    # noqa: E731
    calm = s.top(-w(s.vol))
    if tag != "L05":
        cash = s.f("operating_cash_flow_now") > 0
        rich = np.where(ok & cash, g.rdm, np.nan)
        inno = s.top(rich)
        screen(s, "US12", "b", inno)
        screen(s, "US12", "c", s.top(w(g.rdm)))
        rd_rank = np.nan_to_num(w(g.rdm), nan=0.0)      # no R&D is the lowest place
        screen(s, "US22", "a", s.top(mean_of(w(g.cbop), w(g.accr), rd_rank, least=3)))
        screen(s, "US22", "b", s.top(mean_of(w(g.cbop), w(g.accr), least=2)))
        screen(s, "US23", "a", [(a + b) / 2 for a, b in zip(calm, inno, strict=True)])
        prof = s.top(w(g.cbop))
        screen(s, "US23", "b", [(a + b) / 2 for a, b in zip(calm, prof, strict=True)])
    else:
        screen(s, "US16", "a", calm)
        screen(s, "US06", "a", s.top(g.residual()))
        screen(s, "US06", "b", s.top(only(g.mom)))
        screen(s, "US14", "a", s.top(np.where((g.vol_rank <= 0.5) & ok, g.mom, np.nan)))
    mom = s.top(only(g.mom))
    act = (s.run(mom)["r"] - s.bench).reindex(s.days)
    risk = (act.rolling(126, min_periods=100).std() * 252 ** 0.5).to_numpy()[s.rows]
    share = np.clip(0.04 / risk, 0, 1)
    share = np.where(np.isfinite(share), share, np.nanmean(share[:24]) if tag == "S" else 0.4)
    even = s.equal(ok)
    screen(s, "US24", "a", [x * k + e * (1 - k) for x, e, k in zip(mom, even, share, strict=True)],
           f"momentum share {share.mean():.0%}")
    k = share.mean()
    screen(s, "US24", "b", [x * k + e * (1 - k) for x, e in zip(mom, even, strict=True)])
