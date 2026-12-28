"""Run stage 2 of the second chart engine (plan: docs/research/next-level/prereg/crypto_engine2.md).

    export QUANTDESK_STORE=<main checkout>/data/store
    PY=<python>; RUN=scripts/nl/tests_crypto_engine2/run_engine2.py
    $PY $RUN --stage check          # tiny made-up markets through every path to the last file
    $PY $RUN --stage calibrate      # the noise check; can be stopped, goes on
    $PY $RUN --stage coverage       # real data to 2024: how many cases, no outcome
    $PY $RUN --stage recognition    # frozen plan only: the owner's second round
    $PY $RUN --stage run            # frozen plan only: everything, once

Statistics go to docs/research/next-level/results/crypto_engine2/, tables of cases to the store,
nl_results/crypto_engine2/stage2/ (never committed). No bar after 2024-12-31 is read.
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
    os.environ.setdefault(_k, "1")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tests_crypto_engine2 import (  # noqa: E402
    books2,
    noise2,
    panel,
    round2,
    seeing,
)
from tests_crypto_engine2 import judge2 as jg  # noqa: E402
from tests_crypto_engine2.noise2 import plain  # noqa: E402
from tests_crypto_engine2.stage2 import (  # noqa: E402
    BASE,
    CAL,
    FORECAST,
    FOUR,
    ID,
    MONEY,
    TESTS,
    WORDS,
    code_state,
    definitions,
    refuse_locked,
)

DRAWS = CAL["draws"]


def say(text: str) -> None:
    print(time.strftime("%H:%M:%S"), text, flush=True)


def write(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(plain(obj), indent=1, allow_nan=False) + "\n")


def private() -> Path:
    from quantdesk import store

    return store.root() / "nl_results" / "crypto_engine2"


def results() -> Path:
    from bench import registry

    return registry.research_dir() / "results" / ID


# ------------------------------------------------------------------------------------ counts
def count_cases(p: panel.Panel4, seen: seeing.Seen) -> dict:
    """Cases by kind, year and class. No break, no direction, no return."""
    e, q, t, names = seen.events, seen.pauses, seen.touches, BASE["classes"]["names"]
    k = jg.his(e, seen.limits)

    def of(f: pd.DataFrame) -> dict:
        return {"cases": len(f), "weeks": int(f["week"].nunique()),
                "years": f.groupby("year").size().to_dict(),
                "classes": {n: int((f["cls"] == g).sum()) for g, n in enumerate(names)}}
    sym = (e["family"] == "symmetrical triangle").to_numpy()
    down = (e["way"] < 0).to_numpy()
    sq = seeing.strong(q, seen.limits).to_numpy()
    return {"panel": {"coins": p.pool.shape[1], "coin_bars": int(p.use.sum()), "weeks": p.weeks,
                      "coins_a_bar": float(p.pool[p.year >= 2020].sum(axis=1).mean()), **p.notes},
            "events": of(e), "events_by_name": e.groupby("name").size().to_dict(),
            "four_families": of(e[e["family"].isin(FOUR)]),
            "D1": of(e[k]), "D2": of(e[k & down]), "D3": of(e[k & sym]),
            "D4": of(e[k & sym & down]), "up": of(e[k & ~down]),
            "P": of(e[np.isfinite(e["gauge"].to_numpy(float))]),
            "pauses": of(q), "pauses_strong_and_loud": of(q[sq]),
            "Z_strong_zones_reached": of(t[t["real"].astype(bool)]),
            "Z_random_levels_reached": of(t[~t["real"].astype(bool)]),
            "strong_supports_reached": int((t["real"].astype(bool) & (t["side"] < 0)).sum()),
            "busiest_three_weeks_share": {n: float(
                e[m]["week"].value_counts()[:3].sum() / max(m.sum(), 1))
                for n, m in (("D1", k), ("D2", k & down), ("P", np.ones(len(e), bool)))},
            "limits": seen.limits}


def coverage(end, processes: int) -> dict:
    """Real data to 2024. The reading is told to attach no outcome."""
    from crypto_base import tables

    w = tables.load(refuse_locked(end), fine=False)
    say("tables loaded")
    p = panel.of_world(w)
    out = panel.check(p)
    seen = seeing.look(p, draws=0, processes=processes, outcomes=False, say=say)
    left = [k for f in (seen.events, seen.pauses, seen.touches) for k in (
        "first", "broke", "turned") if k in f and f[k].notna().any()]
    if left:
        raise SystemExit(f"an outcome was attached: {left}")
    return {"checks": out, **count_cases(p, seen), "data_version": tables.version(),
            "code_state": code_state(), "definitions": definitions(),
            "unpriced_eligible_coin_bars": int((p.pool & ~p.u.priced[np.maximum(panel.wd.day_of(
                np.arange(len(p.days)), 240), 0)]).sum())}


# ------------------------------------------------------------------------------- the whole path
def judged(w, p: panel.Panel4, seen: seeing.Seen, kept: dict, folder: Path, draws: int,
           every: bool = False, keep=None, change=None) -> dict:
    """From the cases to the last file. For the checks: ``every``, books of all money tests;
    ``change``, what is done to the cases before they are judged."""
    folder.mkdir(parents=True, exist_ok=True)
    if kept.get("drop_new_sorts"):
        seen = without_new_sorts(seen)
    c = jg.cases(p, seen, tuple(kept["dropped"]))
    c = change(c) if change else c
    f = jg.table(c, draws)
    held = books2.of_tests(f, p, c, w, draws, every, keep)
    held.to_csv(folder / "books.csv", index=False)
    f = books2.final(f, held)
    f.insert(1, "claim", f["test"].map(WORDS))
    f.to_csv(folder / "tests.csv", index=False)
    jg.described(c, draws).to_csv(folder / "described.csv", index=False)
    write(folder / "counts.json", count_cases(p, seen) | {"balance_of_the_pauses": c.balance})
    return {"tests": len(f), "in_set": f.loc[f["in_set"], "test"].tolist(),
            "verdicts": dict(zip(f["test"], f["verdict"], strict=True)),
            "won": f.loc[f["verdict"] == "won", "test"].tolist(),
            "passes": f.loc[f["verdict"] == "passes", "test"].tolist(),
            "outcome": outcome(f, kept), "falsified": falsified(f)}


def without_new_sorts(seen: seeing.Seen) -> seeing.Seen:
    """Long flags are out. Breaks against the books are no kind of event here: an event has not
    broken yet."""
    from dataclasses import replace

    def keep(f):
        return f[~((f["family"] == "flag") & (f["n"] > 21))].reset_index(drop=True)
    return replace(seen, events=keep(seen.events), dealt=keep(seen.dealt))


def outcome(f: pd.DataFrame, kept: dict) -> str:
    """The name of the plan's section 8."""
    v = dict(zip(f["test"], f["verdict"], strict=True))
    if any(v[t] == "passes" for t in MONEY):
        return "a money test passes: the owner decides on one read of 2025 and 2026"
    if any(v[t] == "won" for t in FORECAST):
        return "reading aid with a hint"
    return "reading aid without a direction"


