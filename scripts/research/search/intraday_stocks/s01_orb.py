# ruff: noqa  (exploratory search code)
"""IS01: opening-range breakout on stocks in play. Replication (the paper's years overlap ours), not a test."""
import numpy as np, pandas as pd
from lib import *

O = ["orb_side", "orb_k", "V_0935", "o5", "c5"] + [f"orb_{a}_{n}" for n in ("A", "Aw", "B", "B2", "C", "PB", "PC") for a in ("in", "out", "kx", "st")]


def pick_play(d, n=20, low=False):
    q = d[(d.av14 >= 1e6) & (d.rawatr > .5) & (d.R_0935 >= 1 if not low else d.R_0935.notna()) & (d.orb_side != 0)]
    return cap(q, "R_0935", n, ascending=low)


if __name__ == "__main__":
    d = load(O, liquid=False)
    x = pick_play(d); lo = pick_play(d, low=True)
    print("a day", len(x) / x.date.nunique(), "RV", x.R_0935.median(), "dv20", x.dv20.median(), "price", x.rawprev.median(), "atr", (x.atr / x.prevc).median())
    for v in ("A", "B", "C"):
        y = lo[lo.orb_side == 1]
        report("IS01", f"{v} least in play, long, half-spread", y, y.orb_side.astype(float), y[f"orb_in_{v}"], y[f"orb_out_{v}"], np.clip(y.orb_k + (v != "A"), 5, 385), np.minimum(y[f"orb_kx_{v}"], 385))
