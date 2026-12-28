"""The committed exchange holiday calendar, the site's use of it and the paper job's."""

import json
import re
import shutil
import subprocess
from datetime import date, datetime, time
from pathlib import Path

import pandas as pd
import pytest

from quantdesk import exchange_holidays as XH
from quantdesk import paper as P
from quantdesk.feeds import calendar as rules

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "site" / "assets"
NODE = shutil.which("node")
REGENERATE = ("regenerate with: uv lock --upgrade-package exchange-calendars && uv run --locked "
              "--extra calendars python scripts/exchange_holidays.py")

DOC = XH.load()
SITE = XH.site_data(DOC)["exchanges"]


def test_covers_exactly_the_listed_exchanges():
    listed = re.findall(r'\{ id: "(\w+)", city', (ASSETS / "exchanges.js").read_text())
    assert list(DOC["exchanges"]) == listed


def test_still_valid_next_year():
    assert DOC["valid_through"] >= date.today().year + 1, f"calendar runs out; {REGENERATE}"


def test_entries_are_weekdays_listed_once():
    for name, x in DOC["exchanges"].items():
        for key in ("holidays", "early_closes"):
            days = [e["date"] for e in x[key]]
            assert len(days) == len(set(days)), (name, key)
            assert all(d.weekday() < 5 for d in days), (name, key)
            assert days == sorted(days), (name, key)
            assert all(d.year <= x["published_through"] for d in days), (name, key)
        assert not {e["date"] for e in x["holidays"]} & {e["date"] for e in x["early_closes"]}


@pytest.mark.parametrize("exchange,days", [
    ("NYSE", "2026-12-25 2027-01-01 2027-12-24"),
    ("Xetra", "2026-12-24 2026-12-25 2026-12-31 2027-12-24 2027-12-31"),
    ("LSE", "2026-12-25 2026-12-28 2027-12-27 2027-12-28"),
    ("Euronext", "2026-12-25 2027-01-01"),
    ("SIX", "2026-12-24 2026-12-25 2026-12-31 2027-01-01"),
    ("JPX", "2026-12-31 2027-01-01"),
    ("HKEX", "2026-12-25 2027-12-27"),
    ("SSE", "2026-10-01"),
    ("NSE", "2026-12-25"),
    ("ASX", "2026-12-25 2026-12-28"),
])
def test_anchor_holidays(exchange, days):
    assert set(days.split()) <= set(SITE[exchange]["holidays"])


def test_anchor_early_closes_and_open_days():
    assert SITE["NYSE"]["early"]["2026-12-24"] == SITE["NYSE"]["early"]["2026-11-27"] == "13:00"
    assert SITE["NYSE"]["early"]["2027-11-26"] == "13:00"
    for d in ("2026-12-24", "2026-12-31", "2027-12-24", "2027-12-31"):
        assert SITE["LSE"]["early"][d] == "12:30"
    # Tokyo is shut 31 Dec to 3 Jan: 2 Jan 2026 is a Friday, 3 Jan 2027 a Sunday
    assert {"2026-01-01", "2026-01-02", "2026-12-31", "2027-01-01"} <= set(SITE["JPX"]["holidays"])
    assert "2026-12-31" not in SITE["NYSE"]["holidays"]


def test_nyse_agrees_with_the_standing_rules():
    x = DOC["exchanges"]["NYSE"]
    days = {e["date"] for e in x["holidays"]}
    for y in (2026, 2027, 2028):
        assert {d for d in rules.holidays("XNYS", y) if d.weekday() < 5} \
            == {d for d in days if d.year == y}


def test_site_json(tmp_path):
    XH.write_json(tmp_path)
    got = json.loads((tmp_path / "holidays.json").read_text())
    assert got["exchanges"]["NYSE"]["holidays"]["2026-12-25"] == "Christmas Day"


# ------------------------------------------------------------------------------ paper job
def _frames(*days):
    f = pd.DataFrame({"SPY": range(len(days))}, index=pd.DatetimeIndex(days))
    return {"close": f, "raw": f}


def test_early_close_day_is_booked_by_the_close_run():
    """24 Dec 2026: the close run at 13:54 ET dropped the bar under a fixed 16:20 rule."""
    f = _frames("2026-12-23", "2026-12-24")
    run = datetime.fromisoformat("2026-12-24T18:54:00+00:00")
    assert P.drop_incomplete(f, run)["close"].index[-1] == pd.Timestamp("2026-12-24")
    early = datetime.fromisoformat("2026-12-24T18:10:00+00:00")        # 13:10 ET
    assert P.drop_incomplete(f, early)["close"].index[-1] == pd.Timestamp("2026-12-23")


