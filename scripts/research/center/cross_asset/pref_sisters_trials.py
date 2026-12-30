# ruff: noqa: E501
"""Trials of pref_sisters.py on made-up lines with known answers, before any real price.

    python pref_sisters_trials.py
"""
from __future__ import annotations

import copy

import numpy as np
import pandas as pd
from pref_sisters import CFG, Fund, lead, lists, month_ends, monthly, prepare, run_a, run_b

CAL = pd.bdate_range("2014-01-01", "2018-12-31")
BIG, SMALL = CFG["costs"]["half_spread_big"], CFG["costs"]["half_spread_small"]


def row(day: str) -> int:
    return int(CAL.searchsorted(pd.Timestamp(day)))


def rawline(price: np.ndarray, usd: float = 1e6, a: int = 0, b: int | None = None, wide: float = 0.0) -> pd.DataFrame:
    x = pd.DataFrame({"close": price, "closeunadj": price, "high": price * (1 + wide), "low": price * (1 - wide), "volume": usd / price}, CAL)
    return x.iloc[a:b]


def pays(days=None, amount: float = .4) -> pd.DataFrame:
    days = days if days is not None else [d for d in CAL if d.month in (2, 5, 8, 11) and d.day in (15, 16, 17)]
    q = pd.Series(days, days).groupby([pd.DatetimeIndex(days).year, pd.DatetimeIndex(days).month]).first()
    return pd.DataFrame({"date": pd.DatetimeIndex(q.to_numpy()), "value": amount})


def build(lines: dict, issuer: dict, div: dict | None = None, use: str = "last"):
    dv = {n: pays() for n in lines}
    dv.update(div or {})
    return prepare(lines, dv, issuer, CAL, CFG, use)


def say(ok: bool, text: str) -> None:
    print(("ok    " if ok else "WRONG ") + text)
    if not ok:
        raise SystemExit("a trial failed")


def one_gap() -> None:
    k = row("2016-03-07")
    a, b = np.full(len(CAL), 25.0), np.full(len(CAL), 25.0)
    b[k:k + 10] = 24.0
    # held first: a (made a hair cheaper at the start by a small step up of b before the first list)
    d = build({"a": rawline(a), "b": rawline(b)}, {"a": 1, "b": 1})
    r0, r1 = run_a(d, CFG, 0.0), run_a(d, CFG, 1.0)
    f = [u for u in r1.log if u[4] == "free"]
    m = monthly(r0, d)
    # base of March: nothing moved before but the dividends, so the stake is 1 on both sides
    want = 25 / 24 - 1
    got = m.book["2016-03"] - m.yard["2016-03"]
    say(len(f) == 1 and f[0][0] == k + 2, f"gap of 4% back after ten sessions: one change, signal on sessions 1 and 2 of the gap, filled on the third ({len(f)} change)")
    say(abs(got - want) < 1e-12, f"lead before costs of that month {100 * got:.4f}%, by hand 25/24 - 1 = {100 * want:.4f}%; all four years {4 * lead(r0, d):.3f} points")
    m1 = monthly(r1, d)
    c = r1.cost[0, k + 2].sum() / (r1.nav[0, k + 1] / r1.base[0, k + 2])
    say(abs(c - (1 - (1 - BIG) / (1 + BIG))) < 1e-12, f"cost of the change {100 * c:.4f}%, by hand 1 - (1 - .0017)/(1 + .0017)")
    say(m1.book["2016-03"] < m.book["2016-03"], "with costs less than without")
    # stretched form on the same gap: score of b is -4% less the mean's part
    pff = Fund(np.ones(len(CAL)), np.zeros(len(CAL)), np.zeros(len(CAL)))
    q = run_b(d, pff, np.zeros(len(CAL)), CFG)
    e = q["cases"].iloc[0]
    by_hand = (1 - BIG) / (1 + BIG) * 25 / 24 - 1 - (1 / (1 + BIG)) * 2 * BIG - (1 / (1 + BIG)) * .01 / 252 * (e.out - e["in"])
    say(len(q["cases"]) == 1 and e["in"] == k + 2 and e.out == k + 11 and e.why == "gap", f"(b): one case, in on session 3, out the session after the gap closed ({e.why})")
    say(abs(e.before - want) < 1e-12 and abs(e.after - by_hand) < 1e-12, f"(b): gain before costs {100 * e.before:.3f}%, after spread, PFF's spread and fee {100 * e.after:.3f}%, by hand {100 * by_hand:.3f}%")
    say(abs(q["nav"][-1] - 1 - e.after / 20) < 1e-12, "(b): the book gained a twentieth of it")


