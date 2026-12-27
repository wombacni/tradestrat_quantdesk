# ruff: noqa: E501, B023
"""Sceptic's check of pf_lt05 (26 Dec 2026). No new rule: an independent rebuild from the raw vintage files, the
spells out of the market, bootstraps over spells, paired comparisons and neighbours (only to measure luck).
Everything is cut at 2021-12-31 on reading. Parts: data, spells, compare, luck. Run: python lt05_sceptic.py"""

import check_turn as ct
import lib
import lit
import numpy as np
import pandas as pd
import screen_risk as sr
from stagger import stagger

END = pd.Timestamp("2021-12-31")
rng = np.random.default_rng(7)
mk = lib.market()
mkt = mk["mkt"]
DAYS = mkt.index[mkt.index >= "1961-04-17"]
W = lit.winners()
trials = []


def log(variant, book, figure):
    trials.append({"idea": "pf_lt05_sceptic", "variant": variant, "book": book, "period": "1961-04-17 2021-12-31", "figure": figure})


# ------------------------------------------------------------------ own signal from the raw vintage files
def vintages():
    parts = []
    for f in sorted((lib.STORE / "ext/calendars/raw/alfred/vint/UNRATE").glob("*.csv")):
        x = pd.read_csv(f, index_col=0, parse_dates=True, na_values=".")
        x.columns = pd.to_datetime([c.rsplit("_", 1)[1] for c in x.columns])
        x = x.loc[:, x.columns <= END]
        if x.shape[1]:
            parts.append(x.apply(pd.to_numeric, errors="coerce").rename_axis("obs").melt(ignore_index=False, var_name="vint").dropna().reset_index())
    return pd.concat(parts).drop_duplicates(["obs", "vint"])


V = vintages()
TAB = V.pivot(index="obs", columns="vint", values="value").sort_index()
start0 = TAB.columns[0]
firsts = V[~V.obs.isin(TAB[start0].dropna().index)].sort_values("vint").groupby("obs").first()  # vint, value


def ue(mode="first", n=12, months_late=0):
    """1 where the last known rate is above its n-month mean. mode first: first prints; asof: the whole vintage of that day.
    A release of day v counts from the close of v (or v plus months_late months)."""
    out = {}
    if mode == "first":
        for k in range(n, len(firsts) + 1):
            w = firsts.value.iloc[k - n:k]
            out[firsts.vint.iloc[k - 1] + pd.DateOffset(months=months_late)] = float(w.iloc[-1] > w.mean() + 1e-9)
    else:
        for v in TAB.columns:
            w = TAB[v].dropna().iloc[-n:]
            out[v + pd.DateOffset(months=months_late)] = float(w.iloc[-1] > w.mean() + 1e-9)
    s = pd.Series(out).sort_index()
    return s.reindex(s.index.union(mkt.index)).ffill().reindex(mkt.index)


def under(n=10, r=mkt):
    lv = (1 + r).cumprod()
    m = lv.groupby(lv.index.to_period("M")).last()
    per = lv.index.to_period("M")
    past = m.rolling(n - 1).sum().shift(1).reindex(per).to_numpy()  # the n-1 month ends before the current month
    return pd.Series(lv.to_numpy() < (past + lv.to_numpy()) / n, lv.index) & ~np.isnan(past)


def hold(out_state):
    """Own monthly timing: state at the close of the last session but one, traded at the last close, held next month."""
    g = pd.Series(np.arange(len(out_state)), out_state.index).groupby(out_state.index.to_period("M"))
    e = pd.Series(np.nan, out_state.index)
    for _, i in g:
        last = i.iloc[-1]
        if last + 1 < len(e):
            e.iloc[last + 1] = 0.0 if out_state.iloc[last - 1] else 1.0
    return e.ffill().fillna(1.0)


def res(book, e, bps):
    e = e.reindex(book.index).fillna(1.0).loc[DAYS]
    out, r = lit.judge(book.loc[DAYS], lib.tbill(DAYS), e, bps)
    return out, r, e


def line(name, o, tag="market"):
    f = f"cagr {o['cagr']:.4f}, mdd {o['mdd']:.3f}, sharpe {o['sharpe']:.2f}, gain {o['gain']:.2f} t {o['t']:.2f}, avg {o['avg']:.3f}, trades {o['turn_a']:.2f}"
    print(f"{tag:7s}{name:44s}{f}")
    log(name, tag, f)


