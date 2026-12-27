# ruff: noqa: B023
"""Third round, variants fixed here before the run. Usage: batch3.py S L

US23 c: one book instead of two: the 40 most cash-profitable of the calm half (both within sector).
US26 low turnover (liquidity premium): a: lowest dollar volume / market value within sector;
     b: the smallest fifth by market value.
US27 good companies on sale: a: weakest third of its sector over three years (L; two years in S) and
     cash profit in the better half, ranked by cash profit; b: 30% or more below the 52-week high,
     ranked by cash profit.
US28 steady earners: a: cash profit high and steady over 36 month-ends (mean rank of both).
US29 net cash: a: (cash and short-term investments less debt) / market value among cash earners.
US30 paying down debt: a: cheap third, more indebted half, ranked by debt repaid in a year / market
     value.
US19 January rebound: a: at the last November session the 40 worst of the year with price at least
     5 dollars, bought the next session, held to the end of January; the universe otherwise.
"""

from __future__ import annotations

import sys
import warnings

import numpy as np
from engine import Sample, base_line, mean_of, rank, screen
from signals import Signals, zero

warnings.filterwarnings("ignore")


def lag_rows(x, n):
    out = np.full_like(x, np.nan)
    out[n:] = x[:-n]
    return out


for tag in sys.argv[1:]:
    s = Sample(tag)
    base_line(s)
    g = Signals(s)
    w, ok, f = g.w, s.ok, s.f
    only = lambda x: np.where(ok, x, np.nan)                                    # noqa: E731
    if tag != "L05":
        screen(s, "US23", "c", s.top(np.where(w(s.vol) <= 0.5, w(g.cbop), np.nan)))
        turn = s.dv63[s.rows] / s.mcap
        screen(s, "US26", "a", s.top(-w(turn)))
        screen(s, "US26", "b", s.equal(ok & (rank(only(s.mcap)) <= 0.2)), "wide")
        years = 3 if tag == "L" else 2
        long = s.past(252 * years, 0)
        screen(s, "US27", "a", s.top(np.where((w(long) <= 1 / 3) & (w(g.cbop) >= 0.5),
                                              w(g.cbop), np.nan)), f"{years} years")
        high = np.stack([np.nanmax(s.filled[max(t - 251, 0):t + 1], axis=0) for t in s.rows])
        off = s.filled[s.rows] / high - 1
        screen(s, "US27", "b", s.top(np.where(ok & (off <= -0.3), w(g.cbop), np.nan)))
        # steadiness: the company's own month-end history of cash profit, as known then
        t = g.cbop
        n = np.stack([np.isfinite(t[max(i - 35, 0):i + 1]).sum(0) for i in range(len(t))])
        sd = np.stack([np.nanstd(t[max(i - 35, 0):i + 1], axis=0) for i in range(len(t))])
        sd = np.where(n >= 12, sd, np.nan)
        screen(s, "US28", "a", s.top(mean_of(w(g.cbop), -w(sd), least=2)), "first year thin")
        debt = zero(f("short_term_debt_now")) + zero(f("long_term_debt_now"))
        debt0 = zero(f("short_term_debt_ago")) + zero(f("long_term_debt_ago"))
        cash = zero(f("cash_and_equivalents_now")) + zero(f("short_term_investments_now"))
        net = np.where(~g.fin & (f("operating_cash_flow_now") > 0), (cash - debt) / s.mcap, np.nan)
        screen(s, "US29", "a", s.top(only(net)))
        lev = np.where(~g.fin, debt / s.mcap, np.nan)
        cheap = rank(only(g.value)) >= 2 / 3
        repay = np.where(cheap & (rank(only(lev)) >= 0.5), (debt0 - debt) / s.mcap, np.nan)
        screen(s, "US30", "a", s.top(np.where(repay > 0, repay, np.nan)))
    ytd = s.past(231, 0)
    even = s.equal(ok)
    nov = s.top(-only(ytd), n=40, keep=40)
    books, held = [], None
    for i, d in enumerate(s.dates):
        if d.month == 11:
            held = nov[i]
        books.append(held if d.month in (11, 12) and held is not None else even[i])
    screen(s, "US19", "a", books, "tax-loss losers December and January, universe otherwise")
