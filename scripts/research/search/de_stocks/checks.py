# ruff: noqa: E501
"""Checks on what screen.py left standing. Written after screen.py was read and before any figure below was seen (26 Dec 2026).

DE08 B (MDAX less DAX in January, t 2.5; the better of two index variants, so it must show elsewhere):
  years one by one; every other month as placebo; window ends moved by up to 3 sessions; the two funds; and data nobody
  chose it on: JKP Germany small less large (dead companies included), French Europe size fifths 2 to 4 less the largest,
  British and American mid caps against large caps.
DE10 A (12-1 rotation, t 2.3; the best of three variants whose neighbours fail): decision on each of 21 sessions, look-backs of
  9 to 15 months with and without the skipped month, the picks shifted in time (placebo), Britain and the US, the two funds.
DE01 (published winners): size of the companies, beta and alpha, and one gate: half trend, half turning point on the Europe
  market, quarters, unchanged from area portfolio, 20 bp, on the daily mid-size winners.
Data: MDAX index against its fund (is the index a total return a holder could get?). A look-ahead test of DE10 and DE11.
Reading fixed first: DE08 B is a candidate only if January is positive in both sub-periods of the two published sets that include
dead companies AND in the funds; DE10 A only if most decision days, most look-backs and one other country agree."""

import csv

import numpy as np
import pandas as pd
import screen as s

ct, lib, lf, stagger = s.ct, s.lib, s.lf, s.stagger

note = s.note


def pair(a, b):
    ix = a.index.intersection(b.index)
    return a[ix], b[ix]


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))


def month_gap(a, b, m):
    x = a.groupby([a.index.year, a.index.month]).last().pct_change() - b.groupby([b.index.year, b.index.month]).last().pct_change()
    x = x[x.index.get_level_values(1) == m].droplevel(1).dropna()
    return x


def halves(x):
    h = len(x) // 2
    return f"{len(x)} years, {x.mean() * 1e4:+.0f} bp (t {tstat(x):.1f}), halves {x[:h].mean() * 1e4:+.0f} / {x[h:].mean() * 1e4:+.0f}, up {(x > 0).mean():.0%}"


def january():
    dax, mdax = pair(s.index("^GDAXI"), s.index("^MDAXI"))
    x = month_gap(mdax, dax, 1)
    print((x * 1e4).round(0).astype(int).to_dict())
    for m in range(1, 13):
        g = month_gap(mdax, dax, m)
        note("DE08", f"check: MDAX less DAX in month {m}", f"{g.index[0]}-{g.index[-1]}", halves(g))
    ix = dax.index
    ends = [ix.get_loc(ix[(ix.year == y) & (ix.month == 12)][-1]) for y in range(1996, 2021)]
    outs = [ix.get_loc(ix[(ix.year == y + 1) & (ix.month == 1)][-1]) for y in range(1996, 2021)]
    q = {}
    for i in range(-3, 4):
        for j in (-3, 0, 3):
            v = [mdax.iloc[b + j] / mdax.iloc[a + i] - dax.iloc[b + j] / dax.iloc[a + i] for a, b in zip(ends, outs, strict=True)]
            q[(i, j)] = (np.mean(v) * 1e4, tstat(v))
    q = pd.DataFrame(q, index=["bp", "t"]).T
    note("DE08", "check: window ends moved by up to 3 sessions (21 forms)", "1997-2021", f"{q.bp.min():+.0f} to {q.bp.max():+.0f} bp, t {q.t.min():.1f} to {q.t.max():.1f}")
    a, b = pair(s.fund("EXS3.DE"), s.fund("EXS1.DE"))
    g = month_gap(a, b, 1)
    note("DE08", "check: MDAX fund less DAX fund, January", f"{g.index[0]}-{g.index[-1]}", halves(g))
    f = lf.load_jkp("all_countries_all_factors_monthly_vw_cap", location="deu", name="market_equity", end="2021-12-31")["ret"]
    w = lf.load_french("europe_25_portfolios_me_prior_12_2", "vw_returns_monthly").loc[:"2021-12-31"].astype(float)
    eu = w.iloc[:, 5:20].mean(axis=1) - w.iloc[:, 20:25].mean(axis=1)
    for lab, z in (("JKP Germany small less large thirds", f), ("French Europe size fifths 2-4 less largest", eu)):
        for p, q_ in (("1987", "2004"), ("2005", "2021")):
            v = z.loc[p:q_]
            g = v[v.index.month == 1]
            o = v[v.index.month != 1]
            note("DE08", f"check: {lab}, January", f"{g.index[0].year}-{g.index[-1].year}", f"{halves(g)}; other months {o.mean() * 1e4:+.0f} bp a month")
    for lab, x1, x2 in (("Britain FTSE 250 less 100", "^FTMC", "^FTSE"), ("US S&P 400 less 500", "^MID", "^GSPC")):
        g = month_gap(*pair(s.index(x1), s.index(x2)), 1)
        for p, q_ in ((0, 2004), (2005, 2021)):
            v = g[(g.index >= p) & (g.index <= q_)]
            note("DE08", f"check: {lab}, January, price indices", f"{v.index[0]}-{v.index[-1]}", halves(v))


