# ruff: noqa: E501
"""Area de_stocks: ideas, variants and readings, written on 26 Dec 2026 BEFORE any return was looked at.

DATA RULING. ``ext/de_midcaps`` (MDAX and SDAX members) and ``ext/intl_stocks`` (DAX members) hold survivors only, and the
sheet of the first says "No test may count a result on this set". This file therefore never opens a price of a single
German share. What is left: indices and index funds, and published portfolios that include dead companies.

LOCK. Assumed (no German lock is written down): everything from 2022-01-03 is locked. Every series is cut at 2021-12-31
on reading, before anything is computed.

Stock-level ideas, NOT screened on stocks (needs data); only the published premium is looked at, one series each:
  DE01 momentum in MDAX and SDAX, plain and behind a market gate   JKP Germany ret_12_1; long side: French Europe winners, by size
  DE02 52-week high                                                JKP Germany prc_highprc_252d
  DE03 drift after results                                         JKP Germany niq_su
  DE04 low volatility, and with cash profit                        JKP Germany ivol_capm_252d; cop_at
  DE05 run-up before the yearly dividend (stock level)             nothing published in the store
  DE06 index changes of MDAX and SDAX                              nothing published in the store
  DE07 directors' dealings                                         nothing in the store
Index-level ideas, screened (at most three variants, all fixed here):
  DE08 turn of the year, mid caps against large caps
       A MDAX less DAX, close of the first session from 20 December to the close of the last session of January, 1996-2021
       B the same from the last session of December
       C as A with the funds: SDAX (EXSE) less DAX (EXS1), 2008-2021
  DE09 dividend season in the index
       A DAX in March and April (the run-up before the May ex-dates), against its average for as many days
       B DAX in May and June (payouts are reinvested)
  DE10 DAX or MDAX, whichever was stronger; monthly, against half and half
       A 12 months without the last, B 6 months, C 3 months
  DE11 the MDAX fund behind the two market gates of area ``portfolio``, unchanged, in quarters (sessions 5, 10, 15, last)
       A trend, B turning point, C half of each; against holding and against the same average share held
Not screened: the DAX behind the gates (pf_gates_abroad did it), the winter half-year (ev49), turn of the month (knowledge base).
  DE12 mid caps follow large caps with a delay: dropped by reasoning, the delay is about a day and lag 1 trades after it.

Timing: signal on data through t-1, fill at the close of t. Costs a side: DAX fund 5 bp, MDAX fund 10 bp, SDAX fund 20 bp
(assumed, doubled beside); index results for a fund holder also lose the fund fee (0.16% DAX, 0.51% MDAX, 0.70% SDAX, from memory).
Published long side (DE01): 5 units moved a year (assumed) at 20 bp (Klar, van den Bongard: MDAX quoted half-spread 19 bp, SDAX 60).
Reading fixed first: an index idea is a candidate only if positive net at double cost, in both halves, with t of 2 or more.
"""

import csv
import datetime as dt
import os
import sys
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "2")
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(HERE.parent / "portfolio"), str(ROOT / "scripts/nl/data"), str(ROOT)]
import check_turn as ct  # noqa: E402
import gates_abroad as ga  # noqa: E402
import lib  # noqa: E402
import loaders_factors as lf  # noqa: E402
from stagger import stagger  # noqa: E402

END = pd.Timestamp("2021-12-31")
EXT = lib.STORE / "ext"
FEE = {"DAX": 0.0016, "MDAX": 0.0051, "SDAX": 0.0070}
BPS = {"DAX": 5, "MDAX": 10, "SDAX": 20}
ROWS = []


def note(idea, variant, period, figure):
    ROWS.append([idea, variant, period, figure, dt.date.today().isoformat()])
    print(f"{idea} | {variant} | {period} | {figure}")


def index(sym):
    d = pd.read_parquet(EXT / "index_daily/clean/daily.parquet", columns=["symbol", "close"])
    d = d[d.index <= END]
    return d.loc[d["symbol"] == sym, "close"].dropna().sort_index()


