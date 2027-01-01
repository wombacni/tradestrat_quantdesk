"""momentum-r12: which instruments and years are for learning, drawn by lot before any return.

The seed is not chosen by the department: it is the hash of the head's commit 3c690d16, which
ordered the workshop. Years are drawn in neighbouring pairs, one of each for learning, so that both
halves hold early and late years alike. Instruments are drawn by what moves them (a currency, a
metal, an index), not by pair, because EURJPY and EURUSD hold the same euro.
"""

from __future__ import annotations

import random
from pathlib import Path

import yaml

SEED = "3c690d163d26653cf5053f11a867532fb2b016e5"
OUT = Path(__file__).resolve().parents[4] / "config" / "research" / "mo_minutes_ground.yaml"

# For learning without a lot, because others have read them here; they never count in the test
READ_BEFORE = {
    "JPY": "USDJPY read by three rules on all years",
    "SPX": "SPY and QQQ by the minute read many times from 2016",
    "NSX": "as SPX",
    "GRX": "German index by the minute read from 2013 (opening range, noise band)",
}
# For learning without a lot for another reason; they count in the test on the other years
FORCED = {
    "EUR": "the hub: without it no cross and no Scandinavian or East European pair against the euro",
    "OIL": "the only oil; WTI and Brent are one unit",
}
# One of each group is withheld in all years
GROUPS = [
    ["GBP", "CHF"],
    ["AUD", "NZD", "CAD"],
    ["NOK", "SEK", "SGD"],
    ["HUF", "PLN", "CZK"],
    ["MXN", "TRY", "ZAR"],
    ["XAU", "XAG"],
    ["FRX", "ETX", "UKX"],
    ["JPX", "HKX", "AUX"],
]
# In the files but of no use: pegged, or a basket of the others
UNFIT = {"DKK": "pegged to the euro", "HKD": "pegged to the dollar", "UDX": "basket of the others"}


def draw() -> dict:
    lot = random.Random(SEED)
    pairs = [(y, y + 1) for y in range(2000, 2022, 2)]
    learn_years = [lot.choice(p) for p in pairs]
    withheld = [lot.choice(g) for g in GROUPS]
    drawn = [u for g in GROUPS for u in g]
    return {
        "seed": SEED,
        "years_learning": learn_years,
        "years_closed": [y for p in pairs for y in p if y not in learn_years],
        "units_learning": sorted([*READ_BEFORE, *FORCED, *(u for u in drawn if u not in withheld)]),
        "units_withheld": withheld,
        "units_not_counted": sorted(READ_BEFORE),
        "units_unfit": UNFIT,
    }


if __name__ == "__main__":
    table = draw()
    head = (
        "# momentum-r12, workshop halves, drawn by scripts/research/center/momentum/r12_halves.py.\n"
        "# Learning = learning units IN learning years. Everything else stays closed until the test.\n"
    )
    OUT.write_text(head + yaml.safe_dump({"halves": table}, sort_keys=False, width=110))
    print(OUT.read_text())