def falsified(f: pd.DataFrame) -> dict:
    """True: "not shown"."""
    v = dict(zip(f["test"], f["verdict"], strict=True))
    return {"a_pattern_goes_on_with_a_strong_loud_impulse": v["D1"] != "won",
            "it_does_so_after_a_fall": v["D2"] != "won",
            "symmetrical_triangles_do": v["D3"] != "won" and v["D4"] != "won",
            "strong_zones_turn_the_price": v["Z"] != "won",
            "pressure_tells_the_side": v["P"] != "won",
            "it_pays": not any(v[t] == "passes" for t in MONEY)}


# ------------------------------------------------------------------------------------- check
def lifted(c: jg.Cases) -> jg.Cases:
    """Large effects in every test. The small market lasts one year: its weeks are dealt over five,
    since a find has to hold in four of them."""
    from dataclasses import replace

    rng = np.random.default_rng(1)
    c = replace(c, events=c.events.assign(year=2020 + c.events["week"] % 5), seen=replace(
        c.seen, touches=c.seen.touches.assign(year=2020 + c.seen.touches["week"] % 5)))
    for effect, size in (("go_on", 0.4), ("zone", 0.25), ("pressure", 0.6), ("money", 0.2)):
        c = noise2.planted(c, effect, size, rng)
    return c


