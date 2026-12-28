"""The leak test of section 3: can a forecast of January 2024 have seen what came later?

    P="python scripts/research_center.py run -- <python> scripts/research/center/models/week_rank"
    $P/leak.py --build noisy      # (a), (b), (d) and the noisy half of (c)
    $P/leak.py --build clean      # the clean half of (c)
    <python> .../leak.py --judge  # yes or no

Every price, volume, spread, funding rate and positioning value from 8 January 2024, 00:00 on is
replaced by noise, for two weeks; what lies later is not opened at all, which is noise of the
hardest kind, since the stored forecasts it is compared with had it. The inputs, the raw bars and
the marks of what a fit may see are built again by the code of ``crypto_models``.

    a  ridge and trees of January 2024 (168 hours), choices and fits, give the stored forecasts of
       1 to 8 January, 00:00, at all six hours, exactly
    b  the stored networks of January 2024, five seeds, give theirs from the noisy inputs
    c  network seed 1, fitted again on noisy and on clean tables, agrees equally well with the
       stored one
    d  the last outcome that each of the three January fits may see is known 24 hours before its
       first decision, reckoned here a second time from the trades

No return, spread or figure of a ranking against later prices is made. The memory is kept small by
building the inputs year by year, by keeping the hourly bars of the network in a file, and by a
network that works out its inner values twice; the numbers are the same (tests a and b show it, and
test_week_rank_leak.py). A guard ends the program at 4 GB.
"""

from __future__ import annotations

import argparse
import contextlib
import gc
import json
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_k, "4")                            # as in the run that is checked

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import torch  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wr_inputs as wi  # noqa: E402
import wr_settings as st  # noqa: E402
from crypto_base import tables  # noqa: E402
from crypto_base.world import Bars, World  # noqa: E402
from tests_crypto_models import features as ft  # noqa: E402
from tests_crypto_models import models as md  # noqa: E402
from tests_crypto_models import walk as wk  # noqa: E402
from tests_crypto_models.search import correlation  # noqa: E402
from torch.utils.checkpoint import checkpoint  # noqa: E402

SHELF = "nl_results/crypto_models/run/fits/a6a8ae4c58_4284c263"
WEEKS_OF_NOISE = 2
WARM = 40                                    # days in front of a piece of bars: medians take 30
C168 = 2                                     # column of the 168 hours
MOST_GB = 4.0
CHIP_GB = 2.9                                # what the graphics chip may take of it


def guard(most: float = MOST_GB) -> None:
    def watch():
        while True:
            now, _ = st.memory()
            if now > most:
                print(f"stopped: {now:.2f} GB, the limit is {most}", flush=True)
                os._exit(3)
            time.sleep(0.05)
    threading.Thread(target=watch, daemon=True).start()


# ---------------------------------------------------------------------------- the lean world
class Quarters:
    """The two 5-minute tables that the inputs read, noisy from row ``first`` on."""

    def __init__(self, names: list, first: int | None):
        own = tables.fine_coins("spot")
        at = {n: i for i, n in enumerate(names)}
        self.at = np.array([i for i, n in enumerate(own) if n in at], dtype=int)
        self.cols = np.array([at[own[i]] for i in self.at], dtype=int)
        self.first = first
        self.tables = {k: np.load(wi.folder() / "spot_5" / f"{k}.npy", mmap_mode="r")
                       for k in ("buy", "quote")}

    def load(self, a: int, b: int) -> dict:
        out = {k: np.array(v[self.at, a:b]).T for k, v in self.tables.items()}
        if self.first is not None and b > self.first:
            s = max(self.first - a, 0)
            for v in out.values():
                v[s:] = np.random.default_rng(a).random(v[s:].shape) * 1000
        return out


