"""The fits of one January by the frozen functions, with their states kept in the file of
``states.py``.

    P="python scripts/research_center.py run -- <python> .../fit_states.py --scratch <folder>"
    $P --prove     # January 2024: ridge and trees fitted, the stored networks put through the file
    $P --2026      # the models of 2026 a second time, on the tables of the entered read

Every number is made by ``crypto_models`` and by the way of ``v2_fits``; new is only that weights
and trees are kept. ``--2026`` takes the network's setting from the stored choice of the read and
compares forecasts with forecasts. No outcome, return or loss is shown or stored.
"""

from __future__ import annotations

import argparse
import gc
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "week_rank_v2"), str(HERE.parent / "week_rank")]
import v2_fits as vf  # noqa: E402, I001
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import states as sm  # noqa: E402
import torch  # noqa: E402
import v2_books as vb  # noqa: E402
import v2_read as rd  # noqa: E402
import v2_settings as v2  # noqa: E402
import v2_tables as vt  # noqa: E402
import wr_inputs as wi  # noqa: E402
import wr_settings as st  # noqa: E402

leak, md, wk, C168 = vf.leak, vf.md, vf.wk, vf.C168
CHIP_GB = 8.0                                # as in the read (r02_v2_start.py)
SEEDS = (1, 2, 3, 4, 5)
SHOWN = 360                                  # decisions compared where the year has none yet


class Shelf:
    """Finished fits by name: arrays, the forecasts of the fit itself, the setting without its loss.
    """

    def __init__(self, folder: Path):
        self.folder, self.log = folder, []
        folder.mkdir(parents=True, exist_ok=True)

    def keep(self, name: str, make) -> dict:
        path, began = self.folder / f"{name}.npz", time.time()
        found = path.exists()
        if not found:
            got = make()
            part = path.with_suffix(".part.npz")
            np.savez(part, setting=json.dumps(vf.clean(got.pop("setting"))), **got)
            part.replace(path)
        with np.load(path, allow_pickle=False) as f:
            out = {k: f[k] for k in f.files}
        out["setting"] = json.loads(str(out["setting"]))
        self.log.append({"fit": name, "found": found, "seconds": round(time.time() - began, 1)})
        return out


def allow_chip(device) -> None:
    if device.type == "mps":
        torch.mps.set_per_process_memory_fraction(
            CHIP_GB * 1e9 / torch.mps.recommended_max_memory())


def row_of(g, year: int) -> int:
    """Row of the spot grid of the first decision of a year, also where the tables end before it."""
    return int((pd.Timestamp(year, 1, 1) - g.b.times[0]) / pd.Timedelta(hours=1))


def january(p: vf.Inputs, days: np.ndarray, tape_file: Path, year: int, shelf: Shelf, say,
            setting: dict | None = None, device=None, stored_nets=None) -> dict:
    """Arrays for the file, settings, rows seen, and the forecasts of the fits themselves beside
    those of the arrays. ``setting``: the network's, not chosen anew. ``stored_nets(seed)``: a state
    to put into the file instead of a fit."""
    g, t, window = p.g, p.t, wk.Window(p.g, p.t)
    first = row_of(g, year)
    early, late, _ = window.split(first)
    seen, moment = window.seen(first), g.rows[t.m]
    rows = np.flatnonzero(g.times.year.to_numpy()[t.m] == year)
    if not len(rows):
        rows = np.flatnonzero(t.m >= len(g.rows) - SHOWN)
    if (moment[seen.any(axis=1)] >= first).any():
        raise RuntimeError("a fit would see a decision of its own year")
    y, x_rows = t.y[vf.ft.HOURS[C168]], t.x[rows].copy()
    own = np.flatnonzero(seen[:, C168])
    parts = [np.flatnonzero(x[:, C168]) for x in (early, late)]
    out = {"arrays": {}, "settings": {}, "rows_seen": {}, "fit": {}, "first": first, "rows": rows}

    def ridge():
        s = md.choose_ridge(t.x, y, *parts)
        w, c = md.Moments(t.x[own], y[own]).fit(s["penalty"])
        z = (x_rows.astype(float) @ w + c).astype(np.float32)
        return {"M0/w": w, "M0/c": np.float64(c), "z": z, "setting": s}

    def trees():
        s = md.choose_trees(t.x, y, *parts)
        model = md._trees(s, s["rounds"], early_stopping=False).fit(t.x[own], y[own])
        return sm.tree_arrays(model) | {"z": model.predict(x_rows).astype(np.float32), "setting": s}

    def take(model, got):
        out["fit"][model] = got.pop("z")
        out["settings"][model] = got.pop("setting")
        out["arrays"] |= got
    for model, make in (("M0", ridge), ("M1", trees)):
        take(model, shelf.keep(f"{year}_{model}", make))
        out["rows_seen"][model] = len(own)
        say(f"{model}: {len(own)} rows seen, {out['settings'][model]}, "
            f"{shelf.log[-1]['seconds']:.0f} s")
        gc.collect()

    device = device or md.pick_device(None)
    allow_chip(device)
    tape = vf.tape_of(p, days, tape_file, device)
    names, t.x = list(t.names), None                          # it lies on the device now
    gc.collect()
    every = np.flatnonzero(seen.any(axis=1))
    out["rows_seen"]["M2"] = len(every)
    with leak.thrifty_fits():
        if setting is None:
            setting = shelf.keep(f"{year}_M2_choice", lambda: {"setting": md.choose_net(
                "M2", tape, t.m, np.flatnonzero(early.any(axis=1)), early,
                np.flatnonzero(late.any(axis=1)), late)})["setting"]
            say(f"M2: chosen {setting}, {shelf.log[-1]['seconds']:.0f} s")
        zs = []
        for seed in SEEDS:
            def make(seed=seed):
                if stored_nets is not None:
                    state = stored_nets(seed)
                    net = md.make_net("M2", tape.columns).to(tape.where)
                    net.load_state_dict(state)
                else:
                    learner = md.fit_net("M2", tape, t.m, every, seen, setting, seed)
                    net, state = learner.net, learner.state()
                return {f"M2/s{seed}/{k}": v.numpy() for k, v in state.items()} | {
                    "z": md.predict("M2", net, tape, rows)[:, C168], "setting": setting}
            got = shelf.keep(f"{year}_M2_s{seed}", make)
            got.pop("setting")
            zs.append(got.pop("z"))
            out["arrays"] |= got
            say(f"M2 seed {seed}: {len(every)} rows seen, {shelf.log[-1]['seconds']:.0f} s"
                f"{' (found)' if shelf.log[-1]['found'] else ''}")
    out["settings"]["M2"], out["seeds_z"] = setting, zs
    out["fit"]["M2"] = np.mean(zs, axis=0).astype(np.float32)
    out |= {"names": names, "tape": tape, "x_rows": x_rows, "device": str(device)}
    return out


