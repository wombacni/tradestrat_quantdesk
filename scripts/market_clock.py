"""Start the timed workflows on time (.github/workflows/market-clock.yml).

GitHub starts `schedule:` runs hours late (15 to 18 Dec 2026: 2.5 to more than 10 hours), which
misses the 15:50 ET cutoff for market-on-close orders. Runs started by `workflow_dispatch` begin
within seconds. So one job stays up all week (it hands over to a new
job every 5 hours), and dispatches each event at its minute:

- the data refresh (market-data.yml, then the build) at :07 and :37 from 06:07 to 21:37 UTC
- the paper trade job (paper.yml) 22 minutes before the NYSE close, early closes included
- nights and weekends every 30 minutes, at the same minutes, the desk account alone (pages.yml,
  coins=true): coins never close, and that run fetches no other market data
- the close run (pages.yml, close=true) 45 minutes after the NYSE close (22:45 in Frankfurt, half an
  hour after the VIX stops); 21:45 UTC on a weekday without a NYSE session

It decides nothing else: the trade job keeps its own window, account and approval checks, and a
refresh only fetches what is stale. Every event may be started twice without harm.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from dataclasses import dataclass
from datetime import date, timedelta

import pandas as pd

from quantdesk.feeds import calendar

RUN_FOR = pd.Timedelta(hours=5, minutes=15)      # a job may last 6 hours
PAPER_BEFORE_CLOSE = pd.Timedelta(minutes=22)    # 15:38 ET
CLOSE_AFTER = pd.Timedelta(minutes=45)
PAPER_LATEST = pd.Timedelta(minutes=14)          # later than this the window (12 min) is missed
COMMANDS = {
    "refresh": ["workflow", "run", "market-data.yml"],            # starts the build itself
    "coins": ["workflow", "run", "pages.yml", "-f", "coins=true"],
    "close": ["workflow", "run", "pages.yml", "-f", "close=true"],
    "paper": ["workflow", "run", "paper.yml", "-f", "dry_run=false"],
    "chain": ["workflow", "run", "market-clock.yml"],
}


@dataclass(frozen=True, order=True)
class Event:
    at: pd.Timestamp
    name: str


def events(day: date) -> list[Event]:
    """The day's events in UTC, in order; on weekends the desk account only."""
    t0 = pd.Timestamp(day, tz="UTC")
    marks = [t0 + pd.Timedelta(hours=h, minutes=m) for h in range(24) for m in (7, 37)]
    if day.weekday() >= 5:
        return [Event(at, "coins") for at in marks]
    s = calendar.session("XNYS", day)
    close = s[1] + CLOSE_AFTER if s else t0 + pd.Timedelta(hours=21, minutes=45)
    out = [Event(close, "close")]
    if s is not None:
        out.append(Event(s[1] - PAPER_BEFORE_CLOSE, "paper"))
    for at in marks:
        if not pd.Timedelta(0) <= close - at <= pd.Timedelta(minutes=15):       # the close run
            out.append(Event(at, "refresh" if 6 <= at.hour < 22 else "coins"))  # fetches anyway
    return sorted(out)


def overdue(now: pd.Timestamp) -> list[str]:
    """What a clock that starts in the middle of the day does at once."""
    evs = events(now.date())
    out = []
    last = max((e.at for e in evs if e.name in ("refresh", "close")), default=now)
    if any(e.name == "refresh" and e.at <= now for e in evs) and now < last:
        out.append("refresh")
    grace = PAPER_BEFORE_CLOSE - PAPER_LATEST
    if any(e.name == "paper" and e.at <= now <= e.at + grace for e in evs):
        out.insert(0, "paper")
    return out


def dispatch(name: str, since: pd.Timestamp | None = None) -> bool:
    cmd = ["gh", *COMMANDS[name]]
    if since is not None:
        cmd += ["-f", f"since={since.isoformat()}"]
    for attempt in range(3):
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode == 0:
            print(f"{pd.Timestamp.now(tz='UTC'):%H:%M:%S} UTC started {name}", flush=True)
            return True
        print(f"::warning::could not start {name}: {r.stderr.strip()[:200]}", flush=True)
        time.sleep(5 * (attempt + 1))
    return False


def run(now_fn, sleep_fn, start_fn, since: pd.Timestamp | None = None) -> None:
    """``since``: the last event the clock before this one started; without it, catch up."""
    begin = now_fn()
    if since is None or since.date() != begin.date():
        for name in overdue(begin):
            start_fn(name)
        since = begin
    last = since
    while True:
        days = (begin.date(), begin.date() + timedelta(days=1))
        todo = [e for d in days for e in events(d) if e.at > last]
        if not todo:
            print("the week is done", flush=True)
            return
        e = todo[0]
        limit = begin + RUN_FOR
        if e.at > limit:                          # hand over to a fresh job at the time limit
            while (left := (limit - now_fn()).total_seconds()) > 0:
                sleep_fn(min(left, 60))
            start_fn("chain", last)
            return
        while (left := (e.at - now_fn()).total_seconds()) > 0:
            sleep_fn(min(left, 60))
        if e.name != "paper" or now_fn() <= e.at + PAPER_BEFORE_CLOSE - PAPER_LATEST:
            start_fn(e.name)
        last = e.at


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--list", action="store_true", help="print today's events and stop")
    ap.add_argument("--since", default="", help="set by the previous clock at the handover")
    args = ap.parse_args(argv)
    if args.list:
        for e in events(pd.Timestamp.now(tz="UTC").date()):
            print(f"{e.at:%Y-%m-%d %H:%M} UTC  {e.name}")
        return 0
    run(lambda: pd.Timestamp.now(tz="UTC"), time.sleep, dispatch,
        pd.Timestamp(args.since) if args.since else None)
    return 0


if __name__ == "__main__":
    sys.exit(main())