def pay_out(move: np.ndarray, start: float = 25.0) -> np.ndarray:
    """Price that falls by the dividend on its day. Without that the cheaper line has the higher yield for nothing."""
    x, due = np.empty(len(move)), set(CAL.get_indexer(pays().date))
    p = start
    for t, m in enumerate(move):
        p = p * m - (.4 if t in due else 0)
        x[t] = p
    return x


def wander() -> None:
    raw, net, paid, n_free = [], [], [], []
    for seed in range(36):
        rng = np.random.default_rng(seed)
        lines, iss = {}, {}
        for i in range(60):
            both = rng.normal(0, .003, len(CAL))
            for j in range(3):
                n = f"{i}_{j}"
                x = pay_out(np.exp(both + rng.normal(0, .0045, len(CAL)) - .5 * (.003 ** 2 + .0045 ** 2)))
                lines[n], iss[n] = rawline(x), i          # no clip: a held-down price would come back
        d = build(lines, iss)
        r0, r1 = run_a(d, CFG, 0.0), run_a(d, CFG, 1.0)
        raw.append(lead(r0, d))
        net.append(lead(r1, d))
        paid.append(100 * (r1.cost[0].sum() - r1.cost[1].sum()) / 4)
        n_free.append(sum(u[4] == "free" for u in r1.log) / 60 / 4)
    raw, net, paid = map(np.array, (raw, net, paid))
    se = raw.std(ddof=1) / np.sqrt(len(raw))
    say(abs(raw.mean()) < 2 * se, f"gaps that wander, 36 markets of 60 issuers: lead before costs {raw.mean():+.2f} points a year, error {se:.2f}; {np.mean(n_free):.1f} changes a year an issuer")
    say(np.abs(net - (raw - paid)).max() < .06, f"after costs {net.mean():+.2f} = before less the costs of the book over the yardstick's ({paid.mean():.2f}); largest difference {np.abs(net - (raw - paid)).max():.3f}")


def market(seed: int, issuers: int = 25):
    rng = np.random.default_rng(seed)
    lines, iss = {}, {}
    for i in range(issuers):
        both = rng.normal(0, .003, len(CAL))
        for j in range(3):
            e, g = rng.normal(0, .008, len(CAL)), np.zeros(len(CAL))
            for t in range(1, len(CAL)):
                g[t] = .93 * g[t - 1] + e[t]
            n = f"{i}_{j}"
            a, b = (0, None) if j else (0, int(rng.integers(500, len(CAL))))
            lines[n], iss[n] = rawline(25 * np.exp(np.cumsum(both) + g), usd=float(np.exp(rng.normal(12.6, .8))), a=a, b=b, wide=.003), i
    return lines, iss


def no_peek() -> None:
    lines, iss = market(5)
    d = build(lines, iss)
    pff = Fund(np.ones(len(CAL)), np.zeros(len(CAL)), np.zeros(len(CAL)))
    r, q = run_a(d, CFG, hard=True), run_b(d, pff, np.zeros(len(CAL)), CFG)
    rng = np.random.default_rng(1)
    same = n = 0
    for cut in [row(x) for x in ("2015-03-31", "2015-08-12", "2016-02-29", "2016-11-10", "2017-06-29", "2018-05-04")]:
        new = {}
        for k, x in lines.items():
            y = x.copy()
            z = np.exp(np.cumsum(rng.normal(0, .02, len(y)))) * (y.index >= CAL[cut]) + (y.index < CAL[cut])
            for c in ("close", "closeunadj", "high", "low"):
                y[c] = np.clip(y[c] * z, 5, 60)
            y["volume"] *= np.where(y.index >= CAL[cut], rng.uniform(.1, 5, len(y)), 1)
            new[k] = y
        e = build(new, iss)
        r2, q2 = run_a(e, CFG, hard=True), run_b(e, pff, np.zeros(len(CAL)), CFG)
        a, b = ([u for u in x.log if u[0] <= cut and u[4] != "ended"] for x in (r, r2))
        c1, c2 = ({(int(u["in"]), int(u.i), round(u.gap, 9)) for _, u in x["cases"].iterrows() if u["in"] <= cut and u["out"] <= cut} for x in (q, q2))
        same += a == b and c1 == c2 and np.allclose(r.nav[:, cut - 5], r2.nav[:, cut - 5], equal_nan=True)
        n += len(a)
    say(same == 6, f"prices and volumes changed from session t on: all trades filled to the close of t the same, six dates, {n} trades compared; in the market {sum(u[4] == 'free' for u in r.log)} free changes, lead before costs {lead(run_a(d, CFG, 0.0), d):+.1f}")


