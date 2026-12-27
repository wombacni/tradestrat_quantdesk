"""Do the parts of US23 (cash profit, calm) and US12 (R&D / market value) hold outside the US?
JKP country factors (top less bottom third, capped value weights, gross, in dollars), cut at
2021-12-31, alpha against the own market. The long side alone is not published by country."""

from __future__ import annotations

import csv
import datetime as dt
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "scripts/nl/data"), str(ROOT)]
os.environ.setdefault("OMP_NUM_THREADS", "2")
import loaders_factors as lf  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from engine import TRIALS, nw_t  # noqa: E402

NAMES = ["cop_at", "ivol_capm_252d", "rd_me", "oaccruals_at", "ret_12_1"]
LANDS = ["gbr", "deu", "fra", "jpn", "can", "aus", "che", "swe", "ita", "esp", "nld", "hkg", "kor",
         "twn"]


def alpha(y, m):
    x = pd.concat([y, m], axis=1).dropna()
    if len(x) < 60:
        return np.nan, np.nan, np.nan
    a, b = x.iloc[:, 0], x.iloc[:, 1]
    beta = np.cov(a, b)[0, 1] / b.var()
    e = (a - beta * b).to_numpy()
    return a.mean() * 12, e.mean() * 12, nw_t(e)


f = lf.load_jkp("all_countries_all_factors_monthly_vw_cap", location=[*LANDS, "usa"], name=NAMES,
                end="2021-12-31")
m = lf.load_jkp("all_countries_mkt_monthly_vw_cap", location=[*LANDS, "usa"], end="2021-12-31")
mk = m.reset_index().pivot_table(index="date", columns="location", values="ret")
w = {n: f[f["name"] == n].reset_index().pivot_table(index="date", columns="location", values="ret")
     for n in NAMES}
w["cash+calm"] = (w["cop_at"] + w["ivol_capm_252d"]) / 2
rows = []
for a, b in (("1990", "2004"), ("2005", "2021")):
    for n, t in w.items():
        t = t.loc[a:b]
        lands = [c for c in LANDS if c in t and t[c].count() >= 60]
        each = {c: alpha(t[c], mk[c].reindex(t.index)) for c in lands}
        pool, pm = t[lands].mean(axis=1), mk[lands].reindex(t.index).mean(axis=1)
        p, u = alpha(pool, pm), alpha(t["usa"], mk["usa"].reindex(t.index))
        up = sum(v[1] > 0 for v in each.values())
        line = (f"{n} {a}-{b}: abroad mean {p[0]:+.1%}, alpha {p[1]:+.1%} (t {p[2]:.1f}), alpha "
                f"above zero in {up} of {len(lands)} countries; US mean {u[0]:+.1%} "
                f"alpha {u[1]:+.1%} (t {u[2]:.1f})")
        print(line)
        rows.append(["ABROAD", n, f"{a}-{b}", line, dt.date.today().isoformat()])
with TRIALS.open("a", newline="") as fh:
    csv.writer(fh).writerows(rows)

# the long side alone, US thirds
p = lf.load_jkp("portfolios__usa_all_factors_monthly_vw_cap", name=NAMES[:3], end="2021-12-31")
print(p.columns.tolist(), p.iloc[0].to_dict())
