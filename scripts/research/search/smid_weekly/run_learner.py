# ruff: noqa: E501
"""SW15 (N17): one learner, one form. Ridge on the ranks of the area's scores, refitted every 13 weeks on data whose
outcome was complete; the book holds 100 names and swaps one only if the forecast gain pays the round trip."""

import warnings

import numpy as np
from lib import Data, blocks, cagr, log, loss, nw, roll
from signals import beta, by_industry, large, past, residuals, spread_out, vol, worst_days

warnings.filterwarnings("ignore")
d = Data()
k = len(d.inds)
e = residuals(d)
a, _, ma, _ = worst_days(d)


def shift5(s):
    return np.vstack([np.full((5, s.shape[1]), np.nan), s[:-5]])


def industry(n):
    return spread_out(by_industry(past(d, n), d.ok, d.ind, 5, k), d.ind)


v5 = roll(d.volume, 5)
X = [spread_out(by_industry(past(d, 5), large(d), d.ind, 5, k), d.ind), past(d, 5) - industry(5), past(d, 20) - industry(20),
     v5 / shift5(roll(d.volume, 50, "mean", 40)), past(d, 231, 20), past(d, 121, 5), roll(np.sign(d.raw), 231, "mean", 200),
     d.close / roll(d.level, 252, "max"), industry(20), industry(126), shift5(roll(e, 60, "sum", 54) / roll(e, 60, "std", 54)),
     shift5(roll(e, 121, "sum", 108) / roll(e, 121, "std", 108)), a - beta(d) * ma[:, None], vol(d), d.dv]
H, N, LAM = 20, 100, 0.01


def ranks(t):
    c = np.flatnonzero(d.ok[t])
    out = np.zeros((len(c), len(X)))
    for i, x in enumerate(X):
        v = x[t, c]
        f = np.isfinite(v)
        out[f, i] = (v[f].argsort().argsort() + 0.5) / max(f.sum(), 1) - 0.5
    return c, out


wealth = np.cumsum(np.log1p(np.clip(d.ret, -0.99, None)), axis=0)


def target(t, c):
    r = np.expm1(wealth[t + 1 + H, c] - wealth[t + 1, c])
    return np.clip(r - r.mean(), -0.5, 0.5)


Y1 = d.days.get_loc("2017-01-03")
S0 = d.days.get_loc("2018-07-02")
end = len(d.days) - 1
books, turns, costs, coefs = [], [], [], []
for w in range(5):
    f = d.fills(w)
    train = [t - 1 for t in f if t - 1 >= Y1]
    data = {}
    state = {"held": np.zeros(d.ok.shape[1], bool), "b": None, "age": 99}

    def pick(t, data=data, state=state, train=train):
        if state["age"] >= 13:
            use = [s for s in train if s + 1 + H <= t]               # outcomes complete by today
            for s in use:
                if s not in data:
                    c, x = ranks(s)
                    y = target(s, c)
                    data[s] = (x.T @ x, x.T @ y, len(c))
            A, B, n = (sum(data[s][i] for s in use) for i in range(3))
            state["b"] = np.linalg.solve(A / n + LAM * np.eye(len(X)), B / n)
            state["age"] = 0
            coefs.append(state["b"])
        state["age"] += 1
        c, x = ranks(t)
        gain = x @ state["b"] + 2 * d.cost[t, c] * state["held"][c]   # a swap must earn its cost
        w = np.zeros(d.ok.shape[1])
        w[c[np.argsort(-gain)[:N]]] = 1.0
        state["held"] = w > 0
        return w
    g, c, tr, _ = d.tranche(pick, f[(f > S0) & (f < end)], S0, end)
    books.append(g)
    costs.append(c)
    turns.append(tr)
s = S0 + 7
ix = d.days[s:]
g, c = np.mean(books, 0)[s:], np.mean(costs, 0)[s:]
u = d.eq[s:]
act = g - c - u
se = blocks(act, ix)
al, t, b = nw(g - c - d.rf[s:], (u - d.rf[s:])[:, None])
y = [f"{q}:{act[ix.year == q].mean() * 252:+.0%}" for q in sorted(set(ix.year))]
log("SW15", "a ridge on 15 scores, cost inside the choice, 100 names", f"{ix[0].date()} to {ix[-1].date()}",
    f"net {cagr(g - c):.1%} against {cagr(u):.1%}; gross active {(g - u).mean() * 252:+.1%}, net active {act.mean() * 252:+.1%} (t "
    f"{act.mean() * 252 / se:.1f}, detectable {2.8 * se:.1%}), double cost {(act - c).mean() * 252:+.1%}; beta {b[0]:.2f} alpha {al:+.1%} (t {t:.1f}); "
    f"turnover {np.mean(turns) / (len(ix) / 252):.0f}x; loss {loss(g - c):.0%} against {loss(u):.0%}; years {' '.join(y)}")
print(np.round(np.mean(coefs, 0) * 100, 2))