def check(folder: Path | None = None) -> dict:
    """Every path on tiny made-up markets: a full result, one without any find, one without any
    case at all, one with kinds dropped, a small noise check, and the gate that has to refuse it."""
    began, out = time.time(), {}
    folder = folder or Path(tempfile.mkdtemp(prefix=f"{ID}_"))
    files = {"books.csv", "tests.csv", "described.csv", "counts.json"}
    with np.errstate(all="ignore"):
        w, p, seen, _ = noise2.read({"kind": "money", "size": 0.05, "seed": 11}, 44, "2023-01-01",
                                    1.0, "2023-12-31")
        kept = round2.everything_kept()
        out["full"] = judged(w, p, seen, kept, folder / "full", 200, every=True, change=lifted)
        out["dropped"] = judged(w, p, seen, kept | {
            "dropped": ["flag", "bear_flag", "rectangle"], "drop_new_sorts": True},
            folder / "dropped", 200)
        out["no_find"] = judged(w, p, seen, kept, folder / "no_find", 200)
        none = seeing.Seen(*(getattr(seen, k).iloc[:0] for k in seeing.COLUMNS))
        out["no_case"] = judged(w, p, none, kept, folder / "no_case", 200, every=True)
    for name in ("full", "dropped", "no_find", "no_case"):
        have = {x.name for x in (folder / name).iterdir()}
        if have != files or len(pd.read_csv(folder / name / "tests.csv")) != len(TESTS):
            raise SystemExit(f"{name}: {sorted(files ^ have)}")
    if not {"Z", "P"} <= set(out["full"]["won"]) or "M4" not in out["full"]["in_set"] or (
            out["full"]["outcome"] != "reading aid with a hint"):
        raise SystemExit(f"what was planted is not in the result: {out['full']}")
    if set(out["no_case"]["verdicts"].values()) != {"too few cases"}:
        raise SystemExit("a test without a case has a verdict")
    small = noise2.run(folder / "noise", dict.fromkeys(noise2.KINDS, 1), 16, "2022-06-01", 200,
                       {k: v[-1:] for k, v in CAL["curve"].items()}, 4, say)
    if small["passed"] or small["complete"]:
        raise SystemExit("a small noise check opens the gate")
    out["small_noise_check"] = {"passed": small["passed"], "reasons": small["reasons"]}
    return out | {"folder": str(folder), "seconds": round(time.time() - began)}


# -------------------------------------------------------------------------------------- gates
def noise_check() -> dict:
    path = private() / "stage2" / "calibration" / "calibration.json"
    if not path.exists():
        raise SystemExit("run --stage calibrate first")
    got = json.loads(path.read_text())
    if got.get("code_state") != code_state():
        raise SystemExit("the noise check belongs to other code or settings: run it again")
    if got.get("full") is not True or got.get("complete") is not True:
        raise SystemExit("the noise check was not run in full")
    if got.get("passed") is not True or got.get("reasons") != []:
        raise SystemExit(f"the noise check failed, nothing is run: {got.get('reasons')}")
    for k in ("noise", "spreads", "momentum", "planted", "power"):
        if not got.get(k):
            raise SystemExit(f"the noise check says nothing about {k}")
    return got


def the_marks(path: Path | None) -> tuple[Path, dict]:
    found = path or round2.newest(private() / "mark2")
    return found, round2.read(found)


def stage_recognition(args) -> dict:
    from bench import prereg

    prereg.require_frozen(ID)                                 # the bars stand before he is read
    path, got = the_marks(args.marks)
    write(private() / "stage2" / "recognition.json", got | {"file": path.name})
    return got


