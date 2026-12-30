# ruff: noqa: E501
"""Skeptic on the RESULT of cross_asset-r04 (ca_pref_sisters): takes the finished run apart. Same engine, same setting;
nothing of 2019 or later (load() of pref_sisters cuts and stops). Statistics only, no name, no price.

    python skeptic_result_r04.py <scratch folder>
"""
from __future__ import annotations

import copy
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from pref_sisters import CFG, blocks, daily, lead, load, month_ends, monthly, prepare, run_a, run_b


def say(*x) -> None:
    print(*x, flush=True)


def path(d, t: int, m: int, k: int) -> float:
    """Gain of line m from the close of t to the close of t+k, in %; the last price holds after an end."""
    return 100 * (np.prod(d.grow[t + 1:min(t + k, len(d.cal) - 1) + 1, m]) - 1)


def main(out: Path) -> None:
    raw, divs, cik, cal, funds, bill, bad = load(out, CFG)
    names = np.array(sorted(n for n, x in raw.items() if len(x) >= CFG["list"]["min_days"]))
    d = prepare(raw, divs, cik, cal, CFG)
    dm = prepare(raw, divs, cik, cal, CFG, "mid")
    r, r0, rh = run_a(d, CFG), run_a(d, CFG, 0.0), run_a(d, CFG, hard=True)
    T, N = len(cal), len(d.members)
    t0 = int(np.flatnonzero(np.isfinite(r.nav[0]))[0])
    ends = month_ends(cal, CFG["window"]["start"])
    m, mh, m0 = monthly(r, d), monthly(rh, d), monthly(r0, d)
    L, H, G0 = ((x.book - x.yard).to_numpy() for x in (m, mh, m0))
    say(f"reproduced: headline {lead(r, d):+.2f} hard {lead(rh, d):+.2f} before costs {lead(r0, d):+.2f}")

    say("\n1. HARD FILL")
    for nm, x in (("headline", L), ("hard", H)):
        s = np.sort(x)[::-1]
        say(f"{nm}: without January 2015 {1200 * x[1:].mean():+.2f}; without the best month {1200 * s[1:].mean():+.2f}, best three {1200 * s[3:].mean():+.2f}, worst one {1200 * s[:-1].mean():+.2f}; months above zero {(x > 0).sum()}")
    nv = [(q.nav[0, -1] ** (252 / (T - 1 - t0)) - q.nav[1, -1] ** (252 / (T - 1 - t0))) * 100 for q in (r, rh)]
    say(f"difference of yearly returns: headline {nv[0]:+.2f} hard {nv[1]:+.2f}")
    for nm, q in (("headline", r), ("hard", rh)):
        c = 100 * q.cost.sum(2) / 4
        k = np.zeros(T, bool)
        k[ends] = True
        say(f"costs {nm}: buying in, book {c[0, t0]:.2f} yardstick {c[1, t0]:.2f}; other month ends {c[0, k].sum() - c[0, t0]:.2f}, {c[1, k].sum() - c[1, t0]:.2f}; inside months {c[0, ~k].sum():.2f}, {c[1, ~k].sum():.2f}; book, stakes set equal {100 * q.size[0].sum() / 4:.2f}")
    own = 100 * ((rh.ret - rh.cost)[0].sum(0) - (rh.ret - rh.cost)[1].sum(0)) / 4
    o = np.sort(own)[::-1]
    say(f"hard, by issuer (arithmetic): sum {own.sum():+.2f}; without the best {own.sum() - o[0]:+.2f}, two {own.sum() - o[:2].sum():+.2f}, three {own.sum() - o[:3].sum():+.2f}; above zero {(own > 0).sum()} of {(own != 0).sum()}")
    # yardstick's month-end trades: lines that stay (small orders) against comers and goers
    small, big = {0: 0.0, 1: 0.0}, {0: 0.0, 1: 0.0}
    for hard in (0, 1):
        cb, cs = d.hs + hard * d.xbuy, d.hs + hard * d.xsell
        v = np.zeros(len(d.issuer))
        for a, t in enumerate(ends):
            if a:
                v = v * np.prod(d.grow[ends[a - 1] + 1:t + 1], axis=0)
            on = r.on[t]
            n = np.bincount(d.issuer[on], minlength=N)
            goal = np.where(on, 1 / np.maximum(n[d.issuer], 1), 0) / (n > 0).sum()
            if a:
                have = v / v.sum()
                f = np.where(goal > have, cb[t], cs[t]) * np.abs(goal - have)
                stay = (goal > 0) & (have > 0)
                small[hard] += 25 * f[stay].sum()
                big[hard] += 25 * f[~stay].sum()
            v = goal
    say(f"yardstick at later month ends, points a year (own count): lines that stay {small[0]:.2f} headline, {small[1]:.2f} hard; comers and goers {big[0]:.2f}, {big[1]:.2f}")
    allx = [(d.xbuy[t][r.on[t]].mean(), d.xsell[t][r.on[t]].mean()) for t in range(t0, T - 1)]
    say(f"next day's middle beyond the close, any listed line-day: buying {100 * np.mean([x[0] for x in allx]):.2f} selling {100 * np.mean([x[1] for x in allx]):.2f}")
    free = [u for u in r.log if u[4] == "free"]
    say("free changes", len(free), "| without a next row for one of the lines", sum(not (d.real[u[0] + 1, u[2]] and d.real[u[0] + 1, u[3]]) for u in free), "| on the last fill day", sum(u[0] == T - 2 for u in free))

    say("\n2. THE FIRST SESSION")
    mid = dm.price / d.price - 1                                       # middle of the day over its close
    ks = (1, 2, 3, 5, 10, 21, 42, 63)

    def nextmid(t, x):
        return 100 * (d.grow[t + 1, x] + d.price[t + 1, x] / d.price[t, x] * mid[t + 1, x] - 1)

    E = pd.DataFrame([{"t": u[0], "i": u[1], "old": u[2], "new": u[3]} for u in free])
    base_w = {}
    for q in free:
        t, i = q[0], q[1]
        n_iss = (np.bincount(d.issuer[r.on[t]], minlength=N) > 0).sum()
        base_w[t, i] = 1 / n_iss
    E["w"] = [base_w[t, i] for t, i in zip(E.t, E.i, strict=True)]
    rows = []
    for u in E.itertuples():
        q = d.members[u.i]
        q = q[r.on[u.t][q]]
        f = {"mid_new": 100 * mid[u.t, u.new], "mid_old": 100 * mid[u.t, u.old], "nm_new": nextmid(u.t, u.new), "nm_old": nextmid(u.t, u.old), "sis1": np.mean([path(d, u.t, z, 1) for z in q]),
             "pre": 100 * (d.grow[u.t, u.new] - d.grow[u.t, u.old]), "pre2": 100 * (d.grow[u.t - 1, u.new] - d.grow[u.t - 1, u.old])}
        for k in ks:
            f[f"n{k}"], f[f"o{k}"] = path(d, u.t, u.new, k), path(d, u.t, u.old, k)
        rows.append(f)
    E = pd.concat([E, pd.DataFrame(rows)], axis=1)
    say(f"bought less sold, mean %: session of the signal's close {E.pre2.mean():+.2f}, session of the fill {E.pre.mean():+.2f}")
    say("  after the fill:", " | ".join(f"{k}: {(E[f'n{k}'] - E[f'o{k}']).mean():+.2f} ({(E[f'n{k}'] - E[f'o{k}']).std() / len(E) ** .5:.2f})" for k in ks))
    say("  middle change:", " | ".join(f"{k}: {(E[f'n{k}'] - E[f'o{k}']).median():+.2f}" for k in ks))
    say(f"  first session, bought against its sisters {(E.n1 - E.sis1).mean():+.2f}, sold {(E.o1 - E.sis1).mean():+.2f}; to the next day's middle: bought {E.nm_new.mean():+.2f}, sold {E.nm_old.mean():+.2f}")
    say(f"  middle of the fill day over its close: bought {E.mid_new.mean():+.2f}, sold {E.mid_old.mean():+.2f}")
    c_new, c_old = (E.mid_new + E.nm_new) / 2, (E.mid_old + E.nm_old) / 2
    say(f"  mean of both middles over the close: bought {c_new.mean():+.2f}, sold {c_old.mean():+.2f}, both legs {(c_new - c_old).mean():+.2f} (half spreads as charged {100 * np.mean([d.hs[u.t, u.new] + d.hs[u.t, u.old] for u in E.itertuples()]):.2f})")
    first = 100 * (E.w * (E.n1 - E.o1) / 100).sum() / 4
    say(f"  worth of the first session for the whole book: {first:+.2f} points a year; to the next middle {(E.w * (E.nm_new - E.nm_old)).sum() / 4:+.2f}; of the fill day's middle alone {(E.w * (E.mid_new - E.mid_old)).sum() / 4:+.2f}; both middles {(E.w * (c_new - c_old)).sum() / 4:+.2f}")
    sz = np.array([min(d.size[u.t - 1, u.new], d.size[u.t - 1, u.old]) for u in E.itertuples()])
    for nm, k in (("under 200,000 dollars a day", sz < 2e5), ("200,000 to 600,000", (sz >= 2e5) & (sz < 6e5)), ("over 600,000", sz >= 6e5)):
        x = E[k]
        say(f"  thinner line {nm}: {len(x)} changes, first session {(x.n1 - x.o1).mean():+.2f}, to 21 sessions {(x.n21 - x.o21).mean():+.2f}, both middles over close {(c_new - c_old)[k].mean():+.2f}")
    bs = {k: [np.mean([path(d, u.t, z, k) for z in d.members[u.i][r.on[u.t][d.members[u.i]]]]) for u in E.itertuples()] for k in (21, 63)}
    say("  against the mean of the sisters:", " | ".join(f"{k} sessions: bought {(E[f'n{k}'] - bs[k]).mean():+.2f}, sold {(E[f'o{k}'] - bs[k]).mean():+.2f}" for k in (21, 63)))
    xb, xs = np.array([[100 * d.xbuy[u.t, u.new], 100 * d.xsell[u.t, u.new]] for u in E.itertuples()]), np.array([[100 * d.xsell[u.t, u.old], 100 * d.xbuy[u.t, u.old]] for u in E.itertuples()])
    say(f"  the hard fill's extra: bought line, mean of the moves up only {xb[:, 0].mean():.2f}, of the moves down (not credited) {xb[:, 1].mean():.2f}; sold line, down only {xs[:, 0].mean():.2f}, up (not credited) {xs[:, 1].mean():.2f}")
    dl = copy.copy(d)
    dl.dev = [None if z is None else np.concatenate([np.full_like(z[:1], np.nan), z[:-1]]) for z in d.dev]
    rl, rl0 = run_a(dl, CFG), run_a(dl, CFG, 0.0)
    say(f"  signal a day older, fill as before: lead {lead(rl, dl):+.2f} at the headline cost, {lead(rl0, dl):+.2f} before costs")
    # closes at the end of the day's range
    hi, lo = np.full((T, len(names)), np.nan), np.full((T, len(names)), np.nan)
    for k, n in enumerate(names):
        x = raw[n]
        x = x[x.index >= cal[0]]
        if len(x):
            at = cal.get_indexer(x.index)
            hi[at, k], lo[at, k] = (x.high / x.close).to_numpy(), (x.low / x.close).to_numpy()
    where = np.where(hi > lo, (1 - lo) / np.where(hi > lo, hi - lo, 1), .5)
    on = r.on.copy()
    on[:t0] = False
    say(f"  place of the close in the day's range: bought {np.mean([where[u.t, u.new] for u in E.itertuples()]):.2f}, sold {np.mean([where[u.t, u.old] for u in E.itertuples()]):.2f}, any line-day {np.nanmean(where[on]):.2f}")
    # any listed line-day: what follows a close at the low or high of the range, against sisters
    nx = np.vstack([100 * (d.grow[1:] - 1), np.full((1, len(names)), np.nan)])
    rel = np.full_like(nx, np.nan)
    for q in d.members:
        z = np.where(on[:, q], nx[:, q], np.nan)
        cnt = np.isfinite(z).sum(1)
        rel[:, q] = z - np.where(cnt > 1, np.nansum(z, 1) / np.maximum(cnt, 1), np.nan)[:, None]
    lows, highs = on & (where <= .2), on & (where >= .8)
    say(f"  any listed line, next session against its sisters: after a close in the lowest fifth of the range {np.nanmean(rel[lows]):+.3f}, in the highest {np.nanmean(rel[highs]):+.3f}")
    # first session after the signal for changes whose closes lay the harmless way
    good = np.array([where[u.t, u.new] >= .5 for u in E.itertuples()]) & np.array([where[u.t, u.old] <= .5 for u in E.itertuples()])
    badly = np.array([where[u.t, u.new] < .5 for u in E.itertuples()]) & np.array([where[u.t, u.old] > .5 for u in E.itertuples()])
    for nm, k in (("closes on the harmless side (bought in the upper, sold in the lower half)", good), ("both on the flattering side", badly)):
        x = E[k]
        say(f"  {nm}: {len(x)} changes, first session {(x.n1 - x.o1).mean():+.2f} ({(x.n1 - x.o1).std() / len(x) ** .5:.2f}), 21 sessions {(x.n21 - x.o21).mean():+.2f}")

    say("\n3. RISK")
    G = 100 * (r.ret[0] - r.ret[1]) / 4
    C = 100 * (r.cost[0] - r.cost[1]) / 4
    Ch = 100 * (rh.cost[0] - rh.cost[1]) / 4
    pr = pd.DataFrame(d.close).ffill().shift(1).to_numpy()
    onp = np.vstack([np.zeros((1, len(names)), bool), r.on[:-1]])
    mp = np.full((T, N), np.nan)
    for i, q in enumerate(d.members):
        z = np.where(onp[:, q], pr[:, q], np.nan)
        cnt = np.isfinite(z).sum(1)
        mp[:, i] = np.where(cnt > 0, np.nansum(z, 1) / np.maximum(cnt, 1), np.nan)
    act = r.held >= 0
    act[:t0 + 1] = False
    hp = np.where(act, np.take_along_axis(pr, np.where(act, r.held, 0), 1), np.nan)
    chg = np.zeros((T, N), bool)
    for u in free:
        chg[u[0], u[1]] = True
    for nm, z in (("held line", hp), ("mean of the issuer's sisters", mp)):
        for a, b in ((0, 20), (20, 25), (25, 26), (26, 99)):
            k = act & (z > a) & (z <= b)
            g = G[k]
            say(f"  {nm} {a} to {b} dollars: time {k.sum() / act.sum():4.0%}, before costs {g.sum():+.2f}, after {(G - C)[k].sum():+.2f}, hard {(G - Ch)[k].sum():+.2f} points a year; issuers {k.any(0).sum()}, free changes {(chg & k).sum()}; swing of a stake's lead {np.std((r.ret[0] - r.ret[1])[k]) * 1587:.1f}% a year, three best issuers {np.sort(np.where(k, G, 0).sum(0))[-3:].sum():+.2f}, worst three {np.sort(np.where(k, G, 0).sum(0))[:3].sum():+.2f}")
    low = act & (mp <= 25)
    say("  issuers whose sisters stand at or under 25, lead before costs by year:", {y: round(float(4 * np.where(low, G, 0)[cal.year == y].sum()), 2) for y in (2015, 2016, 2017, 2018)}, "share of the time", {y: round(float(low[cal.year == y].sum() / act[cal.year == y].sum()), 2) for y in (2015, 2016, 2017, 2018)})
    y = m.yard.to_numpy()
    fr = pd.DataFrame({k: x.closeadj for k, x in funds.items()}).pct_change()
    mon = (1 + fr[t0 + 1:]).groupby(cal[t0 + 1:].to_period("M")).prod() - 1
    X = np.column_stack([np.ones(48), y, mon.SPY, mon.IEF])
    be, *_ = np.linalg.lstsq(X, L, rcond=None)
    res = L - X @ be
    se = np.sqrt(np.diag(np.linalg.inv(X.T @ X)) * (res @ res) / 44)
    say(f"  lead by month on yardstick, SPY, IEF: rest {1200 * be[0]:+.2f} ({1200 * se[0]:.2f}), slopes {be[1]:+.2f} ({se[1]:.2f}), {be[2]:+.2f} ({se[2]:.2f}), {be[3]:+.2f} ({se[3]:.2f})")
    q = np.argsort(y)
    say(f"  lead in the 8 worst months of the yardstick {100 * L[q[:8]].mean():+.3f}% a month, 8 best {100 * L[q[-8:]].mean():+.3f}, others {100 * L[q[8:-8]].mean():+.3f}")
    ld = daily(r.nav[0], d) - daily(r.nav[1], d)
    w = ld.cumsum()
    say(f"  swing of the lead {100 * ld.std() * 252 ** .5:.2f}% a year by days, {100 * L.std(ddof=1) * 12 ** .5:.2f} by months; largest fall of the summed lead {100 * (w - w.cummax()).min():.2f}%; link of the lead's days, one apart {ld.autocorr(1):+.2f}")
    for nm, nav in (("book", r.nav[0]), ("yardstick", r.nav[1])):
        x = pd.Series(nav[t0:], cal[t0:])
        dd = x / x.cummax() - 1
        say(f"  largest loss of the {nm} {100 * dd.min():.2f}% at {dd.idxmin().date()}, begun {x[:dd.idxmin()].idxmax().date()}")
    lm = pd.Series(L, m.index)
    say(f"  lead in the last quarter of 2018 {100 * lm.iloc[-3:].sum():+.2f}%, yardstick {100 * m.yard.iloc[-3:].sum():+.2f}%")

    say("\n4. REPAIRED DIVIDENDS")
    isbad = np.isin(names, list(bad))
    touched = np.array([isbad[q].any() for q in d.members])
    say(f"  issuers with a repaired line {touched.sum()} of {N}: lead before costs {G[:, touched].sum():+.2f}, after {(G - C)[:, touched].sum():+.2f}; others {G[:, ~touched].sum():+.2f}, {(G - C)[:, ~touched].sum():+.2f}; share of the time {act[:, touched].sum() / act.sum():.0%}")
    hb = act & isbad[np.where(act, r.held, 0)]
    say(f"  days on which a repaired line is held: {hb.sum() / act.sum():.0%} of the time, lead {G[hb].sum():+.2f}; changes into one {sum(isbad[u[3]] for u in free)}, out of one {sum(isbad[u[2]] for u in free)} of {len(free)}")
    df = prepare({k: x for k, x in raw.items() if k not in bad}, divs, cik, cal, CFG)
    rf, rfh = run_a(df, CFG), run_a(df, CFG, hard=True)
    F = (monthly(rfh, df).book - monthly(rfh, df).yard).to_numpy()
    say(f"  only filed lines: headline {lead(rf, df):+.2f}, hard {lead(rfh, df):+.2f} (error {blocks(F, CFG).std():.2f}), changes {sum(u[4] == 'free' for u in rf.log)}")
    rmh = run_a(dm, CFG)
    say(f"  middle of the range for signal and fill: {lead(rmh, dm):+.2f}")

    say("\n5. READING AHEAD: real data cut earlier, all trades before the cut the same?")
    for cut in ("2016-06-30", "2017-03-31", "2018-02-15"):
        c = pd.Timestamp(cut)
        cc = cal[cal <= c]
        rw = {k: x[x.index <= c] for k, x in raw.items()}
        rw = {k: x for k, x in rw.items() if len(x)}
        dv = {k: g[g.date <= c] for k, g in divs.items()}
        nn = np.array(sorted(n for n, x in rw.items() if len(x) >= CFG["list"]["min_days"]))
        z = prepare(rw, dv, cik, cc, CFG)
        a = {(u[0], nn[u[2]] if u[2] >= 0 else "", nn[u[3]] if u[3] >= 0 else "", u[4]) for u in run_a(z, CFG).log if u[0] < len(cc) - 2}
        b = {(u[0], names[u[2]] if u[2] >= 0 else "", names[u[3]] if u[3] >= 0 else "", u[4]) for u in r.log if u[0] < len(cc) - 2}
        say(f"  cut {cut}: {len(a)} trades, {len(b)} in the full run, different {len(a ^ b)}")

    say("\n6. (c)")
    x = funds["PFF"]
    from pref_sisters import Fund
    g = x.closeadj / x.closeadj.shift(1)
    nxx = (g - (x.close - (x.high + x.low) / 2) / x.close.shift(1)).shift(-1) - 1
    pff = Fund(g.fillna(1).to_numpy(), nxx.clip(lower=0).fillna(0).to_numpy(), (-nxx).clip(lower=0).fillna(0).to_numpy())
    e, eb = run_b(d, pff, bill, CFG, True)["cases"], run_b(d, pff, bill, CFG, False)["cases"]
    a = 100 * e.after.to_numpy()
    k = cal[e["in"]].to_period("M")

    def clus(v, key):
        u = v - v.mean()
        s = pd.Series(u).groupby(np.asarray(key)).sum()
        return np.sqrt((s ** 2).sum()) / len(v)

    s = np.sort(a)[::-1]
    say(f"  after costs {a.mean():+.2f}: error by month of entry {clus(a, k.astype(str)):.2f}, by issuer {clus(a, e.i):.2f}; middle case {np.median(a):+.2f}; without the five best {s[5:].mean():+.2f}, ten best {s[10:].mean():+.2f}; five worst {s[-5:].mean():+.2f}, five best {s[:5].mean():+.2f}")
    say("  by year of entry:", {int(yy): (round(float(v.mean()), 2), len(v)) for yy, v in pd.Series(a).groupby(cal.year[e["in"]])}, "| PFF at 0.02% a side by arithmetic", round(a.mean() + .30, 2))
    sis = []
    for u in e.itertuples():
        z = d.members[u.i]
        z = z[r.on[u[2]][z]]
        sis.append(np.mean([path(d, u[2], j, u.out - u[2]) for j in z]) if len(z) else np.nan)
    sis = np.array(sis)
    lng, hedge = 100 * e.long.to_numpy(), 100 * (e.long - e.before).to_numpy()
    say(f"  the line {lng.mean():+.2f}, all its sisters (itself among them) {np.nanmean(sis):+.2f}, PFF {hedge.mean():+.2f}: from the gap {np.nanmean(lng - sis):+.2f}, issuer against PFF {np.nanmean(sis - hedge):+.2f}")
    rng = np.random.default_rng(1)
    bb = 100 * eb.before.to_numpy()
    dr = np.array([rng.choice(bb, len(e), replace=False).mean() for _ in range(5000)])
    say(f"  before costs {100 * e.before.mean():+.2f} against {bb.mean():+.2f} in all cases of (b); as good by lot in {(dr >= 100 * e.before.mean()).mean():.1%}")

    say("\n7. CHANCE OF 2019 TO 2021 (36 months from the 48 pairs of months, circular blocks of three; test as in the plan)")
    rng = np.random.default_rng(7)

    def draw(n, size, of=48):
        at = rng.integers(0, of, (size, int(np.ceil(n / 3))))
        return ((at[:, :, None] + np.arange(3)) % of).reshape(size, -1)[:, :n]

    scale0 = G0.mean()
    for nm, sh in (("lead as seen", 1.0), ("half the lead after costs", None), ("half the lead before costs", .5), ("nothing after costs at the headline", "zero")):
        cut_ = 0 if sh == 1.0 else L.mean() / 2 if sh is None else scale0 / 2 if sh == .5 else L.mean()
        for wild, spring in ((1.0, 1.0), (1.5, 1.0), (1.0, 5.0)):
            ok = np.zeros(4)
            sims = 1500
            idx = draw(36, sims)
            for j in idx:
                l_, h_ = L[j] - L.mean(), H[j] - H.mean()
                f = np.full(36, wild)
                f[13:17] *= spring                                     # February to May 2020
                l_, h_ = l_ * f + L.mean() - cut_, h_ * f + H.mean() - cut_
                b = draw(36, 1000, 36)
                p = (l_[b].mean(1) <= 0).mean() < .05
                a3 = np.delete(l_, range(13, 17)).mean() > 0
                ok += [p, h_.mean() > 0, a3, p and h_.mean() > 0 and a3]
            say(f"  {nm:38s} headline {1200 * (L.mean() - cut_):+.2f} hard {1200 * (H.mean() - cut_):+.2f} | swing x{wild}, spring 2020 x{spring:.0f}: shown at 5% {ok[0] / sims:.0%}, hard above zero {ok[1] / sims:.0%}, without spring {ok[2] / sims:.0%}, all three {ok[3] / sims:.0%}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
