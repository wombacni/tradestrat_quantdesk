"""The same rules on a third set of companies: Russell 2000 members outside the S&P 1500 (R), where
fewer institutions look. No new variant; the list was fixed before the run."""

from __future__ import annotations

import warnings

import numpy as np
from engine import Sample, base_line, rank, screen
from signals import Signals, zero

warnings.filterwarnings("ignore")
s = Sample("R")
base_line(s)
g = Signals(s)
w, ok, f = g.w, s.ok, s.f
only = lambda x: np.where(ok, x, np.nan)                                        # noqa: E731
calm, prof = s.top(-w(s.vol)), s.top(w(g.cbop))
screen(s, "US16", "a", calm)
screen(s, "US02", "a", prof)
screen(s, "US23", "b", [(a + b) / 2 for a, b in zip(calm, prof, strict=True)])
screen(s, "US23", "c", s.top(np.where(w(s.vol) <= 0.5, w(g.cbop), np.nan)))
screen(s, "US12", "b", s.top(np.where(ok & (f("operating_cash_flow_now") > 0), g.rdm, np.nan)))
screen(s, "US03", "a", s.top(only(g.payout)))
screen(s, "US03", "b", s.top(only(g.shrink)))
screen(s, "US11", "a", s.top(w(g.accr)))
screen(s, "US10", "a", s.top(g.value))
screen(s, "US06", "b", s.top(only(g.mom)))
low = lambda x: np.nan_to_num(w(x), nan=0.5) <= 0.2                              # noqa: E731
flags = sum(low(x).astype(int) for x in (g.shrink, g.growth, g.accr, g.cbop, g.mom, -s.vol))
screen(s, "US04", "a", s.equal(ok & (flags < 2)), "wide")
debt = zero(f("short_term_debt_now")) + zero(f("long_term_debt_now"))
cash = zero(f("cash_and_equivalents_now")) + zero(f("short_term_investments_now"))
net = np.where(~g.fin & (f("operating_cash_flow_now") > 0), (cash - debt) / s.mcap, np.nan)
screen(s, "US29", "b", s.top(w(net)), "within sector")
q = rank(only(g.cbop))
for k in range(5):
    r = s.run(s.equal((q > k / 5) & (q <= (k + 1) / 5)), free=True)["r"]
    print("cash profit fifth", k + 1, f"{r.mean() * 252:.1%} vol {r.std() * 252 ** .5:.0%}")
