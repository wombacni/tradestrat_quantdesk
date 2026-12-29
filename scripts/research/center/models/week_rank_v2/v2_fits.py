"""Inputs, fits and forecasts of the read, by the functions of ``crypto_models``.

    old   the stored tables to ``split``: inputs of all decisions before it, exactly as they were
    new   the joined tables from a year and a half before ``split``: inputs of the decisions from
          it on, and the outcomes of the last days before it, which end behind it

January of each year chooses on the last fifth of the days it may see and fits on all of them: ridge
and trees for 168 hours, the network with five seeds. An outcome counts only if it was known 24
hours before the first decision of the year.

    python scripts/research_center.py run -- <python> .../v2_fits.py --prove --scratch <folder>

makes January 2024 this way, with 2024 cut off from the stored tables and put behind them again, and
compares ridge, trees and the stored networks with the stored fits of the whole year 2024.

NOTHING THAT SPEAKS OF OUTCOMES IS SHOWN OR STORED: the losses by which a setting was chosen are
thrown away where they are made. Said are counts, rows, times and hashes.
"""

from __future__ import annotations

import argparse
import contextlib
import gc
import hashlib
import json
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import v2_settings as v2

sys.path.insert(0, str(v2.PARENT))
import leak  # noqa: E402  (the thrifty way of the first version's leak test)
import torch  # noqa: E402
import v2_tables as vt  # noqa: E402
import wr_settings as st  # noqa: E402
from crypto_base import readings as rd  # noqa: E402
from tests_crypto_models import features as ft  # noqa: E402
from tests_crypto_models import models as md  # noqa: E402
from tests_crypto_models import walk as wk  # noqa: E402

RUN_UP = pd.DateOffset(months=19)            # start of the joined tables before ``split``
OVERLAP = pd.Timedelta(days=17)              # decisions whose outcomes come from the joined tables
MODELS = ("M0", "M1", "M2")
C168 = leak.C168
PIECE = 1095                                 # decisions whose inputs are made at once: half a year
CHIP_GB = 3.3                                # the most that the graphics chip may take
BARS = 24 * 90                               # hours of the network's bars made at once


@contextlib.contextmanager
def unlocked(limit: pd.Timestamp):
    """The date lock of ``crypto_base.readings`` moved to ``limit`` while this lasts. The only lock
    that the frozen functions used here still ask. Beyond 2024 it needs the entered read."""
    if limit > st.LAST:
        v2.require_read()
    keep, rd.LOCKED_FROM = rd.LOCKED_FROM, pd.Timestamp(limit)
    try:
        yield f"crypto_base.readings.LOCKED_FROM: {keep.date()} -> {pd.Timestamp(limit).date()}"
    finally:
        rd.LOCKED_FROM = keep


# ------------------------------------------------------------------------------------- inputs
@dataclass
class Inputs:
    """All decisions on one numbering: rows of the spot grid since its first hour, columns of the
    union of the coins."""

    g: ft.Grid
    t: ft.Table
    names: list
    checked: dict                       # how the two worlds agree where both know a decision


