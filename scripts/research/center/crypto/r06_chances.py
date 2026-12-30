# ruff: noqa: E501
"""crypto-r06, ARITHMETIC ONLY, from figures published before this round. No return, no price and no order is looked at.

1. What N28 (spot, 5-minute bars, the trees' own orders) would mean at the fees of perpetuals.
2. What the fully paid neutral book earns at 4, 6, 8, 10 bp a trade, its swing, largest loss, and the chance to see it.
Inputs: search/crypto_other/p4_orders*.csv; ml_coin_rank_ls/speeds.csv; models.csv (monthly M1, 24 h: interval of the spread, 1,096 days).
`inputs` and `book` are also used by r06_queue.py, with the measured cost.
"""
import os
from math import erf, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).parents[4]
MAKER, TAKER = 2.0, 5.0


def inputs():
    """The speeds of the ranking, its published figures, and the swing of a day of the fully paid book (half long, half short) in bp."""
    sp = pd.read_csv(Path(os.environ["QUANTDESK_STORE"]) / "nl_results/center/ml_coin_rank_ls/speeds.csv").query("model == 'M1'")
    mo = pd.read_csv(ROOT / "docs/research/next-level/results/crypto_models/models.csv").query("schedule == 'monthly' and model == 'M1' and horizon == 24").iloc[0]
    return sp, mo, (mo["spread_high"] - mo["spread_low"]) * 1e4 / 2 / 1.96 * sqrt(mo["decisions"]) / 2


def phi(x):
    return .5 * (1 + erf(x / sqrt(2)))


def book(way, gross, turn, edge, c, sd, rng):
    """One line of the table: edge and cost c in bp, turn = traded a day."""
    s = sd * gross / 2
    net = (edge - turn * c) / 2
    w = np.cumsum((rng.standard_t(4, (4000, 1096)) / sqrt(2) * s + net) / 1e4, 1)
    dd = 100 * (np.maximum.accumulate(np.maximum(w, 0), 1) - w).max(1)

    def see(m, n):
        return 100 * phi(m * sqrt(n) / s - 1.645)
    return {"way": round(way, 2), "bp a trade": c, "edge/cost": edge / turn / c, "% a year": net * 3.65, "swing": s * sqrt(365) / 100, "loss, middle": np.median(dd),
            "loss, 1 in 10": np.quantile(dd, .9), "seen 2022-24": see(net, 1096), "seen 23 months": see(net, 699), "23 months, half the edge": see((edge / 2 - turn * c) / 2, 699)}


def main():
    SP, _, sd = inputs()
    hurried = SP["cost bp"].iloc[0] / SP["traded a day"].iloc[0]
    print(f"hurried trade on perpetuals {hurried:.2f} bp; most a trade may cost for 'twice', by the way gone each day:")
    print({round(w, 2): round(e / 2 / t, 2) for w, e, t in zip(SP["way"], SP["edge 2024"], SP["traded a day"], strict=True)})
    P = ROOT / "scripts/research/search/crypto_other"
    for tag, f in (("traded through", "p4_orders.csv"), ("touched", "p4_orders_touch.csv")):
        x = pd.read_csv(P / f).query("book == 'trees 24 h' and orders == 'all'")
        for limit, fill, saved in x[["limit", "fill", "saved a side"]].itertuples(index=False):      # saved at equal fees
            print(f"  {tag:15s} {limit:14s} filled {fill:.0%}  saved at equal fees {saved:+.2f}  -> all in on perpetuals {hurried - saved - (TAKER - MAKER) * fill:.1f} bp")
    print(f"\nswing of the fully paid book, whole way: {sd * sqrt(365) / 100:.1f}% a year")
    rng = np.random.default_rng(1)
    out = [book(way, gross, turn, edge, c, sd, rng)
           for way, gross, turn, edge in SP[["way", "gross exposure", "traded a day", "edge 2024"]].itertuples(index=False) for c in (4, 6, 8, 10)]
    print(pd.DataFrame(out).round(2).to_string(index=False))
    print("net % a year needed for 80 in 100 over 699 days, whole way:", round((1.645 + .842) * sd / sqrt(699) * 3.65, 1))


if __name__ == "__main__":
    main()
