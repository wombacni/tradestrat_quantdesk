"""events_flow-r13: the traces look at nothing after the evening, the looks are locked."""

import importlib.util
import sys
from pathlib import Path

import pytest

FOLDER = Path(__file__).resolve().parents[1] / "scripts/research/center/events_flow"


def load(name):
    spec = importlib.util.spec_from_file_location(name, FOLDER / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


DAYS = load("r13_days")
LOOKS = load("r13_looks")


def test_invented_days_carry_their_traces_and_nothing_after_the_evening_counts():
    DAYS.check()


def test_a_planted_return_is_read_and_a_jump_before_the_fill_is_not_earned():
    LOOKS.trial()


@pytest.mark.parametrize("commit", ["", "HEAD", "0" * 40])
def test_no_look_without_a_commit(commit):
    with pytest.raises(SystemExit):
        LOOKS.unlocked(1, commit)


def test_closed_years_stay_closed():
    with pytest.raises(DAYS.BARS.Closed):
        DAYS.BARS.bars("EURUSD", 2012)
    with pytest.raises(DAYS.BARS.Closed):
        DAYS.BARS.bars("GBPUSD", 2013)
