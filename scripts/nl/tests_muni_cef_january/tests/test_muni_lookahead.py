"""The bench's look-ahead probe for all 8 cells, and mutations that must make it fail."""

import pytest
from bench import probes, validate

from tests_muni_cef_january import rule
from tests_muni_cef_january.tests import toy

GRID = {"selection": ["all", "ytd_losers"], "entry": ["last_session", "fifth_last"],
        "hedge": [0.0, 1.0]}
CELLS = validate.grid_cells(GRID)
PANEL = toy.random_panel(seed=1)


@pytest.mark.parametrize("cell", CELLS, ids=lambda c: "-".join(str(v) for v in c.values()))
def test_no_look_ahead(cell):
    result = probes.lookahead(rule.signal, PANEL, cell)
    assert result.ok, result.message()
    # the only warnings allowed: the extras carry no publication date (a close is known that day)
    assert all("no 'available' date" in w for w in result.warnings), result.warnings


@pytest.mark.parametrize("cell", [c for c in CELLS if c["hedge"] == 1.0],
                         ids=lambda c: f"{c['selection']}-{c['entry']}")
def test_using_the_data_of_the_fill_day_is_caught(cell, monkeypatch):
    """The mutant decides on the close of F_in instead of F_in-1, with the same row dates."""
    monkeypatch.setattr(rule, "data_position", lambda fill: fill)
    result = probes.lookahead(rule.signal, PANEL, cell, cuts=30)
    assert not result.passed, "the probe did not see a mutant that reads the fill day"
    assert result.message().startswith("LOOK-AHEAD")


def test_the_fill_day_changes_nothing_in_the_frozen_code(monkeypatch):
    """Direct check: halve the raw closes and volumes of every F_in day."""
    days = PANEL.prices.index
    plans = rule.plan(PANEL, "ytd_losers", "last_session")
    fills = [p.f_in for p in plans if p.f_in in days]
    assert fills
    raw, volume = PANEL.extra["close_raw"].copy(), PANEL.extra["volume"].copy()
    raw.loc[fills] *= 0.4
    volume.loc[fills] *= 0.01
    changed = toy.panel(PANEL.prices, close_raw=raw, volume=volume)
    before = rule.signal(PANEL, "ytd_losers", "last_session", 1.0)
    after = rule.signal(changed, "ytd_losers", "last_session", 1.0)
    assert before.equals(after)
    monkeypatch.setattr(rule, "data_position", lambda fill: fill)
    mutant = rule.signal(PANEL, "ytd_losers", "last_session", 1.0)
    mutant_changed = rule.signal(changed, "ytd_losers", "last_session", 1.0)
    assert not mutant.equals(mutant_changed)
