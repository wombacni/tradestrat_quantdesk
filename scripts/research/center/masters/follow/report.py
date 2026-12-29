"""Plan `ma_gmx_follow`: the three steps, each once, from the locks to the files.

Into docs/research/next-level/results/ma_gmx_follow/ go finished statistics over many accounts
(json, md) and nothing else; the daily series of the book goes to the store. `figures_of` is the one
way from loaded objects to figures, for real and for made-up rows.
"""

from __future__ import annotations

import resource
import sys
import time

import lock
import numpy as np
import pages
import pandas as pd
from follow import CFG
from rules import (
    DAY,
    DEV_END,
    JUDGED_FROM,
    LEAD_FROM,
    PLAN,
    READ_END,
    READ_FROM,
    Calendar,
    dev,
    read,
    series,
)
from study import Accounts, Study, V, Window, word

# ------------------------------------------------------------------ figures


def figures_of(step: str, who, mk, bills, say=lambda *_: None) -> tuple[dict, pd.DataFrame | None]:
    s = Study(who, mk, say)
    if step == "step_a":
        f = s.step_a()
        return {"passed": f.pop("passed"), "figures": f}, None
    if step == "step_b":
        first = JUDGED_FROM.start_time
        w = Window(s, first, DEV_END, LEAD_FROM, bills, close_at_end=False)
        f = w.figures()
        over = w.main.lead(mk)[s.cal.day(LEAD_FROM) :]
        gate = float(over.mean() * 365)
        return {"passed": gate > CFG["gate_b"]["lead_above"], "gate": gate, "figures": f}, w.daily()
    w = Window(s, READ_FROM, READ_END, READ_FROM, bills, close_at_end=True)
    f = w.figures()
    main = f["forms"]["main"]
    f["development days as in step b"] = as_before(w.main.net(), s.cal)
    named = word(main["lead"], f["sum of money"])
    enough = named == "SHOWN" and main["a year"] >= V["owner_least_a_year"]
    hour = f["forms"]["one hour instead of 60 seconds"]["lead"]["year"]
    v = {
        "passed": named == "SHOWN",
        "word": named,
        "before the owner": enough,
        "gone after an hour": bool(main["lead"]["year"] > 0 >= hour),
        "figures": f,
    }
    return v, w.daily()


def as_before(net: np.ndarray, cal: Calendar) -> dict:
    """The book of the read runs on from step B: its days up to 30 December 2024 must be the same.
    (The last day differs by the funding stamp of midnight, which stands in the January file.)"""
    path = series() / "step_b_daily.csv"
    if not path.exists():
        return {"compared": 0}
    old = pd.read_csv(path, parse_dates=["date"]).set_index("date").net.iloc[:-1]
    now = pd.Series(net, index=cal.dates).reindex(old.index)
    return {"compared": len(old), "largest difference": float((now - old).abs().max())}


# ------------------------------------------------------------------ the steps


def step(name: str) -> dict:
    """One step on the files of the store, once."""
    import load

    lock.gate(name)
    lock.once(name)
    begun = time.time()
    cal = read() if name == "read" else dev()

    def say(*text):
        most = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        most /= 1e9 if sys.platform == "darwin" else 1e6
        print(f"[{time.time() - begun:5.0f} s, most {most:.2f} GB]", *text, file=sys.stderr)

    ch = load.load_changes(cal)
    counts = {"changes": ch.counts}
    say(f"{len(ch):,} changes")
    who = Accounts(ch, cal, say)
    mk = load.load_market(cal)
    counts["market"] = mk.counts
    say(f"{len(mk.names)} contracts, {mk.last // DAY} days")
    v, daily = figures_of(name, who, mk, load.load_bills(cal), say)
    head = {
        "plan": PLAN,
        "step": name,
        "frozen": lock.last_freeze(),
        "mended": lock.mended() if name == "read" else {},
        "data": {**counts, **load.state(cal)},
    }
    pages.save(name, head | v, daily)
    say("written")
    return v