def noisy(x: np.ndarray, first: int, rng, money: bool) -> None:
    """Rows from ``first`` on: scaled at random, a tenth of them gone; rates (``money`` False) are
    drawn anew."""
    part = x[first:]
    if money:
        part *= np.exp(rng.normal(0, 1, part.shape)).astype(part.dtype)
        part[rng.random(part.shape) < 0.1] = np.nan if np.isnan(x[:first]).any() else 0
    else:
        part[:] = rng.normal(0, 1e-3, part.shape)


def lean_world(names: list, cut: pd.Timestamp, noise: bool) -> World:
    """The tables up to two weeks after ``cut``, only those that the inputs read."""
    table = tables.coin_table()
    assets = sorted(table["asset"].unique())
    codes, rng = {a: i for i, a in enumerate(assets)}, np.random.default_rng(1)
    stop, out = cut + pd.Timedelta(weeks=WEEKS_OF_NOISE), {}
    for market in ("spot", "um"):
        c = wi.coins(market)
        rows = pd.Series(np.arange(len(c)), c["coin"])[names].to_numpy() if market == "spot" else \
            np.arange(len(c))
        times = tables.grid(market, 60)
        n = int(times.searchsorted(stop, side="right"))
        first = int(times.searchsorted(cut, side="right"))

        def cut_out(name, market=market, n=n, rows=rows, first=first):
            x = np.ascontiguousarray(wi.table(market, name)[:, :n][rows].T)
            if noise:
                noisy(x, first, rng, name != "funding")
            return x
        want = ("open", "high", "low", "close", "quote", "buy", "trades", "hs")
        have = {k: cut_out(k) for k in want if market == "spot" or k not in ("open", "high", "low")}
        empty = np.broadcast_to(np.float32(np.nan), have["close"].shape)
        have |= {k: empty for k in want if k not in have}     # of a perpetual only closes are read
        b = Bars(market, 60, times[:n], list(c["coin"].iloc[rows]),
                 np.array([codes[a] for a in c["asset"].iloc[rows]]), **have,
                 funding=cut_out("funding") if market == "um" else None)
        if market == "spot":
            still = np.load(wi.folder() / "spot_5" / "still.npy", mmap_mode="r")
            b.outage = np.array(still[:12 * n]).reshape(-1, 12).any(axis=1)
        else:
            fine = tables.fine_coins("um")
            at = {x: i for i, x in enumerate(b.names)}
            own = np.array([i for i, x in enumerate(fine) if x in at], dtype=int)
            for k in ("oi", "ls_all", "ls_top"):
                x = np.full(have["close"].shape, np.nan, dtype=np.float32)
                t = np.load(wi.folder() / "um_5" / f"{k}.npy", mmap_mode="r")
                x[:, [at[fine[i]] for i in own]] = np.array(t[:, 11:12 * n:12])[own].T
                if noise:
                    noisy(x, first, rng, True)
                b.more[k] = x
        out[market] = b
    w = World(out["spot"], out["um"], assets, made_up=False)
    first = int(w.spot.times.searchsorted(cut, side="right"))
    w.fine_spot = Quarters(names, 12 * first if noise else None)
    return w


# -------------------------------------------------------------------- inputs, year by year
def part_of(g: ft.Grid, k: np.ndarray) -> ft.Grid:
    """The grid of some decisions."""
    return ft.Grid(g.w, g.b, g.u, g.rows[k], g.use[k], g.cls[k], g.beta[k], g.vol[k], g.hs[k],
                   e1={h: x[k] for h, x in g.e1.items()},
                   known={h: x[k] for h, x in g.known.items()})


class Until:
    """A source of 5-minute bars that is not read beyond the hours a piece needs."""

    def __init__(self, src, stop: int):
        self.src, self.stop, self.cols = src, stop, src.cols

    def load(self, a: int, b: int) -> dict:
        if a >= self.stop:
            return {k: np.zeros((b - a, len(self.cols)), np.float32) for k in ("buy", "quote")}
        return self.src.load(a, b)


