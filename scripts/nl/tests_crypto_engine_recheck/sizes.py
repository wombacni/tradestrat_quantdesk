"""Recheck of crypto_engine, the owner's question: do patterns work better in small coins?

Description, no test of the plan. Every signal of a group of patterns, 10 bars, against the other
coins of the same size class (e1), before costs; small minus large and middle coins, blocks of
weeks or months. ``after``: less a full round trip.

    python scripts/nl/tests_crypto_engine_recheck/sizes.py
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from measures import BP, WORK, Panel, blocks_p, contrast, one_arm


def main() -> None:
    out = []
    for size in ("h4", "d1"):
        p = Panel(size)
        e, cost = p.e("e1", 10), p.trip(10)
        sets = {g: p.group(g) for g in ("continuation", "reversal", "range", "bearish")}
        sets["all bullish and range"] = sets["continuation"] | sets["reversal"] | sets["range"]
        sets["the five shapes, bought before (R2)"] = p.shapes("accumulation")[0]
        sets["the five shapes, volume surge (R2)"] = p.shapes("surge")[0]
        for name, a in sets.items():
            row = {"size": size, "signals": name}
            for g, w in enumerate(("large", "middle", "small")):
                k = p.cls == g
                est, parts = one_arm(p, a & k, e)
                row |= {f"{w}: events": int((a & k & np.isfinite(e)).sum()), w: est * BP,
                        f"{w}: error": blocks_p(p, parts, "2020-01-01")[1] * BP,
                        f"{w}: after costs": one_arm(p, a & k, e - cost)[0] * BP}
            est, parts = contrast(p, a & (p.cls == 2), a & (p.cls < 2), e)
            chance, se = blocks_p(p, parts, "2020-01-01")
            out.append(row | {"small minus others": est * BP, "error": se * BP, "p": chance})
    f = pd.DataFrame(out)
    f.to_csv(WORK / "sizes.csv", index=False)
    print(f.round(3).to_string())


if __name__ == "__main__":
    main()
