# ruff: noqa: E501, E702, E741
"""models-r01, planning after the skeptic: the gain of choosing itself as the primary measure.

x(u, y) = return of the chosen setting minus return of the average book, both at volatility one, in year y of unit u.
D = mean of x over all unit-years. Its error comes from calendar years as clusters (all units of a year together), lags 1
and 2 with falling weight. Demeaned data and planted truths only."""
import sys

import numpy as np
import r01_plan_power as p

K, LBS = p.K, p.LB
M = p.Sim(p.units())
UN = M.names
FAM = ["industries", "countries", "factors", "futures"]
SHAPES = {"smooth": None, "slope": np.linspace(-1, 1, K), "1 month bad": np.array([-1.] + [0] * 6), "1 and 3 bad": np.array([-1., -1] + [0] * 5),
          "one good": np.array([0, 0, 0, 0, 1., 0, 0])}


def truth(rng, R, tau, length, shared, shape):
    T = M.truth(rng, R, tau, length, shared)
    if SHAPES[shape] is None:
        return T
    z = SHAPES[shape] - SHAPES[shape].mean()
    z = tau * z / np.sqrt((z ** 2).sum() / (K - 1))
    return [np.broadcast_to(z, t.shape) for t in T]


def world(R, tau, length, shared, seed, base=.3, shape="smooth", only=None):
    """Per unit R x years x forms: gains over the average of (last ten, once, all past), with seven and with six settings."""
    rng = np.random.default_rng(seed)
    s = rng.choice([-1., 1.], (R, M.Y))
    T = truth(rng, R, tau, length, shared, shape)
    X = np.full((R, len(M.X), M.Y, 4), np.nan)
    if only:
        T = [z if only in n else 0 * z for z, n in zip(T, UN, strict=True)]
    true = []
    for u, x in enumerate(M.X):
        n = len(x)
        Y = x[None] * s[:, M.Y - n:, None] + T[u] + base
        mu = T[u] + base
        t = np.arange(10, n)
        for j, k0 in ((0, 0), (3, 1)):
            Z, m = Y[..., k0:], mu[..., k0:]
            k = K - k0
            vol = np.sqrt(M.C[u][k0:, k0:].mean())
            cs = np.concatenate([np.zeros((R, 1, k)), np.cumsum(Z, 1)], 1)
            avg = Z.mean(2)[:, t] / vol
            pick = (cs[:, t] - cs[:, t - 10]).argmax(2)
            c = np.take_along_axis(Z[:, t], pick[..., None], 2)[..., 0]
            X[:, u, M.Y - n + 10:, j] = c - avg
            if j == 0:
                once = np.take_along_axis(Z[:, t], np.repeat(pick[:, :1], len(t), 1)[..., None], 2)[..., 0]
                ever = np.take_along_axis(Z[:, t], cs[:, t].argmax(2)[..., None], 2)[..., 0]
                X[:, u, M.Y - n + 10:, 1] = c - once
                X[:, u, M.Y - n + 10:, 2] = ever - avg
                true.append((np.take_along_axis(m[:, t], pick[..., None], 2)[..., 0] - m[:, t].mean(2) / vol).sum(1))
    return X, np.sum(true, 0) / sum(len(x) - 10 for x in M.X)


def estimate(x):
    """x: R x units x years. Mean over unit-years and its error by calendar year."""
    ok = ~np.isnan(x)
    N = ok.sum((1, 2))
    D = np.nansum(x, (1, 2)) / N
    e = np.where(ok, x - D[:, None, None], 0).sum(1)
    v = (e ** 2).sum(1)
    for lag, w in ((1, 2 / 3), (2, 1 / 3)):
        v = v + 2 * w * (e[:, lag:] * e[:, :-lag]).sum(1)
    return D, np.sqrt(np.maximum(v, 1e-12)) / N


if __name__ == "__main__":
    R = int(sys.argv[1]) if len(sys.argv) > 1 else 600
    q = float(sys.argv[2]) if len(sys.argv) > 2 else 1.73
    outs = [np.array([w not in n for n in UN]) for w in FAM]
    MID = .025
    print("shape, change, ranking, spread | true gain | D: spread around the truth, stated error | wrong side: lower above truth, upper below truth | raw pays, raw average | pays, average, undecided | yearly minus once: mean, error, share shown")
    cases = [(sh, 0, own, t, .3, None) for sh in SHAPES for own in ((False, True) if sh == "smooth" else (True,)) for t in ((0, .05, .1, .15, .2, .3) if sh == "smooth" else (.07, .12, .18))]
    cases += [("smooth", le, own, t, .3, None) for le in (20, 10, 5) for own in (False, True) for t in (.05, .1, .15, .2, .3)]
    cases += [("smooth", 0, False, t, .3, f) for f in FAM for t in (.3,)]
    cases += [("smooth", le, False, t, b, None) for b in (.1, .5) for le in (0, 10) for t in (0, .1, .2)]
    for i, (sh, le, shared, t, base, only) in enumerate(cases):
        X, g = world(R, t, le, shared, 50 + i, base, sh, only)
        D, se = estimate(X[..., 0])
        O, so = estimate(X[..., 1])
        lo, up = D - q * se, D + q * se
        rest = np.array([estimate(X[..., 0][:, k])[0] for k in outs] + [estimate(X[..., 3])[0]])
        pays, avg = (lo > 0) & (rest > MID).all(0), (up < .05) & (rest < MID).all(0)
        tag = (f" only {only}" if only else "") + (f" rule Sharpe {base}" if base != .3 else "")
        print(f"{sh:11s} {'constant' if not le else f'{le} years':8s} {'one' if shared else 'own':3s} {t:.2f}{tag} | {g.mean():+.3f} | {(D - g).std():.3f} {se.mean():.3f} | {(lo > g).mean():.3f} {(up < g).mean():.3f} | "
              f"{(lo > 0).mean():.2f} {(up < .05).mean():.2f} | {pays.mean():.2f} {avg.mean():.2f} {1 - (pays | avg).mean():.2f} | {O.mean():+.3f} {O.std():.3f} {(O - q * so > 0).mean():.2f}", flush=True)
