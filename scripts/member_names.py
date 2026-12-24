"""Write ``config/member_names.yaml``: company names of today's S&P 500 and Nasdaq-100 members.

No download: members from ``history/paper/gen2/state.json`` and the radar's cached member table
(branch ``market-cache``), names from that table, else from the local store's ``universe.csv``
(iShares and NASDAQ Trader, what ``fetch_data.py meta`` wrote). Run from the repository root:
``python scripts/member_names.py <path to universe.csv>``.
"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import yaml

from quantdesk.radar import clean_name, title_name

ROOT = Path(__file__).resolve().parent.parent
# where the cleaned listing name reads badly
OVERRIDES = {"RKLB": "Rocket Lab", "SHOP": "Shopify", "SPCX": "SpaceX"}
HEAD = """# Company names of the S&P 500 and Nasdaq-100 members, so that every build has them.
# Written {day} by scripts/member_names.py from data the build already fetches: the sector radar's
# member table (iShares holdings of {holdings}, NASDAQ Trader names) and, for the other Nasdaq-100
# members, the symbol list of iShares and NASDAQ Trader in the local store.
"""


def main(universe: str) -> None:
    state = json.loads((ROOT / "history/paper/gen2/state.json").read_text())
    radar = json.loads(subprocess.check_output(
        ["git", "show", "origin/market-cache:radar/members.json"], cwd=ROOT))
    listed = pd.read_csv(universe, dtype=str).dropna(subset=["name"]).set_index("ticker")["name"]
    names = {m["t"]: m["n"] for m in radar["members"]}
    for t in sorted({*state["members"], *state["members_sp500"]} - set(names)):
        if t in listed:
            raw = listed[t]
            names[t] = title_name(raw) if raw.isupper() else clean_name(raw)
        else:
            print(f"no name for {t}: add it to config/names.yaml")
    names.update({t: n for t, n in OVERRIDES.items() if t in names})
    head = HEAD.format(day=f"{datetime.now(UTC):%Y-%m-%d}", holdings=radar["holdings_asof"])
    body = yaml.safe_dump(dict(sorted(names.items())), allow_unicode=True, width=100)
    (ROOT / "config/member_names.yaml").write_text(head + body, encoding="utf-8")
    print(f"{len(names)} names")


if __name__ == "__main__":
    main(sys.argv[1])
