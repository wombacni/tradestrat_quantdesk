# ruff: noqa: E501
"""T1 trend and T2 carry on 52 futures markets (same-contract returns), T3 the trend book as calm half.
Lag 1: positions decided from data to the close of day d are traded at the close of d+1 and earn from d+2."""

import sys

import numpy as np
import pandas as pd
import yaml
from lib import CUT, HERE, SCRATCH, F, X, log, monthly, nw_alpha, stats

plan = yaml.safe_load((HERE / "plan.yaml").read_text())["T1_trend_futures"]
CLS, COST = plan["markets"], plan["cost_bp_side"]
LAG = 2

raw = pd.read_parquet(X.common.dataset_dir("futures_proxies") / "clean/carver_multiple.parquet",
                      filters=[("date", "<=", CUT)])
ret, carry, roll, klass = {}, {}, {}, {}
for cl, ms in CLS.items():
    for m in ms:
        d = raw[raw["market"] == m].drop(columns="market")
        d = d[d.index.day_of_week < 5]
        assert d.index.is_unique and len(d)
        ret[m] = X.roll_safe_returns(d)
        roll[m] = (d["price_contract"] != d["price_contract"].shift(1)).astype(float)
        mo = [pd.to_numeric(d[c], errors="coerce") for c in ("price_contract", "carry_contract")]
        num = [(v // 10000) * 12 + (v // 100) % 100 for v in mo]
        gap = num[1] - num[0]
        c = (d["price"] - d["carry"]) / d["price"] / gap.where(gap != 0) * 12
        carry[m] = c.where((d["price"] > 0) & (d["carry"] > 0))
        klass[m] = cl
R = pd.DataFrame(ret).sort_index()
listed = R.notna().cumsum() > 0
R0 = R.fillna(0).where(listed)
roll = pd.DataFrame(roll).reindex(R.index).fillna(0)
carry = pd.DataFrame(carry).reindex(R.index).ffill(limit=5)
big = R.abs().stack()
print("markets", R.shape[1], "from", R.index.min().date(), "returns above 25% in a day:", int((big > 0.25).sum()),
      "unlinkable days", int((R.isna() & listed).sum().sum()))
vol = R0.ewm(span=60, min_periods=60).std() * 252**0.5
vol = vol.clip(lower=0.02)
ready = (R0.notna().cumsum() > 260) & vol.notna()
kl = pd.Series(klass)
cost = kl.map(COST) * 1e-4
logp = np.log1p(R0)


def past(n):
    return logp.rolling(n, min_periods=int(n * 0.9)).sum()


def weights(signal):
    """Each available asset class the same risk, equally split over its available markets, inverse volatility."""
    s = signal.where(ready)
    n = ready.T.groupby(kl).sum().T
    ncl = (n > 0).sum(axis=1)
    share = pd.DataFrame({m: 1 / n[klass[m]].replace(0, np.nan) / ncl.replace(0, np.nan) for m in R.columns})
    return (s * share / vol).fillna(0)


def on_days(w, freq):
    """Keep the weights of the last day of each period (Wednesday for weekly)."""
    last = pd.Series(w.index, index=w.index).groupby(w.index.to_period(freq)).max()
    return w.loc[last.values].reindex(w.index).ffill()


def book(w, lag=LAG, double=1, target=0.10):
    """Excess return of the book at about ``target`` volatility, net of trading and roll cost."""
    pos = w.shift(lag)
    gross = (pos * R0).sum(axis=1, min_count=1)
    k = (target / (gross.rolling(252, min_periods=126).std() * 252**0.5)).shift(1).clip(upper=30)
    k = k.groupby(k.index.to_period("M")).transform("first")  # one leverage factor a month
    p = pos.mul(k, axis=0)
    c = (p.diff().abs() * cost).sum(axis=1) + (p.abs() * roll * 2 * cost).sum(axis=1)
    net = (p * R0).sum(axis=1, min_count=1) - double * c
    out = net[k.notna()].loc["1980":]
    info = {"gross_exposure": p.abs().sum(axis=1).loc["1980":].mean(), "cost": c.loc["1980":].mean() * 252,
            "turn": p.diff().abs().sum(axis=1).loc["1980":].mean() * 252}
    return out, info, p


sign12 = np.sign(past(252))
blend = (np.sign(past(21)) + np.sign(past(63)) + np.sign(past(252))) / 3
sig = {"V1": (on_days(weights(sign12), "M")), "V2": on_days(weights(blend), "W-WED"),
       "V3": on_days(weights(blend.clip(lower=0)), "W-WED")}
passive = on_days(weights(pd.DataFrame(1.0, R.index, R.columns)), "M")
PER = {"1980-2008": ("1980", "2008"), "2009-2021": ("2009", "2021"), "2013-2021": ("2013", "2021"),
       "1980-2021": ("1980", "2021")}
spy = X.load_etf_panel("adj_close", ["SPY", "IEF"], start="2002-08-01", end=str(CUT.date())).pct_change()
rfd = F.french_us_factors("daily", "ff3")["rf"].loc[:CUT]


def show(idea, v, r, bench):
    for name, (a, b) in PER.items():
        y, x = r.loc[a:b], bench.reindex(r.index).loc[a:b]
        s, z = stats(y), stats(x)
        al, beta, t = nw_alpha(monthly(y), monthly(x))
        txt = (f"excess ret {s['ret']:.1%} vol {s['vol']:.1%} SR {s['sr']:.2f} dd {s['dd']:.0%} | passive ret {z['ret']:.1%}"
               f" SR {z['sr']:.2f} dd {z['dd']:.0%} | alpha {al:.1%} beta {beta:.2f} t {t:.1f}")
        print(idea, v, name, txt)
        log(idea, v, name, txt)


base, info, _ = book(passive)
series = {"passive": base}
print("passive", info)


def run(idea, v, w):
    r, info, p = book(w)
    series[f"{idea}{v}"] = r
    show(idea, v, r, base)
    r2 = book(w, double=2)[0]
    r0 = book(w, lag=1)[0]
    s2 = f"SR 2009-21 at double cost {stats(r2.loc['2009':])['sr']:.2f}; lag 0 {stats(r0.loc['2009':])['sr']:.2f}"
    best = (1 + r.loc["2009":]).groupby(r.loc["2009":].index.year).prod() - 1
    print(f"   {s2}; cost a year {info['cost']:.2%}; gross exposure {info['gross_exposure']:.1f}x; best year since 2009 "
          f"{best.idxmax()} {best.max():.0%} of sum {best.sum():.0%}")
    log(idea, v, "2009-2021 double cost and lag 0", s2)
    return p


for v in ("V1", "V2", "V3"):
    run("T1", v, sig[v])

# carry
cs = carry.rolling(63, min_periods=40).mean()
rank = {}
for _cl, ms in CLS.items():
    q = cs[ms].where(ready[ms]).rank(axis=1, pct=True)
    n = cs[ms].where(ready[ms]).notna().sum(axis=1)
    rank.update({m: ((q[m] > 2 / 3).astype(float) - (q[m] <= 1 / 3).astype(float)).where(n >= 3, 0) for m in ms})
w1 = on_days(weights(np.sign(cs).fillna(0)), "M")
w2 = on_days(weights(pd.DataFrame(rank)[R.columns]), "M")
run("T2", "V1", w1)
run("T2", "V2", w2)


def unit(w):
    g = (w.shift(LAG) * R0).sum(axis=1)
    return w.div((g.rolling(252, min_periods=126).std() * 252**0.5).replace(0, np.nan), axis=0).fillna(0)


run("T2", "V3", 0.5 * unit(sig["V2"]) + 0.5 * unit(w1))

# by asset class (of the weekly blend), 2009-2021
_, _, p = book(sig["V2"])
for cl, ms in CLS.items():
    g = (p[ms] * R0[ms]).sum(axis=1)
    c = (p[ms].diff().abs() * cost[ms]).sum(axis=1) + (p[ms].abs() * roll[ms] * 2 * cost[ms]).sum(axis=1)
    y = (g - c).loc["2009":]
    txt = f"SR {stats(y)['sr']:.2f} (1980-2008 {stats((g - c).loc['1980':'2008'])['sr']:.2f}) contribution {y.mean() * 252:.1%} a year"
    print("class", cl, txt)
    log("T1", f"V2 class {cl}", "2009-2021", txt)

pd.DataFrame(series).to_parquet(SCRATCH / "futures_books.parquet")

# external checks: AQR's published series and two managed-futures funds
aq = F.aqr_tsmom().loc[:CUT]
col = [c for c in aq.columns if c.upper().startswith("TSMOM")][0]
print("AQR columns", list(aq.columns))
for k in ("T1V1", "T1V2"):
    m = monthly(series[k])
    m.index = m.index.to_timestamp("M")
    d = pd.concat([m, aq[col]], axis=1, sort=True).dropna().loc["2009":]
    print(k, "corr with AQR TSMOM 2009-21", round(d.corr().iloc[0, 1], 2), "AQR SR", round(stats(d.iloc[:, 1], 12)["sr"], 2))

funds = {}
for n in ("AQMIX", "RYMTX"):
    d = pd.read_parquet(X.common.dataset_dir("trend_benchmarks") / f"raw/yahoo/{n}.parquet")
    d.columns = [str(c).lower().replace(" ", "_") for c in d.columns]
    if "date" in d.columns:
        d = d.set_index("date")
    d.index = pd.DatetimeIndex(d.index).tz_localize(None).normalize()
    funds[n] = d["adj_close"].loc[:CUT].pct_change().dropna()
for n in ("WTMF", "FMF", "DBMF"):
    funds[n] = X.load_etf_panel("adj_close", [n], end=str(CUT.date()))[n].dropna().pct_change().dropna()
for n, f in funds.items():
    ex = (f - rfd.reindex(f.index).fillna(0))
    s = stats(ex)
    m = pd.concat([monthly(ex), monthly(series["T1V2"])], axis=1, sort=True).dropna()
    txt = (f"{ex.index[0].date()}..2021 excess ret {s['ret']:.1%} SR {s['sr']:.2f} dd {s['dd']:.0%}; monthly corr with own book "
           f"{m.corr().iloc[0, 1]:.2f}; own book same months SR {stats(series['T1V2'].loc[ex.index[0]:])['sr']:.2f}")
    print(n, txt)
    log("T1", f"fund {n}", "from start", txt)

# T3: the calm half
D = SCRATCH.parent / "portfolio/draft"


def load(n):
    return pd.read_parquet(D / f"{n}.parquet")["net"].loc[:CUT]


mom, bill = load("mom").loc["2008-03-03":], load("tbill")
ix = mom.index
rfx = rfd.reindex(ix).fillna(0)
sl = {n: load(n).reindex(ix) for n in ("ev20", "ev25", "in42")}
sl["ev20"] = sl["ev20"].fillna(bill.reindex(ix))
shares = {"ev20": 0.25, "ev25": 0.20, "in42": 0.55}


def mix(parts):
    """Parts reset to their shares at each month end, 5 bp a unit moved."""
    P = pd.DataFrame({k: v[0] for k, v in parts.items()}).reindex(ix).fillna(0)
    w = pd.Series({k: v[1] for k, v in parts.items()})
    cur, out, last = w.copy(), [], None
    for day, row in P.iterrows():
        c = 0.0
        if last is not None and day.month != last.month:
            c = (cur - w).abs().sum() * 5e-4
            cur = w.copy()
        g = float((cur * row).sum())
        out.append(g - c)
        cur = cur * (1 + row) / (1 + g)
        last = day
    return pd.Series(out, ix)


calm = mix({k: (sl[k], shares[k]) for k in sl})
trend = (series["T1V2"].reindex(ix).fillna(0) + rfx)
aq_f = (funds["AQMIX"]).reindex(ix)
aq_f = aq_f.where(ix >= funds["AQMIX"].index[0], rfx).fillna(0)
tb = bill.reindex(ix).fillna(rfx)
etfr = spy.reindex(ix).fillna(0)
halves = {"existing calm half": calm, "V1 trend book": trend, "V2 half existing half trend": mix({"a": (calm, 0.5), "b": (trend, 0.5)}),
          "V3 fund AQMIX": aq_f, "T-bills": tb, "IEF": etfr["IEF"], "extra: trend T1 V1": series["T1V1"].reindex(ix).fillna(0) + rfx,
          "extra: carry T2 V1": series["T2V1"].reindex(ix).fillna(0) + rfx, "extra: trend and carry T2 V3": series["T2V3"].reindex(ix).fillna(0) + rfx, "trend long-or-cash (T1 V3)": series["T1V3"].reindex(ix).fillna(0) + rfx}
market = etfr["SPY"]
mm = monthly(market)
worst = mm.nsmallest(17).index  # about a tenth of the months
episodes = {"2008-03..2009-03": ("2008-03-03", "2009-03-09"), "2018-Q4": ("2018-10-01", "2018-12-24"),
            "2020 Feb-Mar": ("2020-02-20", "2020-03-23")}


def total(r, a, b):
    return (1 + r.loc[a:b]).prod() - 1


print("SPY", {k: f"{total(market, *v):.0%}" for k, v in episodes.items()}, "mean worst months", f"{mm.loc[worst].mean():.1%}")
rows = []
for name, h in halves.items():
    for form, r in (("half alone", h), ("book: half momentum + half this", mix({"m": (mom, 0.5), "c": (h, 0.5)}))):
        a = "2010-02" if "AQMIX" in name else "2008-03"
        y = r.loc[a:]
        s = stats(y)
        ex = y - rfx.loc[a:]
        row = {"calm half": name, "form": form, "from": a, "ret": s["ret"], "vol": s["vol"], "sr_excess": stats(ex)["sr"],
               "dd": s["dd"], "corr_spy": monthly(y).corr(mm), "corr_mom": monthly(y).corr(monthly(mom)),
               "mean_in_worst_spy_months": monthly(y).reindex(worst).mean(), "worst_year": ((1 + y).groupby(y.index.year).prod() - 1).min()}
        row.update({k: (total(r, *v) if a <= v[0][:7] else np.nan) for k, v in episodes.items()})
        rows.append(row)
        if "T-bills" not in name and name != "IEF" and "long-or" not in name:
            log("T3", f"{name} | {form}", f"{a} to 2021", f"ret {s['ret']:.1%} vol {s['vol']:.1%} SR {row['sr_excess']:.2f} dd {s['dd']:.0%}")
    if name == "existing calm half":
        print("volatility of the existing calm half", round(stats(h)["vol"], 3))
out = pd.DataFrame(rows)
out.round(4).to_csv(HERE / "calm_half.csv", index=False)
pd.set_option("display.width", 250)
print(out.round(3).to_string())
a = "2010-02"
for name in ("existing calm half", "V1 trend book"):
    y = mix({"m": (mom, 0.5), "c": (halves[name], 0.5)}).loc[a:]
    print("same days as AQMIX:", name, {k: round(float(v), 3) for k, v in stats(y).items()})
assert sys and yaml

# checks made after the first look (no new rules)
for k in ("T1V1", "T1V2", "T2V1", "T2V3"):
    y = series[k].loc["2009":]
    no = y[y.index.year != 2014]
    txt = f"2009-21 SR {stats(y)['sr']:.2f}, without 2014 {stats(no)['sr']:.2f}; 2015-21 {stats(y.loc['2015':])['sr']:.2f}; worst-SPY-months mean {monthly(series[k].loc['2008-03':]).reindex(worst).mean():.1%}; corr trend V1 {monthly(y).corr(monthly(series['T1V1'].loc['2009':])):.2f}"
    print(k, txt)
    log("check", k, "2009-2021", txt)
_, _, pc = book(w1)
for cl, ms in CLS.items():
    g = (pc[ms] * R0[ms]).sum(axis=1)
    c = (pc[ms].diff().abs() * cost[ms]).sum(axis=1) + (pc[ms].abs() * roll[ms] * 2 * cost[ms]).sum(axis=1)
    y = (g - c).loc["2009":]
    txt = f"SR {stats(y)['sr']:.2f} (1980-2008 {stats((g - c).loc['1980':'2008'])['sr']:.2f}) contribution {y.mean() * 252:.1%} a year; mean net position {pc[ms].loc['2009':].sum(axis=1).mean():.1f}x"
    print("carry class", cl, txt)
    log("T2", f"V1 class {cl}", "2009-2021", txt)
# look-ahead: rebuild every signal and weight from data cut at 2015-06-30 and compare
T = pd.Timestamp("2015-06-30")
full = {k: w.loc[:T] for k, w in {"V1": sig["V1"], "V2": sig["V2"], "carry": w1}.items()}
R0, ready, vol, logp, cs, R = R0.loc[:T], ready.loc[:T], vol.loc[:T], logp.loc[:T], carry.loc[:T].rolling(63, min_periods=40).mean(), R.loc[:T]
cut = {"V1": on_days(weights(np.sign(past(252))), "M"), "V2": on_days(weights((np.sign(past(21)) + np.sign(past(63)) + np.sign(past(252))) / 3), "W-WED"),
       "carry": on_days(weights(np.sign(cs).fillna(0)), "M")}
print("look-ahead check, largest weight difference before the cut:", {k: float((full[k] - cut[k]).abs().iloc[:-25].max().max()) for k in cut})
