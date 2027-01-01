"""models-r12: which quarters of 2021 to 2024 are for learning, drawn by lot before any figure.

    python scripts/research/center/models/r12_halves.py <hash>

The hash is that of the head's commit that holds this file.

Sixteen quarters make eight neighbouring pairs; one of each pair is for learning, the other is left
alone for one check. Coins are not halved: only some twenty of them pay lockers, and funding moves
together over all coins, so another quarter is other evidence and another coin in the same quarter
is not. Funding itself is under the lock, because it is most of what the hedge earns.
"""

from __future__ import annotations

import random
import re
import sys
from pathlib import Path

import yaml

OUT = Path(__file__).resolve().parents[4] / "config/research/ca_staked_hedge_halves.yaml"
LOOKS = 60


def draw(seed: str) -> dict:
    lot = random.Random(seed)
    quarters = [f"{y}Q{q}" for y in range(2021, 2025) for q in range(1, 5)]
    pairs = list(zip(quarters[::2], quarters[1::2], strict=True))
    learn = [lot.choice(p) for p in pairs]
    return {
        "seed": seed,
        "quarters_learning": learn,
        "quarters_left_alone": [q for q in quarters if q not in learn],
        "years_closed": [2025, 2026],
        "looks_at_most": LOOKS,
    }


if __name__ == "__main__":
    if OUT.exists():
        raise SystemExit(f"already drawn: {OUT.name}")
    if not re.fullmatch(r"[0-9a-f]{40}", sys.argv[1]):
        raise SystemExit("the full hash of a commit is needed")
    OUT.write_text(
        "# models-r12, drawn once by scripts/research/center/models/r12_halves.py before any\n"
        "# figure of funding by coin and any return. The rest waits for one check.\n"
        + yaml.safe_dump(draw(sys.argv[1]), sort_keys=False, width=100)
    )
    print(OUT.read_text())