def put_away(got: dict, year: int, path: Path, code: str, note: str, made_again: bool = False,
             made_up: bool = False) -> tuple[str, dict]:
    """Writes the file, loads it as another program would, and compares its forecasts with those of
    the fits themselves: (sum of the file, largest difference by model)."""
    head = sm.header(year, got["names"], got["settings"], got["rows_seen"], code, got["device"],
                     note, made_up, made_again)
    path.with_suffix(".try.npz").unlink(missing_ok=True)
    sm.write(path.with_suffix(".try.npz"), head, got["arrays"])
    s = sm.load(path.with_suffix(".try.npz"), year, made_up=made_up)
    z = s.over_tape(got["x_rows"], got["tape"], got["rows"])
    gap = {m: float(np.abs(z[m] - got["fit"][m]).max()) for m in vf.MODELS}
    if gap["M0"] or gap["M1"] or gap["M2"] > 1e-5 or path.exists():
        raise RuntimeError(f"STOP: the file does not give the forecasts of the fits: {gap}")
    path.with_suffix(".try.npz").replace(path)
    return sm.write_sum(path), gap


# -------------------------------------------------------------------------------- January 2024
def prove(scratch: Path, say) -> dict:
    """Stored tables cut at 1 January 2024. The stored forecasts of ``crypto_models`` against those
    that come out of the file. Forecasts against forecasts."""
    split = pd.Timestamp("2024-01-01")
    names = [str(x) for x in np.load(st.store() / st.config()["forecasts"])["names"]]
    j, tape = vt.from_stored(split, st.LAST, split - vf.RUN_UP), scratch / "tape.npy"
    with vf.unlocked(st.LAST):
        p, days = vf.inputs(j, names, names, np.arange(len(j.coins["um"])), "2024-12-31", tape,
                            say)
    first, end = row_of(p.g, 2024), 65035
    was = {m: leak.stored(f"fit_{m}_168_{first}_{end}_j") for m in ("M0", "M1")}
    nets = {s: leak.stored(f"fit_M2_s{s}_{first}_{end}_j") for s in SEEDS}
    got = january(p, days, tape, 2024, Shelf(scratch / "proof_2024"), say, nets[1]["setting"],
                  stored_nets=lambda s: nets[s]["state"])
    file = scratch / "proof_2024" / "states.npz"
    _, gap = put_away(got, 2024, file, "proof", "Proof on January 2024.", made_again=True)
    z = sm.load(file, 2024).over_tape(got["x_rows"], got["tape"], got["rows"])
    old = {m: was[m]["z"].numpy() for m in was} | {"M2": np.mean(
        [nets[s]["z"].numpy()[:, C168] for s in SEEDS], axis=0)}
    out = {"forecasts": len(got["rows"]), "file_against_fit": gap, "file_against_stored": {
        m: float(np.abs(z[m] - old[m]).max()) for m in vf.MODELS}, "same_setting": {
        m: vf.clean(was[m]["setting"]) == got["settings"][m] for m in was}}
    got["tape"].hours = None
    tape.unlink()
    return out


