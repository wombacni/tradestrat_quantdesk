# ruff: noqa: E501, B007, B023, UP031
"""The fund-based candidates with their European funds, same rules, no variant, one look each (26 Dec 2026).

Signals are computed from the US series exactly as screened (they are read, not bought). Only what is HELD changes:
the European listing, from the first date its history is usable, filled at the first European close at or after the
close the US rule would have traded. Development only; the last European day is 2021-12-30. Figures in USD and EUR
(EUR = the same book seen by a euro investor who does not hedge). Cost 5 bp a side as in the screens."""
import importlib.util
import sys
from pathlib import Path

import exlib as x
import numpy as np
import pandas as pd

SEARCH = Path(__file__).resolve().parents[1]


def module(area, name, alias):
    sys.path.insert(0, str(SEARCH / area))
    spec = importlib.util.spec_from_file_location(alias, SEARCH / area / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    sys.modules[alias] = m
    spec.loader.exec_module(m)
    return m


etf = module("etf_allocation", "lib", "lib")          # simulate, bill
LAST = pd.Timestamp("2021-12-30")
spy = x.us("SPY")
DAYS = spy.loc[:LAST].index
FX = x.usd_per_eur().reindex(DAYS.union(x.usd_per_eur().index)).ffill().reindex(DAYS)
RF = etf.bill(DAYS)


def eu_ret(ticker, us_sym, ccy="EUR"):
    """Daily return in USD (hedged lines: as quoted) of a European listing on US sessions; NaN before it exists.
    A day on which Europe is shut takes the next European close (the price an order would get)."""
    p, _, _ = x.clean(ticker, us_sym, ccy)
    on = p.reindex(DAYS.union(p.index)).bfill().reindex(DAYS)
    on[DAYS < p.index[0]] = np.nan
    return on.pct_change(fill_method=None)


def us_ret(sym):
    return x.us(sym).reindex(DAYS).pct_change(fill_method=None)


def figures(r, start, end=LAST):
    r = r.loc[start:end].dropna()
    rf = RF.reindex(r.index)
    out = {}
    for lab, s in (("USD", r), ("EUR", (1 + r) * FX.shift(1).reindex(r.index) / FX.reindex(r.index) - 1)):
        s = s.dropna()
        v = (1 + s).cumprod()
        out[lab] = (float(v.iloc[-1] ** (252 / len(s)) - 1), float((v / v.cummax().clip(lower=1) - 1).min()))
    e = r - rf
    out["sharpe"] = float(e.mean() / e.std() * 252**0.5)
    return r.index[0].date(), r.index[-1].date(), out


rows = []


def report(idea, variant, series, start, end=LAST):
    a, z, o = figures(series, start, end)
    s = (f"USD {o['USD'][0]:.1%}, loss {o['USD'][1]:.0%}, Sharpe {o['sharpe']:.2f}; "
         f"EUR {o['EUR'][0]:.1%}, loss {o['EUR'][1]:.0%}")
    print(f"{idea:12s} {variant:44s} {a}..{z} {s}")
    x.log_trial(idea, variant, f"{a}..{z}", s)


def ea52():
    d = x.us("DBC").reindex(DAYS)
    up = (d > d.rolling(100).mean()).astype(float).where(d.rolling(100).mean().notna())
    t = pd.DataFrame({"TIP": up, "IEF": 1 - up})
    t = t.where(etf.rebalance_days(DAYS, "W") & up.notna())
    start = x.clean("IUSM.DE", "IEF", "EUR")[0].index[0]
    for name, rets in (("US funds TIP or IEF", pd.DataFrame({"TIP": us_ret("TIP"), "IEF": us_ret("IEF")})),
                       ("IUST or IUSM", pd.DataFrame({"TIP": eu_ret("IUST.DE", "TIP"), "IEF": eu_ret("IUSM.DE", "IEF")}))):
        r, _, _ = etf.simulate(t.loc[start:], rets.loc[start:], RF.loc[start:], 0.0005)
        report("exec_EA52", name, r, start)
        half = rets.loc[r.index].mean(axis=1)
        report("exec_EA52", name + ": half and half", half, r.index[0])


def ea03():
    s = (spy.reindex(DAYS) > spy.rolling(200).mean().reindex(DAYS)).astype(float)
    start = x.clean("DBPG.DE", "SSO", "EUR")[0].index[0]
    t = pd.DataFrame({"L": s}).where(s != s.shift(1))
    t.loc[DAYS[DAYS >= start][0], "L"] = s.loc[DAYS[DAYS >= start][0]]
    for name, lev, one, lt, ot in (("SSO or bills", "SSO", "SPY", us_ret("SSO"), us_ret("SPY")),
                                   ("DBPG or bills", "SSO", "SPY", eu_ret("DBPG.DE", "SSO"), eu_ret("SXR8.DE", "SPY"))):
        r, _, _ = etf.simulate(t.loc[start:], pd.DataFrame({"L": lt}).loc[start:], RF.loc[start:], 0.0005)
        report("exec_EA03", name, r, r.index[0])
        report("exec_EA03", name + f": {'SPY' if name.startswith('SSO') else 'SXR8'} held", ot, r.index[0])


def ev20():
    events = module("events", "bondauction", "bondauction")
    au = events.T("30-Year")
    start = x.clean("IS04.DE", "TLT", "EUR")[0].index[0]
    ix = DAYS
    me = pd.Series(range(len(ix)), index=ix).groupby(ix.to_period("M")).max()
    for name, ret, delay in (("TLT, bought the auction day (as screened)", us_ret("TLT"), 0),
                             ("IS04, bought at the next Xetra close", eu_ret("IS04.DE", "TLT"), 1)):
        pos = pd.Series(0.0, ix)
        for d in au[(au >= start) & (au <= LAST)]:
            i = ix.searchsorted(d)
            z = me[ix[i].to_period("M")]
            pos.iloc[i + 1 + delay : z + 1] = 1
        net = pos * ret + (1 - pos) * RF - pos.diff().abs().fillna(0) * 5 / 1e4
        report("exec_ev20", name, net, start)
        report("exec_ev20", name.split(",")[0] + " held", ret, start)


def momentum():
    for p in ("portfolio",):
        sys.path.insert(0, str(SEARCH / p))
    del sys.modules["lib"]
    pl = module("portfolio", "lib", "lib")
    sr = module("portfolio", "screen_risk", "screen_risk")
    ct = module("portfolio", "check_turn", "check_turn")
    st = module("portfolio", "stagger", "stagger")
    half = pd.concat([pl.load("ndx5"), pl.load("sp5")], axis=1, sort=True).loc["2008-03-03":LAST].mean(axis=1)
    days = half.index
    rf = pl.tbill(days)
    e = sr.monthly(ct.turn(pl.fund("SPY"), "turn_out"), 1.0)
    ib = eu_ret("IB01.L", "BIL", "USD").reindex(days)
    cash = ib.fillna(rf)                                  # IB01 from its launch, the T-bill before it
    mom = st.filtered(half, cash, e, 5)
    report("exec_filter", "US cash (T-bill) while out", st.filtered(half, rf, e, 5), days[0])
    report("exec_filter", "IB01 while out from 2019", mom, days[0])
    report("exec_two", "T-bill calm half, US", st.mix(st.filtered(half, rf, e, 5), rf), days[0])
    report("exec_two", "T-bill calm half, IB01 from 2019", st.mix(mom, cash), days[0])
    g0 = x.clean("4GLD.DE", "GLD", "EUR")[0].index[0]
    for name, gold in (("gold calm half, GLD", us_ret("GLD")), ("gold calm half, Xetra-Gold", eu_ret("4GLD.DE", "GLD"))):
        gd = days[days >= g0][1:]
        report("exec_two", name, st.mix(mom.loc[gd], gold.reindex(gd).fillna(0)), gd[0])
    rb(pl, sr, st, half, e)


def rb(pl, sr, st, half, e):
    """rb_core rebuilt: inverse-volatility weights (63, 252, 756 days; with and without commodities; the six cells
    averaged), decided at each month end on the US series, filled at the next close; 5 bp."""
    legs = ["SPY", "IEF", "GLD", "DBC"]
    u = pd.DataFrame({s: us_ret(s) for s in legs})
    cells = []
    month_last = pd.Series(DAYS.to_period("M"), DAYS)
    month_last = month_last != month_last.shift(-1)
    for n in (63, 252, 756):
        for assets in (legs[:3], legs):
            sd = u[assets].apply(lambda c: c.rolling(n, min_periods=252 if n > 63 else 63).std())
            w = (1 / sd).div((1 / sd).sum(axis=1), axis=0).reindex(columns=legs).fillna(0)
            cells.append(w)
    target = (sum(cells) / len(cells)).where(month_last & u.SPY.notna()).loc["2007-12-01":]
    euro = pd.DataFrame({"SPY": eu_ret("SXR8.DE", "SPY"), "IEF": eu_ret("IUSM.DE", "IEF"),
                         "GLD": eu_ret("4GLD.DE", "GLD"), "DBC": eu_ret("XDBC.DE", "DBC", "hedged")})
    start = euro.dropna().index[0]
    xa = pl.load("xa_trend")
    rec = pl.load("rb_core")
    for name, rets in (("rebuilt on US funds", u), ("European funds", euro)):
        r, _, _ = etf.simulate(target.loc[start:], rets.loc[start:], RF.loc[start:], 0.0005)
        r = r.loc[:"2018-12-31"]
        report("exec_rbcore", name, r, r.index[0], "2018-12-31")
        calm = pd.concat([r, xa.reindex(r.index)], axis=1).mean(axis=1)
        m = st.filtered(half.loc[r.index], pl.tbill(r.index), e, 5)
        report("exec_two", f"rb_core {name} + xa_trend (US record)", st.mix(m, calm), r.index[0], "2018-12-31")
    common = r.index.intersection(rec.index)
    report("exec_rbcore", "record rb_core (check of the rebuild)", rec.loc[common], common[0], "2018-12-31")


if __name__ == "__main__":
    ea52()
    ea03()
    ev20()
    momentum()
