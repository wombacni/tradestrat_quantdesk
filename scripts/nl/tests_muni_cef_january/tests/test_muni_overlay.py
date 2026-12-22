"""The dataset of clarification C3: store plus overlay. A synthetic check of the wiring, and a
check on the real files (only with QUANTDESK_REAL_STORE set) that prints a yes or no and dates,
never a return."""

import os

import numpy as np
import pandas as pd
import pytest
from bench import prereg

from tests_muni_cef_january import data
from tests_muni_cef_january.tests import toy

DAYS = toy.sessions("2006-01-03", "2009-03-31")
REAL = os.environ.get("QUANTDESK_REAL_STORE")


def test_fetch_applies_the_overlay_to_the_adjusted_close_only(tmp_path, monkeypatch):
    funds = {name: toy.fake_fund(DAYS, seed) for seed, name in enumerate(["SYNA", toy.HEDGE])}
    store = toy.write_store(tmp_path / "store", DAYS, funds)
    day = DAYS[310]                                   # no distribution on this day
    paid = DAYS[DAYS.to_period("M") != DAYS.to_series().shift().dt.to_period("M").to_numpy()][5]
    before = funds["SYNA"].astype(float)
    implied = 0.004 * before["close_raw"].shift(1).loc[paid]
    monkeypatch.setattr(data, "CORRECTIONS", (
        ("SYNA", str(day.date()), 0.10, "test"),
        ("SYNA", str(paid.date()), float(implied), "test, already there"),
        ("SYNZ", str(day.date()), 0.10, "test, not here")))
    notes: dict = {}
    out = data.fetcher(data.default_sources(store), ["SYNA"], toy.HEDGE, notes)(None, None)
    assert [f["status"] for f in notes["overlay"]["flags"]] == [
        "applied", "already_in_data", "not_in_panel"]
    assert len(notes["overlay"]["sha256"]) == 64
    close = out["prices"]["SYNA"]
    k = 1 - 0.10 / before["close_raw"].iloc[309]
    np.testing.assert_allclose(close.loc[:DAYS[309]], before["close"].loc[:DAYS[309]] * k,
                               rtol=1e-6)
    np.testing.assert_allclose(close.loc[day:], before["close"].loc[day:], rtol=1e-12)
    np.testing.assert_allclose(out["extra"]["close_raw"]["SYNA"], before["close_raw"])
    np.testing.assert_allclose(out["extra"]["volume"]["SYNA"], before["volume"])
    np.testing.assert_allclose(out["prices"][toy.HEDGE], funds[toy.HEDGE]["close"].astype(float))


@pytest.mark.skipif(not REAL, reason="set QUANTDESK_REAL_STORE to check the real files")
def test_the_overlay_changes_no_return_of_the_development_period(monkeypatch):
    """Development universe (primary funds and MUB): returns are compared inside the development
    period only. The single-state funds are a replication set, so for them only the adjusted
    levels are compared (equal levels mean equal returns). Before the development period, the days
    on which the two versions differ are where the overlay's factor steps (no return is
    computed). Nothing after the development period is looked at. Only booleans and dates can be
    printed."""
    monkeypatch.delenv("QUANTDESK_NL_ROOT")          # read the real pre-registration's dates
    pre = prereg.load("muni_cef_january")
    start, end = pd.Timestamp(pre.dev_start), pd.Timestamp(pre.dev_end)
    sources = data.default_sources(REAL)
    state = list(data.loaders_muni_cef.SINGLE_STATE)
    tickers = list(data.loaders_muni_cef.TICKERS)
    full = data.read_funds(sources, tickers, data.read_sessions(sources))
    with_it, flags = data.overlay(full["close"], full["close_raw"])
    with_it, without = with_it.loc[:end], full["close"].loc[:end]

    dev = [t for t in tickers if t not in state]
    a, b = (level[dev].pct_change(fill_method=None).loc[start:end] for level in (with_it, without))
    same = (a == b) | (a.isna() & b.isna())
    levels = (with_it[state] == without[state]) | (with_it[state].isna() & without[state].isna())
    returns_ok = bool(same.all().all()) and bool(levels.loc[start:end].all().all())
    factor = with_it / without
    steps = ((factor / factor.shift(1) - 1).abs() > 1e-12).any(axis=1)
    differ = sorted(set(factor.index[steps]) | set(a.index[~same.all(axis=1)]))
    print("\nsame returns in the development period:", "yes" if returns_ok else "no")
    print("days on which they differ:", ", ".join(str(d.date()) for d in differ) or "none")
    early = all(d < start for d in differ)
    assert returns_ok
    assert early
    assert {f["status"] for f in flags} <= {"applied", "already_in_data", "not_in_panel"}
