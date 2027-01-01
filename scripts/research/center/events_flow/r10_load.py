# ruff: noqa: E501
"""events_flow-r10: which weeks are read for `ef_deposit_rank`, and the load of their transfers.

    r10_load.py draw     the days d and the order of the load, by lot (seed 20270101), to the notes
    r10_load.py load     loads them in that order; stops at the clock, the caps or the first refusal; goes on when called again

A complete reading of a day d needs two files: d and the day before (r05_flows.deposits: `near` and `h` of day n = 1).
Nothing here reads a price. The reader of the bucket is r05_load.py, unchanged; only its folder is another one.
"""

from __future__ import annotations

import json
import os
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import r05_load as r05

ROOT = Path(__file__).resolve().parents[4]
NOTE = ROOT / "docs/research/center/departments/events_flow/notes/events_flow-r10_weeks.csv"
OLD = Path(os.environ["QUANTDESK_STORE"]) / "ext/ef_eth_flows"
NEW = Path(os.environ["QUANTDESK_STORE"]) / "ext/ef_eth_flows_weeks"
SEED = 20270101
DAY = pd.Timedelta(days=1)
FIRST, LAST = pd.Timestamp("2021-01-02"), pd.Timestamp("2024-12-23")  # d-1 and d+8 lie in 2021-24
CLOCK = datetime(2027, 1, 1, 11, 30, tzinfo=UTC)
READ_CAP, KEEP_CAP = 30e9, 3e9


def allowed(judged: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Days at least seven days from every day the old look traded on: then no holding week
    shares an hour with one of its weeks."""
    days = pd.date_range(FIRST, LAST)
    far = np.abs(days.to_numpy()[:, None] - judged.to_numpy()[None, :]).min(axis=1)
    return days[far >= np.timedelta64(7, "D")]


def draw(judged: pd.DatetimeIndex, seed: int = SEED) -> pd.DataFrame:
    """In each gap between two old blocks as many days seven days apart as fit, the first by lot;
    then the order of the load by lot."""
    rng = np.random.default_rng(seed)
    days = allowed(judged)
    gaps = np.split(days, np.flatnonzero(np.diff(days) > np.timedelta64(1, "D")) + 1)
    out = []
    for g in gaps:
        weeks = (len(g) - 1) // 7 + 1
        start = int(rng.integers(0, len(g) - 7 * (weeks - 1)))
        out += list(g[start::7][:weeks])
    return pd.DataFrame({"order": np.arange(1, len(out) + 1), "day": rng.permutation(out)})


def judged_days() -> pd.DatetimeIndex:
    old = (OLD / "drawn_days.txt").read_text().split()
    return pd.DatetimeIndex([d for b in range(0, len(old), 4) for d in old[b + 1 : b + 3]])


def weeks() -> list[pd.Timestamp]:
    return list(pd.to_datetime(pd.read_csv(NOTE).sort_values("order").day))


def files(day: pd.Timestamp) -> list[str]:
    return [f"{day - DAY:%Y-%m-%d}", f"{day:%Y-%m-%d}"]


def ledger() -> pd.DataFrame:
    f = NEW / "ledger.jsonl"
    rows = [json.loads(x) for x in f.read_text().splitlines()] if f.exists() else []
    return pd.DataFrame(rows, columns=["day", "fetched", "stored", "first", "last", "kept"])


def whole(led: pd.DataFrame) -> set[str]:
    """Days whose file covers the day (first block by 00:10, last from 23:50 on)."""
    a, z = led["first"].str[11:16] <= "00:10", led["last"].str[11:16] >= "23:50"
    same = (led["first"].str[:10] == led.day) & (led["last"].str[:10] == led.day)
    return set(led.day[a & z & same & (led.kept > 0)])


def complete() -> list[pd.Timestamp]:
    """Weeks with both files, in the order of the lot."""
    have = whole(ledger())
    return [d for d in weeks() if all(f in have for f in files(d))]


def load() -> str:
    NEW.mkdir(parents=True, exist_ok=True)
    r05.OUT = NEW
    plain, refused = r05.get, []

    def get(*a, **k):
        try:
            return plain(*a, **k)
        except SystemExit as e:
            refused.append(str(e))
            raise

    r05.get = get
    lost = 0  # bytes of broken tries are not in the ledger: 100 MB charged for each
    for n, d in enumerate(weeks(), 1):
        for f in files(d):
            assert "2021-01-01" <= f <= "2024-12-31"
            for k in range(6):
                led = ledger()
                if datetime.now(UTC) >= CLOCK:
                    return "the clock"
                if led.fetched.sum() + lost + 1e8 > READ_CAP or led.stored.sum() + 1e7 > KEEP_CAP:
                    return "the cap"
                try:
                    info = r05.store(f)
                    break
                except BaseException as e:
                    if refused or not isinstance(e, Exception):
                        return f"refusal: {refused or repr(e)}"
                    lost += 1e8
                    print("broken try", f, type(e).__name__, str(e)[:120], flush=True)
                    time.sleep(30 * (k + 1))
            else:
                return f"six broken tries on {f}"
            if info:
                mb, sec = info["fetched"] / 1e6, info["seconds"]
                print(f"{datetime.now(UTC):%H:%M:%S} {n} {f} {mb:.0f} MB {sec:.0f} s", flush=True)
    return "all weeks loaded"


if __name__ == "__main__":
    if sys.argv[1] == "draw":
        assert not NOTE.exists(), "drawn already"
        t = draw(judged_days())
        t.assign(day=t.day.dt.strftime("%Y-%m-%d")).to_csv(NOTE, index=False)
        print(len(t), "weeks,", t.day.dt.year.value_counts().sort_index().to_dict())
    elif sys.argv[1] == "load":
        r05.pa.set_cpu_count(2)
        print("stopped by:", load(), "| weeks complete:", len(complete()), flush=True)
