"""Run crypto_engine (plan: docs/research/next-level/prereg/crypto_engine.md).

    export QUANTDESK_STORE=<main checkout>/data/store
    PY=<python>; RUN=scripts/nl/tests_crypto_engine/run_engine.py
    $PY $RUN --check                # made-up markets, every step at small sizes, temporary folder
    $PY $RUN --time                 # made-up market of the real size: seconds of every kind of fit
    $PY $RUN --stage coverage       # real data: coins and signals by class and year, no outcome
    $PY $RUN --stage calibrate      # made-up data: noise and power; can be stopped, goes on
                                    # (--part rules, real_size or networks: one part of it)
    $PY $RUN --stage run            # frozen plan only; fits are kept, a stopped run goes on

The tables are those of ``tests_crypto_map/run_map.py --stage tables``. Statistics:
docs/research/next-level/results/crypto_engine/; networks, forecasts, records and the viewer's page:
the store, nl_results/crypto_engine/ (never committed). No bar after 2024-12-31 is read.
"""

from __future__ import annotations

import argparse
import json
import os
import resource
import sys
import tempfile
import time
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_k, "2")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from crypto_base import tables  # noqa: E402
from tests_crypto_map.calibrate import plain  # noqa: E402

from tests_crypto_engine import (  # noqa: E402
    books,
    calibrate,
    charts,
    explain,
    fake,
    learn,
    nets,
    study,
)
from tests_crypto_engine import evaluate as ev  # noqa: E402
from tests_crypto_engine.settings import (  # noqa: E402
    BASE,
    CONFIG,
    ID,
    SIZES,
    all_tests,
    code_state,
    open_points,
    refuse_locked,
    rule_tests,
    spec,
)

CAL, DRAWS = CONFIG["calibration"], BASE["stats"]["bootstrap_draws"]


def say(text: str) -> None:
    print(time.strftime("%H:%M:%S"), text, flush=True)


def write(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(plain(obj), indent=1) + "\n")


def private() -> Path:
    from quantdesk import store

    return store.root() / "nl_results" / ID


# ------------------------------------------------------------------------------------ counts
def coverage(w, processes: int = 1) -> dict:
    """Signals that count, by pattern, year and size class, and coins in a range. No return, no
    outcome: the study is prepared without readings of anything that follows a signal."""
    m, out = charts.market(w), {}
    names = BASE["classes"]["names"]
    for size in SIZES:
        s = study.prepare(m, spec(size, calibrate._fine(m)), learn=False, processes=processes)
        year, cls = s.days.year.to_numpy(), s.frame.cls
        first = pd.Timestamp(CONFIG["first_signal"])
        rows = {}
        for y in np.unique(year[s.days >= first]):
            k = (year == y)[:, None]
            rows[int(y)] = {"coin_bars": int((s.use & k).sum()),
                            "coins_a_bar": float(s.use[year == y].sum(axis=1).mean()),
                            "in_a_range": float((s.use & k & (s.range.length > 0)).sum()
                                                / max((s.use & k).sum(), 1)),
                            "u_over_u0_median": float(np.nanmedian(s.k[s.use & k]))
                            if (s.use & k).any() else None}
        count = {}
        every = {**s.events, **{f"group_{g}": v for g, v in s.groups.items()}}
        for t in (t for t in rule_tests(size) if t.family == "R2"):
            a, b = ev.arms(s, t)
            every |= {f"{t.of['mark']}_first_arm": a, f"{t.of['mark']}_second_arm": b}
        least = BASE["stats"]["least_units"][s.spec.unit]
        for n, hit in every.items():
            t, i = np.nonzero(hit)
            units = len(np.unique(ev.clock(s).unit[t]))
            count[n] = {"events": len(t), "units": units,
                        "enough": len(t) >= BASE["stats"]["least_events"] and units >= least,
                        **{c: int((cls[t, i] == g).sum()) for g, c in enumerate(names)},
                        **{str(y): int((year[t] == y).sum()) for y in rows}}
        out[size] = {"coins": m.bars.n, "years": rows, "signals": count,
                     "too_few_for_a_test": sorted(
                         t.name for t in rule_tests(size)
                         for a in [ev.arms(s, t)] for x in [[z for z in a if z is not None]]
                         if any(z.sum() < BASE["stats"]["least_events"]
                                or len(np.unique(ev.clock(s).unit[np.nonzero(z)[0]])) < least
                                for z in x))}
        say(f"  {size}: counted")
    return out