print("== 1 data")
print("raw vintages", TAB.shape[1], start0.date(), TAB.columns[-1].date(), "| first prints", len(firsts), "missing months", len(pd.period_range(firsts.index[0], firsts.index[-1], freq="M")) - len(firsts))
lag = (firsts.vint - (firsts.index + pd.offsets.MonthEnd(0))).dt.days
print("days from month end to release: min/median/max", lag.min(), lag.median(), lag.max(), "| before month end:", int((lag <= 0).sum()), firsts.vint[lag <= 0].dt.date.tolist()[:12])
print("releases on a non-session day:", int((~firsts.vint.isin(mkt.index)).sum()))
clean = pd.read_parquet(lib.STORE / "ext/calendars/clean/first_releases.parquet")
clean = clean[(clean.series == "UNRATE") & (clean.vintage <= END)].set_index("period")
print("clean table equals my first prints:", bool(np.allclose(clean.value, firsts.value) and (clean.vintage.to_numpy() == firsts.vint.to_numpy()).all()))
rev = []
for o, r_ in firsts.iterrows():
    row = TAB.loc[o].dropna()
    rev.append(row.iloc[-1] - r_.value)
rev = np.array(rev)
print("last value in the 18-month window minus first print: share changed", round((np.abs(rev) > 0.049).mean(), 2), "largest", rev.min().round(2), rev.max().round(2))
u_old = lit.unemployment(DAYS)
a, b, c = ue().loc[DAYS], ue("asof").loc[DAYS], under().loc[DAYS]
print("own first-print signal differs from lit.unemployment on days:", int((a != u_old).sum()), "| from the as-known vintage signal:", int((a != b).sum()), "of", len(DAYS))
G = under() & (ue() == 1)
e0 = hold(G).loc[DAYS]
lit_e = sr.monthly(1.0 - (lit.price_under(mkt) & (lit.unemployment(mkt.index[mkt.index >= "1960-06-01"]).reindex(mkt.index).ffill() == 1)).astype(float), 1.0).loc[DAYS]
print("own exposure differs from lit.py's on days:", int((e0 != lit_e).sum()), sorted({str(x.to_period('M')) for x in DAYS[(e0 != lit_e).to_numpy()]}))
for tag, bk, bps in (("market", mkt, 5), ("W", W, 10)):
    for name, s in {"rebuilt, first prints": ue(), "as-known vintage of the day": ue("asof"), "first prints, one month later": ue(months_late=1),
                    "first prints, two months later": ue(months_late=2)}.items():
        o, _, _ = res(bk, hold(under() & (s == 1)), bps)
        line(name, o, tag)

print("\n== 2 spells")
rf = lib.tbill(DAYS)


def spells(book, e, bps, show=True):
    x = (book.loc[DAYS] - rf)
    ident = (e.diff().abs() > 0.5).cumsum()
    mu, rows = x.mean(), []
    lr = np.log1p(book.loc[DAYS]) - np.log1p(rf)
    for _, d in e[e < 0.5].groupby(ident[e < 0.5]):
        i = d.index
        sm = (1 + book.loc[i]).prod() - 1
        rows.append({"out from": i[0].date(), "back after": i[-1].date(), "days": len(i), "book": sm * 100, "bills": ((1 + rf.loc[i]).prod() - 1) * 100,
                     "net gain log %": -lr.loc[i].sum() * 100 - 2 * bps / 100, "same-exposure pts": (len(i) * mu - x.loc[i].sum()) * 100 - 2 * bps / 100})
    s = pd.DataFrame(rows)
    if show:
        print(s.round(1).to_string(index=False))
    return s


