# ruff: noqa: E501, E702
"""models-r01, planning: does choosing ANEW pay? This year's choice against the choice made ten years earlier.

Both look at ten years of data; only their age differs. Under a ranking that never changes the expected difference is zero.
Demeaned data and planted truths only."""
import numpy as np
import r01_plan_gain as g

M, K = g.M, g.K


def fresh(R, tau, length, shared, seed, shape="smooth", fixed_truth=False):
    rng = np.random.default_rng(seed)
    s = rng.choice([-1., 1.], (R, M.Y))
    T = g.truth(rng, R, tau, length, shared, shape)
    if fixed_truth:
        T = [np.repeat(t[:1], R, 0) for t in T]
    X = np.full((R, len(M.X), M.Y), np.nan)
    true, count = 0, 0
    for u, x in enumerate(M.X):
        n = len(x)
        if n < 25:
            continue
        Y = x[None] * s[:, M.Y - n:, None] + T[u]
        cs = np.concatenate([np.zeros((R, 1, K)), np.cumsum(Y, 1)], 1)
        t = np.arange(20, n)
        new, old = (cs[:, t] - cs[:, t - 10]).argmax(2), (cs[:, t - 10] - cs[:, t - 20]).argmax(2)

        def of(a, pick, t=t):
            return np.take_along_axis(a[:, t], pick[..., None], 2)[..., 0]
        X[:, u, M.Y - n + 20:] = of(Y, new) - of(Y, old)
        true = true + (of(T[u], new) - of(T[u], old)).sum(1); count += len(t)
    return X, true / count


if __name__ == "__main__":
    R, q = 1500, 1.73
    cases = [("smooth", 0, o, t, False) for o in (False, True) for t in (0, .1, .2, .3)] + [(sh, 0, True, .18, False) for sh in g.SHAPES if sh != "smooth"]
    cases += [("smooth", le, o, t, False) for le in (20, 10, 5) for o in (False, True) for t in (.1, .2, .3)]
    cases += [("smooth", 0, True, t, True) for t in (.1, .1, .1, .2, .2, .2, .3, .3, .3)]
    for i, (sh, le, o, t, fx) in enumerate(cases):
        X, true = fresh(R, t, le, o, 300 + i, sh, fx)
        F, se = g.estimate(X)
        m = F.mean()
        print(f"{sh:11s} {le:2d} {'one' if o else 'own'} {t:.2f} {'truth held fixed' if fx else '':16s} | true {true.mean():+.3f} | mean {m:+.3f}, spread {F.std():.3f}, stated {se.mean():.3f} | lower end above the mean {(F - q * se > m).mean():.3f}, upper below {(F + q * se < m).mean():.3f} | shown {(F - q * se > 0).mean():.2f}")