def test_normal_day_keeps_the_16_20_rule():
    f = _frames("2026-12-22", "2026-12-23")
    before = datetime.fromisoformat("2026-12-23T21:19:00+00:00")
    after = datetime.fromisoformat("2026-12-23T21:20:00+00:00")
    assert len(P.drop_incomplete(f, before)["close"]) == 1
    assert len(P.drop_incomplete(f, after)["close"]) == 2


def test_month_end_without_the_brokers_calendar_knows_holidays():
    # Good Friday 29 March 2029: the 28th is March's last session
    assert P.is_last_session_of_month(pd.Timestamp("2029-03-29"),
                                      P.approx_later_sessions(pd.Timestamp("2029-03-29")))
    assert P.next_month_end_session(pd.Timestamp("2027-05-28")) == pd.Timestamp("2027-06-30")
    # a year before the calendar: the standing rules
    assert XH.nyse_close(date(2025, 12, 24)) == time(13, 0)


# ------------------------------------------------------------------------------ site
@pytest.mark.skipif(NODE is None, reason="needs Node")
def test_site_status_uses_the_calendar(tmp_path):
    for f in ("exchanges.js", "util.js", "icons.js", "gesture.js"):
        shutil.copy(ASSETS / f, tmp_path / f)
    (tmp_path / "package.json").write_text('{"type": "module"}')
    (tmp_path / "cal.json").write_text(json.dumps(XH.site_data(DOC)))
    (tmp_path / "run.js").write_text("""
import { readFileSync } from "node:fs";
import { setCalendar, exchangeStatus, holidayLines } from "./exchanges.js";
setCalendar(JSON.parse(readFileSync(new URL("./cal.json", import.meta.url))));
const at = (t) => exchangeStatus(Date.parse(t));
const by = (t) => Object.fromEntries(at(t).map((e) => [e.id, e]));
console.log(JSON.stringify({
  xmas: by("2026-12-25T11:00:00Z"), xmasLines: holidayLines(at("2026-12-25T11:00:00Z")),
  eve: by("2026-12-24T15:00:00Z"), late: by("2026-12-24T19:00:00Z"),
  y2027: by("2027-03-03T09:00:00Z"),
}));
""")
    r = subprocess.run([NODE, "run.js"], cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    got = json.loads(r.stdout)
    nyse = got["xmas"]["NYSE"]
    assert not nyse["open"] and nyse["note"] == "Closed: Christmas Day"
    assert got["xmas"]["JPX"]["holiday"] is None
    assert got["xmasLines"][0].startswith("Holiday today: NYSE, Xetra, LSE, Euronext, SIX")
    # 24 Dec: New York shuts at 13:00 (19:00 in Berlin)
    assert got["eve"]["NYSE"]["open"] and got["eve"]["NYSE"]["text"] == "closes 19:00"
    assert got["eve"]["NYSE"]["note"] == "closes early at 13:00 local"
    assert not got["late"]["NYSE"]["open"]
    assert got["late"]["NYSE"]["note"] == "closed early at 13:00 local"
    assert got["late"]["NYSE"]["text"].endswith("15:30")
    assert got["eve"]["NYSE"]["next"] == {"date": "2026-12-25", "name": "Christmas Day"}
    assert "holidays not yet published" in got["y2027"]["SSE"]["note"]
    assert "not yet published" not in got["y2027"]["NYSE"]["note"]


def test_broker_positions_stay_in_sync_over_a_holiday():
    """After the close of Thursday 24 Dec 2026 the account still describes that close on
    Christmas Day and over the weekend, until Monday's open."""
    import pandas as pd

    from quantdesk import paper

    day = pd.Timestamp("2026-12-24")
    at = lambda text: pd.Timestamp(text, tz="America/New_York").tz_convert("UTC").to_pydatetime()  # noqa: E731
    assert paper.alpaca_in_sync(day, at("2026-12-25 12:00"))
    assert paper.alpaca_in_sync(day, at("2026-12-28 09:00"))
    assert not paper.alpaca_in_sync(day, at("2026-12-28 09:31"))
    assert not paper.alpaca_in_sync(pd.Timestamp("2026-12-22"), at("2026-12-23 09:31"))
