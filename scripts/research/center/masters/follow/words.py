"""How often the whole program says which word, over made-up worlds of 40 months.

    python words.py SEEDS FIRST "none=0.5" "20%=0.6" ...

Each argument: a name and the chance with which 15 in 100 of the steady accounts take the side that
wins; "s0.05" instead: every steady account has a chance of its own, scattered by 0.05 around one
half, so that skill is spread over all and not held by a few. One world gives all three steps: the
gates on October 2023 to December 2024, the word on 2025 and 2026. Printed: where it stops, words,
and the mean lead that was really there.
"""

from __future__ import annotations

import sys
from collections import Counter

import numpy as np
import study
import world
from rules import CFG, DEV_END, LEAD_FROM, READ_END, READ_FROM, read

SKILLED = 0.15


def one(p: float, spread: float, seed: int) -> dict:
    cal = read()
    plan = world.Plan(skilled=SKILLED if p != 0.5 else 0.0, p=p, spread=spread)
    ch, mk = world.made_up(cal, plan, seed)
    s = study.Study(study.Accounts(ch, cal), mk)
    dev = [m for m in cal.judged if cal.months[m].start_time <= DEV_END]
    ranks = float(np.mean([study.rank_correlation(*s.values(m)) for m in dev]))
    gap = float(np.mean([np.subtract(*s.best_and_rest(m)) for m in dev]))
    b = s.book(close_at_end=True)
    lead, net = b.lead(s.mk), b.net()
    before = float(lead[cal.day(LEAD_FROM) : cal.day(DEV_END) + 1].mean() * 365)
    d = slice(cal.day(READ_FROM), cal.day(READ_END) + 1)
    week = study.by_weeks(lead[d], cal.dates[d])
    out = {
        "best less rest": gap,
        "ranks": ranks,
        "lead before": before,
        "lead": week["year"],
        "money": float(net[d].sum() * 365 / (d.stop - d.start)),
        "cost": float(b.cost[d].sum() / 25_000 * 365 / (d.stop - d.start)),
        "swing of the lead": float(lead[d].std() * 365**0.5),
        "money at work": float(b.gross[d].mean() / 25_000),
        "word of the read alone": study.word(week, net[d].sum()),
    }
    if gap < CFG["gate_a"]["least_gap_a_month"]:
        out["end"] = "stopped at A"
    elif before <= CFG["gate_b"]["lead_above"]:
        out["end"] = "stopped at B"
    else:
        out["end"] = out["word of the read alone"]
    return out


def main(argv: list[str]) -> None:
    many, first = int(argv[0]), int(argv[1])
    for text in argv[2:]:
        name, p = text.split("=")
        kind = (0.5, float(p[1:])) if p[0] == "s" else (float(p), 0.0)
        got = [one(*kind, first + i) for i in range(many)]
        print(f"{name}, p {p}, {many} worlds from {first}")
        print("   ends:", dict(Counter(g["end"] for g in got)))
        print("   the read alone:", dict(Counter(g["word of the read alone"] for g in got)))
        for k in [k for k, v in got[0].items() if isinstance(v, float)]:
            v = np.array([g[k] for g in got])
            print(f"   {k:20s} mean {v.mean():+.4f}  scatter {v.std(ddof=1):.4f}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
