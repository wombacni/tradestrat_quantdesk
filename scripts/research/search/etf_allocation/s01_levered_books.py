# ruff: noqa: E501
"""EA01, EA02, EA03, EA13: books that use 2x funds, against SPY, QQQ and exposure-matched holdings."""
import numpy as np
import pandas as pd
from lib import bill, french_market, prices, rebalance_days, run


def signal_rows(t, days):
    return t.where(days, np.nan)


def with_2x(want, base, lev, cap=1.0):
    """Split wanted exposures into 1x and 2x funds so that the money spent is at most ``cap``."""
    g = want.sum(axis=1)
    k = ((g - cap).clip(lower=0) / g.replace(0, np.nan)).fillna(0)  # share of exposure to double up
    out = {}
    for b, lv in zip(base, lev, strict=True):
        # money m1 + m2 with m1 + 2 m2 = want; total money = g - sum m2 = cap
        m2 = want[b] * k
        out[b] = want[b] - 2 * m2
        out[lv] = m2
    o = pd.DataFrame(out)
    # a book that needs more than all doubled is capped at gross 2
    return o.clip(lower=0)


p = prices(["SPY", "QQQ", "TLT", "IEF", "GLD", "SSO", "QLD", "UBT", "UGL"])
r = p.pct_change(fill_method=None)
rf = bill(p.index)

# EA01
base, lev = ["SPY", "TLT", "GLD"], ["SSO", "UBT", "UGL"]
b3 = r[base].dropna()
v = b3.rolling(63).std() * 252**0.5
iv = (1 / v).div((1 / v).sum(axis=1), axis=0)
cov = b3.rolling(63).cov()
pv = pd.Series({d: np.sqrt(iv.loc[d] @ cov.loc[d].to_numpy() @ iv.loc[d] * 252) for d in iv.dropna().index})
scale = (0.15 / pv).clip(upper=2.0)
want = iv.mul(scale, axis=0).dropna()
W = rebalance_days(p.index, "W")
M = rebalance_days(p.index, "M")
beg = "2010-02-01"
full = with_2x(want, base, lev)
R = r.loc[beg:]
f = rf.loc[beg:]
t1 = full.where(W.reindex(full.index)).loc[beg:]
run("V1 inverse vol to 15%, weekly", t1, R, f, r["SPY"], "EA01")
t2 = pd.DataFrame({"SSO": 0.45, "TLT": 0.35, "GLD": 0.20}, index=p.index).where(M).loc["2006-06-22":]
run("V2 fixed 45 SSO 35 TLT 20 GLD, monthly", t2, r.loc["2006-06-22":], rf.loc["2006-06-22":], r["SPY"], "EA01")
up = (p[base] > p[base].rolling(200).mean()).astype(float)
full3 = with_2x(want * up.reindex(want.index), base, lev)
run("V3 V1 with 200-day filter per sleeve", full3.where(W.reindex(full3.index)).loc[beg:], R, f, r["SPY"], "EA01")
# plain comparison without leverage
run("plain: inverse vol, no leverage (not a variant)", iv.where(W.reindex(iv.index)).loc[beg:], R, f, r["SPY"], "EA01")

# EA02
for nm, one, two, tv, st in [("V1 SPY", "SPY", "SSO", .16, "2006-07-24"), ("V2 QQQ", "QQQ", "QLD", .20, "2006-07-24")]:
    e = (tv / (r[one].rolling(21).std() * 252**0.5)).clip(upper=1.5)
    t = pd.DataFrame({one: np.where(e > 1, 2 - e, e), two: (e - 1).clip(lower=0)}, index=p.index)
    run(f"{nm} vol-managed cap 1.5 weekly", t.where(W).loc[st:], r.loc[st:], rf.loc[st:], r[one], "EA02")
