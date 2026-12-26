# ruff: noqa: E501, E702, E731, E741, B023, B905, B007, F841, SIM105, C416, UP
"""ev20 replication: the plain rule (session 11 to month end) on computed 10- and 30-year government bond returns of Germany,
Britain and Japan. Their auction calendars are not in the store. One look, to 2021-12-31."""
import glob

import evlib as e
import numpy as np
import pandas as pd

for nm in ("bund_curve", "boe_curves", "jgb_mof"):
    for f in glob.glob(str(e.STORE / f"ext/{nm}/clean/*return*.parquet")):
        d = pd.read_parquet(f)
        if "date" in d:
            d = d.set_index("date")
        d.index = pd.to_datetime(d.index)
        d = d[d.index <= e.CUT]
        for M in sorted(d["maturity"].unique()):
            if M not in (10, 20, 30):
                continue
            r = d[d["maturity"] == M]["ret"].dropna().sort_index()
            for lo, hi in (("1990", "2008"), ("2009", "2021")):
                x = r[lo:hi]
                if len(x) < 700:
                    continue
                k = pd.Series(x.index, index=x.index).groupby(pd.PeriodIndex(x.index, freq="M")).rank()
                a, b = x[k >= 11], x[k < 11]
                t = (a.mean() - b.mean()) / np.sqrt(a.var() / len(a) + b.var() / len(b))
                txt = f"sessions 11+ {a.mean()*1e4:.1f} bp/day, sessions 1-10 {b.mean()*1e4:.1f}; difference t {t:.2f}"
                print(nm, M, lo, hi, txt)
                e.log("ev20", f"replication abroad {nm} {M}y sessions 11+ against 1-10", f"{lo}-{hi}", txt)