def build(g: ft.Grid, size: int = 2190) -> ft.Table:
    """``features.build`` in pieces of ``size`` decisions. No input of a decision looks at another
    decision, so the pieces put together are the whole."""
    parts, src = [], g.w.fine_spot
    for a in range(0, len(g.rows), size):
        k = np.arange(a, min(a + size, len(g.rows)))
        g.w.fine_spot = None if src is None else Until(src, 12 * (int(g.rows[k[-1]]) + 1))
        t = ft.build(part_of(g, k))
        t.m = t.m + a
        parts.append(t)
        gc.collect()
    g.w.fine_spot = src

    def join(xs):
        return np.concatenate(xs)
    x = np.empty((sum(len(p.m) for p in parts), len(parts[0].names)), dtype=np.float32)
    at = 0
    for p in parts:
        x[at:at + len(p.m)], at, p.x = p.x, at + len(p.m), None
    return ft.Table(x, parts[0].names, parts[0].groups, join([p.m for p in parts]),
                    join([p.i for p in parts]), {h: join([p.y[h] for p in parts])
                                                 for h in parts[0].y})


def stretch(g: ft.Grid, a: int, z: int, cols: np.ndarray) -> ft.Grid:
    """A grid without decisions on the bars ``a`` to ``z`` - 1 of the coins ``cols``."""
    def cut(b, a, z, keep):
        def x(v):
            return None if v is None else np.ascontiguousarray(v[a:z][:, keep])
        return Bars(b.market, 60, b.times[a:z], [b.names[i] for i in keep], b.asset[keep],
                    *(x(getattr(b, k)) for k in ("open", "high", "low", "close", "quote", "buy",
                                                 "trades", "hs")), funding=x(b.funding),
                    more={k: x(v) for k, v in b.more.items() if k == "oi"})
    late = int(g.w.spot.times.searchsorted(g.w.um.times[0]))
    um = cut(g.w.um, max(a - late, 0), max(z - late, 0), np.arange(g.w.um.n))
    w = World(cut(g.w.spot, a, z, cols), um if len(um.times) else None, g.w.assets, made_up=False)
    return ft.Grid(w, w.spot, None, None, None, None, None, None, None)


class FileTape(md.Tape):
    """``models.Tape`` whose hourly bars lie in a file. The bars of a batch are copied from it
    unchanged; every calculation is the one of ``models.Tape``."""

    def _window(self, table, row, coin, n: int, unit, a_bar: float) -> torch.Tensor:
        if isinstance(table, np.ndarray):
            r = row.cpu().numpy() - np.arange(n - 1, -1, -1)[:, None]            # bars x batch
            table = torch.from_numpy(table[r, coin.cpu().numpy()]).to(self.where)
            row, coin = torch.full_like(row, n - 1), torch.arange(len(row), device=self.where)
        return super()._window(table, row, coin, n, unit, a_bar)