def summary(s, e, years, label):
    for col in ("net gain log %", "same-exposure pts"):
        v = s[col].to_numpy()
        o = np.sort(v)[::-1]
        n = len(v)
        B = rng.choice(v, (20000, n)).sum(1) / years
        t = v.mean() / v.std(ddof=1) * n**0.5
        print(f"{label:9s}{col:20s} n {n}, winners {(v > 0).sum()}, a year: all {v.sum() / years:+.2f}, without best {o[1:].sum() / years:+.2f}, best two {o[2:].sum() / years:+.2f}, best three {o[3:].sum() / years:+.2f};"
              f" bootstrap over spells 95% {np.quantile(B, .025):+.2f} to {np.quantile(B, .975):+.2f}, share<=0 {(B <= 0).mean():.3f}; t over spells {t:.2f}; median spell {np.median(v):+.1f}; effective n {v.clip(0).sum()**2 / (v.clip(0)**2).sum():.1f}")


yrs = len(DAYS) / 252
for tag, bk, bps in (("market", mkt, 5), ("W", W, 10)):
    print(tag)
    s = spells(bk, e0, bps)
    summary(s, e0, yrs, tag)
    # spells less than 12 months apart belong to one market fall
    cl = ((pd.to_datetime(s["out from"]) - pd.to_datetime(s["back after"]).shift(1)).dt.days > 365).cumsum()
    g = s.groupby(cl.to_numpy())[["net gain log %", "same-exposure pts"]].sum()
    g.insert(0, "from", s.groupby(cl.to_numpy())["out from"].first())
    print(g.round(1).to_string(index=False))
    summary(g, e0, yrs, tag + " cl")
    log("spells", tag, f"{len(s)} spells, {len(g)} falls")

# cycles: from one exit to the next; whole histories rebuilt from resampled cycles
def cycle_boot(book, e, bps, n=5000):
    r = lit.run(book.loc[DAYS], rf, e, bps)
    x = pd.DataFrame({"r": np.log1p(r), "b": np.log1p(book.loc[DAYS]), "x": book.loc[DAYS] - rf, "o": r - rf, "e": e})
    cid = ((e.diff() < -0.5).cumsum())
    a = x.groupby(cid).sum()
    a["n"] = x.groupby(cid).size()
    M = a.to_numpy()
    k = rng.integers(0, len(M), (n, len(M)))
    s = M[k].sum(1)
    N = s[:, 5]
    grow = (s[:, 0] - s[:, 1]) / N * 252 * 100
    gain = (s[:, 3] - s[:, 4] / N * s[:, 2]) / N * 252 * 100
    q = lambda z: f"{np.median(z):+.2f} ({np.quantile(z, .025):+.2f} to {np.quantile(z, .975):+.2f}), share<=0 {(z <= 0).mean():.3f}"  # noqa: E731
    return len(M), q(grow), q(gain)


for tag, bk, bps in (("market", mkt, 5), ("W", W, 10)):
    n, g1, g2 = cycle_boot(bk, e0, bps)
    print(tag, "whole cycles resampled, n", n, "| growth above holding:", g1, "| gain at same exposure:", g2)
    # the same path of exits put on other dates
    x = (bk.loc[DAYS] - rf).to_numpy()
    ev = e0.to_numpy()
    real = ((ev - ev.mean()) * x).mean() * 25200
    fx, fe = np.fft.rfft(x), np.fft.rfft(ev - ev.mean())
    allrot = np.fft.irfft(fx * np.conj(fe), len(x)) / len(x) * 25200
    print(tag, "gain before costs", round(real, 2), "| share of all", len(x), "rotations at least as good:", round(float((allrot >= real - 1e-9).mean()), 4))

print("\n== 3 comparisons, same days")
forms = {"gate": G, "price alone": under(), "unemployment alone": ue() == 1, "turning point": ct.turn(mkt, "turn_out") < 0.5}


def pair(a, b, rfx, n=4000, block=504):
    """Paired stationary bootstrap, blocks of two years: difference of growth, of Sharpe and of the largest loss."""
    A, Bv, f = a.to_numpy(), b.to_numpy(), rfx.to_numpy()
    st, ln = lib.stats.draw_blocks(len(A), n, block, np.random.default_rng(11))
    out = []
    for i in range(n):
        ix = lib.stats.blocks_to_indices(st[i:i + 1], ln[i:i + 1], len(A))[0]
        p, q, ff = A[ix], Bv[ix], f[ix]
        out.append((lib.cagr(p) - lib.cagr(q), lib.sharpe(p, ff) - lib.sharpe(q, ff), lib.max_dd(p) - lib.max_dd(q)))
    o = np.array(out)
    return [(np.quantile(o[:, j], .025), np.quantile(o[:, j], .975), (o[:, j] <= 0).mean()) for j in range(3)]


