# ruff: noqa: E501
"""A made-up market for ``run.py --check`` and the tests: survivors that the old source holds, and names that vanish and
stand only in the "bought" tables. All names begin with SYN, so the bench can never take them for real data."""

from __future__ import annotations

import numpy as np
import pandas as pd
from tests_mom_div import nyse_calendar
from tests_reruns_wave2 import sectors as wave2

from . import books, data

BENCH = "SYN_IDX"
FIRST, LAST = data.CONFIG["new"]["first"], data.CONFIG["end"]


class World:
    """``fall``: yearly drift (log) added to the vanishing names in the 126 sessions before their end. ``gone`` = 0: old
    and new source hold the same companies."""

    real = False

    def __init__(self, stay: int = 48, gone: int = 24, fall: float = 0.0, seed: int = 0, swing: float = 0.016):
        rng = np.random.default_rng(seed)
        days = pd.DatetimeIndex(nyse_calendar.planned_sessions(FIRST, LAST), name="date")
        n, names = len(days), [f"SYNA{k:02d}" for k in range(stay)] + [f"SYNZ{k:02d}" for k in range(gone)]
        market = rng.normal(0.0004, 0.01, n)
        steps = market[:, None] + rng.normal(0, swing, (n, stay + gone)) + 0.0004 * np.sin(
            np.arange(n)[:, None] / 300 + rng.uniform(0, 6.28, stay + gone))
        ends = {names[stay + k]: 700 + int(k * (n - 1100) / max(gone, 1)) for k in range(gone)}
        for k in range(gone):
            z = ends[names[stay + k]]
            steps[z - 126 : z + 1, stay + k] += fall / 252
        level = pd.DataFrame(40 * np.exp(steps.cumsum(axis=0)), index=days, columns=names)
        for name, z in ends.items():
            level.iloc[z + 1 :, level.columns.get_loc(name)] = np.nan
        self.ends_at = {k + data.SUFFIX: days[z] for k, z in ends.items()}
        wide = level.rename(columns=lambda c: c + data.SUFFIX)
        flag = wide.notna()
        reason = ["bankruptcy" if k % 2 else "paid" for k in range(gone)]
        ends_table = pd.DataFrame({"column": list(self.ends_at), "reason": reason,
                                   data.CONFIG["new"]["delisting"]["headline"]: [-0.55 if r == "bankruptcy" else 0.01 for r in reason],
                                   data.CONFIG["new"]["delisting"]["beside"]: [-1.0 if r == "bankruptcy" else 0.01 for r in reason]})
        labels = list(data.CONFIG["sectors"])[:3]
        kind = pd.Series([labels[k % 3] for k in range(stay + gone)], index=wide.columns)
        usd = pd.DataFrame(5e8, index=days, columns=wide.columns).where(flag)
        self._bought = data.Bought(level=wide, open=wide * 0.999, high=wide * 1.01, low=wide * 0.99, raw=wide.copy(), usd=usd,
                                   member={"sp500": flag, "ndx100": flag.copy()}, ends=ends_table, sector=kind, second=[],
                                   ndx_table=pd.DataFrame())
        fund = 100 * np.exp(np.cumsum(market))
        self.rf = pd.Series(0.00008, index=days, name="rf")
        style = pd.DataFrame({k: 100 * np.exp(np.cumsum(market + rng.normal(0, 0.004, n))) for k in ("SPY", "IWM", "IWD", "IWF")}, index=days)
        self._tables = {"funds": pd.DataFrame({BENCH: fund}, index=days), "factors": style, "rf": self.rf,
                        "trend": pd.Series(fund, index=days, name="close").rename_axis("date"), "sector_names": sector_names()}

    def bought(self):
        return self._bought

    def tables(self):
        return self._tables

    def old(self, rid):
        """Survivors only, from the year 2000 (the Nasdaq books: the same), under names of their own."""
        one = books.RERUNS[rid]
        b = self._bought
        whole = data.new_dict(b, one["index"], BENCH, kind=one["kind"], tables=self._tables)
        lost = set(self.ends_at)
        rename = {c: c.replace(data.SUFFIX, "") for c in whole["prices"].columns}
        at = b.days >= pd.Timestamp("2000-01-03")

        def cut(x):
            if isinstance(x, pd.DataFrame):
                x = x[[c for c in x.columns if c not in lost]].rename(columns=rename)
            return x.loc[x.index >= pd.Timestamp("2000-01-03")]

        return {"prices": cut(whole["prices"]), "rf": whole["rf"][at], "extra": {k: cut(v) for k, v in whole["extra"].items()}}

    def record(self, rid):
        rng = np.random.default_rng(5)
        x = pd.Series(rng.normal(0.0004, 0.01, len(self.rf)), index=self.rf.index)
        return pd.DataFrame({"net": x, "rf": self.rf, "excess": x - self.rf}), "made up"


def sector_names() -> list[str]:
    return sorted(set(data.CONFIG["sectors"].values()))


assert wave2.SUFFIX != data.SUFFIX
