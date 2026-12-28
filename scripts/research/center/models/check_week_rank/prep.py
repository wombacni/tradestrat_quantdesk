"""Inputs of the recomputation: scores, perpetual arrays (unfilled and filled), published spreads.

Named imports only (make_grid, usual_takes, neutral, ranks, Perp, readings.outer, spread).
Writes to scratch.
"""

import json

import numpy as np
import pandas as pd
from common import DEV, FC, HOLES, SCRATCH
from crypto_base import readings as rd
from crypto_base import tables
from tests_crypto_models import evaluate as ev
from tests_crypto_models import features as ft

SCRATCH.mkdir(parents=True, exist_ok=True)


def holes(um_close, um_trades, spot_close, spot_trades, um_asset, spot_asset, um_times, spot_times):
    """(um column, first um row, row after the last, spot column, first spot row) of every
    filled span."""
    out, found = [], []
    for start, hours in HOLES:
        a = um_times.get_loc(pd.Timestamp(start))
        b = a + hours
        sa = spot_times.get_loc(pd.Timestamp(start))
        t = um_trades > 0
        cols = np.flatnonzero(~t[:, a:b].any(axis=1) & t[:, a - 1] & t[:, b])
        n = 0
        for c in cols:
            js = [
                j
                for j in np.flatnonzero(spot_asset == um_asset[c])
                if (spot_trades[j, sa - 1 : sa + hours] > 0).all()
            ]
            if len(js) != 1:
                raise SystemExit(f"hole: {len(js)} spot series for um column {c}")
            out.append((int(c), a, b, int(js[0]), sa))
            n += 1
        found.append(n)
    return out, found


def apply_fill(spec, um, spot):
    """``um``, ``spot``: dicts column x time. Changes um in place."""
    for c, a, b, j, sa in spec:
        k = float(um["close"][c, a - 1]) / float(spot["close"][j, sa - 1])
        for name in ("open", "high", "low", "close"):
            um[name][c, a:b] = spot[name][j, sa : sa + (b - a)].astype(np.float64) * k
        um["hs"][c, a:b] = um["hs"][c, a - 1]
        um["trades"][c, a:b] = 1.0


