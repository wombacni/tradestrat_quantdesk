"""The data of ``loser_eom`` as ``bench.guard`` wants it: ``stockpanel.fetch`` of ``mom_div``
(same members, prices, corrections and T-bill), which carries both dollar volumes in one panel,

``extra["dollar_volume_traded"]``  close as traded x the shares that traded on the day: the
    deciding version of clarification C11;
``extra["dollar_volume"]``         adjusted close x volume, the version as first frozen;

plus ``extra["spy_close"]``, the SPY close as traded, for the whole-share run. Both volumes in one
panel, because the locked period can be read only once.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for _p in (str(HERE), str(ROOT / "scripts" / "nl" / "data"), str(ROOT / "scripts" / "nl"),
           str(ROOT), str(ROOT / "scripts" / "nl" / "tests_mom_div")):
    if _p not in sys.path:
        sys.path.append(_p)

import loaders_xasset  # noqa: E402
import stockpanel  # noqa: E402

SPY = "SPY"


def fetch(start, end, *, corrected: bool = True) -> dict:
    data = stockpanel.fetch(start, end, corrected=corrected)
    days = data["prices"].index
    spy = loaders_xasset.load_etf_panel("close", [SPY], end=str(pd.Timestamp(end).date()))[SPY]
    data["extra"]["spy_close"] = spy.reindex(days).rename("spy_close").rename_axis("date")
    return data


def fetch_uncorrected(start, end) -> dict:
    """The check of clarification C5.1: the same without the price corrections."""
    return fetch(start, end, corrected=False)