# ------------------------------------------------------------------------------------- the run
def parts(w, folder: Path, store: Path, draws: int, small: dict | None = None, data: str = "",
          panel=None, team=None, register=False, every=False, processes: int = 2) -> dict:
    """Everything after the data check."""
    folder.mkdir(parents=True, exist_ok=True)
    shelf, studies = learn.Shelf(store / "fits", data), {}
    begun = calibrate.begun(w, small, shelf, say)
    say("pre-training done, its 1-hour charts freed")
    m, um = charts.market(w), charts.market(w, "um") if w.um is not None else None
    for size in SIZES:
        studies[size] = study.prepare(m, spec(size, calibrate._fine(m)), processes=processes)
        say(f"charts ready: {size}, {int(studies[size].use.sum())} coin-bars")
    results = ev.all_rules(studies)
    tests = all_tests()
    first = ev.table(results, studies, [t for t in tests if t.family in ("R1", "R2", "V", "G")],
                     draws)
    first.to_csv(folder / "rules_alone.csv", index=False)
    say("the 40 rules stored (their set is formed with the engine's 12 tests)")

    got, rare = calibrate.small_networks(begun, studies, small, shelf, say)
    for size, s in studies.items():
        results |= ev.engine_results(s, got[size], rare[size])
    f = ev.confirm(ev.table(results, studies, tests, draws), studies, got, rare, draws)
    f[f["control"] == "price"].to_csv(folder / "tests.csv", index=False)
    say("all tests stored, deals drawn for those near the set")
    held = books.of_passing(f, results, studies, w, draws, panel, team, register,
                            store / books.shelf_name(data), every)
    held.to_csv(folder / "books.csv", index=False)
    f = books.words(f, held)
    shapes_ = f["control"] == "geometry"                    # described only, in their own table
    f[~shapes_].dropna(axis=1, how="all").to_csv(folder / "tests.csv", index=False)
    f[shapes_].dropna(axis=1, how="all").to_csv(folder / "geometry.csv", index=False)
    say("books done")
    described(studies, results, got, rare, um, folder)
    if CONFIG["trees_beside"]:
        write(folder / "trees_beside.json", trees(studies, rare, draws))
    again(m, folder / "days_cut_at_noon.csv", "d1", processes, CONFIG["noon_shift_hours"])
    if um is not None and um.source is not None:
        for size in SIZES:
            again(um, folder / f"perpetuals_{size}.csv", size, processes,
                  first=BASE["perpetuals_from"])
    say("descriptions done")

    spaces = {k: explain.embedding(s, got[k]["engine"].nets, CONFIG["cluster"]["fit_on"])
              for k, s in studies.items()}
    write(folder / "clusters.json", {"note": "description, no outcome was looked at", "clusters": [
        c for k, s in studies.items() if spaces[k] is not None
        for c in explain.clusters(s, spaces[k])]})
    shown = explain.write(studies, {k: g["engine"] for k, g in got.items()},
                          {k: g["minus"] for k, g in got.items()}, store / "explain", spaces, um)
    say(f"explanation records: {shown['records']}")
    write(folder / "fits.json", {k: {n: g[n].log for n in ("engine", "minus")}
                                 for k, g in got.items()})
    price = f[f["control"] == "price"]
    return {"tests": len(f), "price_tests": len(price), "rare": rare,
            "in_set": price.loc[price["in_set"], "test"].tolist(),
            "verdicts": price["verdict"].value_counts().to_dict(),
            "passes": price.loc[price["verdict"] == "passes", "test"].tolist(),
            "geometry_in_set": f.loc[(f["control"] == "geometry") & f["in_set"], "test"].tolist(),
            "reported_only": {v: price.loc[price["verdict"] == v, "test"].tolist()
                              for v in ("pattern without a tradable gain", "warning")},
            "falsified": falsifiers(f), "records": shown["records"]}


def described(studies, results, got, rare, um, folder: Path) -> None:
    out = []
    for r in results.values():
        if r.picks is None:
            continue
        s = studies[r.test.size]
        key = ("extra", r.hold)
        if key not in s.cache:
            s.cache[key] = {"one_hour_later": study.one_hour_later(s, r.hold),
                            "perpetual": None if um is None else study.on_perpetual(s, um, r.hold)}
        extra = {k: v for k, v in s.cache[key].items()
                 if k != "perpetual" or r.test.sided}       # rules: on their own charts, below
        out.append(ev.beside(r, s, extra))
    pd.DataFrame(out).to_csv(folder / "beside.csv", index=False)
    write(folder / "engine.json", {k: {
        "exit": ev.describe_exit(s, got[k]["engine"].z, got[k]["E0"]),
        "forming": ev.describe_forming(s, got[k]["engine"].z, got[k]["E0"], rare[k])}
        for k, s in studies.items()})