def lean_tape(g: ft.Grid, t: ft.Table, device, file: Path, days: int = 180) -> FileTape:
    """The tape with the hourly bars made in pieces of ``days`` (each with ``WARM`` days in front
    for its medians) and written to ``file``."""
    s, pad = md.M["M2"], md.M["M2"]["hours"]
    cols = np.flatnonzero(g.use.any(axis=0))
    first, n = max(int(g.rows[0]) + 1 - pad, 0), len(g.b.times)
    tape = FileTape(g, t, device, bars=False)
    hours = np.lib.format.open_memmap(file, mode="w+", dtype=np.float32, shape=(
        pad + n - first, len(cols), len(md.CHANNELS)))
    hours[:pad, :, 1:4] = np.nan
    for a in range(first, n, 24 * days):
        z, front = min(a + 24 * days, n), max(a // 24 - WARM, 0) * 24
        own = stretch(g, front, z, cols)
        bars = md._bar_channels(own, own.b, np.arange(z - front), False)[a - front:]
        hours[pad + a - first:pad + z - first] = bars
        hours.flush()
        del own, bars
        gc.collect()
    del hours
    tape.hours = np.load(file, mmap_mode="r")
    d = g.w.days_of(g.b)
    daily = md._bar_channels(g, d, np.arange(len(d.times)) * 24 + 23, True)
    tape.days = tape._put(daily[:, cols], s["days"])
    # from here on as in models.Tape
    at = np.full(g.use.shape[1], -1)
    at[cols] = np.arange(len(cols))
    tape.hour = torch.from_numpy(g.rows[t.m] - first + pad).to(device)
    tape.day = torch.from_numpy(g.day[t.m] + s["days"]).to(device)
    tape.coin = torch.from_numpy(at[t.i]).to(device)
    tape.vol = torch.from_numpy(g.vol[t.m, t.i].astype(np.float32)).to(device)
    tape.back = {k: torch.arange(k - 1, -1, -1, device=device) for k in (pad, s["days"])}
    return tape


# --------------------------------------------------------------- a fit with a third of the memory
def thrifty(net):
    """The same network, but each block forgets its inner values and works them out again when the
    slopes are taken, with the same random numbers and without counting the batch twice in its
    running means. The weights come out the same to the last bit (test_week_rank_leak.py)."""
    def wrap(block):
        plain, norms = block.forward, [m for m in block.modules()
                                       if isinstance(m, torch.nn.BatchNorm1d)]

        def forward(x):
            if not block.training:
                return plain(x)
            chip = torch.mps if x.device.type == "mps" else torch
            first = []

            def once(v):
                if not first:
                    first.append(chip.get_rng_state())
                    return plain(v)
                now, keep = chip.get_rng_state(), [m.momentum for m in norms]
                chip.set_rng_state(first[0])
                for m in norms:
                    m.momentum = 0.0
                try:
                    return plain(v)
                finally:
                    chip.set_rng_state(now)
                    for m, k in zip(norms, keep, strict=True):
                        m.momentum = k
            return checkpoint(once, x, use_reentrant=False, preserve_rng_state=False)
        block.forward = forward
    for part in (net.hours, net.days):
        for block in part.body:
            wrap(block)
    return net


@contextlib.contextmanager
def thrifty_fits(nudge: float = 0.0):
    """Networks made inside are thrifty; nothing in ``crypto_models`` is changed for good.
    ``nudge``: the first weights are moved by this share, as rounding would."""
    make = md.make_net

    def new(kind, columns):
        net, own = thrifty(make(kind, columns)), torch.Generator().manual_seed(0)
        if nudge:
            with torch.no_grad():
                for p in net.parameters():
                    p.mul_(1 + nudge * torch.randn(p.shape, generator=own))
        return net
    md.make_net = new
    try:
        yield
    finally:
        md.make_net = make


# ------------------------------------------------------------------------ what a fit may see
def known_again(b: Bars, rows: np.ndarray, coins: np.ndarray, hours: int) -> np.ndarray:
    """Row at whose end the outcome of each (decision, coin) is known, from the trades: the first
    trade from the due bar on; if none comes for five days, the end of these five days."""
    due = rows + ft.EXIT + hours
    n = len(b.times)
    at = np.where(b.traded, np.arange(n, dtype=np.int32)[:, None], np.int32(10**7))
    nxt = np.minimum.accumulate(at[::-1], axis=0)[::-1]
    got = np.full(len(rows), 10**7)
    ok = due < n
    got[ok] = nxt[due[ok], coins[ok]]
    return np.where(got - due > ft.OVER, due + ft.OVER, got)


def last_known(g: ft.Grid, t: ft.Table, window: wk.Window) -> dict:
    """For each January: hours between the last outcome the fit may see and its first decision."""
    out = {}
    for year in (2022, 2023, 2024):
        first = int(g.rows[g.times.get_indexer([pd.Timestamp(year, 1, 1)])[0]])
        seen = window.seen(first)
        for c, h in enumerate(ft.HOURS):
            k = np.flatnonzero(seen[:, c])
            last = known_again(g.b, g.rows[t.m[k]], t.i[k], h).max()
            out[f"{year}, {h} hours"] = {"rows": len(k), "hours_before": int(first - last)}
    return out


# --------------------------------------------------------------------------------- the two builds
def stored(name: str) -> dict:
    return torch.load(st.store() / SHELF / f"{name}.pt", weights_only=True)


def one_build(noise: bool, out: Path, scratch: Path, say, only_refit: bool = False,
              rounding: bool = False) -> None:
    """``only_refit``: (c) alone, into the file that holds the others. ``scratch``: for the hourly
    bars, 0.6 GB, deleted at the end. ``rounding``: fits once more from weights moved by a ten
    millionth, to see how far the rounding of the graphics chip carries."""
    cfg = st.config()
    c = cfg["leak_test"]
    cut, january = pd.Timestamp(c["noise_from"]), pd.Timestamp(c["january"])
    names = [str(x) for x in np.load(st.store() / cfg["forecasts"])["names"]]
    path = out / f"{'noisy' if noise else 'clean'}.json"
    res = json.loads(path.read_text()) if only_refit and path.exists() else {}
    res |= {"noise": noise, "cut": str(cut)}
    w = lean_world(names, cut, noise)
    say(f"tables, {len(w.spot.times)} hours of spot, up to {w.spot.times[-1]}")
    g = ft.make_grid(w, end=cut)
    g.f, g.eb, g.e_vol = {}, {}, {}
    say(f"{len(g.rows)} decisions")
    t = build(g)
    window = wk.Window(g, t)
    a = int(g.times.get_indexer([january])[0])
    rows = np.flatnonzero((t.m >= a) & (g.times[t.m] <= cut))
    first = int(g.rows[a])
    end = 65035                                               # last decision of 2024 in the shelf
    res |= {"rows": len(t.m), "forecasts": len(rows), "hours": sorted(
        {int(x) for x in g.times[t.m[rows]].hour})}
    say(f"inputs, {t.x.shape}")
    if noise and not only_refit:
        res["known"] = last_known(g, t, window)
        for model, choose, fit in (("M0", md.choose_ridge, lambda x, y, s: md.fit_ridge(
                x, y, s["penalty"])), ("M1", md.choose_trees, md.fit_trees)):
            old = stored(f"fit_{model}_168_{first}_{end}_j")
            early, late, _ = window.split(first)
            y = t.y[168]
            chosen = choose(t.x, y, np.flatnonzero(early[:, C168]), np.flatnonzero(late[:, C168]))
            own = np.flatnonzero(window.seen(first)[:, C168])
            z = fit(t.x[own], y[own], chosen)(t.x[rows]).astype(np.float32)
            was = old["z"].numpy()[:len(rows)]
            res[model] = {"same_choice": chosen == old["setting"], "rows": len(own),
                          "rows_stored": int(old["n"]), "largest_difference": float(
                              np.abs(z - was).max()), "size": float(np.abs(was).mean())}
            say(f"{model}: {res[model]}")
    seen, moment, coin, times = window.seen(first), t.m, t.i, g.times
    g.e1 = {}
    device = md.pick_device(None)
    if device.type == "mps":                                  # it drops its reserves at this size
        torch.mps.set_per_process_memory_fraction(
            CHIP_GB * 1e9 / torch.mps.recommended_max_memory())
    scratch.mkdir(parents=True, exist_ok=True)
    file = scratch / f"hours_{'noisy' if noise else 'clean'}_{os.getpid()}.npy"
    tape = lean_tape(g, t, device, file)
    del g, w, window, t
    gc.collect()
    say(f"tape on {tape.where}")
    if noise and not only_refit:
        res["M2"] = {}
        for seed in range(1, 6):
            old = stored(f"fit_M2_s{seed}_{first}_{end}_j")
            net = md.make_net("M2", tape.columns).to(tape.where)
            net.load_state_dict(old["state"])
            z = md.predict("M2", net, tape, rows)
            res["M2"][seed] = float(np.abs(z - old["z"].numpy()[:len(rows)]).max())
        say(f"stored networks, largest differences {res['M2']}")
        torch.mps.empty_cache()

    def keep():
        res.update(memory_gb=max(st.memory()[1], res.get("memory_gb", 0)),
                   first_decision=str(times[a]))
        out.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(res, indent=1, default=str) + "\n")
    keep()                                                    # (a), (b), (d) are safe
    seed = c["refit_seed"]
    old = stored(f"fit_M2_s{seed}_{first}_{end}_j")
    was = old["z"].numpy()[:len(rows), C168]

    def again(nudge=0.0):
        with thrifty_fits(nudge):
            own = np.flatnonzero(seen.any(axis=1))
            net = md.fit_net("M2", tape, moment, own, seen, old["setting"], seed)
        return md.predict("M2", net.net, tape, rows)[:, C168], len(own)
    z, n = again()
    res["refit"] = {"rank_correlation": agreement(z, was, moment[rows], coin[rows]), "rows": n,
                    "rows_stored": int(old["n"])}
    if rounding:                                              # beside the test: what rounding does
        x, _ = again(1e-7)
        res["refit"]["with_a_nudged_start"] = agreement(z, x, moment[rows], coin[rows])
    keep()
    tape.hours = None
    file.unlink()
    say(f"network seed {seed} fitted again: {res['refit']}")