# -------------------------------------------------------------------------------- January 2026
def place(year: int) -> Path:
    return st.store() / "nl_results" / "center" / v2.ID / "models" / str(year) / "states.npz"


def agreement(p: rd.Place, z: dict, rows_m, rows_i, year: int, scratch: Path) -> dict:
    """The new forecasts of a year against those of the read, coin by coin. No outcome."""
    f = dict(np.load(p.forecasts))
    times = pd.DatetimeIndex(f["times"])
    on = times[f["m"]].year == year
    if not (np.array_equal(f["i"][on], rows_i) and len(np.unique(f["m"][on])) == len(
            np.unique(rows_m))):
        raise RuntimeError("the coins of the decisions are not those of the read")
    out = {m: {"not_equal": int((f[m][on] != z[m]).sum()), "largest_difference": float(np.abs(
        f[m][on] - z[m]).max()), "rank_correlation": leak.agreement(z[m], f[m][on], f["m"][on],
                                                                    f["i"][on])}
           for m in vf.MODELS}
    new = scratch / "forecasts_again.npz"
    for m in vf.MODELS:
        f[m] = f[m].copy()
        f[m][on] = z[m]
    np.savez(new, **f)
    cfg, j = v2.config(), vt.load(p.folder / "tables", p.split - vb.RUN_UP)
    um, picks = j.filled(), {}
    for name, file in (("read", p.forecasts), ("again", new)):
        s = vb.steps(j, um, file)
        score = s.score(s.mix("yearly"))
        here = s.times.year == year
        picks[name] = [x[here] for x in wi.fifths(score, s.step4, cfg["first"])], score[here], \
            s.step4[here]
        del s
        gc.collect()
    new.unlink()
    (a, u, ok), (b, v, _) = picks["read"], picks["again"]
    out["the rule's score, rank correlation"] = float(np.nanmean(vb.correlation(u, v, ok)))
    for k, name in enumerate(("best fifth", "worst fifth")):
        out[f"same coins, {name}"] = float((a[k] & b[k]).sum() / a[k].sum())
    out["a coin on the other side"] = int((a[0] & b[1]).sum() + (a[1] & b[0]).sum())
    return out


def again_2026(scratch: Path, say) -> dict:
    row, cfg, p = v2.require_read(), v2.config(), rd.place()
    path = place(2026)
    if path.exists():
        raise SystemExit(f"{path} stands: the first complete set counts")
    limit, last = rd.limit_of(cfg), pd.Timestamp(cfg["read"]["decisions"][1])
    j = vt.load(p.folder / "tables", p.split - vf.RUN_UP)
    old = [str(n) for n in np.load(st.store() / cfg["first"]["forecasts"])["names"]]
    names, um_rows = vt.kept(j, old)
    tape = scratch / "bars_2026.npy"
    with np.load(p.folder / "fits" / "2026_M2_choice.npz") as f:
        setting = json.loads(str(f["setting"]))
    try:
        with vf.unlocked(limit):
            data, days = vf.inputs(j, old, names, um_rows, last, tape, say)
        del j
        gc.collect()
        got = january(data, days, tape, 2026, Shelf(path.parent / "fits"), say, setting)
        rows_m, rows_i = data.t.m[got["rows"]], data.t.i[got["rows"]]
        for m in ("M0", "M1"):
            with np.load(p.folder / "fits" / f"2026_{m}.npz") as f:
                if not np.array_equal(f["z"], got["fit"][m]) or json.loads(
                        str(f["setting"])) != got["settings"][m]:
                    raise SystemExit(f"STOP: {m} does not give the stored forecasts of the read")
        say("ridge and trees give the stored forecasts of the read exactly")
        total, gap = put_away(got, 2026, path, row["commit"], "A second making of the models of "
                              "the read; ridge and trees equal, networks fitted anew.", True)
        got["tape"].hours = None
        z = got["fit"]
        del got, data, days
        gc.collect()
        torch.mps.empty_cache()
    finally:
        tape.unlink(missing_ok=True)
    out = {"year": 2026, "sha256": total, "made": sm.load(path).header["made"],
           "what": "second making of the models of the read", "file_against_fit": gap,
           "against_the_read": agreement(p, z, rows_m, rows_i, 2026, scratch)}
    (path.parent / "made.json").write_text(json.dumps(out, indent=1) + "\n")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument("--prove", action="store_true")
    what.add_argument("--2026", dest="again", action="store_true")
    ap.add_argument("--scratch", type=Path, required=True)
    a, began = ap.parse_args(), time.time()
    st.quiet()
    a.scratch.mkdir(parents=True, exist_ok=True)

    def say(text):
        now, most = st.memory()
        print(f"{time.time() - began:5.0f} s  {now:.2f} GB (most {most:.2f})  {text}", flush=True)
    print(json.dumps((prove if a.prove else again_2026)(a.scratch, say), indent=1))
    say("done")


if __name__ == "__main__":
    st.give_memory_back()
    main()
