"""Finishes the real run of crypto_models that stopped on 27 December 2026 at 11:48.

What happened. All 453 fits, the 35 tests, the search and the 24 cluster tests were done and stored.
Nothing of the search was confirmed, so the table of books held models alone and had no column
``book_holds`` (only the book of a find brings it). ``pipeline.finds_that_pass`` asked for that
column and stopped with a KeyError.

Ways to finish, weighed before anything was touched:

1. This script. Files of the test stay byte for byte what the noise check saw (code state
   7eb950ff3371). In memory, and only here, ``finds_that_pass`` is wrapped: without a confirmed find
   it answers "none pass", and in every other case the frozen function answers. The frozen
   ``run_models --stage run`` then runs from the start with all its gates, takes the 453 fits from
   the shelf and does the statistics again (they are seeded).
2. A guard inside ``pipeline.py``. It changes the code state, the gate refuses, and the noise check
   of about 30 hours would have to be made again. Not needed.
3. ``everything(every=True)``, which never calls the function. It would build books for finds that
   were not confirmed and write other files. Not what the plan says.
4. A second script with only the last steps. It would copy frozen code, and each copy could differ.

Memory. In one process the frozen run needs more than 15 GB at the search (12 were allowed on the
day). So the search (``pipeline.discover``, with its clusters) and the average charts of the
clusters are made first, by the frozen functions, in a process of their own. The rest is handed
what they returned, and does without the raw bars on the graphics chip: no network is fitted.

The six files the stopped run had stored are the check on real data: they must come out the same.

    export QUANTDESK_STORE=<main checkout>/data/store
    python scripts/nl/tests_crypto_models_finish/finish.py --prove <folder>  # made-up markets
    python scripts/nl/tests_crypto_models_finish/finish.py --search          # real: the search
    python scripts/nl/tests_crypto_models_finish/finish.py --run             # real: all the rest
"""

from __future__ import annotations

import argparse
import contextlib
import gc
import hashlib
import json
import os
import pickle
import shutil
import subprocess
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

