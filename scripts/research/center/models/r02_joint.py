# ruff: noqa: E501
"""models-r02: joint chance of the hurdles of ml_coin_week_rank (all but 6 and 9), after the skeptic's r02_plan_nine.py, whose assumed
correlations are kept. Random numbers only. Two gates: the first (all nine) and the head's of 28 December 2026, set before any return of the book
existed: 1, 2, 5 (6 and 9 taken as met here) must be met, of 3, 4, 7, 8 at most one missed. The largest loss is that of simulated weeks: normal,
independent, so milder than coins are."""
import numpy as np

N, W, S = 20000, 156, 52**.5


# Sharpe ratio at 5 and at 10 bp, return and largest loss of the safe form, misses allowed of 3, 4, 7, 8
GATES = {"all nine": (1.6, 1.2, .20, .30, 0), "head's gate, loss 30%": (1.3, .9, .15, .30, 1), "head's gate, loss 50%": (1.3, .9, .15, .50, 1)}


def books(true, rho, rng, small=.8, rest=.7, vol=.20, safe_cost=.10, safe_keep=.93):
    z = lambda: rng.standard_normal((N // 10, W))                    # noqa: E731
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
    ic = rng.normal(1, .35, (N // 10, 3)) * np.array([1.15, 1.05, .8])
    if true == 0:                                                    # no edge, no ranking: the fade above is that of a real one
        ic = rng.normal(0, .35, (N // 10, 3))
    five = (t >= 2) & (a >= .5 * main.mean(1)) & (main.mean(1) > 0) & (sr(rst) >= .8) & (rst.mean(1) >= .5 * main.mean(1))
    soft = [sr(main[:, -52:]) >= .8, sr(big) >= .8, np.min([sr(x) for x in six], 0) >= .8, (ic.min(1) > 0) & (ic[:, 2] >= .5 * ic[:, :2].mean(1))]
    week = main * vol / S * safe_keep - safe_cost / 52
    e = np.cumprod(np.concatenate([np.ones((len(week), 1)), 1 + week], 1), 1)
    loss = (1 - e / np.maximum.accumulate(e, 1)).max(1)
    return sr(main), week.mean(1) * 52, loss, five, np.sum(soft, 0)


def chance(true, rho, **more):
    rng, got = np.random.default_rng(7), {k: 0. for k in GATES}
    for _ in range(10):
        ratio, safe, loss, five, soft = books(true, rho, rng, **more)
        for k, (h1, h1b, h2, most, miss) in GATES.items():
            got[k] += float(((ratio >= h1) & (ratio - .33 >= h1b) & (safe >= h2) & (loss <= most) & five & (soft >= 4 - miss)).mean()) / 10
    return got


for cost in (.10, .05, .15):
    print(f"forced closing costs {cost:.0%} a year")
    for true in (0., 1., 1.6, 2.1, 2.5):
        x = [chance(true, rho, safe_cost=cost) for rho in (.3, .5)]
        print(f"  true {true:.1f}  " + "   ".join(f"{k} " + " to ".join(f"{100 * v:.1f}" for v in sorted(y[k] for y in x)) for k in GATES))
print("a rest book worth nothing, forced closing 10%")
for true in (1.6, 2.1, 2.5):
    x = [chance(true, rho, rest=0.) for rho in (.3, .5)]
    print(f"  true {true:.1f}  " + "   ".join(f"{k} " + " to ".join(f"{100 * v:.1f}" for v in sorted(y[k] for y in x)) for k in GATES))
print("yearly volatility 30% instead of 20%, forced closing 15%")
for true in (0., 1., 1.6, 2.1, 2.5):
    x = [chance(true, rho, vol=.30, safe_cost=.15) for rho in (.3, .5)]
    print(f"  true {true:.1f}  " + "   ".join(f"{k} " + " to ".join(f"{100 * v:.1f}" for v in sorted(y[k] for y in x)) for k in GATES))
