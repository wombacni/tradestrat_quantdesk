"""masters-r12, links 2 and 3: who buys into what, do hedgers go back, which class carries it."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r12_door as door
import r12_lab as lab
from r12_w2 import panel_slope, show
from r12_w3 import ranks
from r12_w4 import table

FINE = {"producers": "producer", "banks": "swap", "funds": "money", "others": "other"}


def main() -> None:
    p = table()
    by = p.groupby("good")
    for k in range(1, 9):
        p[f"q+{k}"] = 100 * by.q.shift(-k)
    p["weeks 1-4"] = p[[f"q+{k}" for k in range(1, 5)]].sum(axis=1, min_count=4)
    p["weeks 5-8"] = p[[f"q+{k}" for k in range(5, 9)]].sum(axis=1, min_count=4)
    p["same week"] = 100 * p.q
    p["only_q"] = p.q_s.where(p.q_s.notna())
    print("hedgers' change afterwards, top less bottom quarter, per cent of open contracts")
    for s in ("q_s", "both", "past_s"):
        cols = ["same week", "q+1", "q+2", "weeks 1-4", "weeks 5-8"]
        print(s, lab.sorts(p, s, cols, lags=8)[["mean", "t"]].round(1).T.to_string(), sep="\n")
    print("\nprice before and after, four groups, per cent over the mean of all goods")
    up, bought = p.past_s > 0, p.q_s > 0
    cols = ["past2", "past", "since", "early", "d1_5", "d6_10", "d11_15"]
    ex = p[cols] - p[cols].groupby(level=0).transform("mean")
    g = ex.groupby(
        [up.map({True: "rose", False: "fell"}), bought.map({True: "bought", False: "sold"})]
    )
    print(g.mean().round(2).assign(rows=g.size()).to_string())
    parts = []
    for good in door.LEARN:
        f = door.finer(good)
        if f.empty:
            continue
        d = p[p.good == good].copy()
        oi = f.open_interest.shift(1)
        for nm, c in FINE.items():
            x = (f[f"{c}_long"] - f[f"{c}_short"]).diff() / oi
            usual = x.abs().expanding(20).mean().shift(1)
            d[nm] = (x / usual).reindex(d.index)
        parts.append(d)
    f = pd.concat(parts).sort_index()
    f = f[f.producers.notna()]
    print(
        "\nfiner report, learning years from 2006:", f.index.year.unique().tolist(), len(f), "rows"
    )
    rest = ["past_s", "past2_s", "since_s"]
    for nm in (*FINE, "q_s"):
        print(f"{nm:10s} at equal past price", show(panel_slope(f, "d1_10_s", [nm, *rest])))
    for nm in ("producers", "banks", "funds", "q_s"):
        sign = -1 if nm == "funds" else 1
        f["sum"] = sign * ranks(f, nm) + ranks(f, "past_s")
        t = lab.sorts(f, "sum", ["d1_10", "d1_15"], lags=3).round(2)
        print(f"sum with {nm:10s}", t[["mean", "t"]].T.to_string().replace("\n", " | "))


if __name__ == "__main__":
    main()
