"""Own figures against the run's, form by form. Read only, after the own figures were written
down."""

import json

import numpy as np
import pandas as pd
from common import ROOT, SCRATCH, STORE

NAMES = {
    "3 main": "main",
    "4 main 10bp": "main, 10 bp",
    "5 main 10bp 2hs": "main, 10 bp, twice the spread",
    "6 safe": "safe form",
    "7 cap alone": "cap alone",
    "8 forced alone": "forced closing alone",
    "17 rest": "rest book",
    "18 known": "known part",
    "10 hour 00": "00:00 alone",
    "11 hour 04": "04:00 alone",
    "12 hour 08": "08:00 alone",
    "13 hour 12": "12:00 alone",
    "14 hour 16": "16:00 alone",
    "15 hour 20": "20:00 alone",
    "16 largest60": "60 largest",
    "27 late 24h": "filled 24 hours later",
    "9 monthly": "monthly fits",
    "28 trees M1": "trees alone",
    "19 B": "B",
    "26 E": "E",
    "C daily": "C daily",
    "C half_way": "C half way",
    "D daily": "D daily",
    "D half_way": "D half way",
    "D0 daily": "D0 daily",
    "D0 half_way": "D0 half way",
}
BOOKS = ("main", "safe", "rest", "hours", "ladder")


def main():
    res = json.loads(
        (ROOT / "docs/research/next-level/results/ml_coin_week_rank/result.json").read_text()
    )
    theirs = pd.read_parquet(STORE / "nl_results/center/ml_coin_week_rank/all_forms.parquet")
    mine, series = {}, {}
    for b in BOOKS:
        mine |= json.loads((SCRATCH / f"forms_{b}.json").read_text())
        s = pd.read_parquet(SCRATCH / f"series_{b}.parquet")
        for name in s.columns.get_level_values(0).unique():
            series[name] = s[(name, "net")]
    sis = json.loads((SCRATCH / "sister.json").read_text())
    ss = pd.read_parquet(SCRATCH / "sister_series.parquet")
    for name, v in sis.items():
        mine[name], series[name] = v, ss[name]
    rows = []
    for own, run in NAMES.items():
        m, r = mine[own], res["forms"][run]
        a, b = series[own].dropna().align(theirs[run].dropna(), join="inner")
        rows.append(
            {
                "form": run,
                "own_ret": m["ret"],
                "run_ret": r["return"],
                "own_sr": m["sharpe"],
                "run_sr": r["sharpe"],
                "own_loss": m["loss"],
                "run_loss": r["largest_loss"],
                "corr": float(np.corrcoef(a, b)[0, 1]),
                "max_day_gap": float((a - b).abs().max()),
                "days_own": len(series[own].loc[a.index]),
                "traded_own": m.get("traded_day"),
                "traded_run": r.get("traded_a_day"),
            }
        )
    t = pd.DataFrame(rows).set_index("form")
    pd.set_option("display.width", 250)
    print(t.round(5).to_string())
    t.to_csv(SCRATCH / "compare.csv")


if __name__ == "__main__":
    main()
