"""Run crypto_models (plan: docs/research/next-level/prereg/crypto_models.md).

    export QUANTDESK_STORE=<main checkout>/data/store
    PY=<python>; RUN=scripts/nl/tests_crypto_models/run_models.py
    $PY $RUN --check               # small made-up market, tiny models, every step, temporary folder
    $PY $RUN --time                # made-up market of the real size: seconds of each part, hours
    $PY $RUN --stage coverage      # real data: counts of rows only, no return is computed
    $PY $RUN --stage calibrate --only cheap_none   # first: 40 panels, and the margins from them
    $PY $RUN --stage calibrate --only networks     # then: 10 panels of networks
    $PY $RUN --stage calibrate     # last: planted effects and the verdict (alone: all in turn)
    $PY $RUN --stage run           # frozen plan only; can be stopped, finished fits are kept

Statistics: docs/research/next-level/results/crypto_models/; fits, forecasts and clusters by coin:
the store, under nl_results/crypto_models/ (never committed). The tables come from the loader of the
shared base, which refuses every file dated 2025 or later before it is opened.
"""

from __future__ import annotations

import argparse
import contextlib
import copy
import json
import os
import resource
import sys
import tempfile
import time
import warnings
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
# before numpy and scikit-learn, which read it once
_CONFIG = yaml.safe_load((ROOT / "config" / "research" / "crypto_models.yaml").read_text())
for _k in ("OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_k, str(_CONFIG["threads"]))
for _p in (ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from crypto_base import tables  # noqa: E402
from crypto_base import world as wd  # noqa: E402
from crypto_base.settings import CONFIG as BASE  # noqa: E402
from crypto_base.settings import refuse_locked  # noqa: E402

from tests_crypto_models import calibrate, describe, evaluate, made_up, pipeline  # noqa: E402
from tests_crypto_models import features as ft  # noqa: E402
from tests_crypto_models import models as md  # noqa: E402
from tests_crypto_models import walk as wk  # noqa: E402
from tests_crypto_models.calibrate import plain  # noqa: E402
from tests_crypto_models.settings import (  # noqa: E402
    CONFIG,
    HOURS,
    ID,
    PARENT,
    code_state,
    open_points,
)

say = wk.say


def write(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(plain(obj), indent=1) + "\n")


def private() -> Path:
    from quantdesk import store

    return store.root() / "nl_results" / ID


def results(name: str = ID) -> Path:
    from bench import registry

    return registry.research_dir() / "results" / name


@contextlib.contextmanager
def small(**walk):
    """Tiny models and other years, for --check and the tests; the plan's values come back."""
    keep = copy.deepcopy(CONFIG)
    CONFIG["walk"].update(walk)
    m = CONFIG["models"]
    m["M1"].update(leaves=[4, 8], rows_a_leaf=[200], rounds=20, patience=5)
    m["M2"].update(width=8, blocks=2, embedding=16, hours=48, days=20, rates=[0.003], passes=2,
                   patience=1, batch=256)
    m["MF"].update(layers=2, units=32, rates=[0.003], passes=2, patience=1, batch=256)
    CONFIG["search"]["clusters"].update(number=12, windows=2000)
    try:
        yield
    finally:
        _back(CONFIG, keep)


def _back(now: dict, before: dict) -> None:
    for k in [k for k in now if k not in before]:
        del now[k]
    for k, v in before.items():
        if isinstance(v, dict) and isinstance(now.get(k), dict):
            _back(now[k], v)
        else:
            now[k] = v


def years(start: str, first_test: str, end: str) -> dict:
    """Other years for a small market: the search ends where the tests begin."""
    cut = str((pd.Timestamp(first_test) - pd.Timedelta(days=1)).date())
    s = CONFIG["search"]
    s.update(start=start, end=cut, judge_end=end)
    s["clusters"]["net_of"] = first_test
    return {"start": start, "first_test": first_test, "end": end}


# --------------------------------------------------------------------------------------- stages
def counts(w: wd.World) -> dict:
    """Numbers of decisions, coins and rows: nothing here is a return."""
    g = ft.make_grid(w)
    year = g.times.year.to_numpy()
    out = {"rows": int(g.use.sum()), "decisions": len(g.rows), "coins": int(
        g.use.any(axis=0).sum()), "problems": [], "years": {}}
    for y in np.unique(year):
        k = year == y
        out["years"][int(y)] = {
            "decisions": int(k.sum()), "coins_a_decision": float(g.use[k].sum(axis=1).mean()),
            **{n: float((g.use & (g.cls == c))[k].sum(axis=1).mean())
               for c, n in enumerate(BASE["classes"]["names"])}}
    few = g.use[g.times >= pd.Timestamp(CONFIG["walk"]["first_test"])].sum(axis=1)
    if not len(few) or np.median(few) < BASE["groups"]["least"]:
        out["problems"].append("fewer than 20 coins on most test days")
    p = ft.Perp(w, g.rows)
    out["share_with_perpetual"] = float(np.isfinite(p.at(
        lambda r: p.b.level[r]))[g.use].mean()) if w.um is not None else 0.0
    out["five_minute_bars"] = w.fine_spot is not None
    if w.fine_spot is None:
        out["problems"].append("no 5-minute bars")
    return out


def need_rulings() -> None:
    left = open_points()
    if left:
        raise SystemExit("the lead has not ruled on: " + ", ".join(left)
                         + " (open_points in config/research/crypto_models.yaml)")


def noise_check() -> dict:
    path = private() / "calibration" / "calibration.json"
    if not path.exists():
        raise SystemExit("run --stage calibrate first")
    noise = json.loads(path.read_text())
    if noise["code_state"] != code_state():
        raise SystemExit("the noise check belongs to other code or settings: run it again")
    if not noise.get("full"):
        raise SystemExit("the noise check was not run at the plan's size")
    if noise.get("passed") is not True:
        raise SystemExit(f"the noise check failed, nothing is run: {noise.get('reasons')}")
    if noise.get("margins", {}) != CONFIG["margins"]:
        raise SystemExit("the margins of the plan are not those the noise check derived: "
                         f"{noise.get('margins', {})} (margins in the config, and the plan)")
    return noise


def ready() -> tuple:
    """Everything that must be there before real data are opened."""
    from bench import prereg

    pre, _ = prereg.require_frozen(ID)
    need_rulings()
    if not (results(PARENT) / "result.json").exists():
        raise SystemExit(f"{PARENT} has no result yet: this test runs after it")
    noise = noise_check()
    if not BASE["data_version"]:
        raise SystemExit("data_version is not set: amend the plan and the config first")
    if tables.version() != BASE["data_version"]:
        raise SystemExit("the development tables are not those of the plan's data version")
    if (results() / "result.json").exists():
        raise SystemExit(f"{results()} holds a result")
    return pre, noise


def stage_run(args) -> None:
    pre, noise = ready()
    from bench import guard
    from tests_crypto_map.run_map import fetch

    panel = guard.dev_panel(ID, fetch)
    w = tables.load(args.end)
    seen = counts(w)
    if seen["problems"]:
        raise SystemExit(f"data check failed, nothing run: {seen['problems']}")
    say(f"data check ok, {seen['rows']} rows")
    folder = results()
    got = pipeline.everything(w, folder, private() / "run", BASE["data_version"].split("@")[-1],
                              BASE["stats"]["bootstrap_draws"], device=args.device)
    paths = got.pop("paths")
    rows = register(folder, pre, args.team) + book_rows(panel, paths, args.team, w.usdt)
    write(folder / "result.json", {
        "id": ID, "parent": PARENT, "exploratory": True, "tier": None, "coverage": seen,
        "calibration": {k: v for k, v in noise.items() if k != "beside"},
        "code_state": code_state(), "data_version": BASE["data_version"], **got,
        "registry_rows": rows})
    say(f"written: {folder}")
    told = got["candidates_with_the_owners_measure"]
    say(f"candidates, in the plan's order: {told or 'none'}")


def register(folder: Path, pre, team: str) -> int:
    """One row for each of the tests, looks and forecasts shown beside."""
    from bench import engine, registry

    period = f"{pre.dev_start}:{pre.dev_end}"

    def row(hypothesis, params, note):
        return (engine.RunInfo(team=team, candidate=ID, hypothesis_id=hypothesis, purpose="dev",
                               params=params), pre.dataset, period, None, note)
    rows = [row("models", {"test": r.name}, f"{r.estimate:.6f}, p {r.p:.4f}; in the set {r.in_set}")
            for r in pd.read_csv(folder / "tests.csv").itertuples(index=False)]
    rows += [row("screen", {"feature": r.feature, "horizon": int(r.horizon)},
                 f"{r.estimate:.6f}, p {r.p:.4f}")
             for r in pd.read_csv(folder / "screen.csv").itertuples(index=False)]
    rows += [row("discoveries", {"test": r.name}, f"{r.estimate:.6f}, p {r.p:.4f}; {r.confirmed}")
             for r in pd.read_csv(folder / "discoveries.csv").itertuples(index=False)]
    rows += [row("beside", {"model": r.model, "schedule": r.schedule, "horizon": int(r.horizon)},
                 f"spread {r.spread_estimate:.6f}, book {r.book_estimate:.6f}")
             for r in pd.read_csv(folder / "models.csv").itertuples(index=False)]
    return len(registry.record_many(rows))


def book_rows(panel, paths: dict, team: str, usdt, register: bool = True) -> int:
    """Every daily book as a run of the bench: turned into dollars, the T-bill deducted, one row."""
    from bench import engine, series

    first, last = engine.eval_window(panel.prices.index, panel.eval_start, panel.eval_end)
    days = panel.prices.index[first: last + 1]
    change = 0.0 if usdt is None else usdt.reindex(days).ffill().pct_change().fillna(0.0)
    for name, p in paths.items():
        def on(x, p=p):
            return pd.Series(x, index=p.days).reindex(days).fillna(0.0)
        info = None if not register else engine.RunInfo(
            team=team, candidate=ID, hypothesis_id="books", purpose="dev", params={"book": name})
        series.run_series(panel, (1 + on(p.gross)) * (1 + change) - 1, info=info,
                          cost=on(p.cost()), exposure=on(p.exposure), lag=1, cash="zero",
                          basis="total", note=f"{ID} {name}: path on its own grid, marked at its "
                                              "fills", register=register)
    return len(paths)


# --------------------------------------------------------------------------------------- made up
def check(folder: Path | None = None, device: str | None = None) -> dict:
    """Every step on a small made-up market; nothing in it is a finding."""
    folder = folder or Path(tempfile.mkdtemp(prefix=f"{ID}_"))
    with small(**years("2021-04-01", "2022-01-01", "2022-12-31")), np.errstate(all="ignore"):
        w = made_up.world(11, coins=110, start="2021-01-01", end="2022-12-31")
        seen = counts(w)
        got = pipeline.everything(w, folder / "results", folder / "store", "check", 200, seeds=2,
                                  device=device, every=True)
        got.pop("paths")
        again = wk.Shelf(folder / "store" / "fits", "check")
        kept = len(list(again.folder.glob("*.pt")))
        say("noise check, tiny")
        noise = calibrate.run(folder / "calibration", cheap=2, networks=1, power=0, coins=90,
                              start="2021-01-01", end="2022-12-31", draws=100, processes=1,
                              device=device)
    return {"folder": str(folder), "coverage": seen, "fits_on_the_shelf": kept, **got,
            "calibration": {k: noise.get(k) for k in ("panels", "verdict", "passed")},
            "files": sorted(p.name for p in (folder / "results").iterdir())}


def timing(device: str | None = None) -> dict:
    """Seconds of each part at the real size, and the hours that follow from them. Made-up."""
    out, clock = {}, time.time()

    def lap(name):
        nonlocal clock
        out[name] = round(time.time() - clock, 1)
        clock = time.time()
    c = CONFIG["calibration"]
    w = made_up.world(21, coins=c["coins"], start=c["start"], end=c["end"])
    lap("make_the_market")
    g = ft.make_grid(w)
    lap("universe_and_outcomes")
    t = ft.build(g)
    lap("table_of_features")
    walk = wk.Walk(g, t, wk.Shelf(None, ""), which=("M2",), device=device)
    md.torch.mps.synchronize() if walk.tape.where.type == "mps" else None
    lap("raw_bars_to_the_device")
    parts = wk.periods(g, 12)
    first = [int(g.rows[a]) for a, _ in parts]
    seen = [np.flatnonzero(walk.window.seen(r).any(axis=1)) for r in first]
    early, late, _ = walk.window.split(first[-1])
    h = HOURS.index(24)
    x, y = t.x, t.y[24]
    clock = time.time()
    md.choose_ridge(x, y, np.flatnonzero(early[:, h]), np.flatnonzero(late[:, h]))
    lap("ridge_choice")
    setting = md.choose_trees(x, y, np.flatnonzero(early[:, h]), np.flatnonzero(late[:, h]))
    lap("trees_choice_last_year")
    md.fit_trees(x[seen[-1]], np.nan_to_num(y[seen[-1]]), setting | {"rounds": 100})
    lap("trees_100_rounds_last_year")
    speed = {}
    rng = np.random.default_rng(1)
    for kind, n in (("M2", 60000), ("MF", 400000)):
        rows = rng.choice(seen[-1], min(n, len(seen[-1])), replace=False)
        own = md.Learner(kind, walk.tape, 0, 1e-3)
        k = md.torch.from_numpy(walk.window.seen(first[-1])).to(walk.tape.where)
        own.one_pass(rows[:2000], k)                          # the first batches compile
        clock = time.time()
        own.one_pass(rows, k)
        own.loss(rows[:100], walk.window.seen(first[-1]))
        a = time.time()
        md.predict(kind, own.net, walk.tape, rows)
        speed[kind] = {"weights": md.weights(kind, walk.tape.columns),
                       "learns_rows_a_second": round(len(rows) / (a - clock)),
                       "forecasts_rows_a_second": round(len(rows) / (time.time() - a))}
    clock = time.time()
    pipeline.screen(w, BASE["stats"]["bootstrap_draws"])
    lap("search_on_2020_to_2022")
    out |= {"rows": len(t.m), "training_rows_by_year": [len(s) for s in seen], "speed": speed}
    return out | {"hours": hours(out, len(t.m))}


def hours(m: dict, rows: int) -> dict:
    """Projected from the measured speeds, for networks that use ``typical`` or all their passes."""
    s, v = CONFIG["models"]["M2"], m["speed"]["M2"]
    learn, tell = v["learns_rows_a_second"], v["forecasts_rows_a_second"]
    seen, step = np.array(m["training_rows_by_year"]), CONFIG["epoch_step"]
    test = rows - seen[0]
    quarters = sum(3 * a + 1.5 * b for a, b in zip(seen, np.diff([*seen, rows]), strict=True))

    def network(passes: float, seeds: int, monthly: bool, quarterly: bool) -> float:
        tried = min(passes + s["patience"], s["passes"])
        choose = len(s["rates"]) * tried * (0.8 * seen.sum() / step / learn + 0.2 * seen.sum()
                                            / CONFIG["validation_step"] / tell)
        final = seeds * passes * seen.sum() / step / learn + seeds * test / tell
        month = seeds * (test * (1 + CONFIG["update"]["old_rows"]) / learn + test / tell)
        quarter = CONFIG["seeds_quarterly"] * (passes * quarters / step / learn + test / tell)
        return (choose + final + monthly * month + quarterly * quarter) / 3600
    trees = 3 * (3 * m["trees_choice_last_year"] + 12 * 3 * m["trees_100_rounds_last_year"]) / 3600
    base = (m["make_the_market"] + m["universe_and_outcomes"] + m["table_of_features"]
            + 2 * m["search_on_2020_to_2022"]) / 3600
    c, out = CONFIG["calibration"], {}
    panels = {k: c["power"][k] * len(x) for k, x in c["effects"].items()}
    planted = sum(n for k, n in panels.items() if k in c["power_networks"])
    plain_ = sum(panels.values()) - planted
    monthly = "monthly" in c["network_schedules"]
    for name, passes in (("2 passes", 2), ("4 passes", 4), ("all 12 passes", 12)):
        out[name] = {
            "run": round(base + trees + network(passes, CONFIG["seeds"], True, True), 1),
            "run_without_quarterly_networks": round(base + trees + network(
                passes, CONFIG["seeds"], True, False), 1),
            "noise_check_networks": round(c["networks"] * (base + network(
                passes, 1, monthly, False)), 1),
            "noise_check_planted": round(planted * (base + network(passes, 1, monthly, False))
                                         + plain_ * (base + trees / 3), 1)}
    out["noise_check_cheap, two at a time"] = round(c["cheap"] * (base + trees) / 2, 1)
    return out


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="small made-up market, tiny models")
    parser.add_argument("--time", action="store_true", help="made-up market of the real size")
    parser.add_argument("--stage", choices=("coverage", "calibrate", "run"))
    parser.add_argument("--end", default=BASE["dev_end"],
                        help="last day of data; later than 2024-12-31 is refused")
    parser.add_argument("--device", choices=("mps", "cpu"), help="default: the GPU if there is one")
    parser.add_argument("--folder", type=Path, help="check, calibrate: write here instead")
    parser.add_argument("--team", default="crypto_models runner")
    parser.add_argument("--processes", type=int, default=2, choices=(1, 2, 3, 4))
    parser.add_argument("--cheap", type=int, help="calibrate: panels for ridge, trees, search")
    parser.add_argument("--networks", type=int, help="calibrate: panels for the networks")
    parser.add_argument("--power", type=int, help="calibrate: panels for each planted effect")
    parser.add_argument("--coins", type=int)
    parser.add_argument("--only", help="calibrate: only panels with this text in their name")
    args = parser.parse_args(argv)
    if args.check + args.time + bool(args.stage) != 1:
        parser.error("give one of --check, --time, --stage")
    refuse_locked(args.end)
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    if args.check:
        out = check(args.folder, args.device)
    elif args.time:
        out = timing(args.device)
    elif args.stage == "coverage":
        out = counts(tables.load(args.end))
        write(private() / "coverage.json", out)
    elif args.stage == "calibrate":
        sizes = (args.cheap, args.networks, args.power, args.coins)
        if all(x is None for x in sizes):
            need_rulings()
        out = calibrate.run(args.folder or private() / "calibration", args.cheap, args.networks,
                            args.power, args.coins, processes=args.processes, device=args.device,
                            only=args.only)
    else:
        return stage_run(args)
    print(json.dumps(plain(out), indent=1))
    peak = max(resource.getrusage(x).ru_maxrss for x in (resource.RUSAGE_SELF,
                                                         resource.RUSAGE_CHILDREN)) / 1e9
    say(f"largest memory of one process: {peak:.1f} GB")


__all__ = ["book_rows", "check", "counts", "describe", "evaluate", "main", "small", "timing",
           "years"]

if __name__ == "__main__":
    main()
