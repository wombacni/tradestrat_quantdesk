# ruff: noqa: E501
"""Skeptic of models-r02: chance that a book with a known true Sharpe ratio clears the nine hurdles. Random numbers, normal weeks; all
correlations are the skeptic's assumptions. Leaves out hurdle 6 and 9 (assumed met) and drawdown."""
import numpy as np

rng = np.random.default_rng(7)
N, W = 4000, 156


def run(true, rho, small=.8, rest=.7, vol=.20, safe_cost=.115, safe_keep=.93):
    """rho: correlation of main with the sister's neutral book. small, rest: true Sharpe ratio (60 largest, rest book) as a share of main's."""
    s = 52**.5
    z = rng.standard_normal
    neu = z((N, W))                                                  # the sister's neutral book, 1.2 a year in 2022 to 2024
    common = rho * neu + (1 - rho**2)**.5 * z((N, W))
    main = common + true / s
    x6 = [(.97 * common + (1 - .97**2)**.5 * z((N, W))) + .95 * true / s for _ in range(6)]
    big = .85 * common + (1 - .85**2)**.5 * z((N, W)) + small * true / s
    res = (common - rho * neu) / (1 - rho**2)**.5
    rst = .8 * res + .6 * z((N, W)) + rest * true / s
    neu = neu + 1.2 / s
    sr = lambda a: a.mean(1) / a.std(1) * s                          # noqa: E731
    nd = neu - neu.mean(1, keepdims=True)
    b = (nd * main).sum(1) / (nd**2).sum(1)
    al = main.mean(1) - b * neu.mean(1)
    e = main - al[:, None] - b[:, None] * neu
    t = al / (e.std(1) / W**.5 * (1 + neu.mean(1)**2 / neu.var(1))**.5)
    ic = rng.normal(1, .35, (N, 3)) * np.array([1.15, 1.05, .8])     # yearly rank correlations, t of 3 a year, fading as published on spot
    h = {"1": (sr(main) >= 1.6) & (sr(main) - .33 >= 1.2), "2": main.mean(1) * W / 3 * vol / s * safe_keep - safe_cost >= .20, "3": sr(main[:, -52:]) >= .8,
         "4": sr(big) >= .8, "5 alpha": (t >= 2) & (al >= .5 * main.mean(1)), "5 rest": (sr(rst) >= .8) & (rst.mean(1) >= .5 * main.mean(1)),
         "7": np.min([sr(a) for a in x6], 0) >= .8, "8": (ic.min(1) > 0) & (ic[:, 2] >= .5 * ic[:, :2].mean(1))}
    return {k: round(float(v.mean()), 2) for k, v in h.items()}, round(float(np.all(list(h.values()), 0).mean()), 2)


for true in (1.0, 1.6, 2.1, 2.5):
    for rho in (.3, .5):
        print("true", true, "correlation with the sister", rho, *run(true, rho))
