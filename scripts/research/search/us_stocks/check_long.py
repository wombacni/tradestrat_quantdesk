"""Long history of the first-round survivors from published portfolios (Open Source Asset Pricing):
top value-weighted decile less the US market, by period, cut at 2021-12-31. Gross, lag 0, no
delisting check of ours. Rows go to trials.csv."""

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

END = pd.Timestamp("2021-12-31")
PERIODS = [("1965", "1989"), ("1990", "2004"), ("2005", "2021")]
fac = lf.french_us_factors("monthly", "all").loc[:END]
fac.index = fac.index + pd.offsets.MonthEnd(0)
doc = lf.osap_signaldoc()
rows = []
for sig in sys.argv[1:] or ["RD", "Accruals", "PctAcc", "CBOperProf", "GP", "ShareIss1Y",
                            "NetPayoutYield", "OperProfRD", "RDAbility", "cfp", "RDcap"]:
    for variant in ("decilesvw", "quintilesvw"):
        try:
            p = lf.load_osap_ports(sig, variant=variant)
        except Exception as err:                                                 # noqa: BLE001
            print(sig, variant, "missing", str(err)[:80])
            continue
        p = p[pd.to_datetime(p["date"]) <= END] if "date" in p else p.loc[:END]
        if "port" in p:
            w = p.pivot_table(index="date", columns="port", values="ret")
        else:
            w = p
        w = w[[c for c in w.columns if str(c).upper() != "LS"]].dropna(how="all")
        w.index = pd.DatetimeIndex(w.index) + pd.offsets.MonthEnd(0)
        top = w[max(w.columns)]
        f = fac.reindex(top.index)
        act = (top - f["mkt_rf"] - f["rf"]).dropna()
        text = []
        for a, b in PERIODS:
            x = act.loc[a:b]
            if len(x) < 60:
                continue
            g = f.loc[x.index, ["mkt_rf", "smb", "hml", "rmw", "cma", "mom"]]
            y = top.loc[x.index] - f.loc[x.index, "rf"]
            X = np.column_stack([np.ones(len(g)), g])
            beta, *_ = np.linalg.lstsq(X, y, rcond=None)
            res = y - X @ beta
            al_t = nw_t((beta[0] + res).to_numpy())
            text.append(f"{x.index[0].year}-{b}: {x.mean() * 12:+.1%} (t {nw_t(x.to_numpy()):.1f})"
                        f", six-factor alpha {beta[0] * 12:+.1%} (t {al_t:.1f})")
        line = "; ".join(text)
        print(f"{sig:15s}{variant:12s} {line}")
        rows.append(["LONG", f"{sig} {variant} top minus market", "to 2021-12-31", line,
                     dt.date.today().isoformat()])
with TRIALS.open("a", newline="") as fh:
    csv.writer(fh).writerows(rows)
