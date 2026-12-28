# ruff: noqa  (exploratory search code)
"""Rules that wait for a price: IS12 (sudden moves), IS03 (first pullback). Then a closer look at the one lead of s02 (IS02 C, B short)."""
import numpy as np, pandas as pd
from lib import *

if __name__ == "__main__":
    q = [f"dr{n}{l}_{c}" for n in ("5", "10") for l in ("dn", "up") for c in ("k", "in", "in2", "x30", "sig", "pl", "plx30")]
    p = [f"pb{l}_{c}" for l in ("up", "dn") for c in ("k", "in", "in2", "out", "out60")]
    d = load(q + p + ["drive", "R_1000", "F1_1000", "F1_1030", "P_1000", "open", "low"]); one = lambda x, s: pd.Series(float(s), x.index)
    print("=== IS12 sudden moves within five minutes (at most 20 a day, the first ones)")
    for v, n, ex in (("A 0.5 ATR, 30 min", "5", "x30"), ("B 0.5 ATR, to close", "5", "close"), ("C 1.0 ATR, 30 min", "10", "x30")):
        for l, sd in (("dn", 1), ("up", -1)):
            z = f"dr{n}{l}_"; x = cap(d[d[z + "k"] < 390], z + "k", ascending=True)
            out = x[z + "x30"] if ex == "x30" else x.close
            plo = x[z + "plx30"] if ex == "x30" else x.close
            pl = sd * (plo / x[z + "pl"] - 1) * 1e4
            sg = np.nanmean(sd * (out / x[z + "sig"] - 1)) * 1e4
            kin = np.clip(x[z + "k"] + 1, 5, 385).to_numpy()
            o, r, _, y = report("IS12", f"{v}, {'drop bought' if sd > 0 else 'surge sold short'}", x, one(x, sd), x[z + "in"], out, kin, np.minimum(kin + 30, 385) if ex == "x30" else 385, placebo=pl, delay=x[z + "in2"], note=f"at the signal bar's close {sg:.1f}")
            c = r.groupby(y.date).agg(["sum", "size"]).sort_values("size", ascending=False); print("       share of trades on the 10 fullest days", round(c["size"].head(10).sum() / c["size"].sum(), 2), "gross without March 2020", round(r[~((y.date >= "2020-02-20") & (y.date <= "2020-04-30"))].mean(), 1))
    print("=== IS03 first pullback (at most 20 a day, highest RV); plain = the same drives bought at 10:01")
    for l, sd in (("up", 1), ("dn", -1)):
        for v, vol, ex in (("A to close", True, "out"), ("B 60 min", True, "out60"), ("C no volume condition", False, "out")):
            z = f"pb{l}_"; base = d[(sd * d.drive >= .5 * d.atr) & ((d.R_1000 >= 2) | (not vol))]; plain = cap(base, "R_1000")
            x = cap(base[base[z + "k"] < 390], "R_1000"); kin = np.clip(x[z + "k"], 5, 385)
            pr = sd * (plain.close / plain.F1_1000 - 1) * 1e4
            report("IS03", f"{v}, {'long' if sd > 0 else 'short'}", x, one(x, sd), x[z + "in"], x[z + ex], kin, 385 if ex == "out" else np.minimum(kin + 60, 385), delay=x[z + "in2"], note=f"plain drive from 10:01 {ct(pr, plain.date)[0]:.1f} (t {ct(pr, plain.date)[1]:.1f})")
