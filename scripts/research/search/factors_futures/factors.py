# ruff: noqa: E501
"""F1 factor momentum (US themes), F2 the same in 22 countries, F4a volatility management, F4b value timing."""

import numpy as np
import pandas as pd
from lib import CUT, F, french, held, jkp, log, monthly, nw_alpha, past, report, stats

PER = {"1928-1963": ("1928", "1963"), "1964-2015": ("1964", "2015"), "2016-2021": ("2016", "2021"),
       "2019-2021": ("2019", "2021"), "1964-2021": ("1964", "2021")}
CPER = {"1991-2015": ("1991", "2015"), "2016-2021": ("2016", "2021"), "1991-2021": ("1991", "2021")}
COUNTRIES = "can gbr deu fra jpn aus che nld swe ita esp hkg sgp bel dnk nor fin aut nzl isr irl prt".split()
RULES = {"V1": (252, "ts"), "V2": (252, "xs"), "V3": (21, "ts")}


def fm(daily, n, kind):
    """Factor momentum book (gross, long-short weights summing to 1 in absolute value) and the always-long book."""
    def sig():
        p = past(daily, n)
        if kind == "ts":
            s = np.sign(p)
        else:
            rk = p.rank(axis=1, ascending=False)
            k = p.notna().sum(axis=1) // 2
            s = (rk.le(k, axis=0)).astype(float) - (rk.gt(p.notna().sum(axis=1) - k, axis=0)).astype(float)
            s = s.where(p.notna())
        return s.div(s.notna().sum(axis=1), axis=0)

    w = held(sig, daily, "M")
    r = (w * daily).sum(axis=1, min_count=1)
    ew = held(lambda: daily.notna().astype(float).div(daily.notna().sum(axis=1), axis=0), daily, "M")
    b = (ew * daily).sum(axis=1, min_count=1)
    turn = w.fillna(0).diff().abs().sum(axis=1).mean() * 252
    ok = r.notna() & b.notna()
    return r[ok], b[ok], turn


def scaled(r, b):
    return r * (b.std() / r.std())


def wide(df):
    return df.pivot(columns="name", values="ret").astype(float)


us = wide(jkp("usa_all_themes_daily_vw_cap"))
for v, (n, kind) in RULES.items():
    r, b, turn = fm(us, n, kind)
    report("F1", v, scaled(r, b), b, PER)
    print("   turnover a year", round(turn, 1))

# countries: each country's own book at its own volatility, then the average over countries
c = jkp("all_countries_all_themes_daily_vw_cap", location=COUNTRIES, start="1989-01-01")
for v, (n, kind) in RULES.items():
    rs, bs, win = {}, {}, 0
    for loc, g in c.groupby("location"):
        r, b, _ = fm(wide(g).loc["1990":], n, kind)
        if len(r) < 2000:
            continue
        rs[loc], bs[loc] = scaled(r, b), b
        win += (r.mean() / r.std()) > (b.mean() / b.std())
    R, B = pd.DataFrame(rs).mean(axis=1), pd.DataFrame(bs).mean(axis=1)
    report("F2", v, scaled(R, B), B, CPER)
    print(f"   {v}: better Sharpe than always long in {win} of {len(rs)} countries")
    log("F2", v, "countries better than always long", f"{win} of {len(rs)}")

# F4a: volatility-managed themes (lag 1: variance of the 21 days before the decision day)
var = us.rolling(21, min_periods=15).var()
forms = {"V1": 1 / var, "V2": 1 / var**0.5}
forms["V3"] = None
for v, raw in forms.items():
    out, base, alphas = {}, {}, []
    for k in us.columns:
        x = us[k].dropna()
        x = x.loc["1927":]
        if v == "V3":
            raw_k = 1 / var[k]
            raw_k = np.minimum(raw_k, 2 * raw_k.expanding(252).mean())
        else:
            raw_k = raw[k]
        w = held(lambda raw_k=raw_k, x=x: raw_k.reindex(x.index), x, "M")
        m = (w * x).dropna()
        u = x.reindex(m.index)
        m = m * (u.std() / m.std())  # same volatility, one constant for the whole sample (as in the paper)
        out[k], base[k] = m, u
        alphas.append(nw_alpha(monthly(m), monthly(u))[0])
    R, B = pd.DataFrame(out).mean(axis=1), pd.DataFrame(base).mean(axis=1)
    R = R * (B.std() / R.std())
    report("F4a", v, R, B, PER)
    better = sum(stats(out[k])["sr"] > stats(base[k])["sr"] for k in out)
    print(f"   {v}: better Sharpe in {better} of {len(out)} themes; median theme alpha {np.median(alphas):.2%}")
    log("F4a", v, "themes with better Sharpe, all years", f"{better} of {len(out)}")
    for k in ("momentum", "value", "quality", "low_risk", "profitability"):
        print(f"      {k} 1964-2021 SR {stats(out[k].loc['1964':])['sr']:.2f} against {stats(base[k].loc['1964':])['sr']:.2f},"
              f" 2005-2021 {stats(out[k].loc['2005':])['sr']:.2f} against {stats(base[k].loc['2005':])['sr']:.2f}")

# F4b V1: HML by the value spread
beme = french("6_portfolios_2x3", "vwavg_be_me_monthly")
value = beme[[c for c in beme.columns if "HiBM" in c or "Hi" in c.split()[-1]]].mean(axis=1)
growth = beme[[c for c in beme.columns if "LoBM" in c or "Lo" in c.split()[-1]]].mean(axis=1)
spread = np.log(value.where(value > 0) / growth.where(growth > 0))
z = (spread - spread.expanding(120).mean()) / spread.expanding(120).std()
h = F.french_us_factors("monthly", "ff3")["hml"].loc[:CUT]
w = (1 + z).clip(0, 2).shift(2)  # one month skipped: the ratios of month t are used for month t+2
m = (w * h).dropna()
m = m * (h.reindex(m.index).std() / m.std())
for name, (a, b) in PER.items():
    y, x = m.loc[a:b], h.reindex(m.index).loc[a:b]
    if len(y) < 30:
        continue
    al, beta, t = nw_alpha(y, x)
    s = f"ret {stats(y, 12)['ret']:.1%} SR {stats(y, 12)['sr']:.2f} | HML {stats(x, 12)['ret']:.1%} SR {stats(x, 12)['sr']:.2f} | alpha {al:.1%} t {t:.1f}"
    print("F4b V1", name, s)
    log("F4b", "V1", name, s)
print("value spread columns", list(beme.columns))

# F4b V2 / V3: long or out on the themes
for v in ("V2", "V3"):
    def sig(v=v):
        if v == "V2":
            p5 = past(us, 1260)
            s = (p5 < p5.expanding(1260).mean()).astype(float).where(p5.notna())
        else:
            p = past(us, 252)
            s = (p > 0).astype(float).where(p.notna())
        return s

    w = held(sig, us, "M")
    r = (w * us).where(w.notna()).mean(axis=1)
    b = us.where(w.notna()).mean(axis=1)
    r, b = r.dropna(), b.reindex(r.dropna().index)
    print(v, "average share held", round(float(w.stack().mean()), 2))
    report("F4b", v, r * (b.std() / r.std()), b, PER)
assert CUT >= us.index.max()
