# ruff: noqa: E501
"""SL3, VO03 before its fund existed: VIXY modelled from the VIX and VIX3M indices, July 2006 to 2010."""

import sys

import numpy as np
import pandas as pd
from sl import SEARCH, log

sys.path.insert(0, str(SEARCH / "volatility"))
import lib as v  # noqa: E402

r = v.funds()
x = v.indices(r.index)
cash = v.rf(r.index)
ratio = x.VIX / x.VIX3M
F = pd.DataFrame(
    {"c": 1.0, "vix": np.log(x.VIX).diff(), "vix3m": np.log(x.VIX3M).diff(), "slope": np.log(ratio).shift()}
)
ok = F.notna().all(axis=1) & r.VIXY.notna()


def fit(k):
    return np.linalg.lstsq(F[k].to_numpy(), r.VIXY[k].to_numpy(), rcond=None)[0]


mid = pd.Timestamp("2016-07-01")
for name, a, b in (("fitted 2011-16, checked 2016-21", ok & (ok.index < mid), ok & (ok.index >= mid)), ("fitted 2016-21, checked 2011-16", ok & (ok.index >= mid), ok & (ok.index < mid))):
    c = fit(a)
    m = pd.Series(F[b].to_numpy() @ c, r.index[b])
    y = r.VIXY[b]
    inv = (ratio.shift(2) > 1)[b]
    print(name, "coefficients", c.round(4), "R2", round(1 - ((y - m) ** 2).sum() / ((y - y.mean()) ** 2).sum(), 2),
          "mean a year real, model", round(y.mean() * 252, 3), round(m.mean() * 252, 3), "| while held", round(y[inv].mean() * 252, 2), round(m[inv].mean() * 252, 2), int(inv.sum()))
c = fit(ok)
model = pd.Series(F.to_numpy() @ c, r.index).clip(lower=-0.9)
inv = (ratio > 1.0).astype(float).where(ratio.notna())
print("ratio from", ratio.first_valid_index().date())


def go(tag, a, b, fund):
    q = r[["SPY"]].assign(VIXY=fund)
    one = pd.Series(1.0, r.index)
    w = v.held(pd.DataFrame({"SPY": 0.9 * one, "VIXY": 0.1 * inv.fillna(0)})).loc[:b]
    net = v.run(w, q.loc[:b], cash.loc[:b], start=a)
    spy = r.SPY.loc[a:b]
    k = (net - cash.loc[a:b]).std() / (spy - cash.loc[a:b]).std()
    less = cash.loc[a:b] + k * (spy - cash.loc[a:b])
    halved = v.run(v.held(pd.DataFrame({"SPY": 1 - 0.5 * inv.fillna(0)})).loc[:b], r.loc[:b], cash.loc[:b], start=a)
    e = v.held(pd.DataFrame({"i": 1 - 0.5 * inv.fillna(0)}))["i"].loc[a:b].mean()
    same = cash.loc[a:b] + e * (spy - cash.loc[a:b])
    al, _, t = v.nw_alpha(net - cash.loc[a:b], spy - cash.loc[a:b])
    ah, _, th = v.nw_alpha(halved - cash.loc[a:b], spy - cash.loc[a:b])
    f = lambda z: (lambda s: f"{s['cagr']:.1%} SR {s['sr']:.2f} loss {s['dd']:.0%}")(v.stats(z, cash))  # noqa: E731
    yr = lambda z: ((1 + z).groupby(z.index.year).prod() - 1).round(3).to_dict()  # noqa: E731
    log("VO03", tag, f"{a} to {b}", f"cover {f(net)}, alpha {al:+.1%} (t {t:.1f}); less stock, same volatility {f(less)}; SPY {f(spy)}; cover on {inv.loc[a:b].mean():.0%} of days")
    log("VO03", tag + ": SPY halved on the signal", f"{a} to {b}", f"{f(halved)}, alpha {ah:+.1%} (t {th:.1f}); same average share ({e:.0%}) {f(same)}; years rule {yr(halved)}, cover {yr(net)}, SPY {yr(spy)}")


if __name__ == "__main__":
    go("SL3 modelled fund, unseen years", "2006-08-01", "2010-12-31", model)
    go("SL3 check: real fund", "2011-01-07", "2021-12-31", r.VIXY)
    go("SL3 check: modelled fund in the seen years", "2011-01-07", "2021-12-31", model)
