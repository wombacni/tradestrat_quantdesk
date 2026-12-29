# ruff: noqa: E501
"""models-r02, the skeptic on the programs of the read: a rehearsal on REAL files of the second half of 2024 in which things are as they will be from
2025 on. The stored tables are cut at 1 July 2024 and made to forget every coin that first traded after it; the read's own code then cuts the hours
behind from the raw files, finds the new coins, holes and jumps, and builds steps 1 to 4. Everything is compared by the NAME of the coin with the stored
tables. Only counts of differences are printed: no return, no file after 2024.

    QUANTDESK_STORE=... python scripts/research_center.py run -- python .../r02_v2_rehearsal.py <new scratch folder>
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / x) for x in ("week_rank_v2", "week_rank")]
import wr_settings as st  # noqa: E402

if __name__ == "__main__":
    st.give_memory_back()
import v2_books as vb  # noqa: E402
import v2_raw as raw  # noqa: E402
import v2_settings as v2  # noqa: E402
import v2_tables as vt  # noqa: E402
import wr_figures as wf  # noqa: E402
import wr_inputs as wi  # noqa: E402

SPLIT, LIMIT = pd.Timestamp("2024-07-01"), pd.Timestamp("2025-01-01")
REAL = {"coins": wi.coins, "table": wi.table, "columns": raw.stored_columns, "fine": raw.tables.fine_coins}


def forget():
    """The stored tables without the coins that first traded after SPLIT."""
    rows = {}
    for m in ("spot", "um"):
        n = int(raw.tables.grid(m, 60).searchsorted(SPLIT, side="right"))
        rows[m] = np.flatnonzero((np.nan_to_num(REAL["table"](m, "trades")[:, :n]) > 0).any(axis=1))

    def coins(m):
        return REAL["coins"](m).iloc[rows[m]].reset_index(drop=True)

    def table(m, name, mode="r"):
        return REAL["table"](m, name, mode)[rows[m]]

    def fine(m):
        have = set(coins(m)["coin"])
        return [c for c in REAL["fine"](m) if c in have]

    def columns(m, a, z, names=None):
        wi.coins, wi.table, raw.tables.fine_coins = REAL["coins"], REAL["table"], REAL["fine"]
        try:
            got = REAL["columns"](m, a, z, names)
        finally:
            wi.coins, wi.table, raw.tables.fine_coins = coins, table, fine
        return {k: x if x.ndim == 1 else x[rows[m]] for k, x in got.items()}
    wi.coins, wi.table, raw.stored_columns, raw.tables.fine_coins = coins, table, columns, fine
    return {m: len(REAL["coins"](m)) - len(r) for m, r in rows.items()}


def remember():
    wi.coins, wi.table, raw.stored_columns, raw.tables.fine_coins = (REAL[k] for k in ("coins", "table", "columns", "fine"))


def differ(x, y):
    return int((~((x == y) | ((x != x) & (y != y)))).sum())


def main(folder):
    st.quiet()
    cfg = v2.config()
    print("coins forgotten:", forget(), flush=True)
    start = SPLIT - vt.pd.DateOffset(months=19)
    if not (folder / "done.json").exists():
        vt.cut_new(cfg, SPLIT, LIMIT, folder, 2, start, lambda t: print("  ", t, flush=True))
    j = vt.load(folder, start)
    print("jumps:", [(x["market"], x["coin"], x["back"], x["hours_without_trade"], round(x["ratio"], 4), x["new_coin"]) for x in j.jumps])
    print("holes:", sorted(set(j.times[j.old_hours + j.holes["hour"].to_numpy(int)].astype(str))), len(j.holes))

    f = np.load(st.store() / cfg["first"]["forecasts"])
    all_names = [str(x) for x in f["names"]]
    here = set(j.coins["spot"]["coin"])
    old = [n for n in all_names if n in set(wi.coins("spot")["coin"])]
    names, um_rows = vt.kept(j, old)
    print("forecast file: old names", len(old), "new", len(names) - len(old), "; stored file has", len(all_names), "; in it and not in ours", sorted(set(all_names) - set(names))[:10], "; of these known to the tables", len((set(all_names) - set(names)) & here), "; only ours", sorted(set(names) - set(all_names))[:10])
    times = pd.DatetimeIndex(f["times"])
    first = int(times.searchsorted(SPLIT))
    on = f["m"] >= first
    at = pd.Series(np.arange(len(names)), names).reindex(all_names).to_numpy()[f["i"][on]]
    print("stored forecasts without a column in ours:", int(np.isnan(at).sum()))
    good = ~np.isnan(at)
    np.savez(folder / "f.npz", times=f["times"][first:], names=np.array(names, dtype=str), m=f["m"][on][good] - first, i=at[good].astype(int),
             **{k: f[f"yearly {k}"][on][good][:, 2] for k in ("M0", "M1", "M2")})
    k = j.after(SPLIT - vb.RUN_UP)
    um = {x: k.get("um", x) for x in (*vt.FILLED, "hs", "quote", "funding")}
    s = vb.steps(k, um, folder / "f.npz")
    print("steps 1 to 4 on seven months of run-up, unfilled: eligible as in the forecast file;", int(s.step4.sum()), "coins of step 4")
    filled = k.filled()
    s2 = vb.steps(k, filled, folder / "f.npz")
    print("the same with the holes filled: eligible as in the forecast file; step 4 differs in", int((s.step4 != s2.step4).sum()), "picks in", int((s.pick != s2.pick).sum()))
    m = vb.market(k, um, SPLIT - vt.DAY + vt.HOUR)
    eight = vb.ws.eight(vb.Panels(k, um), s, cfg["first"]["hours"])
    um_names, my_names = np.array(k.coins["um"]["coin"]), list(s.names)
    after = wf.week_later(vb.dataclasses.replace(s, pick=vb.in_world(s.pick, vt.kept(k, s.names)[1], len(um_names))))[0]
    mine = {"times": s.times, "use": s.use, "step4": s.step4, "pick": np.where(s.pick >= 0, um_names[s.pick], "").astype(str), "vol": s.grid.vol, "beta": s.grid.beta, "mix": s.mix("yearly"),
            "volume": s.volume, "big": s.largest(60), "after": after, "cls": s.cls, **{f"signal {a}": x for a, x in eight.items()}}
    tab = {x: getattr(m, x) for x in ("open", "high", "low", "mark", "traded", "hs", "funding")}
    mtimes = m.times
    del um, filled, s, s2, eight

    # ------------------------------------------------------------- the same from the first version's code on the full stored tables
    remember()
    whole = wi.unfilled()
    p = wi.steps(cfg["first"], whole)
    d = np.flatnonzero(p.times >= SPLIT)
    if not p.times[d].equals(mine["times"]):
        raise SystemExit("other decisions")
    c = [p.names.index(n) if n in p.names else -1 for n in my_names]
    have = np.array(c) >= 0
    c = np.array(c)[have]
    names_um = np.array(wi.coins("um")["coin"])
    theirs = {"use": p.use, "step4": p.step4, "pick": np.where(p.pick >= 0, names_um[p.pick], "").astype(str), "vol": p.grid.vol, "beta": p.grid.beta, "mix": p.mix("yearly"), "volume": p.volume,
              "big": p.largest(60), "after": wf.week_later(p)[0], "cls": p.cls}
    use = mine["use"][:, have]
    print("== against the first version's own steps, by name of the coin, eligible coins only:")
    for name, y in theirs.items():
        a, b = mine[name][:, have], y[d][:, c]
        a, b = (np.where(use, x, "" if x.dtype.kind == "U" else x.dtype.type(0)) for x in (a, b))
        gap = "" if a.dtype.kind in "Ub" else f", largest gap {np.nanmax(np.abs(a.astype(float) - b.astype(float))):.2g}"
        print("  ", name, "different", differ(a, b), "of", int(use.sum()), gap)
    print("   coins of ours that the first version does not have, ever eligible:", int(mine["use"][:, ~have].sum()))
    # the panel of all six hours from the full stored tables
    q = vt.from_stored(SPLIT, LIMIT, SPLIT - vb.RUN_UP)
    um2 = {x: q.get("um", x) for x in ("close", "hs", "quote", "funding")}
    t = vb.dataclasses.replace(p, times=p.times[d], pick=p.pick[d])
    for name, x in vb.ws.eight(vb.Panels(q, um2), t, cfg["first"]["hours"]).items():
        a, b = (np.where(mine["step4"][:, have], z, 0) for z in (mine[f"signal {name}"][:, have], x[:, c]))
        print("   signal", name, "different", differ(a, b), f", largest gap {np.nanmax(np.abs(a - b)):.2g}")
    old = wi.market(whole, SPLIT - vt.DAY + vt.HOUR)
    if not old.times.equals(mtimes):
        raise SystemExit("other hours")
    at = [list(names_um).index(n) if n in set(names_um) else -1 for n in um_names]
    ok = np.array(at) >= 0
    print("== the market the engine reads, by name: perpetuals", int(ok.sum()), "of", len(um_names), {x: differ(y[:, ok], getattr(old, x)[:, np.array(at)[ok]]) for x, y in tab.items()}, "; not in ours", len(set(names_um) - set(um_names)))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