fr = french_market()
mk = fr["mkt_rf"] + fr["rf"]
f2 = pd.DataFrame({"M": mk, "M2": 2 * mk - fr["rf"] - 0.014 / 252})
e = (.16 / (mk.rolling(21).std() * 252**0.5)).clip(upper=1.5)
t = pd.DataFrame({"M": np.where(e > 1, 2 - e, e), "M2": (e - 1).clip(lower=0)}, index=mk.index)
run("V3 French market vol-managed 1926", t.where(rebalance_days(mk.index, "W")).iloc[21:], f2, fr["rf"], mk, "EA02")

# EA03 daily check, trades only on a change of state
def on_change(s, a, b):
    ch = s != s.shift(1)
    t = pd.DataFrame({c: s * a.get(c, 0) + (1 - s) * b.get(c, 0) for c in {**a, **b}}, index=s.index)
    return t.where(ch)


st = "2006-06-22"
for nm, one, two in [("V1 SSO or bills", "SPY", "SSO"), ("V2 QLD or bills", "QQQ", "QLD")]:
    s = (p[one] > p[one].rolling(200).mean()).astype(float).loc[st:]
    run(nm, on_change(s, {two: 1.0}, {two: 0.0}), r.loc[st:], rf.loc[st:], r[one], "EA03")
    run(nm.replace(two, one) + " (plain, no leverage)", on_change(s, {one: 1.0}, {one: 0.0}), r.loc[st:], rf.loc[st:], r[one], "EA03")
ix = (1 + mk).cumprod()
s = (ix > ix.rolling(200).mean()).astype(float).iloc[200:]
run("V3 French 2x or bills 1926", on_change(s, {"M2": 1.0}, {"M2": 0.0}), f2.iloc[200:], fr["rf"], mk, "EA03")
run("V3 French 1x or bills 1926 (plain)", on_change(s, {"M": 1.0}, {"M": 0.0}), f2.iloc[200:], fr["rf"], mk, "EA03")

# EA13
st = "2005-09-07"
for nm, one in [("V1 QQQ or IEF+GLD", "QQQ"), ("V2 SPY or IEF+GLD", "SPY")]:
    s = (p[one] > p[one].rolling(200).mean()).astype(float).loc[st:]
    run(nm, on_change(s, {one: 1.0}, {"IEF": .5, "GLD": .5}), r.loc[st:], rf.loc[st:], r[one], "EA13")

# EA01 long check: V1 on the market, a computed 10-year Treasury and gold futures, 1975 to 2021
from lib import DEV_END, loaders, lx  # noqa: E402

g = lx.load_futures_returns("GOLD").loc[:DEV_END].dropna()
b = loaders.load_ust10_computed().loc[:DEV_END]["ret"]
q = pd.concat({"M": mk, "B": b, "G": g}, axis=1).dropna(subset=["M"]).loc["1975-06-01":]
q["G"] = q["G"].fillna(0) + fr["rf"].reindex(q.index)  # a futures return is an excess return
q["B"] = q["B"].fillna(0)
f3 = fr["rf"].reindex(q.index)
v = q.rolling(63).std()
iv = (1 / v).div((1 / v).sum(axis=1), axis=0).dropna()
cov = q.rolling(63).cov()
pv = pd.Series({d: np.sqrt(iv.loc[d] @ cov.loc[d].to_numpy() @ iv.loc[d] * 252) for d in iv.index})
W3 = rebalance_days(q.index, "W")
lv = iv.mul((0.15 / pv).clip(upper=2.0), axis=0)
# borrowed money costs the bill plus 1.4% a year (financing 0.5%, fund fee 0.9%)
run("long check of V1, 1975", lv.where(W3.reindex(iv.index)), q, f3, mk, "EA01", spread=0.014)
run("long check plain, no leverage, 1975", iv.where(W3.reindex(iv.index)), q, f3, mk, "EA01")
for a, z in [("1975-06-01", "1981-12-31"), ("1982-01-01", "1999-12-31"), ("2000-01-01", "2021-12-31")]:
    run(f"  V1 long, {a[:4]} to {z[:4]}", lv.where(W3.reindex(iv.index)).loc[a:z], q.loc[a:z], f3, mk, "EA01", spread=0.014)
