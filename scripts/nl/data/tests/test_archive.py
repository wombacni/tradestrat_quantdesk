"""The derived series and the cross-check of the sets added on 24 Dec 2026 (no store needed)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import archive_changes  # noqa: E402
import archive_tables  # noqa: E402


def test_constant_maturity_return_of_an_unchanged_yield_is_the_coupon():
    y = pd.Series([4.0, 4.0], index=pd.to_datetime(["2020-01-02", "2020-01-03"]))
    r = archive_tables.constant_maturity_returns(y, 10, "semiannual")
    assert r.ret.iloc[0] == pytest.approx(0.04 / 365.25)


def test_constant_maturity_return_handles_zero_yields_and_holes():
    y = pd.Series([0.0, 0.1, 0.1], index=pd.to_datetime(["2020-01-02", "2020-01-03",
                                                         "2020-03-02"]))
    r = archive_tables.constant_maturity_returns(y, 2, "semiannual")
    assert len(r) == 1  # the return over the two-month hole is dropped
    assert r.ret.iloc[0] == pytest.approx(-0.002, abs=1e-5)


def test_yield_compounding_is_restated_semiannually():
    y = pd.Series([5.0])
    assert archive_tables.to_semiannual(y, "annual").iloc[0] == pytest.approx(4.939, abs=1e-3)
    assert archive_tables.to_semiannual(y, "continuous").iloc[0] == pytest.approx(
        200 * np.expm1(0.025))


def test_bund_maturity_codes():
    assert [archive_tables.bund_maturity(c) for c in ("R005X", "R01XX", "R105X", "R30XX")] == [
        0.5, 1, 10.5, 30]


def test_rate_differential_uses_the_last_us_value():
    d = pd.to_datetime(["2020-01-02", "2020-01-03", "2020-01-03"])
    rates = pd.DataFrame({"date": [d[0], d[1], d[2]], "area": ["US", "GB", "JP"],
                          "rate": [1.5, 0.75, -0.1]})
    got = archive_tables.differential_vs_usd(rates).set_index("area").diff_vs_usd
    assert got["GB"] == pytest.approx(-0.75) and got["JP"] == pytest.approx(-1.6)


def test_membership_is_walked_back_from_the_latest_matrix():
    days = pd.to_datetime(["2020-01-02", "2020-01-03", "2020-01-06"])
    comp = pd.DataFrame({"date": [days[2]] * 2, "ticker": ["A", "C"]})
    changes = pd.DataFrame({"date": [days[1]], "added": ["C"], "removed": ["B"]})
    theirs = archive_changes.theirs_daily(comp, changes, days)
    assert theirs[days[0]] == {"A", "B"} and theirs[days[1]] == {"A", "C"}
    desk = archive_changes.desk_daily(pd.DataFrame(
        {"ticker": ["A", "B", "C"], "start": ["2019-01-01", "2019-01-01", "2020-01-03"],
         "end": [None, "2020-01-03", None]}), days)
    summary, diff = archive_changes.compare(theirs, desk)
    assert summary["member_day_agreement"] == 1.0 and diff.empty
    assert archive_changes.norm("foxa (old)") == "FOXA"