def edges() -> None:
    T = len(CAL)
    flat = np.full(T, 25.0)
    # a line that ends inside a month at 25: the money waits, no cost, no haircut; the yardstick keeps the other two parts
    k = row("2016-05-11")
    lo = flat.copy()
    lo[row("2014-12-15"):] = 24.5       # the cheapest at the first list, so it is held
    d = build({"a": rawline(lo, b=k + 1), "b": rawline(flat), "c": rawline(flat)}, dict.fromkeys("abc", 1))
    r = run_a(d, CFG)
    e = [u for u in r.log if u[4] == "ended"]
    after = [u for u in r.log if u[0] > k][0]
    j = row("2016-05-16")
    say(len(e) == 1 and e[0][0] == k and np.isclose(r.nav[0, k], r.nav[0, k + 5]) and r.nav[1, j] > r.nav[1, j - 1], "ended line: paid at its last price, the book's money waits without interest (no dividend in May), the yardstick's other parts get theirs")
    say(after[0] == row("2016-05-31") and after[4] == "forced", "ended line: next line taken at the last close of the month")
    for last, cut in ((24.0, 0), (20.0, 0), (14.0, .3), (26.5, 0)):
        x = lo.copy()
        x[k] = last
        d = build({"a": rawline(x, b=k + 1), "b": rawline(flat), "c": rawline(flat)}, dict.fromkeys("abc", 1))
        r = run_a(d, CFG)
        g = r.nav[0, k] / r.nav[0, k - 1]
        say(np.isclose(g, last / 24.5 * (1 - cut)), f"last price {last}: stake times {g:.4f}, by hand {last / 24.5 * (1 - cut):.4f}")
    # a line that misses its dividend leaves after 100 days, filled the next close, into the cheapest sister
    p = pays()
    p = p[p.date < "2016-05-01"]
    d = build({"a": rawline(lo), "b": rawline(flat), "c": rawline(flat)}, dict.fromkeys("abc", 1), {"a": p})
    r = run_a(d, CFG)
    due = CAL.searchsorted(p.date.iloc[-1] + pd.Timedelta(days=101))
    f = [u for u in r.log if u[4] == "forced"]
    in_month = due + 1 not in month_ends(CAL, "2015-01-01")
    say(len(f) == 1 and f[0][0] == due + 1 and in_month and r.cost[1, due + 1].sum() > 0, "missed dividend: seen on day 101, changed at the next close; the yardstick sells its part and pays too")
    # changed dividend
    p = pays()
    p.loc[p.date > "2016-08-01", "value"] = .5
    d = build({"a": rawline(lo), "b": rawline(flat)}, {"a": 1, "b": 1}, {"a": p})
    r = run_a(d, CFG)
    f = [u for u in r.log if u[0] > row("2016-08-01")]
    n = [x for x in f if x[4] == "exit"]
    first = CAL.searchsorted(p.date[p.date > "2016-08-01"].iloc[1])
    say(f[0][4] == "forced" and f[0][0] == first + 1 and len(n) == 1 and n[0][0] == row("2016-11-30"), "changed dividend (the second one off, one is allowed): out at the next close; the issuer left with one line keeps it to the next list, then goes")
    q = r.nav[:, first + 2:row("2016-11-30")] / r.nav[:, [first + 2]]
    say(np.allclose(q[0], q[1]), "issuer with one line left: book and yardstick are the same from then on")
    # hard fill with a dividend on the day after the fill
    k = row("2016-08-15") - 3            # gap on k and k+1, fill k+2, dividend k+3
    b = flat.copy()
    b[k:k + 12] = 24.0
    b[k + 3:k + 12] = 23.7               # falls by 0.3 on a dividend of 0.4: middle put back 24.1
    a = flat.copy()
    a[k + 3:] = 24.5                     # sold line: 24.5 + 0.4 = 24.9 under 25
    day = [d0 for d0 in pays().date]
    say(CAL[k + 3] in day, "the dividend falls on the day after the fill")
    d = build({"a": rawline(a), "b": rawline(b)}, {"a": 1, "b": 1})
    r = run_a(d, CFG, hard=True)
    f = [u for u in r.log if u[4] == "free"][0]
    c = r.cost[0, k + 2].sum() * r.base[0, k + 2] / r.nav[0, k + 1]
    hand = 1 - (1 - BIG - (1 - 24.9 / 25)) / (1 + BIG + (24.1 / 24 - 1))
    say(f[0] == k + 2 and np.isclose(c, hand), f"hard fill, dividend the next day: a change costs {100 * c:.4f}%, by hand {100 * hand:.4f}% (dividend put back on both sides)")
    # dividend on the fill day itself: the seller has it, the buyer does not
    k2 = row("2016-08-15") - 2
    b = flat.copy()
    b[k2:k2 + 12] = 24.0
    d = build({"a": rawline(flat), "b": rawline(b)}, {"a": 1, "b": 1})
    r = run_a(d, CFG, 0.0)
    g = r.nav[0, k2 + 2] / r.nav[0, k2 + 1]
    say(np.isclose(g, 25.4 / 25), "dividend on the fill day: goes to the line held before, once")
    # list: floor to come and to stay, small lines pay more
    us = np.full(T, 2e5)
    us[row("2016-01-04"):] = 7e4
    late = np.full(T, 7e4)
    d = build({"a": rawline(flat, 2e5), "b": rawline(flat, us), "c": rawline(flat, late)}, dict.fromkeys("abc", 1))
    z = lists(d, month_ends(CAL, "2015-01-01"), CFG)
    last = z[max(z)]
    say(last.tolist() == [True, True, False], "70,000 dollars a day: the line that was on the list stays, the one that never was does not come on")
    say(np.isclose(d.hs[-1, 0], SMALL), "line under 300,000 dollars a day pays 0.25% a side")


