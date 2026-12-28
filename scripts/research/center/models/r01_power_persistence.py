# ruff: noqa: E501
"""models-r01, scouting: how often would the split-half persistence statistic decide? Demeaned data, planted truths."""
import warnings

import numpy as np
import r01_power as p

warnings.filterwarnings("ignore")
Z = p.units()
P, C, S = "persistent variance (split half)", "choice-average", "shrunk-average"
null = p.sims(Z, 0, .3, 0, 600, seed=11)
limit = {k: np.quantile(null[k], .95) for k in (P, C, S)}
print("95% limits without any spread", {k: round(float(v), 4) for k, v in limit.items()})
low = {}
for tau in (.1, .15, .2):
    for common in (False, True):
        r = p.sims(Z, tau, .3, 0, 600, seed=int(100 * tau) + common, common=common)
        low[tau, common] = np.quantile(r[P], .05)
        print(f"spread {tau:.2f}", "same ranking everywhere" if common else "own ranking a unit",
              "| found by persistence", round((r[P] > limit[P]).mean(), 2),
              "| choice above average, two-sided 5%", round((r[C] > 1.96 * r[C].std()).mean(), 2),
              "| shrunk above average", round((r[S] > 1.96 * r[S].std()).mean(), 2),
              "| excluded when there is none", round((null[P] < low[tau, common]).mean(), 2))
