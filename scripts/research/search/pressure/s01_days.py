# ruff: noqa
"""P01 large trades with a flat price, P02 who made the jump, P03 signed volume over a week, P11 closing-auction share for a week. Variants fixed in pressure.md."""
from lib import *
import sys
B = Base(); w = B.w
np.seterr(all="ignore")
with np.errstate(all="ignore"):
    lts = np.log(w["c_sh"] * B.cum / w["c_tr"])
    lts[~np.isfinite(lts)] = np.nan
rs = lts - roll(lts, 60, "median", 1)                                       # day against the 60 before
rs5 = roll(lts, 5, "mean", 0, 4) - roll(lts, 60, "median", 5)
tr = w["tr"]
r1 = w["ret"]
r5 = (tr / sh(tr, 5) - 1).astype("float32")
def less_group(x):
    y = x.copy()
    for g in (1, 2, 3):
        m = B.okc & (B.grp == g) & np.isfinite(x); n = m.sum(1)
        mu = np.where(n > 0, np.where(m, x, 0).sum(1) / np.maximum(n, 1), np.nan)
        y = np.where(B.grp == g, x - mu[:, None], y)
    return y
x5 = less_group(r5) / (B.sig0 * 5**.5)
x1 = less_group(r1) / B.sig
flat = np.abs(x5) < .5
F = {h: B.fwd(h) for h in (5, 20)}
alt = {h: {"open": B.fwd(h, "o930"), "0931": B.fwd(h, "F0931"), "close1": B.fwd(h, None)} for h in (5, 20)}
cost = B.cost(31, 1) + B.cost(370, 1)
D = sh(w["D1001"], -1)
ok = B.okc
which = sys.argv[1:] or ["P01", "P02", "P03", "P11"]
def go(i, v, e, h, **k): return study(B, i, v, e, F[h], cost, h, pool=ok, others=alt[h], dfill=D, **k)
if "P01" in which:
    q = rank_in(rs5, ok, B.grp); top = q > .9; mid = (q > .3) & (q < .7)
    vs = w["sg_tick"] / w["c_dv"]; s5 = roll(w["sg_tick"], 5, "sum", 0, 5) / roll(w["c_dv"], 5, "sum", 0, 5)
    go("P01", "A 5 days", ok & flat & top, 5, plain=ok & flat & mid)
    go("P01", "B 20 days", ok & flat & top, 20, plain=ok & flat & mid)
    go("P01", "C 5 days, buyers by bar sign", ok & flat & top & (s5 > 0), 5, plain=ok & flat & mid)
if "P02" in which:
    tr_ = w["c_tr"]; many = tr_ >= 3 * roll(tr_, 20, "median", 1)
    up, dn = x1 >= 2, x1 <= -2
    if "first" in sys.argv:                                   # as planned: against all stocks of the day. Trade size rises on every busy day, so the crowd class is empty (58 and 54 events)
        q = rank_in(rs, ok, B.grp); lo, hi = q <= .2, q >= .8
    else:                                                     # changed after seeing the counts only: against the busy jumps of the 250 sessions before
        lo = hi = np.zeros(ok.shape, bool)
        for m in (up, dn):
            v = np.where(ok & many & m, rs, np.nan); a = np.full(len(v), np.nan); b = a.copy()
            for i in range(60, len(v)):
                k = v[max(0, i - 250):i]; k = k[np.isfinite(k)]
                if len(k) >= 100: a[i], b[i] = np.percentile(k, [20, 80])
            lo = lo | (m & (rs <= a[:, None])); hi = hi | (m & (rs >= b[:, None]))
    go("P02", "A up, crowd", ok & many & up & lo, 5, plain=ok & many & up)
    go("P02", "A up, crowd", ok & many & up & lo, 5, plain=ok & many & up, side=-1)
    go("P02", "B up, large trades", ok & many & up & hi, 5, plain=ok & many & up)
    go("P02", "C down, crowd", ok & many & dn & lo, 5, plain=ok & many & dn)
if "P03" in which:
    s5 = roll(w["sg_tick"], 5, "sum", 0, 5) / roll(w["c_dv"], 5, "sum", 0, 5)
    z = (s5 - roll(s5, 60, "mean", 5)) / roll(s5, 60, "std", 5); q = rank_in(z, ok, B.grp)
    go("P03", "A bought, flat price", ok & flat & (q > .9), 5, plain=ok & flat & (q > .3) & (q < .7))
    go("P03", "B sold, flat price", ok & flat & (q < .1), 5, plain=ok & flat & (q > .3) & (q < .7))
    go("P03", "C sold and down", ok & (x5 <= -1) & (q < .1), 20, plain=ok & (x5 <= -1) & (q >= .1))
if "P11" in which:
    a = np.log(w["a_sh"] / (w["reg_sh"] + w["a_sh"])); a[~np.isfinite(a)] = np.nan
    a5 = roll(a, 5, "mean", 0, 4) - roll(a, 60, "median", 5); q = rank_in(a5, ok, B.grp); top = q > .9; mid = (q > .3) & (q < .7)
    go("P11", "A rising", ok & top & (x5 > 0), 5, plain=ok & mid & (x5 > 0))
    go("P11", "B falling", ok & top & (x5 < 0), 5, plain=ok & mid & (x5 < 0))
    go("P11", "C all", ok & top, 20, plain=ok & mid)
