"""events_flow-r12: which quarters of 2021 to 2024 are for learning, drawn by lot before any return.

The seed is the hash of the head's commit c64b9c8f, which opened this round. Sixteen quarters make
eight neighbouring pairs; one of each pair is for learning, the other is left alone for the first
check. Names are not halved: some fifty coins have shared owners, a half of them is too few to rank,
and two coins in the same week are no separate evidence, two different quarters are.
"""

from __future__ import annotations

import random
from pathlib import Path

import yaml

SEED = "c64b9c8f231f3d619affac8163ada689a2e1e6b2"
OUT = Path(__file__).resolve().parents[4] / "config/research/ef_linked_coins_halves.yaml"
LOOKS = 100


def draw() -> dict:
    lot = random.Random(SEED)
    quarters = [f"{y}Q{q}" for y in range(2021, 2025) for q in range(1, 5)]
    pairs = list(zip(quarters[::2], quarters[1::2], strict=True))
    learn = [lot.choice(p) for p in pairs]
    return {
        "seed": SEED,
        "quarters_learning": learn,
        "quarters_left_alone": [q for q in quarters if q not in learn],
        "years_closed": [2025, 2026],
        "looks_at_most": LOOKS,
    }


if __name__ == "__main__":
    OUT.write_text(
        "# events_flow-r12, drawn by scripts/research/center/events_flow/r12_halves.py before any\n"
        "# return. Returns are read in the learning quarters only; the rest waits for one check.\n"
        + yaml.safe_dump(draw(), sort_keys=False, width=100)
    )
    print(OUT.read_text())
