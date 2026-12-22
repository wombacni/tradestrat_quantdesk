"""Clarification C9 (replication sets only): a January counts by what is known at the earlier
entry. Toy panels by hand, and the look-ahead probe."""

import numpy as np
import pytest
from bench import probes, validate

from tests_muni_cef_january import rule, windows
from tests_muni_cef_january.tests import toy

DAYS = toy.sessions("2005-01-03", "2008-03-31")
EARLY = toy.day("2007-12-21")    # F_in - 1 of fifth_last, January 2008
LATE = toy.day("2007-12-28")     # F_in - 1 of last_session, January 2008
BASE = toy.day("2006-12-29")
STATE, NATIONAL = "single_state_funds", "national_funds_before_mub"
CELLS = validate.grid_cells({"selection": ["all", "ytd_losers"],
                             "entry": ["last_session", "fifth_last"], "hedge": [0.0, 1.0]})


def _panel(names=("SYNA", "SYNB", "SYNC"), cheap=(), no_base=()):
    """Flat funds; ``cheap``: (fund, day) with a raw close of 4.99; ``no_base``: funds without a
    price on the base day."""
    columns = [*names, toy.HEDGE]
    prices, raw = toy.flat(DAYS, columns), toy.flat(DAYS, columns)
    for name, day in cheap:
        raw.loc[day, name] = 4.99
    for name in no_base:
        prices.loc[BASE, name] = raw.loc[BASE, name] = np.nan
    return toy.panel(prices, close_raw=raw)


def _traded(panel, set_name, entry="last_session", selection="all", hedge=0.0):
    w = rule.replication_signal(set_name)(panel, selection, entry, hedge)
    rows = w.loc["2007-12-01":"2007-12-31"]
    return int((rows.iloc[0] > 0).sum()) if len(rows) else 0


def test_three_funds_at_the_earlier_entry_count():
    p = _panel()
    assert rule.january_counts(p, STATE)[2008] == {
        "data_day": EARLY, "n_eligible": 3, "n_with_base": 3, "counts": True}
    assert _traded(p, STATE) == _traded(p, STATE, "fifth_last") == 3


def test_two_at_the_earlier_entry_do_not_count_even_if_there_are_three_later():
    p = _panel(cheap=[("SYNC", EARLY)])
    assert rule.january_counts(p, STATE)[2008]["n_eligible"] == 2
    assert not rule.january_counts(p, STATE)[2008]["counts"]
    for entry in ("last_session", "fifth_last"):
        for selection in ("all", "ytd_losers"):
            assert _traded(p, STATE, entry, selection, 1.0) == 0
    # development and locked are untouched: the frozen signal trades all three
    assert (rule.signal(p, "all", "last_session", 0.0).loc[LATE, ["SYNA", "SYNB", "SYNC"]] > 0
            ).all()


def test_three_at_the_earlier_entry_count_even_if_there_are_two_later():
    p = _panel(cheap=[("SYNC", LATE)])
    assert rule.january_counts(p, STATE)[2008]["counts"]
    assert _traded(p, STATE, "last_session") == 2 and _traded(p, STATE, "fifth_last") == 3


def test_national_set_counts_only_if_every_cell_can_trade():
    two = _panel(("SYNA", "SYNB"))
    assert rule.january_counts(two, NATIONAL)[2008]["counts"]        # floor(2 / 2) = 1
    assert not rule.january_counts(two, STATE)[2008]["counts"]       # fewer than 3
    one = _panel(("SYNA",))
    assert not rule.january_counts(one, NATIONAL)[2008]["counts"]    # floor(1 / 2) = 0
    assert _traded(one, NATIONAL) == 0
    bare = _panel(no_base=("SYNA", "SYNB", "SYNC"))
    got = rule.january_counts(bare, NATIONAL)[2008]
    assert got["n_eligible"] == 3 and got["n_with_base"] == 0 and not got["counts"]
    assert _traded(bare, NATIONAL) == 0                              # not even the all cells
    assert rule.january_counts(bare, STATE)[2008]["counts"]
    some = _panel(no_base=("SYNA", "SYNB"))
    assert rule.january_counts(some, NATIONAL)[2008]["counts"]


def test_other_set_names_are_refused():
    with pytest.raises(ValueError, match="replication sets"):
        rule.january_counts(_panel(), "dev")


def test_a_january_that_does_not_count_is_t_bills_and_leaves_the_statistics():
    p = _panel(cheap=[("SYNC", EARLY)])
    labels = windows.january_labels(DAYS)
    skip = [str(y) for y, c in rule.january_counts(p, STATE).items() if not c["counts"]]
    assert "2008" in skip and "2007" not in skip
    assert rule.replication_signal(STATE)(p, "all", "last_session", 1.0).loc[
        "2007-12-01":"2008-02-28"].empty
    assert "2007" in set(labels[~labels.isin(skip)])


# ------------------------------------------------------------------------------ the probe
PANEL = toy.random_panel(seed=1, funds=7)


@pytest.mark.parametrize("set_name", [STATE, NATIONAL])
def test_no_look_ahead_with_c9(set_name):
    counts = rule.january_counts(PANEL, set_name)
    assert {c["counts"] for c in counts.values()} == {True, False}    # the filter does work
    signal = rule.replication_signal(set_name)
    for cell in CELLS:
        if set_name == NATIONAL and cell["hedge"]:
            continue
        result = probes.lookahead(signal, PANEL, cell, cuts=30)
        assert result.ok, (cell, result.message())
        assert all("no 'available' date" in w for w in result.warnings), result.warnings


def test_counting_at_the_later_entry_would_be_caught(monkeypatch):
    """The ``fifth_last`` cells would then use data four sessions ahead of their own."""
    monkeypatch.setitem(rule.RULE["c9"], "decided_at", "last_session")
    result = probes.lookahead(rule.replication_signal(STATE), PANEL,
                              {"selection": "all", "entry": "fifth_last", "hedge": 1.0},
                              cuts=30)
    assert not result.passed and result.message().startswith("LOOK-AHEAD")