def trees(studies, rare, draws: int) -> dict:
    """The engine's readings with trees on the numbers of E0 in its place: what it gains on them is
    sight of the chart, what they gain on E0 only curvature. No test."""
    out = {}
    for k, s in studies.items():
        got, _ = calibrate.cheap(s)
        f = ev.table(ev.engine_results(s, got, rare[k]), studies,
                     [t for t in all_tests() if t.size == k and t.family in ("E2", "E3", "S", "F")],
                     draws)
        out[k] = f.set_index("test")[["estimate", "error"]].to_dict("index")
    return out


def again(m, path: Path, size: str, processes: int, shift: int = 0, first=None) -> None:
    """The rules of one bar size read once more, estimates only: on days cut at 12:00 UTC, or on
    the perpetuals' own charts with funding."""
    s = study.prepare(m, spec(size, calibrate._fine(m), shift), learn=False, processes=processes,
                      first=first)
    rows = []
    for t in rule_tests(size):
        r = ev.rule(s, t)
        x = r.samples[0]
        rows.append({"test": t.name, "events": int(x.n[:, 0].sum()), "eb": x.estimate(),
                     "e2": r.samples[1].estimate(), "same_volatility": r.vol.estimate(),
                     **{f"year_{y}": v for y, v in x.years().items()}})
    pd.DataFrame(rows).to_csv(path, index=False)


def falsifiers(f: pd.DataFrame) -> dict:
    """True: "not shown" (plan, front matter). A test counts only if it passes all five points;
    "pattern without a tradable gain" and "warning" are reported and open nothing. Geometry has no
    part in it."""
    t = f.set_index("test")
    good = t["verdict"] == "passes"

    def none(*families):
        return not bool(good[t["family"].isin(families)].any())

    r2 = t[(t["family"] == "R2") & good]
    return {"patterns_say_something_about_prices": none("R1", "G"),
            "balance_tells_good_breaks_from_bad": none("R2"),
            "balance_reading": {n: "followed" if d > 0 else "exhausted"
                                for n, d in r2["direction"].items()},
            "levels_matter": none("V"),
            "forecasting_the_break_pays": not any(all(t.loc[f"{k}_{s}", "verdict"] == "passes"
                                                      for k in ("E2", "E3")) for s in SIZES),
            "signed_volume_makes_the_engine_better": none("S"),
            "early_beats_waiting": not bool((t.loc[t["family"] == "F", "verdict"] == "passes"
                                             ).any())}


# ------------------------------------------------------------------------------------- the clock
def _peak() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e9