def fund(sym):
    d = pd.read_parquet(EXT / "index_daily/clean/paired_etfs.parquet", columns=["ticker", "adj_close", "volume"])
    d = d[d.index <= END]
    d = d[(d["ticker"] == sym) & (d["volume"] > 0)]
    return d["adj_close"].dropna().sort_index()


def cash(ix):
    """German call money, then the euro area policy rate; per session."""
    p = pd.read_parquet(EXT / "bis_policy_rates/clean/policy_daily.parquet").assign(date=lambda x: pd.to_datetime(x["date"]))
    p = p[(p["date"] <= END) & (p["area"] == "XM")].set_index("date")["rate"].dropna().sort_index()
    f = pd.read_parquet(EXT / "fx_rates/clean/fred.parquet")
    f = f[f.index <= END]
    f = f.loc[f["series"] == "IRSTCI01DEM156N", "value"].dropna().sort_index()
    k = pd.concat([f[f.index < p.index[0]], p])
    return k.reindex(k.index.union(ix)).ffill().reindex(ix) / 25200


def nw(x, lags=6):
    x = np.asarray(x, float)
    e = x - x.mean()
    v = e @ e + 2 * sum((1 - j / (lags + 1)) * (e[j:] @ e[:-j]) for j in range(1, lags + 1))
    return x.mean() / (np.sqrt(v) / len(x))


# ---------------------------------------------------------------- published premia
def published():
    names = {"ret_12_1": "DE01", "prc_highprc_252d": "DE02", "niq_su": "DE03", "ivol_capm_252d": "DE04", "cop_at": "DE04"}
    f = lf.load_jkp("all_countries_all_factors_monthly_vw_cap", location="deu", name=list(names), end="2021-12-31")
    m = lf.load_jkp("all_countries_mkt_monthly_vw_cap", location="deu", end="2021-12-31")["ret"]
    for n, i in names.items():
        r = f.loc[f["name"] == n, "ret"]
        for a, b in (("1990", "2004"), ("2005", "2021")):
            x = pd.concat([r, m], axis=1, keys=["r", "m"], sort=True).dropna().loc[a:b]
            if len(x) < 60:
                continue
            beta = x.cov().iloc[0, 1] / x["m"].var()
            al = x["r"] - beta * x["m"]
            note(i, f"JKP Germany {n}, top less bottom third, gross", f"{x.index[0]:%Y-%m} to {x.index[-1]:%Y-%m}",
                 f"{x.r.mean() * 12:+.1%} a year (t {nw(x.r):.1f}), beta {beta:+.2f}, alpha {al.mean() * 12:+.1%} (t {nw(al):.1f})")
    w = lf.load_french("europe_25_portfolios_me_prior_12_2", "vw_returns_monthly").loc[:"2021-12-31"].astype(float)
    print(list(w.columns))
    w = w.where(w > -0.99)
    for lab, rows in (("small to mid (size fifths 2 to 4)", (1, 2, 3)), ("largest fifth", (4,))):
        win = pd.concat([w.iloc[:, 5 * k + 4] for k in rows], axis=1).mean(axis=1)
        own = pd.concat([w.iloc[:, 5 * k:5 * k + 5].mean(axis=1) for k in rows], axis=1).mean(axis=1)
        for a, b in (("1990", "2004"), ("2005", "2021"), ("2013", "2021")):
            d = (win - own).loc[a:b].dropna()
            note("DE01", f"Europe winners less their size group, long side, {lab}", f"{d.index[0]:%Y-%m} to {d.index[-1]:%Y-%m}",
                 f"gross {d.mean() * 12:+.1%} a year (t {nw(d):.1f}); less 1.0 point cost {d.mean() * 12 - 0.01:+.1%}, double {d.mean() * 12 - 0.02:+.1%}; "
                 f"loss of winners {lib.max_dd(win.loc[a:b].dropna()):.0%}, of the group {lib.max_dd(own.loc[a:b].dropna()):.0%} (months)")


