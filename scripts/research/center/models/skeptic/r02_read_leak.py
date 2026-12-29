# ruff: noqa: E501
"""models-r02, the skeptic on the read: do the inputs, the choice of coins, volatility and beta of decisions in 2025 and 2026 change
when everything behind the decision is spoilt? And when coins that first traded later are taken out of the list? No outcome is read.
python r02_read_leak.py"""
import gc
import sys
from pathlib import Path

import numpy as np
import pandas as pd

for k in ("week_rank", "week_rank_v2"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / k))
import v2_settings as v2  # noqa: E402
import wr_settings as st  # noqa: E402

if __name__ == "__main__":
    st.give_memory_back()
import v2_fits as vf  # noqa: E402
import v2_read as vr2  # noqa: E402
import v2_tables as vt  # noqa: E402
import wr_inputs as wi  # noqa: E402

leak, ft = vf.leak, vf.ft
CUTS = ("2025-10-08 00:00", "2026-06-10 00:00")


class Spoilt(vt.Joined):
    """The joined tables with every value of a bar that ends after ``cut`` changed by chance, and a tenth of them without a trade."""

    def get(self, market, name, rows=None):
        x = super().get(market, name, rows)
        k = int(self.times.searchsorted(self.cut, side="right"))
        rng = np.random.default_rng([len(name), len(market), k])
        x[:, k:] *= np.exp(rng.normal(0, 0.5, x[:, k:].shape)).astype(np.float32)
        if name in ("trades", "quote", "buy"):
            x[:, k:][rng.random(x[:, k:].shape) < 0.1] = 0
        return x


def made(j, names, um_rows, cut):
    w = vt.world(j, names, um_rows)
    g = ft.make_grid(w, start=cut - pd.Timedelta(days=4), end=cut)
    on = np.flatnonzero(g.times <= cut)
    t = leak.build(g, 400)
    keep = np.isin(t.m, on)
    pick = wi.picked(w, g.rows)[on]
    out = {"times": g.times[on], "use": g.use[on], "vol": g.vol[on], "beta": g.beta[on], "cls": g.cls[on], "pick": pick,
           "x": t.x[keep], "m": t.m[keep], "i": t.i[keep]}
    del w, g, t
    gc.collect()
    return out


def same(a, b):
    return int(((a != b) & ~((a != a) & (b != b))).sum())


def main():
    st.quiet()
    v2.require_read()
    p = vr2.place()
    j = vt.load(p.folder / "tables", p.split - vf.RUN_UP)
    names = [str(x) for x in np.load(p.forecasts)["names"]]
    _, um_rows = vt.kept(j, names)
    spot = j.first_trade("spot")
    at = pd.Series(np.arange(len(j.coins["spot"])), j.coins["spot"]["coin"])
    with vf.unlocked(j.limit):
        for c in CUTS:
            cut = pd.Timestamp(c)
            a = made(j, names, um_rows, cut)
            s = Spoilt(j.new, j.coins, j.split, j.limit, j.start, j.holes, j.jumps)
            s.cut = cut
            b = made(s, names, um_rows, cut)
            print(f"{c}: {len(a['times'])} decisions, {len(a['m'])} rows, {a['x'].shape[1]} inputs; changed by spoiling what comes after:", {k: same(a[k], b[k]) if a[k].shape == b[k].shape else "other shape" for k in ("use", "vol", "beta", "cls", "pick", "x")}, flush=True)
            k = int(j.times.searchsorted(cut, side="right"))
            old = np.array([spot[at[n]] < k for n in names])
            few = [n for n, o in zip(names, old, strict=True) if o]
            d = made(j, few, um_rows, cut)
            col = np.flatnonzero(old)
            gap = np.abs(a["beta"][:, col] - d["beta"])[a["use"][:, col]]
            print(f"   largest gap of beta among coins that may be ranked {np.nanmax(gap):.1e}")
            print(f"   list of coins without the {int((~old).sum())} that first traded later:", {q: same(a[q][:, col], d[q]) for q in ("use", "vol", "beta", "cls")}, "inputs", same(a["x"], d["x"]) if a["x"].shape == d["x"].shape else (a["x"].shape, d["x"].shape), f"{st.memory()[1]:.1f} GB", flush=True)


if __name__ == "__main__":
    main()
