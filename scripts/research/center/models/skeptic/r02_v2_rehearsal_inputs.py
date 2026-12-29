# ruff: noqa: E501
"""models-r02, the skeptic: the inputs of the fits, made by ``v2_fits.inputs`` once behind stored tables that forgot the coins of the second half of 2024
(the hours behind cut from the raw files by r02_v2_rehearsal.py) and once behind the stored tables as they are. Compared by the name of the coin: inputs,
targets, when an outcome is known, and the bars of the network. Counts only; nothing after 2024.

    python scripts/research_center.py run -- python .../r02_v2_rehearsal_inputs.py <folder of the rehearsal> forgot | whole | compare
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parent), *(str(Path(__file__).resolve().parents[1] / x) for x in ("week_rank_v2", "week_rank"))]
import wr_settings as st  # noqa: E402

if __name__ == "__main__":
    st.give_memory_back()
import r02_v2_rehearsal as re_  # noqa: E402
import v2_fits as vf  # noqa: E402
import v2_raw as raw  # noqa: E402
import v2_tables as vt  # noqa: E402
import wr_inputs as wi  # noqa: E402

LAST = pd.Timestamp("2024-12-31")


def make(folder, how):
    st.quiet()
    vf.leak.guard()
    start = re_.SPLIT - vf.RUN_UP
    f = np.load(st.store() / st.config()["forecasts"])
    old = [str(x) for x in f["names"]]
    if how == "forgot":
        re_.forget()
        raw.tables.fine_coins = re_.REAL["fine"]              # it numbers the rows of the 5-minute files
        j = vt.load(folder, start)
        old = [n for n in old if n in set(wi.coins("spot")["coin"])]
        names, um = vt.kept(j, old)
    else:
        j = vt.from_stored(re_.SPLIT, re_.LIMIT, start)
        names, um = old, np.arange(len(j.coins["um"]))
    tape = folder / f"tape_{how}.npy"
    with vf.unlocked(re_.LIMIT):
        p, days = vf.inputs(j, old, names, um, LAST, tape, lambda t: print("  ", t, flush=True))
    m0 = int(p.g.times.searchsorted(re_.SPLIT))
    on = p.t.m >= m0 - 6 * 25                                 # also the last weeks before the cut
    x = np.load(tape, mmap_mode="r")
    late = 24 * (re_.LIMIT - re_.SPLIT).days
    np.savez(folder / f"inputs_{how}.npz", names=np.array(names), times=p.g.times.to_numpy(), m=p.t.m[on], i=p.t.i[on], x=p.t.x[on], y=np.column_stack([p.t.y[h][on] for h in vf.ft.HOURS]),
             known=np.column_stack([p.g.known[h] for h in vf.ft.HOURS])[m0 - 150:], rows=p.g.rows[m0 - 150:], vol=p.g.vol[p.t.m[on], p.t.i[on]], bars=x[-late:], days=days[-late // 24:], columns=np.array(p.t.names), all=np.array([len(p.t.m)]))
    tape.unlink()


def compare(folder):
    a, b = (np.load(folder / f"inputs_{k}.npz") for k in ("forgot", "whole"))
    print("rows of the table", int(a["all"][0]), int(b["all"][0]), "; decisions the same", np.array_equal(a["times"], b["times"]), "; rows the same", np.array_equal(a["rows"], b["rows"]), "; coins", len(a["names"]), len(b["names"]))
    na, nb = a["names"], b["names"]
    ka, kb = (pd.MultiIndex.from_arrays([z["m"], n[z["i"]]]) for z, n in ((a, na), (b, nb)))
    at = kb.get_indexer(ka)
    print("rows looked at", len(ka), len(kb), "; without a partner", int((at < 0).sum()))
    for k in ("x", "y", "vol"):
        u, v = a[k], b[k][at]
        bad = ~((u == v) | ((u != u) & (v != v)))
        print(f"   {k}: different {int(bad.sum())} of {bad.size}, largest gap {np.nanmax(np.abs(u - v)):.2g}", list(a["columns"][np.flatnonzero(bad.any(axis=0))][:12]) if k == "x" else "")
    print("   known: different", int((a["known"] != b["known"]).sum()), "of", a["known"].size)
    c = pd.Index(nb).get_indexer(na)
    for k in ("bars", "days"):
        u, v = a[k], b[k][:, c]
        bad = ~((u == v) | ((u != u) & (v != v)))
        print(f"   network, {k}: different {int(bad.sum())} of {bad.size}, further than 0.001 {int((np.abs(u - v) > 1e-3).sum())}")


if __name__ == "__main__":
    where = Path(sys.argv[1])
    compare(where) if sys.argv[2] == "compare" else make(where, sys.argv[2])
