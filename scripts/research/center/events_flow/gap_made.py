# ruff: noqa: E501, E731, B023
"""Made-up markets for `ef_gap_auction`: five years of 1,510 stocks at the size of the real test. Nothing here is a price of a real stock.

`market(seed, ...)` returns the market table the program works on. Built so that orders a day, share of fills, list-wide gaps and the error of the
daily lead come out near the counts of the plan (notes/events_flow-r01_power_plan.txt); the test prints both beside each other."""

import gap_common as g
import numpy as np
import pandas as pd

SIZES = {1: 515, 2: 400, 3: 595}
SEEN = {1: .84, 2: .52, 3: .43}                       # share of stocks with a trade before 9:27
TURN = {1: (2.2e8, .8), 2: (3.7e7, .7), 3: (1.2e7, .9)}
EX = (("NYSE", .53), ("NASDAQ", .35), ("unknown", .12))
BAD = {1: 70., 2: 160., 3: 160.}                      # spread of false NYSE openings, bp (data note, section 1, late days)


def calendar() -> pd.DatetimeIndex:
    d = pd.bdate_range(g.START, g.END)
    return d[~((d.month == 12) & (d.day >= 24)) & ~((d.month == 7) & (d.day <= 4)) & ~((d.month == 11) & (d.day >= 23) & (d.day <= 28))]


