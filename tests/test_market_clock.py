"""The market clock starts each timed workflow at its minute, whatever hour it itself starts."""
import importlib.util
from datetime import date
from pathlib import Path

import pandas as pd
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("market_clock", ROOT / "scripts/market_clock.py")
mc = importlib.util.module_from_spec(spec)
import sys  # noqa: E402

sys.modules["market_clock"] = mc
spec.loader.exec_module(mc)


def ts(s):
    return pd.Timestamp(s, tz="UTC")


def paper_at(day):
    return [e.at.strftime("%H:%M") for e in mc.events(day) if e.name == "paper"]


def test_paper_time_follows_dst_early_closes_and_holidays():
    assert paper_at(date(2027, 1, 4)) == ["20:38"]        # 15:38 EST
    assert paper_at(date(2027, 7, 1)) == ["19:38"]        # 15:38 EDT
    assert paper_at(date(2026, 11, 27)) == ["17:38"]      # 13:00 close after Thanksgiving
    assert paper_at(date(2026, 12, 25)) == []
    assert mc.events(date(2026, 12, 26)) == []            # Saturday


def test_close_run_follows_the_nyse_close():
    def close_at(day):
        return [e.at.tz_convert("Europe/Berlin").strftime("%H:%M") for e in mc.events(day)
                if e.name == "close"]
    assert close_at(date(2027, 1, 4)) == ["22:45"]
    assert close_at(date(2027, 7, 1)) == ["22:45"]
    assert close_at(date(2027, 3, 22)) == ["21:45"]       # US summer time already, Europe not
    assert close_at(date(2026, 11, 27)) == ["19:45"]      # early close
    assert close_at(date(2027, 1, 18)) == ["22:45"]       # NYSE holiday, Europe open


def test_paper_start_lies_inside_the_trade_window():
    lo, hi = yaml.safe_load((ROOT / "config/paper.yaml").read_text())["alpaca"]["window_minutes"]
    assert lo < mc.PAPER_LATEST / pd.Timedelta(minutes=1) < mc.PAPER_BEFORE_CLOSE / pd.Timedelta(
        minutes=1) < hi


class Sim:
    """A fake clock: sleeping moves the time, starts are logged with their minute."""

    def __init__(self, begin):
        self.now, self.log, self.since = ts(begin), [], None

    def start(self, name, since=None):
        self.log.append((self.now.strftime("%H:%M"), name))
        self.since = since

    def go(self, since=None):
        mc.run(lambda: self.now, self.sleep, self.start, since)
        return self

    def sleep(self, s):
        self.now += pd.Timedelta(seconds=s)


@pytest.mark.parametrize("first", ["05:50", "05:20", "03:05", "04:43"])
@pytest.mark.parametrize("gap", [0, 70])          # seconds until the next clock is up
def test_a_day_of_clocks_covers_every_event_once(first, gap):
    """From Monday to Friday, handovers and nights included."""
    log, begin, since, jobs = [], f"2027-01-04 {first}", None, 0
    for _ in range(60):
        jobs += 1
        sim = Sim(begin).go(since)
        log += [x for x in sim.log if x[1] != "chain"]
        assert sim.now - ts(begin) <= mc.RUN_FOR
        if not sim.log or sim.log[-1][1] != "chain":
            break
        since = sim.since
        begin = (sim.now + pd.Timedelta(seconds=gap)).strftime("%Y-%m-%d %H:%M:%S")
    paper = [t for t, n in log if n == "paper"]
    assert len(paper) == 5 and all("20:38" <= t <= "20:40" for t in paper)
    assert log[-1] == ("21:45", "close") and len([1 for _, n in log if n == "close"]) == 5
    assert len([1 for _, n in log if n == "refresh"]) == 5 * 31
    assert jobs <= 24                        # about one job per 5 hours, never a rapid chain


@pytest.mark.parametrize("begin,first", [
    ("2027-01-04 20:41", ["paper", "refresh"]),       # late, but the window is still open
    ("2027-01-04 20:50", ["refresh"]),                # too late to trade: never made up
    ("2027-01-04 03:00", []),
    ("2027-01-04 23:10", []),
    ("2027-01-02 12:00", []),
])
def test_late_starts(begin, first):
    assert mc.overdue(ts(begin)) == first


def test_workflow_can_only_start_workflows_and_sees_no_secret():
    text = (ROOT / ".github/workflows/market-clock.yml").read_text()
    doc = yaml.safe_load(text)
    assert doc["permissions"] == {"contents": "read", "actions": "write"}
    assert "secrets." not in text
    assert doc["jobs"]["clock"]["timeout-minutes"] * 60 > mc.RUN_FOR.total_seconds()
    assert doc["concurrency"] == {"group": "market-clock", "cancel-in-progress": False}
