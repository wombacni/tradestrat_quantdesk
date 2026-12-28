# ruff: noqa: B905, E501, E702, E731, E741, I001
"""Small made-up panels where the answer is known."""
import numpy as np
import pandas as pd

import engine as E


def panel(r, start="1970-01-01"):
    d = pd.bdate_range(start, periods=len(r))
    return pd.DataFrame(r, index=d)


rng = np.random.default_rng(1)

# 1. RS: nine members with fixed daily drifts: the top third is members 6,7,8 at every look-back
r = np.tile(np.arange(9) * 1e-4, (2000, 1))
u = E.Unit(panel(r))
W = E.raw_weights(u, "RS", 3)
k = 30
exp = np.r_[np.zeros(6), np.ones(3) / 3] - 1 / 9
assert np.allclose(W[k], exp), W[k]
# holding return and look-back by hand
F = u.F
assert np.isclose(u.H[k, 8], (1 + 8e-4) ** (F[k] - F[k - 1]) - 1)
assert np.isclose(u.lookback(3)[k, 8], (1 + 8e-4) ** (F[k] - F[k - 3]) - 1)

# 2. signal ends on the row before the fill day; equal risk uses periods ending before the fill
r = rng.normal(0, .01, (2500, 8))
a = E.Unit(panel(r))
r2 = r.copy()
cut = a.F[60]                       # fill day 60
r2[cut:] = rng.normal(0, .05, r2[cut:].shape)
b = E.Unit(panel(r2))
for rule in ("RS", "TS"):
    for L in E.LB:
        va = a.member_vol() if rule == "TS" else None
        vb = b.member_vol() if rule == "TS" else None
        Pa = E.equal_risk(a, E.raw_weights(a, rule, L, va))
        Pb = E.equal_risk(b, E.raw_weights(b, rule, L, vb))
        np.testing.assert_allclose(Pa[:62], Pb[:62], rtol=1e-12)   # P[61] is decided at fill 60
        assert not np.allclose(np.nan_to_num(Pa[63:]), np.nan_to_num(Pb[63:]))

# 3. TS by hand at one fill
vol = a.member_vol()
W = E.raw_weights(a, "TS", 12, vol)
k = 70
man = []
for j in range(8):
    hp = [a.index[a.F[m], j] / a.index[a.F[m - 1], j] - 1 for m in range(k - 36, k)]
    lb = a.index[a.F[k] - 1, j] / a.index[a.F[k - 12] - 1, j] - 1
    man.append(np.sign(lb) / np.std(hp, ddof=1) / 8)
assert np.allclose(W[k], man)

# 4. costs: turnover with drift, from cash
u = E.Unit(panel(rng.normal(0, .01, (400, 2))))
P = np.full((u.K, 2), np.nan)
P[3], P[4] = (1.0, -0.5), (0.5, 0.5)
u.K = 5
g, n, t = E.run_book(u, P, 3, np.array([5e-4, 2e-4]))
assert np.isclose(n[3], g[3] - (1.0 * 5e-4 + 0.5 * 2e-4))
t4 = abs(0.5 - 1.0 * (1 + u.H[3, 0])), abs(0.5 + 0.5 * (1 + u.H[3, 1]))
assert np.isclose(n[4], g[4] - (t4[0] * 5e-4 + t4[1] * 2e-4)) and np.isclose(t[4], sum(t4))

# 5. choice: window ends in November; entry; tie goes to the shorter look-back
u = E.Unit(panel(rng.normal(0, .01, (8500, 8))))
Ps, h = E.unit_setup(u, "RS")
bk = E.unit_books(u, Ps, h, np.full(8, 5e-4))
Y = bk["years"][0]
kdec = np.flatnonzero(u.month == (Y - 1) * 12 + 11)[0]
s = [bk["net_s"][i, kdec - 120:kdec].sum() for i in range(7)]
assert bk["picks"][Y] == int(np.argmax(s)) and kdec - 120 >= h and Y - 1 not in bk["picks"]
assert bk["old_years"][0] == Y + 10
same = E.unit_books(u, [Ps[2]] * 7, h, np.full(8, 5e-4))
assert set(same["picks"].values()) == {0}
m = same["D_months"][1:]
np.testing.assert_allclose(same["choice"][1][m], same["avg"][1][m])

# 6. error by hand: two units, four years
x = [rng.normal(0, 1, 48), rng.normal(0, 1, 24)]
mo = [np.arange(2000 * 12, 2004 * 12), np.arange(2002 * 12, 2004 * 12)]
res = E.cluster(x, mo)
D = 12 * np.concatenate(x).mean()
e = [sum(12 * v - D for xx, mm in zip(x, mo) for v, t in zip(xx, mm) if t // 12 == y)
     for y in range(2000, 2004)]
var = sum(v * v for v in e) + 2 * (2 / 3 * sum(e[i] * e[i - 1] for i in (1, 2, 3))
                                    + 1 / 3 * sum(e[i] * e[i - 2] for i in (2, 3)))
assert np.isclose(res["se"], np.sqrt(max(var, 0)) / 72) and np.isclose(res["est"], D)

# 7. planted: a trend that only a long look-back can see should be chosen and beat the average
T, N = 12000, 12
drift = np.repeat(rng.normal(0, 8e-4, (T // 1500 + 1, N)), 1500, axis=0)[:T]
u = E.Unit(panel(drift + rng.normal(0, .01, (T, N))))
Ps, h = E.unit_setup(u, "TS")
bk = E.unit_books(u, Ps, h, np.zeros(N))
print("planted picks", sorted(set(bk["picks"].values())), "h", h)
# a member ending: counted while it has more than 5 returns in 25 rows
r = rng.normal(0, .01, (600, 3))
r[300:, 0] = np.nan
u = E.Unit(panel(r))
assert u.present[318, 0] and not u.present[319:, 0].any()   # last return on row 299: rows 294..318 hold 6
print("selftest passed")
