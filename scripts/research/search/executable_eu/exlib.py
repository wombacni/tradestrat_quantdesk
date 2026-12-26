# ruff: noqa: E501, B007, B023, UP031
"""Shared loaders of ``executable_eu``. Every series is cut at 2021-12-31 before anything is computed."""
import csv
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "nl" / "data"))
import loaders_xasset as lx  # noqa: E402

HERE = Path(__file__).resolve().parent
SCRATCH = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/executable_eu")
STORE = Path(os.environ["QUANTDESK_STORE"])
END = pd.Timestamp("2021-12-31")
PAIRS = [  # European listing, US fund, quote currency of the listing
    ("SXR8.DE", "SPY", "EUR"), ("IUSA.DE", "SPY", "EUR"), ("SXRV.DE", "QQQ", "EUR"), ("EQQQ.DE", "QQQ", "EUR"),
    ("IS04.DE", "TLT", "EUR"), ("IUSM.DE", "IEF", "EUR"), ("IUST.DE", "TIP", "EUR"), ("IB01.L", "BIL", "USD"),
    ("XFFE.DE", "BIL", "EUR"), ("IUSU.DE", "SHY", "EUR"), ("4GLD.DE", "GLD", "EUR"), ("8PSG.DE", "GLD", "EUR"),
    ("PPFB.DE", "GLD", "EUR"), ("SXRS.DE", "DBC", "EUR"), ("XDBC.DE", "DBC", "hedged"), ("DBPG.DE", "SSO", "EUR"),
    ("LQQ.PA", "QLD", "EUR"),
]


def usd_per_eur():
    s = pd.read_parquet(STORE / "ext/fx_rates/clean/ecb_eur.parquet", columns=["USD"])["USD"]
    return s.loc[:END].dropna()


def eu(ticker):
    s = pd.read_parquet(SCRATCH / f"{ticker}.parquet")["close"].loc[:END].dropna()
    return s[s > 0]


def us(sym):
    """US fund, total-return adjusted close (the store's fund set, cut at END by the loader)."""
    return lx.load_etf_panel("adj_close", [sym], end=str(END.date()))[sym].dropna()


# First day used of each listing: after the last stretch of broken prints Yahoo serves (placeholder levels, an
# unadjusted split, spikes with zero volume). Fixed from a look at the price series alone, before any comparison.
FIRST_GOOD = {"SXR8.DE": "2010-11-02", "EQQQ.DE": "2014-01-02", "SXRV.DE": "2010-11-02", "DBPG.DE": "2010-07-16",
              "LQQ.PA": "2015-01-02", "IB01.L": "2019-02-22", "8PSG.DE": "2013-07-01", "XFFE.DE": "2009-01-12",
              # distributing lines: Yahoo records no distributions before 2014, earlier history is price only
              "IUSA.DE": "2014-01-02", "IUSM.DE": "2014-01-02", "IUSU.DE": "2014-01-02"}


def clean(ticker, us_sym, ccy):
    """Listing in its comparison currency (USD; hedged lines stay in EUR) from FIRST_GOOD on, with isolated bad
    prints removed: days where the price against the US fund is more than 7% off its centred 21-day median."""
    p = eu(ticker).loc[FIRST_GOOD.get(ticker, "2000-01-01"):]
    if ccy == "EUR":
        fx = usd_per_eur().reindex(p.index.union(usd_per_eur().index)).ffill().reindex(p.index)
        p = p * fx
    u = us(us_sym)
    j = p.index.intersection(u.index)
    p, q = p.loc[j], np.log(p.loc[j] / u.loc[j])
    bad = (q - q.rolling(21, center=True, min_periods=5).median()).abs() > 0.07
    return p[~bad], u.loc[j][~bad], int(bad.sum())


def log_trial(idea, variant, period, figure):
    f = HERE / "trials.csv"
    new = not f.exists()
    with f.open("a", newline="") as h:
        w = csv.writer(h)
        if new:
            w.writerow(["idea", "variant", "period", "figure", "date"])
        w.writerow([idea, variant, period, figure, "2026-12-26"])