for tag, bk, bps in (("market", mkt, 5), ("W", W, 10)):
    for kind in ("month end", "quarters"):
        R, E = {}, {}
        for name, st in forms.items():
            sig = 1.0 - st.astype(float)
            e = hold(st) if kind == "month end" else stagger(sig)
            o, R[name], E[name] = res(bk, e, bps)
            line(f"{name}, {kind}", o, tag)
        R["held"] = bk.loc[DAYS]
        R["constant at the gate's average"] = lib.blend(bk.loc[DAYS], rf, E["gate"].mean())
        for other in ("price alone", "unemployment alone", "turning point", "held", "constant at the gate's average"):
            d = R["gate"] - R[other]
            t = lib.stats.mean_t(d)["t"]
            p = pair(R["gate"], R[other], rf)
            print(f"  gate minus {other:32s} growth {100 * (lib.cagr(R['gate']) - lib.cagr(R[other])):+.2f} ({100 * p[0][0]:+.2f} to {100 * p[0][1]:+.2f}; share<=0 {p[0][2]:.2f}), t {t:.2f}; "
                  f"Sharpe {lib.sharpe(R['gate'], rf) - lib.sharpe(R[other], rf):+.2f} ({p[1][0]:+.2f} to {p[1][1]:+.2f}); loss {100 * (lib.max_dd(R['gate']) - lib.max_dd(R[other])):+.0f} ({100 * p[2][0]:+.0f} to {100 * p[2][1]:+.0f}; share<=0 {p[2][2]:.2f})")
        if kind == "month end" and tag == "market":
            g, tp, pr = (E[k] < 0.5 for k in ("gate", "turning point", "price alone"))
            print("days out: gate", int(g.sum()), "turning", int(tp.sum()), "price", int(pr.sum()), "| gate out and turning out", int((g & tp).sum()), "| correlation of exposure", round(E["gate"].corr(E["turning point"]), 2))
            for k in E:
                print("   ", k, "exits", int((E[k].diff() < -0.5).sum()), "share out", round(1 - E[k].mean(), 3))
            x = (R["gate"] - R["turning point"]).groupby(DAYS.year).sum() * 100
            print("gate minus turning point by year, largest:", x.reindex(x.abs().sort_values(ascending=False).index).head(8).round(1).to_dict(), "sum", round(x.sum(), 1))
            for a, z in (("1961", "1975"), ("1976", "1990"), ("1991", "2005"), ("2006", "2021")):
                y = {k: round(100 * lib.cagr(v.loc[a:z]), 1) for k, v in R.items()}
                print("   ", a, z, y)
            print("exits 1961-2021 gate by decade", (E["gate"].diff() < -0.5).groupby(DAYS.year // 10 * 10).sum().to_dict())
            q = stagger(1.0 - G.astype(float)).loc[DAYS]
            print("quarters: order sessions a year", round((q.diff().abs() > 1e-9).sum() / yrs, 2))
        if kind == "month end":
            for a, z in (("since publication 2016-03", "2016-03-01"),):
                print("  ", a, {k: (round(100 * lib.cagr(v.loc[z:]), 1), round(100 * lib.max_dd(v.loc[z:]))) for k, v in R.items()})

print("\n== 4 neighbours (luck only)")
UE = {n: ue(n=n) for n in (11, 12, 13)}
for tag, bk, bps in (("market", mkt, 5), ("W", W, 10)):
    tab = []
    for p in (9, 10, 11):
        for n in (11, 12, 13):
            st = under(p) & (UE[n] == 1)
            o, _, _ = res(bk, hold(st), bps)
            line(f"price {p}, unemployment {n}", o, tag)
            tab.append((o["cagr"], o["mdd"], o["gain"], o["t"]))
    t = np.array(tab)
    print(tag, "nine settings: cagr", t[:, 0].min().round(4), t[:, 0].max().round(4), "mdd", t[:, 1].min().round(3), t[:, 1].max().round(3), "gain", t[:, 2].min().round(2), t[:, 2].max().round(2), "t", t[:, 3].min().round(2), t[:, 3].max().round(2))
lib.log_trial(trials)

print("\n== 5 falls one by one, and the desk's books")
FALLS = {"1962": ("1961-12-01", "1963-12-31"), "1966": ("1966-01-03", "1967-12-29"), "1968-70": ("1968-11-01", "1972-12-29"), "1973-74": ("1973-01-02", "1979-12-31"),
         "1980-82": ("1980-01-02", "1983-12-30"), "1987": ("1987-08-01", "1989-12-29"), "1990": ("1990-06-01", "1991-12-31"), "1998": ("1998-06-01", "1999-12-31"),
         "2000-02": ("2000-03-01", "2006-12-29"), "2007-09": ("2007-10-01", "2013-12-31"), "2020": ("2020-01-02", "2021-12-31")}
for tag, bk, bps in (("market", mkt, 5), ("W", W, 10)):
    R = {k: res(bk, hold(st), bps)[1] for k, st in forms.items() if k in ("gate", "turning point", "price alone")}
    R["held"] = bk.loc[DAYS]
    R["constant"] = lib.blend(bk.loc[DAYS], rf, e0.mean())
    print(tag, "largest loss inside each stretch, %")
    print(pd.DataFrame({k: {f: round(100 * lib.max_dd(r.loc[a:z])) for f, (a, z) in FALLS.items()} for k, r in R.items()}).T.to_string())
    d = R["gate"] - R["turning point"]
    for drop in ((), (2008,), (2008, 1969)):
        y = d[~d.index.year.isin(drop)]
        print("  gate minus turning point without", drop, "points a year", round(y.mean() * 25200, 2), "t", round(lib.stats.mean_t(y)["t"], 2))
    log("gate against turning point without 2008 and 1969", tag, f"{y.mean() * 25200:.2f}")
u12 = ue() == 1
n5, s5 = lit.desk()
for tag, bk, idx in (("N5", n5, lib.fund("QQQ")), ("S5", s5, lib.fund("SPY"))):
    st = {"gate": under(10, idx) & u12.reindex(idx.index).ffill(), "turning point": ct.turn(idx, "turn_out") < 0.5}
    f = lib.tbill(bk.index)
    for kind in ("month end", "quarters"):
        r = {}
        for k, s in st.items():
            e = (hold(s) if kind == "month end" else stagger(1.0 - s.astype(float))).reindex(bk.index).fillna(1.0)
            r[k] = lit.run(bk, f, e, 5)
        d = r["gate"] - r["turning point"]
        p = pair(r["gate"], r["turning point"], f, n=2000)
        fig = f"growth {100 * (lib.cagr(r['gate']) - lib.cagr(r['turning point'])):+.2f} ({100 * p[0][0]:+.1f} to {100 * p[0][1]:+.1f}), t {lib.stats.mean_t(d)['t']:.2f}, loss {100 * lib.max_dd(r['gate']):.0f} against {100 * lib.max_dd(r['turning point']):.0f}"
        print(tag, kind, "gate minus turning point:", fig)
        trials.append({"idea": "pf_lt05_sceptic", "variant": f"gate minus turning point, {kind}", "book": tag, "period": lit.span(bk), "figure": fig})
base = hold(G).loc[DAYS]
print("months in which a neighbour's holding differs from 10/12:", {(p, n): int((hold(under(p) & (UE[n] == 1)).loc[DAYS] != base).groupby(DAYS.to_period("M")).max().sum()) for p in (9, 10, 11) for n in (11, 12, 13)})
old = pd.read_csv(lib.HERE / "trials.csv")
o = old[(old.idea == "pf_lt05_check") & old.variant.str.startswith("day ") & old.book.isin(["market", "W"])]
g = o.assign(g=o.figure.str.extract(r"gain (-?[\d.]+)")[0].astype(float))
print("rank of the month end among 21 decision days:", {b: int(x.g.rank(ascending=False)[x.variant == "day 0"].iloc[0]) for b, x in g.groupby("book")})
print("earlier looks:", old[old.idea.isin(["pf_lt05", "pf_lt05_check"])].idea.value_counts().to_dict(), "| rows in this area before:", int((old.idea != "pf_lt05_sceptic").sum()))
lib.log_trial(trials)