def bars_of(g: ft.Grid, a: int, z: int, cols: np.ndarray) -> np.ndarray:
    """Hourly channels of the network for the bars a to z - 1, medians warmed up."""
    front = max(a // 24 - leak.WARM, 0) * 24
    own = leak.stretch(g, front, z, cols)
    return md._bar_channels(own, own.b, np.arange(z - front), False)[a - front:]


def without_fills(g: ft.Grid) -> ft.Grid:
    """The grid has its outcomes and its universe: opens and half-spreads are not read again."""
    g.f, g.eb, g.e_vol = {}, {}, {}
    for b in g.w.markets():
        b.open = b.hs = np.broadcast_to(np.float32(np.nan), b.close.shape)
    gc.collect()
    return g


def lighten(g: ft.Grid) -> None:
    """Drops what only the inputs needed; the first trades that were set stay."""
    g.u, g.w.universe = None, {}
    for b in g.w.markets():
        b._cache = {k: v for k, v in b._cache.items() if k == "first"}
    gc.collect()


def days_of(g: ft.Grid) -> np.ndarray:
    d = g.w.days_of(g.b)
    return md._bar_channels(g, d, np.arange(len(d.times)) * 24 + 23, True)


def inputs(j: vt.Joined, old_names: list[str], names: list[str], um_rows: np.ndarray, last,
           tape_file: Path, say) -> tuple[Inputs, np.ndarray]:
    """(inputs of all decisions from 2020 to ``last``, daily channels). The hourly channels go to
    ``tape_file``. ``names`` begins with ``old_names``."""
    if names[: len(old_names)] != list(old_names):
        raise ValueError("the coins of the old forecast file must come first")
    split, pad = j.split, md.M["M2"]["hours"]
    n_old, off = j.until["spot"], j.first["spot"]             # rows of the whole spot grid
    total = off + len(j.times)

    # ---- the stored tables alone
    w = leak.lean_world(list(old_names), split - pd.Timedelta(weeks=leak.WEEKS_OF_NOISE), False)
    if len(w.spot.times) != n_old:
        raise RuntimeError("the stored tables do not end where the new ones begin")
    g = without_fills(ft.make_grid(w, end=split - pd.Timedelta(days=1)))
    a = leak.build(g, PIECE)
    lighten(g)
    say(f"stored tables: {len(g.rows)} decisions, {len(a.m)} rows, {a.x.shape[1]} inputs")
    first = max(int(g.rows[0]) + 1 - pad, 0)
    tape = np.lib.format.open_memmap(tape_file, mode="w+", dtype=np.float32, shape=(
        pad + total - first, len(names), len(md.CHANNELS)))
    tape[:, :, 1:4] = np.nan
    cols = np.arange(len(old_names))
    for b in range(first, n_old, BARS):
        z = min(b + BARS, n_old)
        tape[pad + b - first:pad + z - first, : len(cols)] = bars_of(g, b, z, cols)
        gc.collect()
    days = np.zeros((total // 24, len(names), len(md.CHANNELS)), dtype=np.float32)
    days[:, :, 1:4] = np.nan
    days[: n_old // 24, : len(cols)] = days_of(g)
    old = SimpleNamespace(rows=g.rows, times=g.times, use=g.use, vol=g.vol, known=g.known)
    del w, g
    gc.collect()

    # ---- the joined tables
    w = vt.world(j, names, um_rows)
    g = without_fills(ft.make_grid(w, start=split - OVERLAP, end=pd.Timestamp(last).normalize()))
    k = np.flatnonzero(g.times >= split)
    whole = leak.build(g, PIECE)
    lighten(g)
    y_new = {h: whole.y[h] for h in ft.HOURS}
    say(f"joined tables: {len(k)} decisions from {split.date()} on, {int((whole.m >= k[0]).sum())}"
        " rows")
    for b in range(n_old - off, len(j.times), BARS):
        z = min(b + BARS, len(j.times))
        tape[pad + off + b - first:pad + off + z - first] = bars_of(g, b, z, np.arange(len(names)))
        gc.collect()
    days[n_old // 24:] = days_of(g)[(n_old - off) // 24:]
    tape.flush()

    # ---- put together
    cut = split - OVERLAP
    a_late, b_late = old.times[a.m] >= cut, g.times[whole.m] < split
    key = [pd.MultiIndex.from_arrays([times[t.m[on]], t.i[on]]) for times, t, on in (
        (old.times, a, a_late), (g.times, whole, b_late))]
    if not key[0].equals(key[1]):
        raise RuntimeError(f"the two worlds call other coins eligible before {split.date()}: "
                           f"{len(key[0])} and {len(key[1])}, "
                           f"{len(key[0].symmetric_difference(key[1]))} apart")
    gap = np.abs(a.x[a_late] - whole.x[b_late])
    checked = {"rows_in_both": int(a_late.sum()), "inputs_in_both": int(gap.size),
               "not_equal": int((gap > 0).sum()), "further_than_a_thousandth": int(
                   (gap > 1e-3).sum()), "largest_gap": float(gap.max()) if gap.size else 0.0}
    say(f"inputs of the last days that both worlds know: {checked}")
    on = ~b_late
    for h in ft.HOURS:
        a.y[h][a_late] = y_new[h][b_late]
    late, early = g.times < split, old.times >= cut
    if not old.times[early].equals(g.times[late]):
        raise RuntimeError("the two worlds do not have the same decisions")
    known = {h: np.r_[np.where(old.times < cut, old.known[h], 0), g.known[h][k] + off]
             for h in ft.HOURS}
    for h in ft.HOURS:
        known[h][np.flatnonzero(early)] = g.known[h][late] + off
    n = len(old.rows)

    def wide(x, none):
        out = np.full((n, len(names)), none, dtype=x.dtype)
        out[:, : x.shape[1]] = x
        return out
    grid = ft.Grid(None, SimpleNamespace(times=pd.date_range(
        vt.tables.START["spot"] + vt.HOUR, periods=total, freq="h")), None,
        np.r_[old.rows, g.rows[k] + off], np.vstack([wide(old.use, False), g.use[k]]), None, None,
        np.vstack([wide(old.vol, np.nan), g.vol[k]]).astype(np.float32), None, known=known)
    x = np.concatenate([a.x, whole.x[on]])
    a.x = whole.x = None
    t = ft.Table(x, a.names, a.groups, np.r_[a.m, whole.m[on] - k[0] + n], np.r_[a.i, whole.i[on]],
                 {h: np.r_[a.y[h], y_new[h][on]] for h in ft.HOURS})
    if a.names != whole.names:
        raise RuntimeError("the two worlds have other inputs")
    return Inputs(grid, t, names, checked), days


def tape_of(p: Inputs, days: np.ndarray, file: Path, device) -> leak.FileTape:
    """``models.Tape`` on the prepared channels."""
    g, t, s = p.g, p.t, md.M["M2"]
    tape = leak.FileTape(g, t, device, bars=False)
    tape.hours, tape.days = np.load(file, mmap_mode="r"), tape._put(days, s["days"])
    first = max(int(g.rows[0]) + 1 - s["hours"], 0)
    tape.hour = torch.from_numpy(g.rows[t.m] - first + s["hours"]).to(device)
    tape.day = torch.from_numpy(g.day[t.m] + s["days"]).to(device)
    tape.coin = torch.from_numpy(t.i).to(device)
    tape.vol = torch.from_numpy(g.vol[t.m, t.i].astype(np.float32)).to(device)
    tape.back = {k: torch.arange(k - 1, -1, -1, device=device) for k in (s["hours"], s["days"])}
    return tape


# --------------------------------------------------------------------------------------- fits
class Shelf:
    """Finished fits by name: forecasts and the setting, never a loss."""

    def __init__(self, folder: Path):
        self.folder, self.log = folder, []
        folder.mkdir(parents=True, exist_ok=True)

    def keep(self, name: str, make) -> dict:
        path, began = self.folder / f"{name}.npz", time.time()
        if path.exists():
            x = np.load(path)
            got = {"z": x["z"], "setting": json.loads(str(x["setting"]))}
            self.log.append({"fit": name, "found": True, "seconds": 0.0})
            return got
        got = make()
        got["setting"] = clean(got["setting"])
        part = path.with_suffix(".part.npz")
        np.savez(part, z=got["z"], setting=json.dumps(got["setting"]))
        part.replace(path)
        self.log.append({"fit": name, "found": False, "seconds": round(time.time() - began, 1)})
        return got


def clean(setting: dict) -> dict:
    """A setting without the loss by which it was chosen."""
    return {k: v for k, v in setting.items() if k != "loss"}


def january(p: Inputs, days: np.ndarray, tape_file: Path, years: list[int], shelf: Shelf, say,
            seeds: int = 5, device=None, network: bool = True) -> dict[str, np.ndarray]:
    """Forecasts for 168 hours of every decision of ``years`` by the fits of their Januaries: model
    -> rows of the table (NaN elsewhere). First ridge and trees, then the network."""
    g, t, window = p.g, p.t, wk.Window(p.g, p.t)
    out = {m: np.full(len(t.m), np.nan, dtype=np.float32) for m in MODELS}
    year_of, spans = g.times.year.to_numpy(), {}
    for year in years:
        first = int(g.rows[np.argmax(year_of == year)])
        early, late, _ = window.split(first)
        spans[year] = first, early, late, window.seen(first), np.flatnonzero(year_of[t.m] == year)
    y = t.y[ft.HOURS[C168]]
    for year, (_, early, late, seen, rows) in spans.items():
        own = np.flatnonzero(seen[:, C168])
        parts = [np.flatnonzero(x[:, C168]) for x in (early, late)]
        for model, choose, fit in (("M0", md.choose_ridge, lambda x, y, s: md.fit_ridge(
                x, y, s["penalty"])), ("M1", md.choose_trees, md.fit_trees)):
            def make(choose=choose, fit=fit, own=own, parts=parts, rows=rows):
                chosen = clean(choose(t.x, y, *parts))
                return {"z": fit(t.x[own], y[own], chosen)(t.x[rows]).astype(np.float32),
                        "setting": chosen}
            out[model][rows] = shelf.keep(f"{year}_{model}", make)["z"]
            gc.collect()
            say(f"January {year}, {model}: {len(own)} rows seen, {len(rows)} forecasts, "
                f"{shelf.log[-1]['seconds']:.0f} s{' (found)' if shelf.log[-1]['found'] else ''}")
    if not network:
        return out
    device = device or md.pick_device(None)
    if device.type == "mps":                                  # it drops its reserves at this size
        torch.mps.set_per_process_memory_fraction(
            CHIP_GB * 1e9 / torch.mps.recommended_max_memory())
    tape = tape_of(p, days, tape_file, device)
    t.x = None                                                # it lies on the device now
    gc.collect()
    for year, (_, early, late, seen, rows) in spans.items():
        own, every = np.flatnonzero(seen.any(axis=1)), []

        def choose(early=early, late=late):
            return {"z": np.zeros(0, np.float32), "setting": md.choose_net(
                "M2", tape, t.m, np.flatnonzero(early.any(axis=1)), early,
                np.flatnonzero(late.any(axis=1)), late)}
        with leak.thrifty_fits():
            setting = shelf.keep(f"{year}_M2_choice", choose)["setting"]
            say(f"January {year}, M2: chosen, {shelf.log[-1]['seconds']:.0f} s")
            for seed in range(1, seeds + 1):
                def make(seed=seed, own=own, seen=seen, setting=setting, rows=rows):
                    net = md.fit_net("M2", tape, t.m, own, seen, setting, seed)
                    return {"z": md.predict("M2", net.net, tape, rows)[:, C168], "setting": setting}
                every.append(shelf.keep(f"{year}_M2_s{seed}", make)["z"])
                say(f"January {year}, M2 seed {seed}: {len(own)} rows seen, {len(rows)} forecasts,"
                    f" {shelf.log[-1]['seconds']:.0f} s"
                    f"{' (found)' if shelf.log[-1]['found'] else ''}")
        out["M2"][rows] = np.mean(every, axis=0)
    tape.hours = None
    return out


# ----------------------------------------------------------------------------- the forecast file
def store(p: Inputs, z: dict[str, np.ndarray], split: pd.Timestamp, path: Path) -> dict:
    """All decisions from ``split`` on; the hash and what is in it."""
    first = int(p.g.times.searchsorted(split))
    on = p.t.m >= first
    if any(not np.isfinite(z[m][on]).all() for m in MODELS):
        raise RuntimeError("the set of forecasts is not complete")
    part = path.with_suffix(".part.npz")
    np.savez(part, times=p.g.times[first:].to_numpy(), names=np.array(p.names, dtype=str),
             m=p.t.m[on] - first, i=p.t.i[on], **{m: z[m][on] for m in MODELS})
    part.replace(path)
    return {"sha256": digest(path), "decisions": len(p.g.times) - first, "rows": int(on.sum()),
            "coins": len(p.names)}


def digest(path: Path) -> str:
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


# --------------------------------------------------------------------------------- the proof
def prove(scratch: Path, say) -> dict:
    """January 2024 against the stored fits. Forecasts against forecasts, no outcome."""
    split, limit = pd.Timestamp("2024-01-01"), st.LAST
    names = [str(x) for x in np.load(st.store() / st.config()["forecasts"])["names"]]
    j = vt.from_stored(split, limit, split - RUN_UP)
    file, out = scratch / "tape.npy", {}
    with unlocked(limit):
        p, days = inputs(j, names, names, np.arange(len(j.coins["um"])), "2024-12-31", file, say)
    out["inputs"] = p.checked
    del j
    gc.collect()
    shelf = scratch / "proof"
    z = january(p, days, file, [2024], Shelf(shelf), say, network=False)
    rows = np.flatnonzero(np.isfinite(z["M0"]))
    first, last = int(p.g.rows[p.t.m[rows[0]]]), 65035
    for model in ("M0", "M1"):
        was = leak.stored(f"fit_{model}_168_{first}_{last}_j")
        gap = np.abs(z[model][rows] - was["z"].numpy())
        out[model] = {"forecasts": len(rows), "not_equal": int((gap > 0).sum()),
                      "largest_difference": float(gap.max()), "same_setting": clean(
                          was["setting"]) == json.loads(str(np.load(shelf / f"2024_{model}.npz")[
                              "setting"]))}
    device = md.pick_device(None)
    if device.type == "mps":
        torch.mps.set_per_process_memory_fraction(
            leak.CHIP_GB * 1e9 / torch.mps.recommended_max_memory())
    tape = tape_of(p, days, file, device)
    p.t.x = None
    gc.collect()
    out["M2"] = {}
    for seed in range(1, 6):
        was = leak.stored(f"fit_M2_s{seed}_{first}_{last}_j")
        net = md.make_net("M2", tape.columns).to(tape.where)
        net.load_state_dict(was["state"])
        got = md.predict("M2", net, tape, rows)
        out["M2"][seed] = float(np.abs(got - was["z"].numpy()).max())
    tape.hours = None
    file.unlink()
    for x in shelf.glob("*"):
        x.unlink()
    shelf.rmdir()
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--prove", action="store_true", required=True)
    ap.add_argument("--scratch", type=Path, required=True)
    a, began = ap.parse_args(), time.time()
    st.quiet()
    leak.guard()

    def say(text):
        now, most = st.memory()
        print(f"{time.time() - began:5.0f} s  {now:.2f} GB (most {most:.2f})  {text}", flush=True)
    print(json.dumps(prove(a.scratch, say), indent=1))
    say("done")


if __name__ == "__main__":
    st.give_memory_back()
    main()
