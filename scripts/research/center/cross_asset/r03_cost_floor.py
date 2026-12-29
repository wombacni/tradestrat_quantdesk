"""What the cost table of step B says about busier contracts only. Made AFTER the figure was seen.

Description for the head's decision, no replacement of the figure that decides. Costs and counts
only, second reading (last order before), 2,500 dollars, one-sided 5% for the chances.
"""

import os
import sys
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from r03_power import BACK, ERROR, PAPER, chosen_move  # noqa: E402

NOTES = Path(__file__).resolve().parents[4] / "docs/research/center/departments/cross_asset/notes"


def main():
    private = Path(os.environ["QUANTDESK_STORE"]) / "ext/ca_nonstock_perps/notes"
    t = pd.read_csv(private / "cross_asset-r03_cost.csv")
    t = t[t.listed].copy()
    t["missing"] = t.state2500_before != "measured"
    t["fee"] = np.where(t.fee_mode == "low", 0.009, 0.090)
    out = [__doc__.strip(), "", "trades from Saturday to Sunday 18:00 at least | contracts by"]
    out.append("weekend | not measured % Sunday, opening | round trip % (0.50, plan's charge)")
    for floor in (50, 500, 1000, 2000, 4000):
        x = t[t.trades_weekend >= floor]
        n = x[x.window == "sunday"].groupby("weekend").size().reindex(t.weekend.unique()).fillna(0)
        miss = 100 * x.groupby("window").missing.mean()
        rt = []
        for col in ("stress2500_before", "cost2500_before"):
            c = 100 * x[col] + x.fee
            rt.append(c.groupby([x.weekend, x.contract]).sum().groupby(level=0).mean().mean())
        out.append(
            f"{floor:5d} | {' '.join(str(int(v)) for v in n)} | "
            f"{miss['sunday']:.0f}, {miss['opening']:.0f} | {rt[0]:.2f}, {rt[1]:.2f}"
        )
    out += ["", "chances in 100 with a list of 15 contracts, 3 sold and 3 bought, 56 weekends:"]
    out.append("size, round trip %, net a weekend %, a year % (52), chance, at 1.5 the swing")
    move = chosen_move(0.85, names=15, side=3)
    for share, word in ((1.0, "full"), (0.5, "half")):
        for cost in (0.10, 0.20, 0.47):
            net = share * BACK * move - cost
            swing = move * ERROR * np.sqrt(PAPER)
            p = [
                100 * (1 - NormalDist().cdf(1.645 - net * np.sqrt(56) / (f * swing)))
                for f in (1.0, 1.5)
            ]
            out.append(f"{word} {cost:.2f} {net:+.2f} {52 * net:+.0f} {p[0]:.0f} {p[1]:.0f}")
    text = "\n".join(out)
    (NOTES / "cross_asset-r03_cost_floor.txt").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
