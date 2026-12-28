# ruff: noqa: E501
"""models-r02: how often would a book with a known true Sharpe ratio clear the hurdles of step 1? Random numbers only (t with 4 degrees of freedom, days independent)."""
import numpy as np

rng = np.random.default_rng(20261228)
VOL, N, DAYS, COST = .20, 6000, 1096, .33                    # yearly volatility; draws; days of 2022 to 2024; Sharpe lost at 10 instead of 5 bp
for true in (0., .5, 1., 1.3, 1.6, 2.1, 2.5):
    x = rng.standard_t(4, (N, DAYS)) / 2**.5 * VOL / 365**.5 + true * VOL / 365
    s = lambda a: a.mean(1) / a.std(1) * 365**.5             # noqa: E731
    last, best = x[:, -366:], np.sort(x, 1)[:, :-10]
    c = x.cumsum(1)
    dd = (np.maximum(np.maximum.accumulate(c, 1), 0) - c).max(1)
    ok = {"5 bp": s(x) >= 1.6, "10 bp": s(x) - COST >= 1.2, "2024": s(last) >= .8, "ten days": best.sum(1) > 0,
          "money": (x.mean(1) * 365 >= .2) & (dd <= .3)}
    print(f"true {true:.1f}", {k: round(float(v.mean()), 2) for k, v in ok.items()}, "all five", round(float(np.all(list(ok.values()), 0).mean()), 2),
          "| read confirmed if 73% lasts:", round(float((rng.normal(true * .73, (365 / 723)**.5, 200000) > 1.645 * (365 / 723)**.5).mean()), 2))
