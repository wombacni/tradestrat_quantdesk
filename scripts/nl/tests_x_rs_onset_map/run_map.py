"""Run the map x_rs_onset_map.

    export QUANTDESK_STORE=<main checkout>/data/store
    PY=<python>
    $PY scripts/nl/tests_x_rs_onset_map/run_map.py --stage check        # real data, counts only
    $PY scripts/nl/tests_x_rs_onset_map/run_map.py --stage calibrate --out <folder>   # made-up data
    $PY scripts/nl/tests_x_rs_onset_map/run_map.py --stage run          # frozen plan only
    $PY scripts/nl/tests_x_rs_onset_map/supplement.py                   # after the run

``run`` needs the frozen pre-registration: look-ahead probe, map, 200 placebo runs, registry rows.
Tables: docs/research/next-level/results/x_rs_onset_map/; everything with names or dates of single
stocks: data/store/nl_results/x_rs_onset_map/ (never committed). ``calibrate`` runs the tests and
the frequency reading on panels without any effect; ``run`` reads its files from the private folder.
At most two processes.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from tests_x_rs_onset_map import build, core, fake, frequency, stats  # noqa: E402

ID = "x_rs_onset_map"
PRIVATE_TABLES = ("winner_runs",)
KEYS = ["family", "cell", "reading", "horizon"]
_STUDY = None


def private_dir() -> Path:
    from tests_ndx_leaders import data as ndx_data

    return Path(ndx_data.store_dir()) / "nl_results" / ID


def results_dir() -> Path:
    from bench import registry

    return registry.research_dir() / "results" / ID


def plain(value):
    if isinstance(value, dict):
        return {str(k): plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(v) for v in value]
    if isinstance(value, np.generic):
        value = value.item()
    return None if isinstance(value, float) and not np.isfinite(value) else value


def say(text: str) -> None:
    print(f"{time.strftime('%H:%M:%S')} {text}", flush=True)


# --------------------------------------------------------------------------------- look-ahead
def probe(data: core.Data, cuts: int = 4) -> dict:
    """All prices, members and sectors after a cut are changed: no eligibility, event, momentum
    fifth or baseline membership on or before the cut may move."""
    rng = np.random.default_rng(stats.SEED)
    f = core.Features(data)
    before = core.cells(f)
    f.max_cache.clear()
    n, bad = len(data.days), []
    for cut in np.linspace(0.45, 0.95, cuts):
        k = int(cut * n)
        shock = np.exp(rng.normal(0, 0.05, data.close.shape).cumsum(axis=0))
        shock[:k] = 1.0
        other = core.Data(data.days, data.names, data.close * shock, data.seen * shock,
                          data.member.copy(), data.sector.copy(), data.spy * shock[:, 0])
        other.member[k:] = rng.random(other.member[k:].shape) < 0.5
        g = core.Features(other)
        if not np.array_equal(f.eligible[:k], g.eligible[:k]) \
                or not np.array_equal(f.fifth[:k], g.fifth[:k]):
            bad.append(f"{cut:.2f}: eligibility or momentum fifth")
        for a, b in zip(before, core.cells(g), strict=True):
            own, new = a.t < k, b.t < k
            if not (np.array_equal(a.t[own], b.t[new]) and np.array_equal(a.i[own], b.i[new])):
                bad.append(f"{cut:.2f}: {a.name}")
        del g, other, shock
    return {"ok": not bad, "cuts": cuts, "moved": bad}


# ------------------------------------------------------------------------------------ placebo
def slim(data: core.Data) -> build.Study:
    """A study with only what the placebo runs read (memory: two processes share 4 GB)."""
    study = build.Study(data, horizons=sorted({*core.CONFIG["tested_horizons"], 252}), beside=False)
    f, o = study.f, study.o
    for name in ("level", "r", "m", "d", "x", "s", "mom", "mom6", "fifth", "conditions", "obs",
                 "has", "max_cache", "sector_mean"):
        setattr(f, name, None)
    f.data = core.Data(data.days, data.names, None, None, None, data.sector.astype(np.int8),
                       data.spy)
    o.fm = o.base = o.fill = None
    for table in (o.e1, o.e2):
        table.pop(252)
    study.shown = []
    return study


def _load(path: str) -> None:
    global _STUDY
    _STUDY = pd.read_pickle(path)


def one_placebo(k: int, study: build.Study | None = None) -> dict:
    study = study or _STUDY
    rng = np.random.default_rng([stats.SEED, 1000 + k])
    events = build.placebo_events(study, rng)
    got = build.judged(build.evaluate(study, events, samples=("search", "held")))
    kept = got[[*KEYS, "mean_search", "mean_held", "verdict"]]
    return {"run": k, "carry_over": build.carry_over(study, events), "tests": kept.assign(run=k)}


def placebos(path: Path, runs: int, processes: int) -> list[dict]:
    with ProcessPoolExecutor(processes, initializer=_load, initargs=(str(path),)) as pool:
        out = []
        for k, one in enumerate(pool.map(one_placebo, range(runs))):
            out.append(one)
            if (k + 1) % 100 == 0:
                say(f"placebo {k + 1} of {runs}")
    return out


def by_placebo(tests: pd.DataFrame, placebo: pd.DataFrame) -> tuple[pd.DataFrame, np.ndarray]:
    """The plan's fallback (section 5, b): p-values of both halves from the placebo runs of the same
    test, around their mean. Returns ``tests`` with the new columns, and the number of "holds" of
    every placebo run judged in the same way against the other runs."""
    index = pd.MultiIndex.from_frame(tests[KEYS])
    p, sign, one = {}, {}, {}
    for half in ("search", "held"):
        wide = placebo.pivot(index=KEYS, columns="run", values=f"mean_{half}").reindex(index)
        x = wide.to_numpy(dtype=float)
        n = np.isfinite(x).sum(axis=1)[:, None]
        mid = (np.nansum(x, axis=1) / np.maximum(n[:, 0], 1))[:, None]
        # first column: the real map; the others: the placebo runs, each against all runs
        value = np.column_stack([tests[f"mean_{half}"].to_numpy(dtype=float), x]) - mid
        away = np.sort(np.where(np.isfinite(x), np.abs(x - mid), -np.inf), axis=1)
        side = {1: np.sort(np.where(np.isfinite(x), x - mid, -np.inf), axis=1),
                -1: np.sort(np.where(np.isfinite(x), mid - x, -np.inf), axis=1)}
        two, single = np.ones(value.shape), np.ones(value.shape)
        for k in range(len(value)):
            ok = np.isfinite(value[k])
            size = np.abs(value[k][ok]) - 1e-12
            runs = x.shape[1]
            two[k, ok] = (1 + runs - np.searchsorted(away[k], size)) / (1 + n[k])
            up = value[k][ok] >= 0
            single[k, ok] = np.where(up, 1 + runs - np.searchsorted(side[1][k], size),
                                     1 + runs - np.searchsorted(side[-1][k], size)) / (1 + n[k])
        p[half], one[half] = np.minimum(two, 1), np.minimum(single, 1)
        sign[half] = np.sign(np.where(np.isfinite(value), value, 0))
    family = tests["family"].to_numpy()
    judged = [stats.verdicts(p["search"][:, c], sign["search"][:, c], one["held"][:, c],
                             sign["held"][:, c], family) for c in range(p["search"].shape[1])]
    verdict = [v for v, _ in judged]
    out = tests.assign(p_search_placebo=p["search"][:, 0], p_one_held_placebo=one["held"][:, 0],
                       verdict_bootstrap=tests["verdict"], verdict=verdict[0],
                       passes_search=judged[0][1])
    out["passes_as_one_family"] = stats.benjamini_hochberg(p["search"][:, 0],
                                                           core.CONFIG["false_discovery"])
    return out, np.array([(v == "holds").sum() for v in verdict[1:]])


# ---------------------------------------------------------------------------------- made-up data
def one_made_up(seed: int, stocks: int = 560) -> dict:
    """A panel without any effect: the share of small p-values and the frequency figures."""
    study = build.Study(fake.panel(seed, stocks), horizons=sorted(
        {*core.CONFIG["tested_horizons"], 252}), beside=False)
    got = build.judged(build.evaluate(study, study.cells, samples=("search", "held")))
    _, moves = frequency.reading(study)
    return {"seed": seed, "tests": got[["family", "cell", "reading", "horizon", "mean_search",
                                        "p_search", "p_held", "verdict"]].assign(seed=seed),
            "frequency": moves.assign(seed=seed)}


def one_placebo_check(job: tuple[int, int]) -> pd.DataFrame:
    """The placebo p-values themselves on a panel without any effect."""
    seed, runs = job
    data = fake.panel(seed, 560)
    study = slim(data)
    tests = build.judged(build.evaluate(study, study.cells, samples=("search", "held")))
    placebo = pd.concat([one_placebo(k, study)["tests"] for k in range(runs)], ignore_index=True)
    judged, holds = by_placebo(tests, placebo)
    return judged[[*KEYS, "p_search_placebo", "p_one_held_placebo", "verdict"]].assign(
        seed=seed, placebo_holds=holds.mean())


def check_placebo(out: Path, panels: int, runs: int, processes: int) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    got = []
    with ProcessPoolExecutor(processes) as pool:
        for one in pool.map(one_placebo_check, [(500 + k, runs) for k in range(panels)]):
            got.append(one)
            say(f"placebo check {len(got)} of {panels}")
    table = pd.concat(got, ignore_index=True)
    table.to_csv(out / "calibration_placebo.csv", index=False)
    small = table["p_search_placebo"] < 0.05
    summary = {"panels": panels, "runs": runs, "share_p_below_0.05": float(small.mean()),
               "by_family": small.groupby(table["family"]).mean().to_dict(),
               "holds_per_panel": float((table["verdict"] == "holds").sum() / panels)}
    (out / "calibration_placebo.json").write_text(json.dumps(plain(summary), indent=1))
    return summary


def calibrate(out: Path, panels: int, processes: int) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(processes) as pool:
        got = []
        for k, one in enumerate(pool.map(one_made_up, range(1, panels + 1))):
            got.append(one)
            say(f"made-up panel {k + 1} of {panels}")
    tests = pd.concat([g["tests"] for g in got], ignore_index=True)
    moves = pd.concat([g["frequency"] for g in got], ignore_index=True)
    tests.to_csv(out / "calibration_tests.csv", index=False)
    moves.to_csv(out / "calibration_frequency.csv", index=False)
    testable = tests[tests["p_search"] < 1]
    summary = {"panels": panels, "share_p_below_0.05": float((testable["p_search"] < 0.05).mean()),
               "by_family": (testable["p_search"] < 0.05).groupby(testable["family"]).mean()
               .to_dict(),
               "held_half_share": float((tests[tests["p_held"] < 1]["p_held"] < 0.05).mean()),
               "holds_per_panel": float((tests["verdict"] == "holds").sum() / panels),
               "limit": 0.08}
    (out / "calibration.json").write_text(json.dumps(plain(summary), indent=1))
    return summary


# ---------------------------------------------------------------------------------------- stages
def real_data(guarded: bool):
    from tests_x_rs_onset_map import data as real

    if guarded:
        from bench import guard

        panel = guard.dev_panel(ID, real.fetch)
        prices, extra = panel.prices, panel.extra
    else:                                     # counts only: before the freeze
        got = real.fetch(None, f"{core.CONFIG['last_year']}-12-31")
        prices, extra = got["prices"], got["extra"]
    data = real.from_panel(prices, extra)
    checked = real.check(data)
    checked["r2_listed"] = len(real.LAST_JOIN["r2"])
    checked["r2_repaired"] = sum(x["repaired"] for x in real.LAST_JOIN["r2"])
    return data, checked


def register(tests: pd.DataFrame, study_cells, team: str) -> int:
    """One registry row per cell (135): the result is a reading, not a Sharpe ratio."""
    from bench import engine, prereg, registry

    pre = prereg.load(ID)
    period = f"{pre.dev_start}:{pre.dev_end}"
    head = tests[(tests["family"] == 1) & (tests["reading"] == "e2") & (tests["horizon"] == 126)]
    rows = pd.concat([head, tests[tests["family"] == 4]])
    meta = {c.name: c for c in study_cells}
    built = []
    for row in rows.itertuples():
        block = meta[row.cell].block if row.cell in meta else "X"
        info = engine.RunInfo(team=team, candidate=ID, hypothesis_id=block, purpose="dev",
                              params={"cell": row.cell})
        note = (f"exploratory map; {row.reading} after {row.horizon} sessions, 2005-2018: "
                f"{row.mean_all:.4f}; {row.verdict}")
        built.append((info, pre.dataset, period, None, note))
    return len(registry.record_many(built))


def run(args) -> None:
    private, folder = private_dir(), results_dir()
    if (folder / "result.json").exists() and not args.overwrite:
        raise SystemExit("result.json exists: nothing run (--overwrite for a rerun)")
    calibration = private / "calibration.json"
    if not calibration.exists():
        raise SystemExit(f"{calibration} is missing: run --stage calibrate --out {private} first")
    private.mkdir(parents=True, exist_ok=True)
    data, checked = real_data(guarded=True)
    if checked["problems"]:
        raise SystemExit(f"data check failed, nothing run: {checked['problems']}")
    say("data check ok")
    looked = probe(data)
    if not looked["ok"]:
        raise SystemExit(f"look-ahead probe failed, nothing run: {looked['moved'][:5]}")
    say("look-ahead probe ok")
    tables = build.build_map(data)
    say("map done")
    path = private / "study.pkl"
    pd.to_pickle(slim(data), path)
    fakes = placebos(path, args.placebos, args.processes)
    path.unlink()
    placebo = pd.concat([x["tests"] for x in fakes], ignore_index=True)
    placebo.to_csv(private / "placebo_tests.csv", index=False)
    tests = tables["tests"]
    made_up = json.loads(calibration.read_text())
    if made_up["share_p_below_0.05"] > made_up["limit"]:
        tests, per_run = by_placebo(tests, placebo)
        tables["tests"] = tests
    else:
        per_run = placebo.assign(h=placebo["verdict"] == "holds").groupby("run")["h"].sum()
    per_run = pd.Series(np.asarray(per_run))
    drifting = pd.read_csv(private / "calibration_frequency.csv").groupby(
        ["data", "setting", "frequency"])[["movement_ratio", "first_to_last"]]
    beside = drifting.mean().add_prefix("made_up_").join(
        drifting.quantile(0.95).add_prefix("made_up_p95_")).reset_index()
    tables["frequency"] = tables["frequency"].merge(beside, how="left",
                                                    on=["data", "setting", "frequency"])
    carried = np.array([x["carry_over"] for x in fakes])
    real = tables["carry_over"]
    result = {"id": ID, "exploratory": True, "tier": None, "data_check": checked, "probe": looked,
              "calibration": made_up,
              "verdicts": tests.groupby(["family", "verdict"]).size().unstack(fill_value=0)
              .to_dict("index"),
              "holds": int((tests["verdict"] == "holds").sum()),
              "placebo_holds": {"mean": float(per_run.mean()), "median": float(per_run.median()),
                                "p95": float(per_run.quantile(0.95)), "max": int(per_run.max())},
              "carry_over": {"rank_correlation": real, "placebo_mean": float(np.nanmean(carried)),
                             "p": float((1 + (carried >= real).sum()) / (1 + len(carried)))},
              "sector_test": tables["sector_test"], "drift_test": tables["drift_test"]}
    folder.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        if isinstance(table, pd.DataFrame):
            where = private if name in PRIVATE_TABLES else folder
            table.to_csv(where / f"{name}.csv", index=False, float_format="%.6g")
    result["registry_rows"] = register(tests, core.cells(core.Features(data)), args.team)
    (folder / "result.json").write_text(json.dumps(plain(result), indent=1) + "\n")
    say(f"written: {folder}")


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--stage", required=True,
                        choices=("check", "calibrate", "check_placebo", "run"))
    parser.add_argument("--out", type=Path, help="folder of the calibration")
    parser.add_argument("--panels", type=int, default=core.CONFIG["frequency"]["made_up_panels"])
    parser.add_argument("--placebos", type=int, default=core.CONFIG["placebo_runs"])
    parser.add_argument("--processes", type=int, default=2, choices=(1, 2))
    parser.add_argument("--team", default="x_rs_onset_map developer")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)
    if args.stage == "check":
        print(json.dumps(plain(real_data(guarded=False)[1]), indent=1))
    elif args.stage == "calibrate":
        print(json.dumps(plain(calibrate(args.out or private_dir(), args.panels,
                                         args.processes)), indent=1))
    elif args.stage == "check_placebo":
        print(json.dumps(plain(check_placebo(args.out or private_dir(), args.panels, args.placebos,
                                             args.processes)), indent=1))
    else:
        run(args)


if __name__ == "__main__":
    main()
