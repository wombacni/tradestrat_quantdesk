# ruff: noqa  (exploratory search code)
"""Last checks: gap size against first-half-hour volume (measurement), IS01 on every archive name (biased upward: names that joined an index
later are included), IS01 by price and size with t of the net figure, IS02 C against random later entries."""
import numpy as np, pandas as pd
from lib import *
from s01_orb import O, pick_play
import s01c_report as R

if __name__ == "__main__":
    ts = ["1000", "1030", "1100", "1200", "1300", "1400", "1500"]
    d = load(["open", "R_1000", "P_1000", "L_1000"] + ["F1_" + t for t in ts])
    e = (d.open - d.prevc) / d.atr; r = (d.close / d.F1_1000 - 1) * 1e4; r = r - r.groupby(d.date).transform("mean")
    f = pd.DataFrame({"gap": pd.cut(e, [-99, -2, -1, -.5, .5, 1, 2, 99]), "rv": pd.cut(d.R_1000, [0, 1, 1.5, 3, 5, 1e9]), "r": r, "date": d.date}).dropna()
    t = f.groupby(["gap", "rv"]).apply(lambda g: pd.Series({"bp": ct(g.r, g.date)[0], "t": ct(g.r, g.date)[1], "n": len(g)})).round(1)
    print("10:01 to the close less the day's mean, by opening gap in ATR and RV at 10:00\n", t.bp.unstack().to_string(), "\n", t.t.unstack().to_string(), "\n", t.n.unstack().to_string())
    write("IS02", "table: 10:01 to close by gap size and RV (35 cells)", str({f"{a}|{b}": v for (a, b), v in t.bp.items()}), "measurement")
    q = d[(d.R_1000 >= 3) & d.earn & (e <= -1) & (d.P_1000 < d.open)]; l10 = q.L_1000 / q.prevc - 1 <= -.10
    pick = np.random.default_rng(2).integers(1, 7, (5, len(q))); F = q[["F1_" + z for z in ts]].to_numpy()
    pl = pd.Series(np.nanmean([-(q.close.to_numpy() / F[np.arange(len(q)), p] - 1) * 1e4 for p in pick], 0), q.index); g = -(q.close / q.F1_1000 - 1) * 1e4
    print("IS02 C at 10:01", round(g.mean(), 1), "random later half hour", round(pl.mean(), 1), "| down 10%:", round(g[l10].mean(), 1), round(pl[l10].mean(), 1), "| 10:30:", round(-((q.close / q.F1_1030 - 1) * 1e4)[l10].mean(), 1), "by year", (g[l10]).groupby(q.date.dt.year).agg(["mean", "size"]).round(0).to_dict())
    write("IS02", "C short against random later entries", f"10:01 {g.mean():.1f}, random later {pl.mean():.1f}; down 10% {g[l10].mean():.1f} and {pl[l10].mean():.1f}")
    print("\nIS01 by group, long and short, paper fill (Am) / worst case (Aw) / next bar (B), net of half-spreads: net (t)")
    x = R.x; x["all"] = "all"
    for c in ("all", "pr", "third_dv", "grp"):
        for l in pd.Series(x[c].unique()).dropna().sort_values():
            s = [R.go(v, "", sub=x[c] == l, log=False, show=False)[0] for v in ("Am", "Aw", "B")]
            print(f"{c:9s}{str(l):10s} n/y {s[0]['n_year']:5d} cost {s[0]['cost']:5.1f}  " + "  ".join(f"{v}: gross {o['gross']:5.1f} net {o['net']:6.1f} ({o['t_net']:4.1f})" for v, o in zip(("Am", "Aw", "B"), s)))
    print("\nIS01 on every name of the archive (biased upward)")
    w = pick_play(load(O, member=False, liquid=False)); com = 2 * .0035 / w.rawprev * 1e4; print("names outside the lists", round((w.grp == 0).mean(), 2))
    for v in ("A", "Aw", "B"):
        for cc, cn in ((com, "commission"), (None, "half-spread")):
            report("IS01", f"every archive name, {v}, {cn}, long+short", w, w.orb_side.astype(float), w[f"orb_in_{v}"], w[f"orb_out_{v}"], np.clip(w.orb_k + (v == "B"), 5, 385), np.minimum(w[f"orb_kx_{v}"], 385), cost=cc)
