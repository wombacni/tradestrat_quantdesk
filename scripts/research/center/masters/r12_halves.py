"""masters-r12: which goods and years are for learning, drawn by lot before any return.

The seed is the hash of the head's commit f365e34c, which opened this round. Units are drawn by what
moves them (crude, heating oil and petrol are one unit), one or two of each group withheld in all
years. Years are drawn in neighbouring pairs, one of each for learning.
"""

from __future__ import annotations

import random
from pathlib import Path

import yaml

SEED = "f365e34c2734dc6182a47313e80a49a604193918"
GROUND = Path(__file__).resolve().parents[4] / "config/research/ma_positions_ground.yaml"
OUT = GROUND.with_name("ma_positions_halves.yaml")
# group of like units: how many of it are withheld in all years
GROUPS = [
    (["oil", "gas"], 1),
    (["gold_silver", "platinum_palladium", "copper"], 1),
    (["wheat", "corn_oats", "soy", "rice"], 2),
    (["cattle", "hogs", "milk"], 1),
    (["sugar", "cocoa", "coffee", "cotton", "orange_juice"], 2),
]


def draw() -> dict:
    lot = random.Random(SEED)
    pairs = [(y, y + 1) for y in range(1993, 2015, 2)]
    learn = [lot.choice(p) for p in pairs]
    withheld = [u for units, n in GROUPS for u in sorted(lot.sample(units, n))]
    every = [u for units, _ in GROUPS for u in units]
    return {
        "seed": SEED,
        "years_learning": learn,
        "years_closed": [y for p in pairs for y in p if y not in learn],
        "years_left_alone": list(range(2015, 2022)),
        "units_learning": [u for u in every if u not in withheld],
        "units_withheld": withheld,
    }


if __name__ == "__main__":
    table = draw()
    goods = yaml.safe_load(GROUND.read_text())["goods"]
    learn, kept = table["units_learning"], table["units_withheld"]
    assert {g["unit"] for g in goods.values()} == {*learn, *kept}
    OUT.write_text(
        "# masters-r12, drawn by scripts/research/center/masters/r12_halves.py before any return.\n"
        "# Learning = learning units IN learning years. All else stays closed.\n"
        + yaml.safe_dump(table, sort_keys=False, width=110)
    )
    print(OUT.read_text())
    print("goods for learning:", [g for g, s in goods.items() if s["unit"] in learn])
    print("goods withheld:", [g for g, s in goods.items() if s["unit"] in kept])
