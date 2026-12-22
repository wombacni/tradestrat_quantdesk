"""Test setup of tsy_eom: a temporary project root for the bench (registry, pre-registration,
results), the real data loaders closed, and toy data typed by hand."""

import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

WORKTREE = Path(__file__).resolve().parents[4]
for _p in (WORKTREE / "scripts" / "nl" / "data", WORKTREE, WORKTREE / "scripts" / "nl"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import loaders_xasset  # noqa: E402
from bench import guard, registry  # noqa: E402

PREREG = WORKTREE / "docs" / "research" / "next-level" / "prereg"
REAL_LOADERS = {name: getattr(loaders_xasset, name)
                for name in ("load_etf_panel", "load_etf_daily", "load_futures_contracts",
                             "load_futures_returns")}


@pytest.fixture(autouse=True)
def nl_root(tmp_path, monkeypatch):
    """A throw-away project root with the frozen pre-registration of tsy_eom."""
    root = tmp_path / "nlroot"
    target = root / "docs" / "research" / "next-level" / "prereg"
    target.mkdir(parents=True)
    for name in ("tsy_eom.md", "frozen.csv"):
        shutil.copy(PREREG / name, target / name)
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(root))
    assert registry.root() == root.resolve()
    return root


@pytest.fixture(autouse=True)
def no_real_data(monkeypatch):
    """A test that reads real data says so by using REAL_LOADERS."""
    def closed(*args, **kwargs):
        raise AssertionError("this test tried to read real data")

    for name in REAL_LOADERS:
        monkeypatch.setattr(loaders_xasset, name, closed)


# ------------------------------------------------------------------ calendars typed by hand
HOLIDAYS = {
    "2010-04-02", "2010-05-31", "2010-07-05", "2010-09-06", "2010-11-25", "2010-12-24",
    "2011-01-17", "2012-09-03", "2012-11-22", "2012-12-25", "2013-02-18", "2013-03-29",
    "2026-09-07", "2026-11-26", "2026-12-25",
}


def sessions(first: str, last: str) -> pd.DatetimeIndex:
    """Weekdays from ``first`` to ``last`` without the NYSE holidays typed above."""
    days = pd.bdate_range(first, last)
    return days[~days.strftime("%Y-%m-%d").isin(HOLIDAYS)]


def toy_returns(days: pd.DatetimeIndex) -> pd.DataFrame:
    """IEF earns day-of-month basis points, TLT minus half of that plus 1 bp."""
    day = days.day.to_numpy(dtype=float)
    return pd.DataFrame({"IEF": day / 10_000.0, "TLT": -day / 20_000.0 + 0.0001}, index=days)


def levels(returns: pd.DataFrame) -> pd.DataFrame:
    """Price levels from returns; the first row is the base and its return is not earned."""
    grown = returns.copy()
    grown.iloc[0] = 0.0
    return 100.0 * (1.0 + grown).cumprod()


def toy_fetch(prices: pd.DataFrame, rate: float = 0.0001, spy_days=None):
    """A guard ``fetch`` over hand-made prices with a constant T-bill return per session."""
    def fetch(start, end):
        cut = prices.loc[:end]
        days = cut.index if spy_days is None else spy_days[spy_days <= end]
        return {"prices": cut, "rf": pd.Series(rate, index=cut.index),
                "extra": {"spy": pd.Series(np.linspace(100.0, 101.0, len(days)), index=days)}}

    return fetch


def toy_panel(first: str, last: str, rate: float = 0.0001):
    days = sessions(first, last)
    return guard.dev_panel("tsy_eom", toy_fetch(levels(toy_returns(days)), rate))
