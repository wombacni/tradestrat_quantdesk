# ruff: noqa: E501, E702
"""models-r01, planning: the chance of every verdict under every planted truth, for the measure 'pairs of years 1 to 10 apart'.

Demeaned data only (r01_plan_power.units). Hurdle = what the choice must know to catch up with the average."""
import sys

import numpy as np
import r01_plan_power as p

K = p.K
FAM = {"industries": ["industries"], "countries": ["countries"], "factors": ["factors"], "futures": ["futures"]}
Z = p.units()
M = p.Sim(Z)
N = np.array([len(x) for x in M.X], float)
UN = M.names


def draw(R, tau, length, shared, seed, keep=None):
    """Per unit: measure (years 1 to 10 apart) and what the last-ten-years choice knows. R x units each."""
    rng = np.random.default_rng(seed)
    s = rng.choice([-1., 1.], (R, M.Y))
    T = M.truth(rng, R, tau, length, shared)
    m, g = [], []
    for u, x in enumerate(M.X):
        n = len(x)
        D = x[None] * s[:, M.Y - n:, None] + T[u]
        if keep is not None:
            D = D[..., keep]
        k = D.shape[2]
        I = D - D.mean(2, keepdims=True)  # noqa: E741
        G = np.einsum("ryk,rzk->ryz", I, I) / (k - 1)
        d = np.abs(np.subtract.outer(np.arange(n), np.arange(n)))
        m.append(G[:, (d >= 1) & (d <= 10)].mean(1))
        cs = np.concatenate([np.zeros((R, 1, k)), np.cumsum(D, 1)], 1)
        t = np.arange(10, n)
        g.append(np.take_along_axis(I[:, t], (cs[:, t] - cs[:, t - 10]).argmax(2)[..., None], 2)[..., 0].mean(1))
    return np.array(m).T, np.array(g).T


def mean(a, use):
    return (a[:, use] * N[use]).sum(1) / N[use].sum()


def limits(hurdle, runs, use, show=False):
    """5%, centre and 95% of the measure where the choice just clears the hurdle: the most cautious of all truths."""
    out = {}
    for name in dict.fromkeys(k[0] for k in runs):
        ts = sorted(t for n, t in runs if n == name)
        g = np.maximum.accumulate([mean(runs[name, t][1], use).mean() for t in ts])
        if g[-1] < hurdle:
            continue
        be = np.interp(hurdle, g, ts)
        S = [mean(runs[name, t][0], use) for t in ts]
        out[name] = [be] + [float(np.interp(be, ts, v)) for v in ([np.quantile(q, .05) for q in S], [q.mean() for q in S], [np.quantile(q, .95) for q in S])]
    if show:
        for k, v in out.items():
            print(f"    {k:17s} spread {v[0]:.3f}, measure x1000: 5% {1000 * v[1]:.1f}, mean {1000 * v[2]:.1f}, 95% {1000 * v[3]:.1f}")
    a = np.array(list(out.values()))
    return a[:, 1].min(), a[:, 3].max(), a[:, 2].mean()


def verdict(S, null95, lo0, hi0, lo5):
    v = np.full(len(S), "undecided", object)
    v[S > hi0] = "pays"
    v[(S < lo5) & (S > null95)] = "average, lasts"
    v[(S < lo5) & (S <= null95)] = "average, not shown to last"
    return v


if __name__ == "__main__":
    R = int(sys.argv[1]) if len(sys.argv) > 1 else 1500
    allu = np.arange(len(UN))
    grid = [0, .04, .07, .1, .13, .16, .2, .25, .3, .4]
    cal = {(n, t): draw(R, t, le, sh, 100 + i) for i, (n, le, sh) in enumerate(p.TRUTHS) for t in grid}
    sm = lambda b: float((N * [b * (1 / np.sqrt(r) - 1) for r in M.rho]).sum() / N.sum())  # noqa: E731
    outs = {f: np.array([u for u in allu if not any(w in UN[u] for w in ws)]) for f, ws in FAM.items()}
    for base in (.3, .15, .5):
        h = max(sm(base), .02)
        lim = {}
        for f, use in {"all": allu, **outs}.items():
            show = f == "all"
            if show:
                print(f"\nrule Sharpe {base}: hurdle {h:.3f}. At break-even:")
            l0, h0, m0 = limits(h, cal, use, show)
            if show:
                print("  Where the choice beats the average by 0.05:")
            l5, _, _ = limits(h + .05, cal, use, show)
            lim[f] = (np.quantile(mean(cal["constant, own", 0][0], use), .95), l0, h0, l5, m0)
        n95, l0, h0, l5, m0 = lim["all"]
        print(f"  limits x1000: zero {1000 * n95:.1f} | below break-even {1000 * l0:.1f} | 0.05 excluded {1000 * l5:.1f} | break-even {1000 * m0:.1f} | pays {1000 * h0:.1f}")
        for i, (n, le, sh) in enumerate(p.TRUTHS):
            for t in ([0, .05, .1, .15, .2, .3] if i == 0 else [.05, .1, .15, .2, .3]):
                if base != .3 and (t in (.05, .3) or i not in (0, 1, 4)):
                    continue
                m, g = draw(R, t, le, sh, 900 + i)
                S = mean(m, allu)
                v = verdict(S, n95, l0, h0, l5)
                bad = np.zeros(R, bool)
                for f, use in outs.items():
                    So = mean(m, use)
                    bad |= ((v == "pays") & (So < lim[f][4])) | (np.char.startswith(v.astype(str), "average") & (So > lim[f][2]))
                v[bad] = "undecided"
                c = {k: round(float((v == k).mean()), 2) for k in ("pays", "average, lasts", "average, not shown to last", "undecided")}
                print(f"  {n:17s} spread {t:.2f} true gain {mean(g, allu).mean() - h:+.3f} | {list(c.values())} | strictly below break-even {(S < l0).mean():.2f}")