for _k in ("OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_k, "4")                            # as run_models does, before numpy

CHECKED = "7eb950ff3371"                                       # the code the noise check passed
FITS = 453
GUARD = ('    if "book_holds" not in books:                          # nothing was confirmed\n'
         "        return []\n")


def guarded(frozen):
    """The frozen function, and "none" where no feature or cluster has a row at all."""
    def finds_that_pass(books):
        if "book_holds" in books:
            return frozen(books)
        if books["kind"].isin(["feature", "cluster"]).any():
            raise RuntimeError("a confirmed find without its book: this is another fault")
        return []
    return finds_that_pass


def like(g) -> str:
    """A code of the decisions, coins and eligibility a table of features belongs to."""
    h = hashlib.sha256(g.rows.tobytes() + g.use.tobytes() + " ".join(g.b.names).encode())
    return h.hexdigest()


def lighter(w) -> None:
    """Lets go of what was computed on the way (it is made again when asked for) and of the tables
    of trades by size, which no code of this test names."""
    for b in w.markets():
        b._cache.clear()
        for k in ("net", "vol", "net10", "vol10", "net100", "vol100", "depth", "near"):
            b.more.pop(k, None)
    gc.collect()


def search_first(w, draws: int, shelf_at: tuple, folder: Path, device=None) -> None:
    """The search, the clusters and their charts, by the frozen functions, kept in ``folder``.
    ``shelf_at``: folder and data code of the shelf with the finished fits."""
    from tests_crypto_models import features as ft
    from tests_crypto_models import library, pipeline
    from tests_crypto_models import walk as wk

    folder.mkdir(parents=True, exist_ok=True)
    looked = pipeline.screen(w, draws)                         # before the raw bars take memory
    g = ft.make_grid(w)
    features, t = library.build(g), ft.build(g)
    lighter(w)
    shelf = wk.Shelf(*shelf_at)
    # the network of January, seed 1, whose inner numbers are grouped, comes from the shelf
    walk = wk.Walk(g, t, shelf, which=("M2",), schedules=("yearly",), seeds=1, device=device,
                   talk=False)
    fits = pipeline.Fits(g, t, walk, walk.run(), {}, None)
    if shelf.made:
        raise SystemExit("a fit was missing on the shelf")
    old = pipeline.screen, library.build
    pipeline.screen, library.build = (lambda *_: looked), (lambda _: features)
    try:
        found = pipeline.discover(w, g, draws, fits)
    finally:
        pipeline.screen, library.build = old
    charts = None if found.clusters is None else pipeline.cluster_charts(fits, found.clusters)
    (folder / "search.pkl").write_bytes(pickle.dumps(
        {"like": like(g), "draws": draws, "found": found, "charts": charts}))


class NoTape:
    """Stands where the raw bars would be. Whoever asks it for anything gets an error."""

    def __init__(self, *_):
        pass


@contextlib.contextmanager
def finishing(folder: Path):
    """The frozen pipeline with the guard, and with what :func:`search_first` kept."""
    from tests_crypto_models import models, pipeline

    kept = pickle.loads((folder / "search.pkl").read_bytes())
    old = pipeline.finds_that_pass, pipeline.discover, pipeline.cluster_charts, models.Tape

    def discover(w, g, draws, fits=None):
        if draws != kept["draws"] or like(g) != kept["like"]:
            raise RuntimeError("the search was made on something else")
        return kept["found"]
    pipeline.finds_that_pass, pipeline.discover = guarded(old[0]), discover
    pipeline.cluster_charts, models.Tape = (lambda fits, c: kept["charts"]), NoTape
    try:
        yield
    finally:
        pipeline.finds_that_pass, pipeline.discover, pipeline.cluster_charts, models.Tape = old


def sums(folder: Path) -> dict[str, str]:
    """Content of every file. Archives by their arrays, since a zip carries the time of writing, and
    to nine decimals: k-means on several threads repeats only up to the last bit (4e-16)."""
    import numpy as np

    out = {}
    for p in sorted(folder.glob("*")):
        if p.suffix == ".npz":
            h, z = hashlib.sha256(), np.load(p)
            for k in sorted(z.files):
                x = z[k] if z[k].dtype.kind != "f" else np.round(z[k], 9) + 0.0
                h.update(k.encode() + str(z[k].dtype).encode() + x.tobytes())
            out[p.name] = h.hexdigest()
        elif p.is_file():
            out[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


# ------------------------------------------------------------------------------ made-up markets
def one(folder: Path, name: str, effect: float, seed: int) -> None:
    """One run of ``everything`` on a small made-up market, as ``run_models --check`` makes it, but
    with ``every`` off as in the real run. ``name``: frozen, finish (guard in memory)."""
    import numpy as np
    from tests_crypto_models import made_up, pipeline, run_models

    more = {"minutes": 60, "effects": {"strength": effect}} if effect else {}

    def market():
        return made_up.world(seed, coins=110, start="2021-01-01", end="2022-12-31", **more)
    with run_models.small(**run_models.years("2021-04-01", "2022-01-01", "2022-12-31")), \
            np.errstate(all="ignore"):
        how = contextlib.nullcontext()
        if name == "finish":
            search_first(market(), 200, (folder / "finish_store" / "fits", "proof"),
                         folder / "parts", "cpu")
            how = finishing(folder / "parts")
        with how:
            got = pipeline.everything(market(), folder / name, folder / f"{name}_store", "proof",
                                      200, seeds=2, device="cpu", say=lambda *_: None)
    paths = got.pop("paths")
    got["paths"] = {k: hashlib.sha256(np.asarray(p.net()).tobytes()).hexdigest()
                    for k, p in paths.items()}
    (folder / f"{name}.pkl").write_bytes(pickle.dumps(got))
    (folder / f"{name}.json").write_text(json.dumps(run_models.plain(got), indent=1))


def call(root: Path, folder: Path, name: str, effect: float, seed: int) -> str:
    """The same in a process of its own. Returns the last line of an error, or nothing."""
    here = root / "scripts" / "nl" / "tests_crypto_models_finish" / "finish.py"
    r = subprocess.run([sys.executable, str(here), "--one", str(folder), name, str(effect),
                        str(seed)], capture_output=True, text=True, cwd=root)
    return "" if r.returncode == 0 else r.stderr.strip().splitlines()[-1]


def patched_copy(folder: Path) -> Path:
    """A copy of the code with the two lines inside ``pipeline.py``: what a repair would be."""
    to = folder / "patched"
    if to.exists():
        shutil.rmtree(to)
    skip = shutil.ignore_patterns("__pycache__", "*.pkl", ".claude")
    for part in ("scripts", "config", "quantdesk"):
        shutil.copytree(ROOT / part, to / part, ignore=skip)
    path = to / "scripts" / "nl" / "tests_crypto_models" / "pipeline.py"
    text, at = path.read_text(), '    own = books[books["kind"].isin(["feature", "cluster"])]\n'
    if text.count(at) != 1:
        raise SystemExit("pipeline.py is not the file this proof was written for")
    path.write_text(text.replace(at, GUARD + at))
    return to


def prove(folder: Path, seed: int) -> dict:
    """Frozen code, this script and a repaired copy on two made-up markets: one with a strong
    planted effect (finds are confirmed, the frozen code runs through) and one without any."""
    from tests_crypto_models.settings import code_state

    out, copy = {"code_state": code_state()[:12]}, patched_copy(folder)
    for case, effect in (("with finds", 0.02), ("without finds", 0.0)):
        own = folder / case.replace(" ", "_")
        if own.exists():
            shutil.rmtree(own)
        own.mkdir(parents=True)
        got = {"frozen": call(ROOT, own, "frozen", effect, seed)}
        for name, root in (("finish", ROOT), ("repaired", copy)):
            # as in the real case: the finished fits lie on the shelf
            shutil.copytree(own / "frozen_store" / "fits", own / f"{name}_store" / "fits")
            got[name] = call(root, own, name, effect, seed)
        files = {n: sums(own / n) | {f"store/{k}": v for k, v in sums(own / f"{n}_store").items()}
                 | {"returned": (own / f"{n}.json").read_text() if (own / f"{n}.json").exists()
                    else None} for n in got}
        a, b, c = (files[n] for n in ("frozen", "finish", "repaired"))
        confirmed = json.loads(b["returned"])["confirmed"] if b["returned"] else None
        out[case] = {
            "errors": got, "confirmed": confirmed, "files": sorted(b),
            "finish_equals_frozen": sorted(k for k in a if a[k] is not None and a[k] == b.get(k)),
            "differ_from_frozen": sorted(k for k in a if a[k] is not None and a[k] != b.get(k)),
            "only_in_finish": sorted(k for k in b if a.get(k) is None),
            "finish_equals_repaired_in_all": b == c}
    return out


# -------------------------------------------------------------------------------- the real run
def real(first: bool) -> None:
    from crypto_base import tables
    from crypto_base.settings import CONFIG as BASE
    from tests_crypto_models import run_models
    from tests_crypto_models.settings import code_state, fit_state

    from quantdesk import store

    if not code_state().startswith(CHECKED):
        raise SystemExit("the code is not the one the noise check passed")
    home = store.root() / "nl_results" / "crypto_models" / "run"
    if len(list((home / "fits").glob(f"{fit_state()[:10]}_*/*.pt"))) != FITS:
        raise SystemExit(f"not {FITS} fits on the shelf: nothing is fitted here")
    if first:
        warnings.filterwarnings("ignore", category=RuntimeWarning)       # as run_models does
        run_models.ready()
        data = BASE["data_version"].split("@")[-1]
        return search_first(tables.load(BASE["dev_end"]), BASE["stats"]["bootstrap_draws"],
                            (home / "fits", data), home / "finish")
    with finishing(home / "finish"):
        run_models.main(["--stage", "run"])
    if len(list((home / "fits").glob("*/*.pt"))) != FITS or not code_state().startswith(CHECKED):
        raise SystemExit("fits or code changed on the way")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--prove", type=Path)
    parser.add_argument("--seed", type=int, default=11)
    parser.add_argument("--one", nargs=4, metavar=("FOLDER", "NAME", "EFFECT", "SEED"))
    parser.add_argument("--search", action="store_true")
    parser.add_argument("--run", action="store_true")
    args = parser.parse_args()
    if args.one:
        folder, name, effect, seed = args.one
        one(Path(folder), name, float(effect), int(seed))
    elif args.prove:
        print(json.dumps(prove(args.prove.resolve(), args.seed), indent=1))
    elif args.search or args.run:
        real(args.search)
    else:
        parser.error("give --prove, --search or --run")


if __name__ == "__main__":
    main()
