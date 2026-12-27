"""Step 6: the checklist on every detection of the run, and on those of the shuffled charts.

    python scripts/nl/tests_crypto_engine2/audit/population.py

Adds to the detections table: code (valid, borderline, not), score (0 to 1), height (of the pattern
in usual bar ranges where the checklist asks for it) and missed (the conditions not met).
"""

from __future__ import annotations

import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

NL = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(NL), str(NL / "data"), str(NL.parents[1])]
from tests_crypto_engine2.audit import checklist as cl  # noqa: E402
from tests_crypto_engine2.audit.data import (  # noqa: E402
    CANDLES,
    CHART,
    FOLDER,
    LEVELS,
    Panel,
)

_panels: dict = {}


def _read(job) -> pd.DataFrame:
    size, kind, part = job
    p, out = _panels.setdefault((size, kind), Panel(size, kind)), []
    with np.errstate(all="ignore"):
        for r in part.itertuples():
            items = cl.read(p, r)
            tall = [x.margin for x in items if "against noise" in x.key]
            out.append((cl.verdict(items), cl.score(items), tall[0] if tall else np.nan,
                        "; ".join(x.key for x in items if x.needed and not x.met)))
    return pd.DataFrame(out, columns=["code", "score", "tall", "missed"], index=part.index)


def read(size: str, kind: str = "") -> pd.DataFrame:
    f = pd.read_parquet(FOLDER / f"detections_{size}{'_' + kind if kind else ''}.parquet")
    f = f[f["rule"].isin((*CHART, *CANDLES, *([] if kind else LEVELS)))]
    jobs = [(size, kind, f.iloc[a: a + 2000]) for a in range(0, len(f), 2000)]
    with ProcessPoolExecutor(2) as pool:
        got = pd.concat(pool.map(_read, jobs))
    return f.join(got)


if __name__ == "__main__":
    for s in ("d1", "h4"):
        for kind in ("", "shuffled"):
            began = time.time()
            g = read(s, kind)
            g.to_parquet(FOLDER / f"read_{s}{'_' + kind if kind else ''}.parquet", index=False)
            print(s, kind, len(g), f"{time.time() - began:.0f} s", flush=True)
