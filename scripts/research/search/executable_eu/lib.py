"""Shared loaders of ``executable_eu``. Every series is cut at 2021-12-31 before anything is computed."""
import os
from pathlib import Path

import pandas as pd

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
    s = pd.read_parquet(STORE / "daily" / f"{sym}.parquet", columns=["close"])["close"]
    return s.loc[:END].dropna()