# ---------------------------------------------------------------- calendar windows
def windows(a, b, first, last, y0, y1):
    """Return of a (less b) from the close of first(year) to the close of last(year)."""
    out = {}
    for y in range(y0, y1 + 1):
        s, e = first(a.index, y), last(a.index, y)
        if s is None or e is None:
            continue
        q = [p.asof(e) / p.asof(s) - 1 for p in (a, b) if p is not None]
        n = ((a.index > s) & (a.index <= e)).sum()
        out[e.year] = (q[0] - sum(q[1:]), n)
    return pd.DataFrame(out, index=["r", "n"]).T


def tell(idea, variant, w, base, cost):
    """base = average return a session of the same series, taken off (extra)."""
    x = w["r"] - w["n"] * base
    h = len(x) // 2
    t = x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))
    note(idea, variant, f"{int(w.index[0])}-{int(w.index[-1])}",
         f"{len(x)} windows of {w.n.mean():.0f} sessions: mean {w.r.mean() * 1e4:+.0f} bp, extra {x.mean() * 1e4:+.0f} (t {t:.1f}), halves {x[:h].mean() * 1e4:+.0f} / {x[h:].mean() * 1e4:+.0f}, "
         f"median {x.median() * 1e4:+.0f}, up {(x > 0).mean():.0%}, without best two {x.sort_values()[:-2].mean() * 1e4:+.0f}; "
         f"mean net of {cost} bp {w.r.mean() * 1e4 - cost:+.0f}, double {w.r.mean() * 1e4 - 2 * cost:+.0f}")


def on_or_after(m, d, dy=0):
    def f(ix, y):
        s = ix[ix >= pd.Timestamp(y + dy, m, d)]
        return s[0] if len(s) and s[0].month == m else None
    return f


def last_of(m, dy=0):
    def f(ix, y):
        s = ix[(ix.year == y + dy) & (ix.month == m)]
        return s[-1] if len(s) else None
    return f


def calendar():
    dax, mdax = index("^GDAXI"), index("^MDAXI")
    ix = dax.index.intersection(mdax.index)
    d, m = dax[ix], mdax[ix]
    gap = (m.pct_change() - d.pct_change()).mean()
    jan = last_of(1, 1)
    c = 2 * (BPS["DAX"] + BPS["MDAX"])
    tell("DE08", "A MDAX less DAX, 20 Dec to end of January", windows(m, d, on_or_after(12, 20), jan, 1996, 2020), gap, c)
    tell("DE08", "B MDAX less DAX, end of December to end of January", windows(m, d, last_of(12), jan, 1996, 2020), gap, c)
    s, x = fund("EXSE.DE"), fund("EXS1.DE")
    ix = s.index.intersection(x.index)
    s, x = s[ix], x[ix]
    tell("DE08", "C SDAX fund less DAX fund, 20 Dec to end of January", windows(s, x, on_or_after(12, 20), jan, 2008, 2020),
         (s.pct_change() - x.pct_change()).mean(), 2 * (BPS["DAX"] + BPS["SDAX"]))
    b = dax.pct_change().mean()
    tell("DE09", "A DAX in March and April", windows(dax, None, last_of(2), last_of(4), 1988, 2021), b, 2 * BPS["DAX"])
    tell("DE09", "B DAX in May and June", windows(dax, None, last_of(4), last_of(6), 1988, 2021), b, 2 * BPS["DAX"])