def clock(coins: int = 150, minutes: int = 5) -> dict:
    """Seconds of one fit of every kind at the plan's sizes on a made-up market of the real size,
    and the projected run."""
    import torch
    from tests_chart_patterns import models as pm
    from tests_chart_patterns import walk

    def done():
        if torch.backends.mps.is_available():
            torch.mps.synchronize()
        return time.time()

    def chip():
        return torch.mps.driver_allocated_memory() / 1e9 if torch.backends.mps.is_available() else 0
    out, began = {"minutes_of_the_finest_bars": minutes}, time.time()
    w = fake.world(1, coins, minutes=minutes)
    last_ = f"{CONFIG['walk']['test_years'][-1]}-01-01"
    out["market"] = time.time() - began
    out["memory_of_the_made_up_bars_gb"] = sum(x.nbytes for x in w.fine_spot.tables.values()) / 1e9

    def cut(size):
        t = time.time()
        stop = last_ if size == "h1" else None
        m = charts.market(w, stop=stop)
        x = study.prepare(m, spec(size, calibrate._fine(m)), rules=size != "h1", stop=stop,
                          processes=2)
        out[f"charts_{size}"] = time.time() - t
        say(f"  charts {size}: {out[f'charts_{size}']:.0f} s")
        return x
    out["weights"] = pm.size_of(nets.ENGINE.net())
    total, hours = 0.0, {}
    walk_ = CONFIG["walk"]
    n = len(walk_["seeds"]) + len(walk_["seeds_minus"])
    begun = min(walk_["pretrain_seeds"], len(walk_["seeds"])) + len(walk_["seeds_minus"])
    # the order of the run: the 1-hour charts are gone before the others are cut
    studies = {}
    for size in ("h1", *SIZES):
        if size == "h4":
            studies = {k: cut(k) for k in SIZES}
            t = time.time()
            learn.plain(studies["h4"].world, True)
            out["plain_numbers_h4"] = time.time() - t
        x = cut(size).world if size == "h1" else studies[size].world
        speed, epochs = None, {"h1": CONFIG["walk"]["pretrain_epochs"]}.get(size, 5)
        for year in CONFIG["walk"]["test_years"]:
            fit, check = walk.split(x.y, x.use, learn.start_of(x), learn.begins(x.days, year))
            samples = len(fit.t) / pm.FIT["stride"]
            if speed is None:
                few = np.sort(np.random.default_rng(0).choice(len(fit.t), min(len(fit.t), 100_000),
                                                              replace=False))
                part = pm.Rows(fit.t[few], fit.i[few], fit.y[few])
                k = np.arange(0, len(check.t), max(1, len(check.t) // 5000))
                small = pm.Rows(check.t[k], check.i[k], check.y[k])
                pm.train(nets.ENGINE, x.tape, part, small, 3e-4, 1, most_epochs=1)      # warm up
                t = done()
                _, info = pm.train(nets.ENGINE, x.tape, part, small, 3e-4, 1, most_epochs=2)
                seconds = done() - t
                t = done()
                pm.predict(nets.ENGINE, nets.ENGINE.net().to(x.tape.where), x.tape, small.t,
                           small.i)
                read = (done() - t) / len(small.t)
                speed = (seconds - 3 * read * len(small.t)) / (2 * len(few) / pm.FIT["stride"])
                out[f"{size}_samples_a_second"] = 1 / speed
                out[f"{size}_forecasts_a_second"] = 1 / read
            fits = begun if size == "h1" else n + 2 * (len(pm.FIT["rates"]) - 1)
            one = epochs * (samples * speed + len(check.t) * read)
            out[f"{size}_{year}"] = {"rows": len(fit.t), "samples_an_epoch": int(samples),
                                     "seconds_a_fit": one, "epochs_assumed": epochs, "fits": fits}
            total += fits * one
            kind = "pre-training" if size == "h1" else "January fits"
            hours[kind] = hours.get(kind, 0.0) + fits * one / 3600
            if size != "h1":
                rows = learn.month_rows(x, learn.start_of(x), learn.begins(x.days, year),
                                        learn.begins(x.days, year, 2), 1)
                out[f"{size}_{year}"]["seconds_an_update"] = len(rows.t) * speed
                total += 11 * n * len(rows.t) * speed
                hours["updates"] = hours.get("updates", 0.0) + 11 * n * len(rows.t) * speed / 3600
                a, b = learn.begins(x.days, year), learn.begins(x.days, year + 1)
                total += n * read * x.use[a:b].sum()
                out[f"{size}_{year}"]["eligible_a_bar"] = float(x.use[a:b].sum(axis=1).mean())
        say(f"  {size}: {out[f'{size}_samples_a_second']:.0f} samples a second")
        out[f"memory_of_the_chip_gb_{size}"] = chip()
        out[f"memory_gb_{size}"] = _peak()
        del x
        learn.release()
        out[f"memory_of_the_chip_gb_after_{size}"] = chip()
    out["hours_of_networks"], out["hours_by_part"] = total / 3600, hours
    return out


# ------------------------------------------------------------------------------------- stages
def need_rulings() -> None:
    left = open_points()
    if left:
        raise SystemExit("the lead has not ruled on: " + ", ".join(left)
                         + " (open_points in config/research/crypto_engine.yaml)")


def noise_check() -> dict:
    path = private() / "calibration" / "calibration.json"
    if not path.exists():
        raise SystemExit("run --stage calibrate first")
    noise = json.loads(path.read_text())
    if noise["code_state"] != code_state():
        raise SystemExit("the noise check belongs to other code or settings: run it again")
    if not noise.get("full") or not noise.get("complete"):
        raise SystemExit("the noise check was not run in full")
    if not noise.get("passed"):
        raise SystemExit(f"the noise check failed, nothing is run: {noise.get('reasons')}")
    return noise


def stage_run(args) -> None:
    from bench import engine, guard, prereg, registry
    from tests_crypto_map.run_map import fetch

    pre, _ = prereg.require_frozen(ID)                      # refuses before any data is opened
    need_rulings()
    noise = noise_check()
    if pd.Timestamp(args.end) != pd.Timestamp(BASE["dev_end"]):
        raise SystemExit("a run reads the whole development period: leave --end out")
    if not BASE["data_version"]:
        raise SystemExit("data_version is not set: amend the plan and the config first")
    if tables.version() != BASE["data_version"]:
        raise SystemExit("the development tables are not those of the plan's data version")
    folder = registry.research_dir() / "results" / ID
    if (folder / "result.json").exists():
        raise SystemExit(f"{folder} holds a result")
    panel = guard.dev_panel(ID, fetch)
    w = tables.load(args.end)
    say("tables loaded")
    got = parts(w, folder, private(), DRAWS, None, BASE["data_version"], panel, args.team,
                True, processes=args.processes)
    f = pd.concat([pd.read_csv(folder / f"{k}.csv") for k in ("tests", "geometry")])
    period = f"{pre.dev_start}:{pre.dev_end}"
    old = registry.read()
    done = set(old.loc[old["candidate"] == ID, "params"])
    rows = [(engine.RunInfo(team=args.team, candidate=ID, hypothesis_id=r.family, purpose="dev",
                            params={"test": r.test, "code": code_state()[:10]}), pre.dataset,
             period, None, f"estimate {getattr(r, 'estimate', np.nan):.6f}, p {r.p:.4f}; "
             f"{r.verdict}") for r in f.itertuples()]
    registry.record_many([r for r in rows if registry.params_json(r[0].params) not in done])
    write(folder / "result.json", {"id": ID, "exploratory": True, "tier": None,
                                   "calibration": noise, "data_version": BASE["data_version"],
                                   **got, "registry_rows": len(rows)})
    say(f"written: {folder}")


def check(folder: Path | None = None, coins: int = 60, start: str = "2020-10-01") -> dict:
    """Every step on a small made-up market with the balance effect planted."""
    began, folder = time.time(), folder or Path(tempfile.mkdtemp(prefix=f"{ID}_"))
    small = {**CAL["networks"], "most_epochs": 1, "updates": True}
    out = {"folder": str(folder)}
    with np.errstate(all="ignore"):
        w = fake.world(11, coins, start, minutes=30, um=True, effects={"balance": 0.02})
        out["coverage"] = {k: v["too_few_for_a_test"] for k, v in coverage(w).items()}
        out |= parts(w, folder / "results", folder / "private", 200, small, every=True,
                     processes=1)
    from tests_crypto_engine.viewer import build

    page = build.build(folder / "private" / "explain",
                       clusters=folder / "results" / "clusters.json")
    return {**out, "viewer": str(page["out"]), "seconds": round(time.time() - began),
            "files": sorted(p.name for p in (folder / "results").iterdir())}


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="made-up markets, temporary folder")
    parser.add_argument("--time", action="store_true", help="measure the fits on made-up data")
    parser.add_argument("--stage", choices=("coverage", "calibrate", "run"))
    parser.add_argument("--part", choices=("all", *calibrate.PARTS), default="all")
    parser.add_argument("--end", default=BASE["dev_end"],
                        help="last day of data; later than 2024-12-31 is refused")
    parser.add_argument("--processes", type=int, default=2, choices=(1, 2, 3, 4))
    parser.add_argument("--folder", type=Path, help="check, calibrate: write here instead")
    parser.add_argument("--team", default="crypto_engine runner")
    parser.add_argument("--panels", type=int, help="calibrate: a smaller one, never enough to run")
    parser.add_argument("--power", type=int)
    parser.add_argument("--coins", type=int)
    parser.add_argument("--start", help="calibrate: first day of the made-up markets")
    parser.add_argument("--draws", type=int)
    args = parser.parse_args(argv)
    if args.check + args.time + bool(args.stage) != 1:
        parser.error("give one of --check, --time or --stage")
    refuse_locked(args.end)
    if args.check:
        out = check(args.folder)
    elif args.time:
        out = clock(args.coins or 150)
    elif args.stage == "coverage":
        out = coverage(tables.load(args.end), args.processes)
        write(private() / "coverage.json", out)
    elif args.stage == "calibrate":
        small = any(x is not None for x in (args.panels, args.power, args.coins, args.start,
                                            args.draws))
        if not small:
            need_rulings()
        out = calibrate.run(args.folder or private() / "calibration",
                            calibrate.PARTS if args.part == "all" else (args.part,), args.panels,
                            args.power, args.coins, args.start, args.draws, args.processes, say)
    else:
        return stage_run(args)
    print(json.dumps(plain(out), indent=1))
    peak = max(resource.getrusage(k).ru_maxrss for k in (resource.RUSAGE_SELF,
                                                         resource.RUSAGE_CHILDREN)) / 1e9
    say(f"largest memory of one process: {peak:.1f} GB")


if __name__ == "__main__":
    main()
