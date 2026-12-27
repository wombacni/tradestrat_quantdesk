# ruff: noqa  (exploratory search code)
"""IS01, second pass over the selected stock-days only: what happens inside the entry bar, and a placebo without look-ahead.

A   the paper's fill, stop from the bar after the entry on (optimistic)
Am  as A, but stopped in the entry bar if that bar closes beyond the stop, or if it opened beyond the range's edge (then the low came later)
Aw  as A, stopped in the entry bar whenever its range touches the stop (worst case)
PB, PC  placebo: random entry minute from the pool of all break times, on EVERY selected stock-day whether or not it breaks, same
        direction, stop 0.10 or 0.50 ATR (mean of 5 draws). Average it over ALL rows: only the days with a break is look-ahead
S   fixed stop of A replaced by a fill at the open of the bar after the stop bar
"""
import numpy as np, pandas as pd
from lib import *
from reduce import dense, ffill, next_idx, open_from, first, pick, run_trade, N
from quantdesk import minute_store as ms
from s01_orb import O, pick_play

if __name__ == "__main__":
    x = pick_play(load(O, liquid=False)).sort_values(["t", "date"]).reset_index(drop=True)
    pool = x.orb_k[x.orb_k < N].to_numpy()
    rng = np.random.default_rng(11); out = []
    for t, g in x.groupby("t"):
        b = ms.read_bars(t, "2017-02-01", "2021-12-31", source="alpaca")
        days = pd.DatetimeIndex(g.date); b = b[b.index.normalize().isin(days)]
        D = dense(b, days); Op, H, L, C = (D[c] for c in ("open", "high", "low", "close")); last = ffill(C)[:, -1]; nx = next_idx(Op)
        sd, atr, k = g.orb_side.to_numpy(float), g.atr.to_numpy(float), g.orb_k.to_numpy(int)
        px = g.orb_in_A.to_numpy(float); r = pd.DataFrame(index=g.index)
        stp = px - sd * .1 * atr
        lev = np.where(sd > 0, np.nanmax(H[:, :5], 1), np.nanmin(L[:, :5], 1))
        touch = np.where(sd > 0, pick(L, k) <= stp, pick(H, k) >= stp)
        gap = sd * (pick(Op, k) - lev) >= 0
        beyond = sd * (pick(C, k) - stp) <= 0
        base = g.orb_out_A.to_numpy(float)
        r["out_Am"] = np.where(touch & (gap | beyond), stp, base); r["kx_Am"] = np.where(touch & (gap | beyond), k, g.orb_kx_A)
        r["amb"] = touch & ~(gap | beyond); r["touch"] = touch
        ks = r.kx_Am.to_numpy(int); s = (ks < N)
        o2, _ = open_from(Op, nx, np.where(s, ks + 1, N), near=10)
        r["out_S"] = np.where(s & np.isfinite(o2), o2, r.out_Am)
        for nm, mult in (("PB", .1), ("PC", .5)):
            acc = np.zeros((5, len(g)))
            for z in range(5):
                p, kp = open_from(Op, nx, rng.choice(pool, len(g)) + 1)
                for q in (1, -1):
                    w = sd == q
                    if w.any():
                        e, _, _ = run_trade(Op[w], H[w], L[w], last[w], kp[w], p[w], p[w] - q * mult * atr[w], q)
                        acc[z, w] = q * (e / p[w] - 1) * 1e4
            r[nm] = np.nanmean(acc, 0)
        out.append(r)
    x.join(pd.concat(out)).to_parquet(SCR / "orb_sel.parquet")