# ---------------------------------------------------------------- rotation
def rotation():
    dax, mdax = index("^GDAXI"), index("^MDAXI")
    ix = dax.index.intersection(mdax.index)
    p = pd.concat([dax[ix], mdax[ix]], axis=1, keys=["DAX", "MDAX"])
    r = p.pct_change()
    fee = pd.Series(FEE) / 252
    me = pd.Series(ix, ix).groupby([ix.year, ix.month]).transform("max") == ix
    for v, (long, skip) in {"A 12 months without the last": (252, 21), "B 6 months": (126, 0), "C 3 months": (63, 0)}.items():
        s = p.shift(skip) / p.shift(long) - 1
        pick = (s["MDAX"] > s["DAX"]).astype(float).where(s.notna().all(axis=1))
        w = pick.shift(1).where(me).ffill().shift(1)  # signal through t-1, filled at the close of t, earns from t+1
        q = w.dropna().index
        w = w[q]
        net = r - fee
        gross = w * net.loc[q, "MDAX"] + (1 - w) * net.loc[q, "DAX"]
        move = w.diff().abs().fillna(0)
        half = net.loc[q].mean(axis=1)
        for mult in (1, 2):
            book = gross - move * mult * (BPS["DAX"] + BPS["MDAX"]) / 1e4
            d = (book - half)
            mo = d.groupby([q.year, q.month]).sum()
            h = len(mo) // 2
            note("DE10", f"{v}, cost x{mult}", f"{q[0]:%Y-%m} to {q[-1]:%Y-%m}",
                 f"{lib.cagr(book):.1%} a year, loss {lib.max_dd(book):.0%}; half and half {lib.cagr(half):.1%}, {lib.max_dd(half):.0%}; MDAX {lib.cagr(net.loc[q, 'MDAX']):.1%}, {lib.max_dd(net.loc[q, 'MDAX']):.0%}; "
                 f"DAX {lib.cagr(net.loc[q, 'DAX']):.1%}; excess on half {mo.mean() * 12:+.1%} (t {nw(mo):.1f}), halves {mo[:h].mean() * 12:+.1%} / {mo[h:].mean() * 12:+.1%}; {move.sum() / (len(q) / 252):.1f} switches a year")


# ---------------------------------------------------------------- MDAX behind the gates
def gate_book(price, fee):
    r = price.pct_change().dropna()
    g = ga.gate_states(r)
    e = {"A trend": stagger(g["trend"]), "B turning point": stagger(g["turn"])}
    e["C half of each"] = (e["A trend"] + e["B turning point"]) / 2
    return r - fee / 252, e


def gates():
    price = index("^MDAXI")
    r, e = gate_book(price, FEE["MDAX"])
    days = r.index[273:]
    b, rf = r[days], cash(days)
    half = days[len(days) // 2]
    for v, x in e.items():
        x = x.reindex(days)
        for bps in (10, 20):
            o = ct.one(b, rf, x, bps)
            parts = [ct.one(b[k], rf[k], x[k], bps) for k in (days < half, days >= half)]
            note("DE11", f"MDAX fund (index less fee), {v}, {bps} bp", f"{days[0]:%Y-%m} to {days[-1]:%Y-%m}",
                 f"{o['cagr']:.1%} a year, loss {o['mdd']:.0%}, invested {o['avg']:.0%}; held {o['plain_cagr']:.1%}, {o['plain_mdd']:.0%}; same share held loss {o['const_mdd']:.0%}, gain on it {o['gain']:+.1f} points (t {o['t']:.1f}), "
                 f"halves {parts[0]['gain']:+.1f} / {parts[1]['gain']:+.1f}, growth less holding {parts[0]['cagr'] - parts[0]['plain_cagr']:+.1%} / {parts[1]['cagr'] - parts[1]['plain_cagr']:+.1%} (split {half:%Y-%m})")
    x = e["C half of each"].reindex(days)
    print("order sessions a year", round((x.diff().abs() > 1e-9).sum() / (len(days) / 252), 1), "moved a year", round(x.diff().abs().sum() / (len(days) / 252), 2))
    tab = pd.DataFrame({k: ct_year(b, rf, v.reindex(days)) for k, v in e.items()} | {"held": b.groupby(b.index.year).apply(lambda q: (1 + q).prod() - 1)})
    print((tab * 100).round(1).to_string())


def ct_year(b, rf, x):
    r = x * b + (1 - x) * rf - x.diff().abs().fillna(0) * 10 / 1e4
    return r.groupby(r.index.year).apply(lambda q: (1 + q).prod() - 1)


def main():
    published()
    calendar()
    rotation()
    gates()
    new = not (HERE / "trials.csv").exists()
    with (HERE / "trials.csv").open("a", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["idea", "variant", "period", "figure", "date"])
        w.writerows(ROWS)


if __name__ == "__main__":
    main()
