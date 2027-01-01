"""momentum-r12: the saved days of mo_day_timetable brought into the form of a strategy record, and
``result.json``. Arithmetic on what the one read left behind; no price file is opened, nothing is
tested again.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from r12_bars import ROOT, STORE
from r12_test import LEGS, OUT, account, figures

RECORD = STORE.parent / "nl_results" / "center" / "momentum" / "r12_timetable"
RESULT = ROOT / "docs/research/next-level/results/mo_day_timetable/result.json"


def exposure(legs: pd.DataFrame) -> pd.Series:
    """Largest part of the account at work at any hour of the day."""
    part = legs.notna() * pd.Series({n: LEGS[n]["part"] for n in legs})
    asia = part.JPXJPY + part.AUXAUD
    europe = part.ETXEUR + part.EURUSD + part.USDCHF
    return pd.concat([asia, europe, part.BCOUSD], axis=1).max(axis=1)


def main() -> None:
    d = pd.read_parquet(OUT / "days.parquet")
    legs = d[list(LEGS)]
    assert (account(legs) - d.net).abs().max() < 1e-12
    out = pd.DataFrame(
        {
            "net": d.net / 100,
            "net_2x": account(legs, times=2.0) / 100,
            "rf": d.bills / 100,
            "exposure": exposure(legs),
        }
    ).rename_axis("date")
    RECORD.mkdir(parents=True, exist_ok=True)
    out.to_parquet(RECORD / "record.parquet")
    x = out.net - out.rf
    print("ratio above bills, 252 days a year:", round(x.mean() / x.std() * 252**0.5, 3))
    table = {
        "id": "mo_day_timetable",
        "result": "AGAINST",
        "read": "2027-01-01, once",
        "years": [2012, 2015, 2017, 2019, 2020],
        "unit": "per cent of one fixed account, a year; legs in hundredths of a per cent a trade",
        "account": {
            k: {a: round(b, 3) for a, b in figures(y).items()}
            for k, y in {
                "before cost": account(legs, times=0.0),
                "middle cost": account(legs),
                "dearer cost": account(legs, "dear"),
                "double cost": account(legs, times=2.0),
            }.items()
        },
        "by year, middle cost": {
            int(y): round(v, 2) for y, v in d.net.groupby(d.index.year).sum().items()
        },
        "legs": {
            n: {
                "trades": int(legs[n].count()),
                "before cost": round(legs[n].mean(), 3),
                "error": round(legs[n].std() / legs[n].count() ** 0.5, 3),
                "cost": LEGS[n]["cost"],
            }
            for n in legs
        },
        "made-up timetables beaten": 0.989,
        "checker": {"word": "AGAINST", "middle cost a year": -4.034, "largest loss": -38.627},
    }
    RESULT.write_text(json.dumps(table, indent=1) + "\n")
    print(json.dumps(table["account"]["middle cost"]))


if __name__ == "__main__":
    main()