def january_book():
    """What the switch does to a holder of the DAX, after fund fees and costs; and January net of the DAX's own move."""
    for lab, a, b, fee in (("index less fees", s.index("^GDAXI"), s.index("^MDAXI"), (s.FEE["DAX"], s.FEE["MDAX"])),
                           ("the two funds", s.fund("EXS1.DE"), s.fund("EXS3.DE"), (0, 0))):
        p = pd.concat(pair(a, b), axis=1, keys=["d", "m"]).loc["1996-12-30":]
        r = p.pct_change().dropna() - np.array(fee) / 252
        if lab == "the two funds":
            r = r.loc["2009-12-31":]
        e = pd.Series((r.index.month == 1).astype(float), r.index)
        move = e.diff().abs().fillna(0)
        out = []
        for bps in (15, 30):
            book = e * r["m"] + (1 - e) * r["d"] - move * bps / 1e4
            out.append(f"{lib.cagr(book):.1%}, {lib.max_dd(book):.0%} at {bps} bp a switch")
        note("DE08", f"check: DAX all year, January in the MDAX, {lab}", f"{r.index[0]:%Y-%m} to {r.index[-1]:%Y-%m}",
             f"{'; '.join(out)}; DAX held {lib.cagr(r['d']):.1%}, {lib.max_dd(r['d']):.0%}; MDAX held {lib.cagr(r['m']):.1%}, {lib.max_dd(r['m']):.0%}")
        j = r[r.index.month == 1]
        beta = r["m"].cov(r["d"]) / r["d"].var()
        x = (j["m"] - beta * j["d"]).groupby(j.index.year).sum()
        note("DE08", f"check: MDAX less {beta:.2f} times the DAX in January, {lab}", f"{x.index[0]}-{x.index[-1]}", halves(x))


def rotate(p, long, skip, day, fee=(0, 0), bps=15, shift=0):
    """Weight of the mid caps decided through t-1, filled at the close of session `day` of the month (0 = last)."""
    r = p.pct_change()
    m = p.shift(skip) / p.shift(long) - 1
    pick = (m.iloc[:, 1] > m.iloc[:, 0]).astype(float).where(m.notna().all(axis=1))
    per = p.index.to_period("M")
    n = pd.Series(1, p.index).groupby(per).cumsum()
    k = n.groupby(per).transform("max")
    hit = (n == k) if day == 0 else (n == np.minimum(day, k))
    w = pick.shift(1).where(hit).ffill().shift(1).dropna()
    if shift:
        w = pd.Series(np.roll(w.to_numpy(), shift), w.index)
    r = r.loc[w.index] - np.array(fee) / 252
    book = w * r.iloc[:, 1] + (1 - w) * r.iloc[:, 0] - w.diff().abs().fillna(0) * bps / 1e4
    return book - r.mean(axis=1), w