def market(seed: int, edge: float | str = 0., false_nyse: float = 0., usual_size: bool = False, false_nasdaq: float = 0., later_bad: float = 0., fall_after_gaps: float = 0.,
           swing: float = 1.0, days: int | None = None) -> pd.DataFrame:
    """edge: gain in bp planted on every order day in the direction of the order, or 'cost' = exactly its cost (net lead zero).
    false_nyse: share of NYSE order days whose official opening is wrong, with mean zero, and small beside the stock's usual one; usual_size: such
    prints have a normal size instead (nothing in the plan can see them). false_nasdaq: wrong prints on Nasdaq-100 names, the cross being right.
    later_bad: on so many of the order days that end badly for us a later minute is by far the largest (prices as before). fall_after_gaps: after a
    day on which a list opens lower as a whole, it falls on by so many ATR; swing: how much of the day's market move an order stock takes."""
    r = np.random.default_rng([g.CFG["seed"], seed])
    wrong = np.random.default_rng([g.CFG["seed"], seed, 1])               # false prints have draws of their own: the same seed without them is the same market
    D = calendar()[:days]
    nd, grp = len(D), np.repeat(list(SIZES), list(SIZES.values())).astype(np.int8)
    ns = len(grp)
    lex = r.choice([e for e, _ in EX], ns, p=[p for _, p in EX])
    ndx = (grp == 1) & (lex == "NASDAQ") & (r.random(ns) < .55)
    # state of the market: calm most of the time, three stormy stretches
    h = np.zeros(nd)
    e = r.normal(0, .12, nd)
    for i in range(1, nd):
        h[i] = .93 * h[i - 1] + e[i]
    storm = np.zeros(nd)
    for start, length, up in ((int(nd * .2), 12, .7), (int(nd * .62), 30, 1.2), (int(nd * .8), 10, .6)):
        storm[start:start + length] = up
    h = np.exp(h - .25 + storm)
    mg = .115 * h * r.standard_t(3, nd)                                    # the market's gap in ATR
    lg = {k: mg + .07 * h * r.normal(size=nd) for k in SIZES}
    md = .30 * h ** .8 * r.standard_t(5, nd) / 1.29                       # its move from open to close
    f = lambda sd: (r.standard_normal((nd, ns), dtype=np.float32) * np.float32(sd))
    fat = lambda sd, n: (r.standard_t(n, (nd, ns)) * sd).astype(np.float32)
    level = r.normal(np.log(.0235), .33, ns)
    atr = np.exp(level[None, :] + .35 * pd.Series(np.log(h)).ewm(span=14).mean().shift(1).fillna(0).to_numpy()[:, None] + f(.12))
    LG = np.stack([lg[k] for k in SIZES], 1)[:, grp - 1]
    ind = r.integers(0, 40, ns)                                           # forty industries: common gaps and common moves of the day
    news = LG + (.085 * h[:, None] ** .35 * r.standard_t(3, (nd, 40)))[:, ind] + fat(.082, 2.3) * (h[:, None] ** .35)
    seen = r.random((nd, ns)) < (np.array([SEEN[k] for k in grp])[None, :] * (.55 + .45 * np.minimum(np.abs(news) / .6, 1)))
    pre = news * 1.02 + f(.13) + .10 * np.sign(f(1)) * (r.random((nd, ns)) < .15)
    gap = .96 * news + f(.12) - .02
    last = np.exp(r.normal(np.log(62), .7, ns))[None, :] * np.exp(np.cumsum(f(.02), 0))
    last = np.maximum(np.round(last, 2), 3)
    turn = np.exp(np.array([np.log(TURN[k][0]) for k in grp]) + np.array([TURN[k][1] for k in grp]) * r.normal(size=ns))[None, :] * np.exp(f(.25))
    true = np.round(last * (1 + gap * atr), 2)
    far = pre * 1.0
    cost = g.cost_bp(g.CFG["costs"]["place_usd_of_the_claim"], turn)
    order = seen & (np.abs(far) >= g.SEEN)
    side = np.where(far < 0, 1, -1)
    idio = fat(.47, 5) * (1 + .60 * np.minimum(np.abs(gap) / .75, 1)) * (h[:, None] ** .25)
    move = md[:, None] * np.where(order, swing, 1.) + idio + (.42 * h[:, None] ** .25 * r.standard_normal((nd, 40)))[:, ind]
    if fall_after_gaps:
        for k in SIZES:
            low = lg[k] < -.5
            move[np.ix_(low, grp == k)] -= fall_after_gaps * np.where(order, swing, 1.)[np.ix_(low, grp == k)]
    move = move * atr
    plant = cost if edge == "cost" else float(edge)
    move = move + order * side * plant / g.BP
    part = .35 * move + f(.12) * atr
    # the opening print and its minutes
    usual = np.round(turn * .008 / last) + 100
    size = np.round(usual * np.exp(f(.4)))
    # the minute bars count a Nasdaq auction twice; how often a later minute is larger, and the print small beside it, as in notes/events_flow-r01_soundness.txt
    nas = (lex == "NASDAQ")[None, :]
    own = np.round(size * (np.where(nas, 2, 1) + np.exp(f(.7) - 1.6)))
    big = np.maximum(own, np.round(own * np.exp(f(1.) * np.where(nas, 1.39, 1.07) - np.where(nas, 1.83, .94))))
    lo2, hi2 = true * (1 - np.abs(f(.10)) * atr), true * (1 + np.abs(f(.10)) * atr)
    vwap = true * (1 + f(.05) * atr + .10 * part)
    opening = true.copy()
    err = wrong.standard_t(3, (nd, ns)) * np.array([BAD[k] for k in grp])[None, :] / 1.7 / g.BP
    was = np.zeros((nd, ns), bool)
    if false_nyse:
        was = (lex == "NYSE")[None, :] & (wrong.random((nd, ns)) < false_nyse)
        opening = np.where(was, np.round(true * (1 + err), 2), opening)
        little = np.maximum(np.round(usual * np.exp(wrong.uniform(np.log(.005), np.log(.2), (nd, ns)))), 1)
        if not usual_size:
            size = np.where(was, little, size)
            own = np.where(was, np.round(size * 4) + 1, own)                  # a busy first minute; the auction itself minutes later
            big = np.where(was, np.maximum(big, own * 5), big)
        lo2, hi2 = np.where(was, np.minimum(lo2, opening), lo2), np.where(was, np.maximum(hi2, opening), hi2)
    odd = r.random((nd, ns)) < .005                                       # days on which the independent source differs a little by itself
    cross = np.where(odd, np.round(true * (1 + 1e-3 * r.standard_normal((nd, ns))), 2), true)
    if false_nasdaq:
        was |= ndx[None, :] & (wrong.random((nd, ns)) < false_nasdaq)
        opening = np.where(was & ndx[None, :], np.round(true * (1 + err), 2), opening)
        lo2, hi2 = np.minimum(lo2, opening), np.maximum(hi2, opening)
    if later_bad:
        bad = order & (side * move < -.8 * atr) & (wrong.random((nd, ns)) < later_bad)
        big = np.where(bad, own * 12, big)
    close = np.round(true * (1 + move), 2)
    n = nd * ns
    di, li = np.repeat(np.arange(nd), ns), np.tile(np.arange(ns), nd)
    names = np.array([f"{g.BLD['made_prefix']}{i:04d}" for i in range(ns)])
    flat = lambda a, t=np.float64: np.asarray(a, t).reshape(n)
    no, zero = np.zeros(n, bool), np.zeros(n)
    x = pd.DataFrame({
        "date": D[di], "label": pd.Categorical.from_codes(li, names), "grp": grp[li], "ndx": ndx[li], "days_old": np.ones(n, np.int8), "last": flat(last), "div": zero,
        "atr": flat(atr), "turn": flat(turn), "event": no, "false_window": no, "early": no, "rule201": r.random(n) < .002,
        "pre_927": flat(np.where(seen, last * (1 + pre * atr), np.nan)), "age_927": flat(np.where(seen, r.exponential(18, (nd, ns)), np.nan)),
        "pre_920": flat(np.where(seen, last * (1 + (pre + f(.05)) * atr), np.nan)), "age_920": flat(np.where(seen, r.exponential(18, (nd, ns)), np.nan)),
        "res_known": r.random(n) < .012, "other_8k": r.random(n) < .02, "lex": pd.Categorical.from_codes(pd.Categorical(lex).codes[li], pd.Categorical(lex).categories),
        "open": flat(opening), "o_min": np.full(n, 570), "o_size": flat(size), "usual": flat(usual), "own_vol": flat(own), "big_vol": flat(big), "big_own": flat(own >= big, bool), "lo2": flat(lo2), "hi2": flat(hi2),
        "vwap": flat(vwap), "second": flat(np.round(true * (1 + part), 2)), "close": flat(close), "exit": flat(close), "exit_late": no,
        "raw_before": flat(last), "no_data": no, "end_left": np.full(n, np.inf), "end_reason": pd.Categorical.from_codes(np.zeros(n, np.int8), ["none"]),
        "raw_open": flat(opening), "raw_close": flat(close), "p_gap": flat(true / last - 1), "apart_before": zero,
        "cross": flat(np.where(ndx[None, :] & (D >= pd.Timestamp(g.BLD["cross_from"]))[:, None], cross, np.nan)), "res_late": r.random(n) < .001, "true": flat(true), "was_false": flat(was, bool)})
    return x


def noise(x: pd.DataFrame, seed: int, known: list[str]) -> pd.DataFrame:
    """Everything that is not known at 9:27 replaced by noise."""
    r = np.random.default_rng(seed)
    q = x.copy()
    for c in q.columns:
        if c not in known:
            q[c] = r.permutation(r.random(len(q)) < .5) if q[c].dtype == bool else r.normal(100, 50, len(q))
    return q
