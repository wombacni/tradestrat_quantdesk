"""My sides against the depot's decision files (run only after my figures were saved)."""

import csv
import pickle
import sys
from pathlib import Path

import pandas as pd

P = Path(
    "/Users/wombacni/Documents/tradestrat_quantdesk/data/store/nl_results/center/coin_rank_depot/proof"
)
mine = pickle.load(open(sys.argv[1], "rb"))["made"]
for which in ("decisions_own", "decisions_read"):
    n = places = diff = coins = perp = 0
    ex = []
    for t, sd in mine.items():
        if not (pd.Timestamp("2026-11-01") <= t <= pd.Timestamp("2026-11-30 20:00")):
            continue
        f = P / which / f"{t:%Y-%m-%dT%H}.csv"
        if not f.exists():
            continue
        with open(f) as h:
            h.readline()
            th = {
                r["coin"]: (r["perpetual"], int(r["side"]) if r["side"] else None)
                for r in csv.DictReader(h)
            }
        n += 1
        coins += len(set(th) ^ set(sd))
        for c in set(th) & set(sd):
            places += 1
            a, b = (sd[c][0], sd[c][1]), th[c]
            if a[1] != b[1]:
                diff += 1
                if len(ex) < 6:
                    ex.append((str(t), c, a, b))
            elif a[0] != b[0]:
                perp += 1
    print(
        which,
        "decisions",
        n,
        "places",
        places,
        "side differs",
        diff,
        "perpetual differs",
        perp,
        "coins on one side",
        coins,
    )
    for e in ex:
        print("   ", e)