def stage_run(args) -> None:
    from bench import engine, guard, prereg, registry
    from crypto_base import tables

    pre, frozen = prereg.require_frozen(ID)                   # refuses before any data is opened
    noise = noise_check()
    if pd.Timestamp(args.end) != pd.Timestamp(BASE["dev_end"]):
        raise SystemExit("a run reads the whole development period: leave --end out")
    if definitions() not in pre.path.read_text():
        raise SystemExit("the plan names other definitions of the detector and the context")
    folder = results()
    if folder.exists() and any(folder.iterdir()):
        raise SystemExit(f"{folder} is not empty")
    if not BASE["data_version"] or tables.version() != BASE["data_version"]:
        raise SystemExit("the development tables are not those of the plan's data version")
    marks, kept = the_marks(args.marks)
    meta = {"id": ID, "exploratory": True, "tier": None, "calibration": noise,
            "data_version": BASE["data_version"], "code_state": code_state(),
            "definitions": definitions(), "frozen_commit": frozen["commit"]}
    if not kept["go_on"]:
        write(folder / "recognition.json", kept | {"file": marks.name})
        write(folder / "result.json", meta | {
            "outcome": "the engine stays closed", "reasons": kept["reasons"], "tests": 0})
        return say("recognition fails: no price was read")
    from tests_crypto_map.run_map import fetch

    bench_panel = guard.dev_panel(ID, fetch)
    w = tables.load(args.end, fine=False)                     # refuses an unlisted token swap
    say("tables loaded")
    p = panel.of_world(w)
    checks = panel.check(p)
    seen = seeing.look(p, processes=args.processes, say=say)
    where = private() / "stage2" / "run"
    where.mkdir(parents=True, exist_ok=True)
    for k in seeing.COLUMNS:
        getattr(seen, k).to_parquet(where / f"{k}.parquet", index=False)
    say("all coins read")
    leaks = noise2.leaks(p, seen)
    if any(leaks.values()):
        raise SystemExit(f"cases that may not be there: {leaks}")
    write(folder / "recognition.json", kept | {"file": marks.name})
    got = judged(w, p, seen, kept, folder, DRAWS, keep=lambda name, path: books2.through_bench(
        path, name, bench_panel, args.team, w.usdt))
    f = pd.read_csv(folder / "tests.csv")
    period = f"{pre.dev_start}:{pre.dev_end}"
    rows = [(engine.RunInfo(team=args.team, candidate=ID, hypothesis_id=r.test, purpose="dev",
                            params={"test": r.test, "code": code_state()[:10]}), pre.dataset,
             period, None, f"estimate {r.estimate:.6f}, p {r.p:.4f}; {r.verdict}")
            for r in f.itertuples()]
    registry.record_many(rows)
    write(folder / "result.json", meta | got | {"checks": checks | leaks,
                                                "registry_rows": len(rows)})
    say(f"written: {folder}")


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--stage", required=True, choices=("check", "calibrate", "coverage",
                                                           "recognition", "run"))
    parser.add_argument("--end", default=BASE["dev_end"],
                        help="last day of data; later than 2024-12-31 is refused")
    parser.add_argument("--processes", type=int, default=8, choices=range(1, 9))
    parser.add_argument("--marks", type=Path, help="recognition, run: this file of marks")
    parser.add_argument("--folder", type=Path, help="check, calibrate: write here instead")
    parser.add_argument("--team", default="crypto_engine2 runner")
    args = parser.parse_args(argv)
    refuse_locked(args.end)
    if args.stage == "check":
        out = check(args.folder)
    elif args.stage == "calibrate":
        out = noise2.run(args.folder or private() / "stage2" / "calibration",
                         processes=args.processes, say=say)
    elif args.stage == "coverage":
        out = coverage(args.end, args.processes)
        write(private() / "stage2" / "coverage.json", out)
    elif args.stage == "recognition":
        out = stage_recognition(args)
    else:
        return stage_run(args)
    print(json.dumps(plain(out), indent=1))
    peak = max(resource.getrusage(k).ru_maxrss for k in (resource.RUSAGE_SELF,
                                                         resource.RUSAGE_CHILDREN)) / 1e9
    say(f"largest memory of one process: {peak:.1f} GB")


if __name__ == "__main__":
    main()
