# ruff: noqa: E501
"""models-r02: joint chance of the hurdles of ml_coin_week_rank (all but 6 and 9), after the skeptic's r02_plan_nine.py, whose assumed
correlations are kept. Random numbers only. Changed: the level of the regression constant; the sister's true ratio 1.2; the read's chance beside it."""
import numpy as np

N, W, S = 6000, 156, 52**.5


def run(true, rho, t_least, small=.8, rest=.7, vol=.20, safe_cost=.10, safe_keep=.93):
    rng = np.random.default_rng(7)
    z = lambda: rng.standard_normal((N, W))                          # noqa: E731
    sr = lambda a: a.mean(1) / a.std(1) * S                          # noqa: E731
    neu = z()
    common = rho * neu + (1 - rho**2)**.5 * z()
    main = common + true / S
    six = [.97 * common + (1 - .97**2)**.5 * z() + .95 * true / S for _ in range(6)]
    big = .85 * common + (1 - .85**2)**.5 * z() + small * true / S
    rst = .8 * (common - rho * neu) / (1 - rho**2)**.5 + .6 * z() + rest * true / S
    neu = neu + 1.2 / S
    d = neu - neu.mean(1, keepdims=True)
    b = (d * main).sum(1) / (d**2).sum(1)
    a = main.mean(1) - b * neu.mean(1)
    e = main - a[:, None] - b[:, None] * neu
    t = a / (e.std(1) / W**.5 * (1 + neu.mean(1)**2 / neu.var(1))**.5)
    ic = rng.normal(1, .35, (N, 3)) * np.array([1.15, 1.05, .8])
    ok = [(sr(main) >= 1.6) & (sr(main) - .33 >= 1.2), main.mean(1) * W / 3 * vol / S * safe_keep - safe_cost >= .20, sr(main[:, -52:]) >= .8, sr(big) >= .8,
          (t >= t_least) & (a >= .5 * main.mean(1)), (sr(rst) >= .8) & (rst.mean(1) >= .5 * main.mean(1)), np.min([sr(x) for x in six], 0) >= .8,
          (ic.min(1) > 0) & (ic[:, 2] >= .5 * ic[:, :2].mean(1))]
    return float(np.all(ok, 0).mean()), float((t >= t_least).mean())


for t_least in (2.0, 1.645):
    for true in (0., 1., 1.6, 2.1, 2.5):
        got = [run(true, rho, t_least) for rho in (.3, .5)]
        print(f"t of at least {t_least}: true {true:.1f}  all " + ", ".join(f"{g[0]:.2f}" for g in got) + "   constant alone " + ", ".join(f"{g[1]:.2f}" for g in got))
