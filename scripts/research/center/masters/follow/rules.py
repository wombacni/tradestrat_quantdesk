"""Settings, places and the calendar of `ma_gmx_follow`. Every number comes from the YAML."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

import pandas as pd
import yaml

PLAN = "ma_gmx_follow"
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
PROGRAM = "scripts/research/center/masters/follow"
CFG = yaml.safe_load((ROOT / f"config/research/{PLAN}.yaml").read_text())

STEP = int(CFG["bars_seconds"])
DAY = 86400 // STEP  # bars of a day
BEGIN = pd.Timestamp(CFG["periods"]["history"])
ZERO = int(BEGIN.timestamp())  # bar k closes at ZERO + k * STEP
JUDGED_FROM = pd.Period(CFG["periods"]["development"][0], "M")
DEV_END = pd.Timestamp(CFG["periods"]["development"][1])
READ_FROM, READ_END = (pd.Timestamp(x) for x in CFG["periods"]["locked"])
LEAD_FROM = pd.Timestamp(CFG["gate_b"]["from"])
USUAL = int(CFG["score"]["usual_days"])
WAIT, HOUR = int(CFG["delay_seconds"]["main"]), int(CFG["delay_seconds"]["beside"])
A = CFG["account"]
YEAR = 365


def store() -> Path:
    return Path(os.environ["QUANTDESK_STORE"])


def results() -> Path:
    return ROOT / f"docs/research/next-level/results/{PLAN}"


def series() -> Path:
    return store() / "nl_results" / PLAN


@dataclass(frozen=True)
class Calendar:
    """Days and months from the first day of the data to `end`, both included."""

    end: pd.Timestamp

    @cached_property
    def days(self) -> int:
        return (self.end - BEGIN).days + 1

    @cached_property
    def last_bar(self) -> int:
        return self.days * DAY

    @cached_property
    def dates(self) -> pd.DatetimeIndex:
        return pd.date_range(BEGIN, self.end)

    @cached_property
    def months(self) -> pd.PeriodIndex:
        return pd.period_range(BEGIN, self.end, freq="M")

    def month(self, period) -> int:
        """Number of a calendar month, the first month of the data is 0."""
        return (pd.Period(period, "M") - pd.Period(BEGIN, "M")).n

    @cached_property
    def judged(self) -> range:
        return range(self.month(JUDGED_FROM), len(self.months))

    def day(self, date) -> int:
        """Number of the day that begins at 00:00 of `date`."""
        return (pd.Timestamp(date) - BEGIN).days

    def first_day(self, m: int) -> int:
        """First day of month number m; also right for the month after the last."""
        return self.day((self.months[0] + m).start_time)


def dev() -> Calendar:
    return Calendar(DEV_END)


def read() -> Calendar:
    return Calendar(READ_END)


def markets() -> pd.DataFrame:
    """The frozen list, in the order of the market's address."""
    t = pd.read_csv(HERE / "markets.csv", dtype=str)
    if t.market.duplicated().any() or t.isna().any().any():
        raise SystemExit("markets.csv: a market twice or a hole")
    return t.sort_values("market").reset_index(drop=True)


def half_spread(contracts) -> list[float]:
    s = CFG["costs"]["half_spread_bp"]
    return [float(s.get(c, s["other"])) / 1e4 for c in contracts]