def rotation():
    fee = (s.FEE["DAX"], s.FEE["MDAX"])
    p = pd.concat(pair(s.index("^GDAXI"), s.index("^MDAXI")), axis=1)
    ann = lambda d: d.mean() * 252  # noqa: E731
    v = pd.Series({k: ann(rotate(p, 252, 21, k, fee)[0]) for k in range(0, 21)})
    note("DE10", "check: A decided on each of 21 sessions", "1997-2021", f"excess {v.min():+.1%} to {v.max():+.1%}, median {v.median():+.1%}, month end {v[0]:+.1%}; above zero {(v > 0).sum()} of 21")
    late = pd.Series({k: ann(rotate(p, 252, 21, k, fee)[0].loc["2009-08":]) for k in range(0, 21)})
    note("DE10", "check: the same from August 2009", "2009-2021", f"excess {late.min():+.1%} to {late.max():+.1%}, median {late.median():+.1%}, above zero {(late > 0).sum()} of 21")
    g = pd.Series({(m, sk): ann(rotate(p, 21 * m, sk, 0, fee)[0]) for m in range(9, 16) for sk in (0, 21)})
    note("DE10", "check: look-backs of 9 to 15 months, with and without the last", "1997-2021", f"excess {g.min():+.1%} to {g.max():+.1%}, median {g.median():+.1%}, above zero {(g > 0).sum()} of 14")
    base, w = rotate(p, 252, 21, 0, fee)
    z = np.array([ann(rotate(p, 252, 21, 0, fee, shift=k)[0]) for k in range(126, len(w) - 126, 21)])
    note("DE10", "check: the same picks shifted in time", "1997-2021", f"real {ann(base):+.1%}; {np.mean(z >= ann(base)):.0%} of {len(z)} shifts do as well, mean {z.mean():+.1%}")
    for lab, a, b in (("Britain", "^FTSE", "^FTMC"), ("US", "^GSPC", "^MID")):
        q = pd.concat(pair(s.index(a), s.index(b)), axis=1)
        d, _ = rotate(q, 252, 21, 0)
        h = d.index[len(d) // 2]
        mo = d.groupby(d.index.to_period("M")).sum()
        note("DE10", f"check: {lab}, large or mid caps, 12-1", f"{d.index[0]:%Y-%m} to {d.index[-1]:%Y-%m}", f"excess {ann(d):+.1%} (t {s.nw(mo):.1f}), halves {ann(d[:h]):+.1%} / {ann(d[h:]):+.1%}")
    q = pd.concat(pair(s.fund("EXS1.DE"), s.fund("EXS3.DE")), axis=1)
    d, _ = rotate(q, 252, 21, 0)
    note("DE10", "check: the two funds, 12-1", f"{d.index[0]:%Y-%m} to {d.index[-1]:%Y-%m}", f"excess {ann(d):+.1%} (t {s.nw(d.groupby(d.index.to_period('M')).sum()):.1f})")


def winners():
    size = lf.load_french("europe_25_portfolios_me_prior_12_2", "avg_firm_size_monthly").loc["2005":"2021-12-31"].astype(float)
    print("median company size of the winner column, USD millions, fifths 1 to 5:", [round(size.iloc[:, 5 * k + 4].median()) for k in range(5)])
    w = lf.load_french("europe_25_portfolios_me_prior_12_2", "vw_returns_monthly").loc["2005":"2021-12-31"].astype(float)
    win, own = w.iloc[:, [9, 14, 19]].mean(axis=1), w.iloc[:, 5:20].mean(axis=1)
    b = win.cov(own) / own.var()
    a = win - b * own
    by = (win - own).groupby(win.index.year).sum()
    note("DE01", "check: Europe mid-size winners, beta and alpha to the size group", "2005-2021", f"beta {b:.2f}, alpha {a.mean() * 12:+.1%} (t {s.nw(a):.1f}, cash not deducted); years above {(by > 0).sum()} of {len(by)}, best year {by.max():+.1%}, worst {by.min():+.1%}")
    f = lib.french("europe_3_factors_daily__factors_daily")
    d = lib.french("europe_25_portfolios_me_prior_250_20_daily__vw_returns_daily").astype(float)
    book = d[["ME2 PRIOR5", "ME3 PRIOR5", "ME4 PRIOR5"]].mean(axis=1).dropna()
    grp = d.iloc[:, 5:20].mean(axis=1)
    mk = (f["Mkt-RF"] + f["RF"]).astype(float)
    days = book.index.intersection(mk.index)
    days = days[(days >= mk.index[273]) & (days <= s.END)]
    g = s.ga.gate_states(mk)
    e = ((stagger(g["trend"]) + stagger(g["turn"])) / 2).reindex(days)
    for p, q in (("1991", "2021"), ("2005", "2021"), ("2013", "2021")):
        k = days[(days >= p) & (days <= f"{q}-12-31")]
        o = ct.one(book[k], f["RF"].astype(float)[k], e[k], 20)
        note("DE01", "check: Europe mid-size winners behind half trend, half turning point, 20 bp", f"{k[0]:%Y-%m} to {k[-1]:%Y-%m}",
             f"{o['cagr']:.1%}, loss {o['mdd']:.0%}, invested {o['avg']:.0%}; winners held {o['plain_cagr']:.1%}, {o['plain_mdd']:.0%}; size group {lib.cagr(grp[k]):.1%}, {lib.max_dd(grp[k]):.0%}; same share loss {o['const_mdd']:.0%}, gain on it {o['gain']:+.1f} (t {o['t']:.1f}); gross of the book's own trades")


def data():
    for i, f_, n in (("^GDAXI", "EXS1.DE", "DAX"), ("^MDAXI", "EXS3.DE", "MDAX"), ("^SDAXI", "EXSE.DE", "SDAX")):
        a, b = pair(s.index(i), s.fund(f_))
        a, b = a["2009":], b["2009":]
        y = len(a) / 252
        ra, rb = a.pct_change(20).iloc[20::20], b.pct_change(20).iloc[20::20]
        print(n, a.index[0].date(), f"index {(a.iloc[-1] / a.iloc[0]) ** (1 / y) - 1:.2%}, fund {(b.iloc[-1] / b.iloc[0]) ** (1 / y) - 1:.2%}, 20-session correlation {ra.corr(rb):.4f}, largest gap {(ra - rb).abs().max():.2%}")


def ahead():
    price = s.index("^MDAXI")
    cut = pd.Timestamp("2010-06-15")
    fake = price.copy()
    fake[fake.index > cut] = fake[fake.index > cut] * np.linspace(1, 3, (fake.index > cut).sum())
    for k, v in s.gate_book(price, 0)[1].items():
        assert np.allclose(v[:cut], s.gate_book(fake, 0)[1][k][:cut]), k
    p = pd.concat(pair(s.index("^GDAXI"), price), axis=1)
    q = p.copy()
    q.loc[q.index > cut] *= np.random.default_rng(1).uniform(0.5, 2, (int((q.index > cut).sum()), 2))
    a, b = rotate(p, 252, 21, 0)[1][:cut], rotate(q, 252, 21, 0)[1][:cut]
    assert a.equals(b)
    print("look-ahead test passed")


if __name__ == "__main__":
    data()
    ahead()
    january()
    january_book()
    rotation()
    winners()
    with (s.HERE / "trials.csv").open("a", newline="") as fh:
        csv.writer(fh).writerows(s.ROWS)