def main():
    w = tables.load("2024-12-31", fine=True)
    g = ft.make_grid(w)
    z = np.load(FC)
    fc_times = pd.DatetimeIndex(z["times"])
    assert (g.times == fc_times).all(), "grid rows are not the forecast rows"
    assert list(z["names"]) == list(w.spot.names)
    k = np.flatnonzero(g.times >= pd.Timestamp("2022-01-01"))
    use = g.use[k]
    m, i = z["m"], z["i"]

    def table(key):
        a = np.full(g.use.shape, np.nan, dtype=np.float32)
        a[m, i] = z[key][:, 2]
        return a[k]

    mixes = {}
    for sched in ("yearly", "monthly"):
        parts = [table(f"{sched} {mm}") for mm in ("M0", "M1", "M2")]
        have = np.logical_and.reduce([np.isfinite(p) for p in parts])
        assert (have == use).all(), f"{sched}: forecast rows are not the eligible coins"
        ranks = [ft.ranks(p, use) for p in parts]
        mixes[sched] = np.mean(ranks, axis=0)
        if sched == "yearly":
            mixes["M1"] = ranks[1]

    # ---- published spreads: unfilled tables, 00:00, neutral over step 1, fifths among perp
    # outcomes
    out_um = rd.Outcomes(w.um, "middle")
    perp = ft.Perp(w, g.rows)
    f_tab = out_um.fills.forward(out_um.form.offset, 168, out_um.paid_from)
    f_perp = perp.at(lambda r: f_tab[r]).astype(np.float32)
    km = np.flatnonzero(g.midnight & (g.times >= pd.Timestamp("2022-01-01")))
    takes_m = ev.usual_takes(g, km, g.use[km])
    published = {}
    for sched in ("yearly", "monthly"):
        parts = [table(f"{sched} {mm}") for mm in ("M0", "M1", "M2")]
        full = np.full(g.use.shape, np.nan, dtype=np.float32)
        full[k] = np.mean([ft.ranks(p, np.isfinite(p)) for p in parts], axis=0)
        flat = ev.neutral(full[km], g.use[km], takes_m)
        f = f_perp[km]
        use_p = g.use[km] & np.isfinite(f)
        row = {}
        for name, e in (("eb", rd.eb(f, use_p, g.beta[km])), ("f", f)):
            s = ev.spread(g, km, np.where(use_p, flat, np.nan), e, use_p)
            x = pd.Series(s.x, index=g.times[km])
            row[name] = float(np.nanmean(x) * 1e4)
            row[name + "_years"] = {
                int(y): float(v.mean() * 1e4) for y, v in x.groupby(x.index.year)
            }
            row["decisions"] = int(x.notna().sum())
        published[sched] = row
    print("published", json.dumps(published, indent=1))
    (SCRATCH / "published.json").write_text(json.dumps(published))

    np.savez(
        SCRATCH / "grid.npz",
        times=g.times[k].to_numpy(),
        use=use,
        vol=g.vol[k],
        beta=g.beta[k],
        mix_yearly=mixes["yearly"],
        mix_monthly=mixes["monthly"],
        rank_m1=mixes["M1"],
        f_perp_mid=f_perp[km],
        mid=np.searchsorted(k, km),
        spot_names=np.array(w.spot.names),
        spot_asset=w.spot.asset,
        um_names=np.array(w.um.names),
        um_asset=w.um.asset,
        assets=np.array(w.assets),
    )

    # takes for any subset of coins are rebuilt from vol and beta: check that this is usual_takes
    mine = ft.ranks(g.vol[k], use)
    ref = ev.usual_takes(g, k, use)
    assert np.allclose(np.nan_to_num(mine), np.nan_to_num(ref[0]))
    assert np.allclose(np.nan_to_num(ft.ranks(g.beta[k], use)), np.nan_to_num(ref[2]))

    # ---- perpetual arrays of the trimmed world, from 1 Nov 2021 on
    first = w.um.times.get_loc(pd.Timestamp("2021-11-01 00:00"))
    um = {
        n: np.ascontiguousarray(getattr(w.um, n).T).astype(np.float32)
        for n in ("open", "high", "low", "close", "quote", "trades", "hs", "funding")
    }
    spot = {
        n: np.ascontiguousarray(getattr(w.spot, n).T)
        for n in ("open", "high", "low", "close", "trades")
    }
    spec, found = holes(
        um["close"],
        um["trades"],
        spot["close"],
        spot["trades"],
        w.um.asset,
        w.spot.asset,
        w.um.times,
        w.spot.times,
    )
    print("filled contracts per span", found)
    np.savez(
        SCRATCH / "um_unfilled.npz",
        times=w.um.times[first:].to_numpy(),
        **{n: a[:, first:] for n, a in um.items()},
    )
    apply_fill(spec, um, spot)
    np.savez(
        SCRATCH / "um_filled.npz",
        times=w.um.times[first:].to_numpy(),
        **{n: a[:, first:] for n, a in um.items()},
    )
    del um

    # ---- a store with filled close and half-spread for crypto_panel (all 395 contracts)
    coins = pd.read_csv(DEV / "coins.csv")
    cu, cs = coins[coins.market == "um"], coins[coins.market == "spot"]
    assets = sorted(coins["asset"].unique())
    code = {a: n for n, a in enumerate(assets)}
    raw_um = {
        n: np.load(DEV / f"um_60/{n}.npy").astype(np.float32)
        for n in ("open", "high", "low", "close", "trades", "hs")
    }
    raw_spot = {
        n: np.load(DEV / f"spot_60/{n}.npy", mmap_mode="r")
        for n in ("open", "high", "low", "close", "trades")
    }
    spec2, found2 = holes(
        raw_um["close"],
        raw_um["trades"],
        raw_spot["close"],
        raw_spot["trades"],
        np.array([code[a] for a in cu.asset]),
        np.array([code[a] for a in cs.asset]),
        w.um.times,
        w.spot.times,
    )
    print("filled contracts per span, raw tables", found2)
    apply_fill(spec2, raw_um, raw_spot)
    fake = SCRATCH / "store_filled/nl_results/crypto_base/dev"
    (fake / "um_60").mkdir(parents=True, exist_ok=True)
    (fake / "um_5").mkdir(parents=True, exist_ok=True)
    np.save(fake / "um_60/close.npy", raw_um["close"])
    np.save(fake / "um_60/hs.npy", raw_um["hs"])
    for n in ("quote", "buy", "funding"):
        link = fake / f"um_60/{n}.npy"
        if not link.exists():
            link.symlink_to(DEV / f"um_60/{n}.npy")
    for n in ("done.json", "oi.npy", "ls_all.npy", "ls_top.npy"):
        link = fake / f"um_5/{n}"
        if not link.exists():
            link.symlink_to(DEV / f"um_5/{n}")
    if not (fake / "coins.csv").exists():
        (fake / "coins.csv").symlink_to(DEV / "coins.csv")
    (SCRATCH / "holes.json").write_text(json.dumps({"trimmed": found, "raw": found2}))


if __name__ == "__main__":
    main()
