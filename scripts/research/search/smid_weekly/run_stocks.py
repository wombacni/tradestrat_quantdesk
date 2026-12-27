# ruff: noqa: E501
"""Screens of the stock rules, in the order of the plan. Variants are those of the plan, nothing else."""

import sys
import warnings

import numpy as np
from lib import Data, by_index, log, roll, screen
from signals import (
    beta,
    by_industry,
    flagged,
    large,
    past,
    residuals,
    spread_out,
    top,
    worst_days,
)

warnings.filterwarnings("ignore")
d = Data()
k = len(d.inds)
Y1 = d.days.get_loc("2017-01-03")          # first signal day of rules with a one-year look-back
H1 = d.days.get_loc("2016-07-01")          # of the rules with a short look-back
want = sys.argv[1:]
if want[0] == "index":                     # second pass over the same picks: by list, cheaper costs
    want, screen = want[1:], by_index      # noqa: F811


def sw06():
    lead = spread_out(by_industry(past(d, 5), large(d), d.ind, 5, k), d.ind)
    screen(d, "SW06", "a large firms' week, held 1 week", top(lead, d.ok), 1, H1)
    screen(d, "SW06", "b held 4 weeks", top(lead, d.ok), 4, H1)
    screen(d, "SW06", "c less the stock's own week, 1 week", top(lead - past(d, 5), d.ok), 1, H1)


def sw13():
    v = np.where(d.volume > 0, d.volume, np.nan)
    before = roll(v, 50, "mean", 40)
    shock = roll(v, 5, "mean", 4) / np.vstack([np.full((5, v.shape[1]), np.nan), before[:-5]])
    screen(d, "SW13", "a week's volume, 4 weeks", top(shock, d.ok), 4, H1)
    r = np.where(d.ok, past(d, 5), np.nan)
    lo, hi = np.nanquantile(r, 0.3, axis=1), np.nanquantile(r, 0.7, axis=1)
    quiet = d.ok & (r >= lo[:, None]) & (r <= hi[:, None])
    screen(d, "SW13", "b with a quiet price, 4 weeks", top(shock, quiet), 4, H1)
    import pandas as pd
    q = pd.DataFrame(v).rolling(49, min_periods=40).quantile(0.9).shift(1).to_numpy()
    screen(d, "SW13", "c day in the top tenth of 50, 4 weeks", flagged(d.ok & (v > q)), 4, H1)


def sw14():
    s = np.sign(d.raw)

    def smooth(n, skip):
        p = past(d, n, skip)
        up = np.vstack([np.full((skip, s.shape[1]), np.nan), roll(s, n, "mean", int(n * .9))[:len(s) - skip]])
        x = np.where(d.ok, p, np.nan)
        cut = np.nanquantile(x, 2 / 3, axis=1)
        return d.ok & (x >= cut[:, None]) & (x > 0), up

    a, up = smooth(231, 20)
    screen(d, "SW14", "a 12-1 winners, even path", top(up, a, 0.5), 4, Y1)
    b, up6 = smooth(121, 5)
    screen(d, "SW14", "b 6-month winners, even path", top(up6, b, 0.5), 4, Y1)
    screen(d, "SW14", "c 12-1 winners alone", flagged(a), 4, Y1)


def sw08():
    ok = d.ok & (d.price >= 10)

    def rel(n):
        p = past(d, n)
        return p - spread_out(by_industry(p, ok, d.ind, 5, k), d.ind)
    screen(d, "SW08", "a last week's losers, 1 week", top(-rel(5), ok), 1, H1)
    screen(d, "SW08", "b 4-week losers, 4 weeks", top(-rel(20), ok), 4, H1)
    v = roll(d.volume, 5)
    busy = v > 1.5 * np.vstack([np.full((5, v.shape[1]), np.nan), roll(d.volume, 50, "mean", 40)[:-5]])
    low = np.where(ok, rel(5), np.nan)
    cut = np.nanquantile(low, 0.2, axis=1)
    screen(d, "SW08", "c a on heavy volume", flagged(ok & busy & (low <= cut[:, None])), 1, H1)


def sw09():
    high = roll(d.level, 252, "max")
    near = d.close / high
    screen(d, "SW09", "a nearness, 4 weeks", top(near, d.ok), 4, Y1)
    new = roll((d.close >= high).astype(float), 5, "max") > 0
    screen(d, "SW09", "b new high in the last week, 4 weeks", flagged(d.ok & new), 4, Y1)
    rel = near - spread_out(by_industry(near, d.ok, d.ind, 5, k), d.ind)
    screen(d, "SW09", "c within industry, 4 weeks", top(rel, d.ok), 4, Y1)


def sw07():
    for v, n, h in (("a 4 weeks, held 4", 20, 4), ("b 26 weeks, held 4", 126, 4), ("c 1 week, held 1", 5, 1)):
        x = spread_out(by_industry(past(d, n), d.ok, d.ind, 5, k), d.ind)
        screen(d, "SW07", v, top(x, d.ok), h, H1)


def sw11():
    e = residuals(d)
    for v, n in (("a 13 weeks", 60), ("b 4 weeks", 20), ("c 26 weeks", 121)):
        s = roll(e, n, "sum", int(n * .9)) / roll(e, n, "std", int(n * .9))
        s = np.vstack([np.full((5, s.shape[1]), np.nan), s[:-5]])
        screen(d, "SW11", v, top(s, d.ok), 4, Y1)


def sw12():
    a, b, ma, mb = worst_days(d)
    bt = beta(d)
    screen(d, "SW12", "a plain return on the ten worst days", top(a, d.ok), 4, Y1)
    ra = a - bt * ma[:, None]
    screen(d, "SW12", "b after beta", top(ra, d.ok), 4, Y1)
    screen(d, "SW12", "c b less the same on other days", top(ra - (b - bt * mb[:, None]), d.ok), 4, Y1)


def sw16():
    """Gross only: best fifth by the mean return on this weekday over 52 weeks, held for that session."""
    import pandas as pd
    wd = d.days.weekday.to_numpy()
    out = []
    ix = []
    for w in range(5):
        rows = np.flatnonzero(wd == w)
        r = pd.DataFrame(d.raw[rows])
        s = r.rolling(50, min_periods=40).mean().shift(1).to_numpy()
        for i, t in enumerate(rows):
            if t < Y1 + 2:
                continue
            ok = d.ok[t - 2] & np.isfinite(s[i])         # bought at the close of t-1, decided on t-2
            c = np.flatnonzero(ok)
            if len(c) < 100:
                continue
            o = c[np.argsort(-s[i, c])][: len(c) // 5]
            out.append((d.ret[t, o].mean() - d.ret[t, c].mean()) * 1e4)
            ix.append(d.days[t])
    x = pd.Series(out, ix).sort_index()
    y = x.groupby(x.index.year).mean()
    log("SW16", "a same weekday, best fifth, one session", f"{x.index[0].date()} to {x.index[-1].date()}",
        f"gross {x.mean():+.1f} bp a day over the universe (t {x.mean() / x.std() * len(x) ** .5:.1f}); a round "
        f"trip costs about 30 bp; years " + " ".join(f"{a}:{b:+.1f}" for a, b in y.items()))


for name in [] if want == ["none"] else want:
    globals()[name]()