def agreement(a: np.ndarray, b: np.ndarray, m: np.ndarray, i: np.ndarray) -> float:
    """Mean over the decisions of the rank correlation of two forecasts."""
    shape = (m.max() - m.min() + 1, i.max() + 1)
    x, y = np.full(shape, np.nan), np.full(shape, np.nan)
    x[m - m.min(), i], y[m - m.min(), i] = a, b
    return float(np.nanmean(correlation(x, y, np.isfinite(x))))


def judge(noise: dict, clean: dict, cfg: dict) -> dict:
    """The four answers. One no: nothing is frozen."""
    c, gap = cfg["leak_test"], int(wk.W["gap_hours"])
    a = all(noise[m]["same_choice"] and noise[m]["rows"] == noise[m]["rows_stored"]
            and noise[m]["largest_difference"] == 0 for m in ("M0", "M1"))
    b = len(noise["M2"]) == 5 and max(noise["M2"].values()) <= c["network_largest_difference"]
    r = [x["refit"]["rank_correlation"] for x in (noise, clean)]
    d = min(x["hours_before"] for x in noise["known"].values()) >= gap
    a = a and noise["hours"] == cfg["hours"]
    got = {"a: ridge and trees give the stored forecasts exactly": a,
           "b: the stored networks give theirs": b,
           "c: the network fitted again agrees equally well": bool(
               abs(r[0] - r[1]) <= c["refit_rank_gap"]),
           f"d: every outcome is known {gap} hours before": d}
    return got | {"passed": all(got.values())}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument("--build", choices=("noisy", "clean"))
    what.add_argument("--judge", action="store_true")
    ap.add_argument("--scratch", type=Path, default=Path(tempfile.gettempdir()))
    ap.add_argument("--only-refit", action="store_true", help="(c) alone")
    ap.add_argument("--rounding", action="store_true", help="and what rounding does to a fit")
    a = ap.parse_args()
    st.quiet()
    cfg, began = st.config(), time.time()
    out = st.store() / cfg["out"] / "leak"
    if a.judge:
        got = [json.loads((out / f"{k}.json").read_text()) for k in ("noisy", "clean")]
        print(json.dumps(judge(*got, cfg), indent=1))
        return
    guard()

    def say(text):
        now, most = st.memory()
        print(f"{time.time() - began:5.0f} s  {now:.2f} GB (most {most:.2f})  {text}", flush=True)
    one_build(a.build == "noisy", out, a.scratch, say, a.only_refit,
              a.rounding)


if __name__ == "__main__":
    st.give_memory_back()
    main()
