# ruff: noqa: E501
"""EA36 against stocks and an inverse-volatility core (a proxy of rb_core) together, and against its fixed-weight form."""
import pandas as pd
from lib import alpha_t, report, simulate, trial
from s06_checks import H, funds, long_proxies
from s08_days import days
from s11_style2 import LG, LV, r, share

for lab, (q, f), a, b, st in [("long 1979", long_proxies(), LG, LV, "1979-07-01"), ("funds 2008", funds(), r.IWF, r.IWD, "2008-04-30")]:
    q = q.assign(A=a.reindex(q.index), B=b.reindex(q.index))
    P = (1 + q[H].fillna(0)).cumprod().where(q[H].notna())
    w = (P / P.shift(63)).rank(axis=1, ascending=False, method="first").le(2).astype(float).where(P.shift(63).notna()) * .2
    s = share(a, b).reindex(q.index)
    w["A"], w["B"] = .6 * s, .6 * (1 - s)
    D = days(q.index, 4)
    x, _, _ = simulate(w.where(D & w.notna().all(axis=1)).loc[st:], q, f)
    c4 = ["S", "BOND", "GOLD", "COMM"]
    v = q[c4].rolling(63).std()
    iv = (1 / v).div((1 / v).sum(axis=1), axis=0)
    core, _, _ = simulate(iv.where(D & iv.notna().all(axis=1)).loc[st:], q, f)
    fx = pd.DataFrame(.08, index=q.index, columns=H).assign(A=.3, B=.3)
    fixed, _, _ = simulate(fx.where(D).loc[st:], q, f)
    d = x.index.intersection(core.index)
    x, core = x.loc[d], core.loc[d]
    al, t, _ = alpha_t(x, pd.concat([q.S.reindex(d), core], axis=1), f)
    print(f"{lab}: alpha against stocks and core together {al:.1%} t {t:.1f}; correlation with stocks {x.corr(q.S.reindex(d)):.2f}, with the core {x.corr(core):.2f}")
    trial("EA36", f"check {lab}, against own fixed weights", report("   against its own fixed weights", x, f, fixed), "half growth, half value, five hedges held")
    z = 2006 if lab.startswith("long") else 2015
    a2, t2, _ = alpha_t(x.loc[str(z):], fixed.reindex(d).loc[str(z):], f)
    print(f"   the same from {z}: alpha {a2:.1%} t {t2:.1f}")