def stakes() -> None:
    T = len(CAL)
    up = np.full(T, 25.0)
    k = row("2016-04-06")
    up[k:] = 30.0
    flat = np.full(T, 25.0)
    d = build({"a": rawline(up), "b": rawline(up), "c": rawline(flat), "e": rawline(flat)}, {"a": 1, "b": 1, "c": 2, "e": 2})
    r = run_a(d, CFG, 0.0)
    m = monthly(r, d)
    div = .4 / 25
    say(np.isclose(m.book["2016-04"], .1), f"one issuer up 20% in April: book up {100 * m.book['2016-04']:.1f}% ")
    may = row("2016-05-16")
    x = r.nav[0, may] / r.nav[0, may - 1] - 1
    say(np.isclose(x, (.4 / 30 + div) / 2), "stakes equal again in May")
    up2 = up.copy()
    up2[k + 3:] = 33.0
    d = build({"a": rawline(up2), "b": rawline(up2), "c": rawline(flat), "e": rawline(flat)}, {"a": 1, "b": 1, "c": 2, "e": 2})
    r = run_a(d, CFG, 0.0)
    say(np.isclose(monthly(r, d).book["2016-04"], .16), "up 20% and then 10% inside April: 16.0%, the stake was left alone (set equal daily it would be 15.5%)")


def reader() -> None:
    from pref_sisters import limit
    c = copy.deepcopy(CFG)
    c["window"]["end"] = "2019-12-31"
    try:
        limit(c)
        say(False, "a later end was let through")
    except SystemExit:
        say(True, "an end after 31 December 2018 stops the program, also if the settings file is changed")


if __name__ == "__main__":
    for f in (one_gap, stakes, edges, no_peek, wander, reader):
        print(f"\n[{f.__name__}]")
        f()
