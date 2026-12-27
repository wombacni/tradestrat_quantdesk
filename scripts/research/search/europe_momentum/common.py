# ruff: noqa: E501
"""Shared code of the area europe_momentum: loaders that cut at 2021-12-31, bootstrap, trials.csv.

``fifth`` and ``boot`` follow smid_weekly (p2_bridge.py, p2_published.py) so the figures can be compared.
"""

import csv
import datetime as dt
import os
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
EXT = Path(os.environ["QUANTDESK_STORE"]) / "ext"
PLAN = yaml.safe_load((HERE / "plan.yaml").read_text())
CUT = pd.Timestamp("2021-12-31")
BASE = "25_portfolios_me_prior_12_2__"
DAILY = "europe_25_portfolios_me_prior_250_20_daily__vw_returns_daily"
MOM = "ret_12_1"
JKP = "jkp/clean/all_countries_all_factors_monthly_vw_cap.parquet"
PERIODS = [(str(a), str(b)) for a, b in PLAN["periods"]]
ALL = [*PLAN["jkp"]["countries"], *PLAN["jkp"]["nordics"]]


def french(name):
    x = pd.read_parquet(EXT / f"french/clean/{name}.parquet", filters=[("date", "<=", CUT)])
    assert x.index.max() <= CUT
    return x.set_index("series", append=True)["value"].unstack().astype(float)


def fifth(k):
    """Five momentum portfolios of size fifth k, losers first, winners last."""
    if k in (1, 5):
        a, n = ("SMALL", 1) if k == 1 else ("BIG", 5)
        return [f"{a} LoPRIOR", *(f"ME{n} PRIOR{j}" for j in (2, 3, 4)), f"{a} HiPRIOR"]
    return [f"ME{k} PRIOR{j}" for j in range(1, 6)]


def sorted_books(region="europe_"):
    """{(weights, fifth): winners, own group, losers}, monthly, dollars."""
    p = region + BASE
    n, s = french(p + "n_firms_monthly"), french(p + "avg_firm_size_monthly")
    out = {}
    for h in ("vw", "ew"):
        r = french(p + f"{h}_returns_monthly")
        for k in range(1, 6):
            c = fifth(k)
            w = (n[c] * (s[c] if h == "vw" else 1)).where(r[c].notna())
            g = (r[c] * w).sum(axis=1) / w.sum(axis=1)
            out[h, k] = pd.DataFrame({"win": r[c[-1]], "group": g, "lose": r[c[0]]}).dropna()
    return out


def jkp(columns=("ret",)):
    d = pd.read_parquet(EXT / JKP, columns=["location", "name", "date", *columns],
                        filters=[("name", "==", MOM), ("date", "<=", CUT)]).reset_index(drop=True)
    d = d[d["location"].isin(ALL)]
    assert d["date"].max() <= CUT
    return [d.pivot(index="date", columns="location", values=c).resample("ME").last() for c in columns]


def ecb():
    """Units of each currency per euro, daily from January 1999."""
    x = pd.read_parquet(EXT / "fx_rates/clean/ecb_eur.parquet")
    x.index = pd.to_datetime(x.index)
    return x.loc[:CUT].astype(float)


def boot(x, runs=5000, seed=1):
    """Yearly mean in points, t with the larger error and the wider 95% range over blocks of 1 and 3 months."""
    x = np.asarray(x, float)
    rng = np.random.default_rng(seed)
    n, se, lo, hi = len(x), 0, 0, 0
    m = x.mean() * 1200
    for b in (1, 3):
        i = (rng.integers(0, n, (runs, -(-n // b)))[..., None] + np.arange(b)).reshape(runs, -1)[:, :n] % n
        z = x[i].mean(1) * 1200
        if z.std(ddof=1) > se:
            se, (lo, hi) = z.std(ddof=1), np.percentile(z, [2.5, 97.5])
    return m, m / se, lo, hi, se


def log(idea, variant, period, figure, kind="check"):
    p = HERE / "trials.csv"
    new = not p.exists()
    with p.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["idea", "variant", "period", "figure", "kind", "date"])
        w.writerow([idea, variant, period, figure, kind, dt.date.today().isoformat()])
