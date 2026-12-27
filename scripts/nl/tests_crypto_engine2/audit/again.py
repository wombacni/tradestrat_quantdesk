"""How steady is the eye? 36 charts of the sample, drawn by seed over all chart patterns, shown a
second time in another order under their pattern's name; the first verdict is not shown.

    python scripts/nl/tests_crypto_engine2/audit/again.py          # the sheets
    python scripts/nl/tests_crypto_engine2/audit/again.py compare  # after eye_again/again.txt
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

NL = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(NL), str(NL / "data"), str(NL.parents[1])]
from tests_crypto_engine2.audit import judge  # noqa: E402
from tests_crypto_engine2.audit import sample as sm  # noqa: E402
from tests_crypto_engine2.audit.data import CHART, FOLDER, SEED, Panel  # noqa: E402

if __name__ == "__main__":
    f = pd.read_parquet(FOLDER / "sample.parquet")
    f = f[f["rule"].isin(CHART)].sample(36, random_state=SEED + 1).reset_index(drop=True)
    f["again"] = f.index + 1
    if len(sys.argv) < 2:
        folder = FOLDER / "sheets" / "again"
        folder.mkdir(parents=True, exist_ok=True)
        panels = {s: Panel(s) for s in ("h4", "d1")}
        for s in range(3):
            cells = [{"label": f"{r.again} {r.rule.replace('_', ' ')}",
                      **sm.window(panels[r.size], r)} for r in f.iloc[12 * s: 12 * s + 12]
                     .itertuples()]
            (folder / f"again_{s + 1}.json").write_text(json.dumps(
                {"title": "second look", "columns": 4, "rows": 3, "cells": cells}))
    else:
        two = judge.by_eye(FOLDER / "eye_again").rename(columns={"place": "again", "eye": "second"})
        g = f.merge(judge.by_eye(), on=["rule", "place"]).merge(two[["again", "second"]],
                                                                on="again")
        print(pd.crosstab(g["eye"], g["second"]))
        print("same verdict", (g["eye"] == g["second"]).mean(), "valid or not the same",
              ((g["eye"] == "valid") == (g["second"] == "valid")).mean())
