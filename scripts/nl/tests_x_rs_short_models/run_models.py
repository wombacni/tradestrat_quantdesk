"""Run the model test (plan: docs/research/next-level/prereg/x_rs_short_models.md).

    export QUANTDESK_STORE=<main checkout>/data/store
    PY=<python>; RUN=scripts/nl/tests_x_rs_short_models/run_models.py
    $PY $RUN --check               # made-up panel, small networks, every step, a temporary folder
    $PY $RUN --time                # made-up panel of the real size: seconds per fit, no reading
    $PY $RUN --stage calibrate     # made-up panels: noise check and power, stored for the run
    $PY $RUN --stage run           # frozen plan, and only after the parent map has its result

Statistics: docs/research/next-level/results/x_rs_short_models/; forecasts by stock and weekly
series: the store, under nl_results/x_rs_short_models/ (never committed). Data come from the
parent's loaders, which refuse every date after 31 December 2021.
"""

from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import json
import os
import sys
import tempfile
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
# before numpy, scikit-learn and the parent's modules, which set one thread
_THREADS = yaml.safe_load((ROOT / "config" / "research" / "rs_short_models.yaml").read_text())
os.environ.setdefault("OMP_NUM_THREADS", str(_THREADS["threads"]))
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from tests_x_rs_short_map import data as real  # noqa: E402
from tests_x_rs_short_map import fake  # noqa: E402
from tests_x_rs_short_map.run_map import coverage, drop_unmeasurable, plain, write  # noqa: E402

from tests_x_rs_short_models import book, features, walk  # noqa: E402
from tests_x_rs_short_models import evaluate as ev  # noqa: E402
from tests_x_rs_short_models.settings import CONFIG, ID, PARENT, PARENT_ID  # noqa: E402

CAL, H = CONFIG["calibration"], CONFIG["horizons"]
say = walk.say


def results_dir(name: str = ID) -> Path:
    from bench import registry

    return registry.research_dir() / "results" / name


def config_code() -> str:
    """Of the constants of this test and of its parent, without the code of the minute archive."""
    text = json.dumps([CONFIG, {k: v for k, v in PARENT.items() if k != "minute_version"}],
                      sort_keys=True, default=str)
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def private_dir() -> Path:
    return real.cache_dir().parent / ID


@contextlib.contextmanager
def small():
    """Tiny models for --check and the tests; the real sizes come back afterwards."""
    kept = copy.deepcopy(CONFIG["models"])
    m = CONFIG["models"]
    m["M1"].update(leaves=[4, 8], rows_a_leaf=[100], rounds=30, patience=10)
    m["M2"].update(sizes=[{"layers": 2, "units": 32, "dropout": 0.1}], passes=10, patience=3,
                   batch=256)
    m["M3"].update(sizes=[{"layers": 1, "units": 16, "heads": 2, "inner": 32, "dropout": 0.1}],
                   passes=2, patience=1)
    try:
        yield
    finally:
        for k, v in kept.items():
            m[k].clear()
            m[k].update(v)


# ------------------------------------------------------------------------------- one panel
def readings(s: features.Sample, forecasts: dict, h: int) -> tuple[np.ndarray, dict, dict]:
    """(rows of the test period, readings of every model and simple rule, those of the forecasts
    made neutral to volatility). Each model's weekly table also gets ``ic_both``: its rank
    correlation when the past month's return is taken out as well (described, never judged)."""
    rows = np.flatnonzero(np.isfinite(next(iter(forecasts.values()))))
    reads = {k: ev.read(v[rows], s, rows, h) for k, v in forecasts.items()}
    reads |= {k: ev.read(s.simple[k][rows], s, rows, h) for k in ev.SIMPLE}
    flat = {k: ev.read(ev.neutral(v[rows], s, rows), s, rows, h) for k, v in forecasts.items()}
    for k, v in forecasts.items():
        both = ev.read(ev.neutral(v[rows], s, rows, month=True), s, rows, h)
        reads[k].weekly["ic_both"] = both.weekly["ic"]
    return rows, reads, flat


def refits(by_schedule: dict[str, dict], draws: int | None) -> pd.DataFrame:
    """Quarterly and monthly minus yearly, per model and averaged over the learned models."""
    out = []
    for name in ("quarterly", "monthly"):
        if name not in by_schedule:
            continue
        for k in ("ic", "top_net"):
            gaps = {m: by_schedule[name][m].weekly[k] - by_schedule["yearly"][m].weekly[k]
                    for m in walk.MODELS if m in by_schedule[name]}
            gaps["average of the learned"] = pd.concat(
                [gaps[m] for m in ev.LEARNED if m in gaps], axis=1).mean(axis=1)
            out += [{"schedule": name, "model": m, "reading": k, **ev.summarise(x, draws)}
                    for m, x in gaps.items()]
    return pd.DataFrame(out)


PAIRS = [(m, "M0") for m in ev.LEARNED] + [(m, r) for m in walk.MODELS for r in ev.SIMPLE] \
    + [("M3+", "M2")]


def run_panel(panel: real.Panel, folder: Path, private: Path, seeds: int | None = None,
              draws: int | None = None, team: str | None = None, real_run: bool = False,
              device: str | None = None) -> dict:
    folder.mkdir(parents=True, exist_ok=True)
    private.mkdir(parents=True, exist_ok=True)
    s = features.build(panel)
    say(f"sample: {len(s)} rows, {s.x.shape[1]} columns")
    h, tables, weekly = H["headline"], [], {}
    out, log = walk.walk(s, h, tuple(CONFIG["walk"]["schedules"]), seeds, device=device)
    by, by_flat = {}, {}
    for name, forecasts in out.items():
        rows, by[name], flat = readings(s, forecasts, h)
        tables.append(ev.overview(by[name], draws).assign(schedule=name, h=h, neutral=False))
        tables.append(ev.overview(flat, draws).assign(schedule=name, h=h, neutral=True))
        by_flat[name] = flat
        if name == "yearly":
            headline_rows, headline_flat = rows, flat
        weekly |= {f"{name} H{h} {k}": r.weekly for k, r in by[name].items()}
    beside, more = walk.walk(s, H["beside"], ("yearly",), seeds, device=device)
    _, reads2, flat2 = readings(s, beside["yearly"], H["beside"])
    for reads, neutral in ((reads2, False), (flat2, True)):
        tables.append(ev.overview(reads, draws).assign(schedule="yearly", h=H["beside"],
                                                       neutral=neutral))
    family = ev.family(by["yearly"], headline_flat, draws)
    versus = pd.concat([ev.versus(a | {k: b[k] for k in ev.SIMPLE}, PAIRS, draws)
                        .assign(h=z, neutral=n) for a, b, z, n in (
                            (by["yearly"], by["yearly"], h, False),
                            (headline_flat, by["yearly"], h, True),
                            (reads2, reads2, H["beside"], False),
                            (flat2, reads2, H["beside"], True))])
    again = pd.concat([refits(by, draws).assign(neutral=False),
                       refits(by_flat, draws).assign(neutral=True)])
    books = book.run(panel, s, headline_rows, {m: by["yearly"][m].top for m in walk.MODELS}, h,
                     team, real_run, draws)
    overview = pd.concat(tables, ignore_index=True)
    fits = [{**x, "settings": json.dumps(plain(x["settings"])),
             "seconds": round(sum(x["seconds"].values()), 1)} for x in log + more]
    for name, t in (("tests", family), ("models", overview), ("versus", versus),
                    ("refit", again), ("books", books), ("fits", pd.DataFrame(fits))):
        t.to_csv(folder / f"{name}.csv", index=False)
    pd.concat(weekly, names=["forecast", "date"]).to_parquet(private / "weekly.parquet")
    np.savez(private / "forecasts.npz", row=s.row, stock=s.stock,
             names=np.array(panel.names, dtype=object),
             **{f"{k}|{m}": v for k, own in out.items() for m, v in own.items()},
             **{f"H{H['beside']}|{m}": v for m, v in beside["yearly"].items()})
    flat_ic = {m: ev.summarise(headline_flat[m].weekly["ic"], draws) for m in ev.LEARNED}
    return {"sample_rows": len(s), "test_weeks": int(family["weeks"].max()),
            "passes": family.loc[family["passes"], "test"].tolist(),
            "falsifiers": falsifiers(family, flat_ic, by["yearly"], again, versus, h),
            "what_follows": follows(family, books),
            "hours_of_fitting": sum(x["seconds"] for x in fits) / 3600}


def falsifiers(t: pd.DataFrame, flat_ic: dict, reads: dict, again: pd.DataFrame,
               versus: pd.DataFrame, h: int) -> dict:
    def none(text):
        return not t.loc[t["test"].str.endswith(text), "passes"].any()
    average = again[again["model"].eq("average of the learned") & again["reading"].eq("ic")
                    & again["neutral"]]
    plus = versus[(versus["a"] == "M3+") & (versus["b"] == "M2") & (versus["reading"] == "ic")
                  & (versus["h"] == h) & versus["neutral"]]
    return {"nothing_to_learn": none("rank correlation above zero"),
            "adds_nothing_to_ridge": none("better than ridge"),
            "it_learned_volatility": {
                m: bool(not flat_ic[m]["low"] > 0) for m in flat_ic},
            "correlation_with_volatility": {
                m: float(reads[m].weekly["with_volatility"].mean()) for m in flat_ic},
            "no_gain_after_costs": none("after costs above zero"),
            "half_hours_add_nothing": not bool(
                (plus["low"] > CONFIG["read"]["margins"]["M3+"]).any()),
            "refitting_more_often_adds_nothing": not bool((average["low"] > 0).any())}


def follows(t: pd.DataFrame, books: pd.DataFrame) -> dict:
    """The plan's section 9: all three tests of a model and its book against its own thirds."""
    all_three = [m for m, own in t.groupby("model", sort=False) if own["passes"].all()]
    good = books.set_index("model")["beats_its_thirds"]
    chosen = [m for m in all_three if good[m]]
    return {"pass_all_three": all_three, "and_the_book": chosen,
            "next": "one pre-registered rule to the owner" if chosen else "the line is closed"}


# -------------------------------------------------------------------------------- calibrate
def one_panel(seed: int, lead: float, steady: float, stocks: int, seeds: int,
              draws: int | None = None) -> dict:
    g = fake.make(seed, stocks=stocks, lead=lead, steady=steady)
    panel = real.from_panel(g["prices"], g["extra"], g["minutes"])
    s = features.build(panel)
    h = H["headline"]
    out, _ = walk.walk(s, h, ("yearly",), seeds, talk=False)
    _, reads, flat = readings(s, out["yearly"], h)
    t = ev.family(reads, flat, draws)
    line = {"seed": seed, "lead": lead, "steady": steady, "config": config_code(),
            "stocks": stocks, "any_pass": bool(t["passes"].any()),
            "p_below_0.05": float((t["p"] < 0.05).mean())}
    for m in walk.MODELS:
        line[f"ic {m}"] = float(flat[m].weekly["ic"].mean())
        line[f"ic as made {m}"] = float(reads[m].weekly["ic"].mean())
        line[f"vol {m}"] = float(reads[m].weekly["with_volatility"].mean())
    for r in t.itertuples():
        line[f"pass {r.test}"] = bool(r.passes)
        if r.test.endswith("rank correlation above zero"):
            line[f"found {r.model}"] = bool(r.raw_p < 0.05)
    return line


def wide_panel(seed: int, stocks: int, draws: int | None = None) -> dict:
    """A no-effect panel as wide as the real one, cheap models only: the p of every confirmatory
    reading, and of the rank correlation of the forecast as made (shown, not judged)."""
    g = fake.make(seed, stocks=stocks)
    s = features.build(real.from_panel(g["prices"], g["extra"], g["minutes"]))
    h, which = H["headline"], tuple(CAL["real_size"]["models"])
    out, _ = walk.walk(s, h, ("yearly",), 1, which=which, talk=False)
    _, reads, flat = readings(s, out["yearly"], h)
    line = {"seed": seed, "config": config_code(), "stocks": stocks}

    def put(name, x):
        got = ev.summarise(x, draws)
        line.update({f"mean {name}": got["mean"], f"p {name}": got["p"]})
    for m in which:
        put(f"{m} rank correlation", flat[m].weekly["ic"])
        put(f"{m} top tenth after costs", reads[m].weekly["top_net"])
        put(f"{m} top tenth before costs", reads[m].weekly["top_e1"])
        put(f"{m} as made", reads[m].weekly["ic"])
        put(f"{m} neutral to both", reads[m].weekly["ic_both"])
        if m != "M0":
            put(f"{m} better than ridge", flat[m].weekly["ic"] - flat["M0"].weekly["ic"])
            put(f"{m} better than ridge, as made", reads[m].weekly["ic"]
                - reads["M0"].weekly["ic"])
    return line


def wide_check(folder: Path, panels: int | None = None, stocks: int | None = None,
               draws: int | None = None) -> dict:
    """``wide_panel`` on every seed; finished panels with the same constants are kept."""
    c = CAL["real_size"]
    panels, stocks = panels or c["panels"], stocks or c["stocks"]
    path = folder / "calibration_wide.csv"
    done = pd.read_csv(path).to_dict("records") if path.exists() else []
    done = [d for d in done if d["config"] == config_code() and d["stocks"] == stocks]
    have = {d["seed"] for d in done}
    for seed in range(9000, 9000 + panels):
        if seed not in have:
            done.append(wide_panel(seed, stocks, draws))
            pd.DataFrame(done).to_csv(path, index=False)
            say(f"wide panel {len(done)} of {panels}")
    return wide_verdict(pd.DataFrame(done))


def wide_verdict(got: pd.DataFrame) -> dict:
    names = [k[2:] for k in got if k.startswith("p ")]
    share = {k: float((got[f"p {k}"] < 0.05).mean()) for k in names}
    judged = [k for k in names if "as made" not in k and "neutral to both" not in k]
    return {"panels": len(got), "share_p_below_0.05": share,
            "mean": {k: float(got[f"mean {k}"].mean()) for k in names},
            "passed": bool(max(share[k] for k in judged) <= CAL["real_size"]["p_limit"])}


def calibrate(folder: Path, panels: int | None = None, power: int | None = None,
              stocks: int | None = None, draws: int | None = None) -> dict:
    """Panels already in ``calibration_panels.csv`` with the same constants are not run again."""
    panels, power = panels or CAL["panels"], power or CAL["power_panels"]
    stocks = stocks or CAL["stocks"]
    jobs = [(3000 + k, 0.0, 0.0) for k in range(panels)]
    jobs += [(6000 + k, e, 0.0) for e in CAL["lead"] for k in range(power)]
    jobs += [(8000 + k, 0.0, e) for e in CAL["steady"] for k in range(power)]
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "calibration_panels.csv"
    wide = wide_check(folder, draws=draws)              # cheap, so it comes first
    if not wide["passed"]:
        write(folder / "calibration.json", {"passed": False, "real_size": wide})
        return {"passed": False, "real_size": wide}
    done = pd.read_csv(path).to_dict("records") if path.exists() else []
    done = [d for d in done if d["config"] == config_code() and d["stocks"] == stocks]
    have = {(d["seed"], d["lead"], d["steady"]) for d in done}
    for job in jobs:
        if job not in have:
            done.append(one_panel(*job, stocks, CAL["seeds"], draws))
            pd.DataFrame(done).to_csv(path, index=False)
            say(f"panel {len(done)} of {len(jobs)}")
    got = pd.DataFrame(done)
    out = verdict(got) | {"stocks": stocks, "seeds": CAL["seeds"],
                               "config": config_code(), "real_size": wide}
    write(folder / "calibration.json", out)
    return out


def verdict(got: pd.DataFrame) -> dict:
    """``ic``: of the forecasts neutral to volatility (see ``evaluate.family``)."""
    noise = got[(got["lead"] == 0) & (got["steady"] == 0)]
    ic = noise[[f"ic {m}" for m in ev.LEARNED]]
    error = ic.std(ddof=1) / np.sqrt(len(ic))
    margin = pd.Series({f"ic {m}": CONFIG["read"]["margins"][m] for m in ev.LEARNED})
    t = ((ic.mean() - margin) / error).to_dict()
    tests = [c for c in got if c.startswith("pass ")]
    planted = got[(got["lead"] > 0) | (got["steady"] > 0)]
    power = {f"lead {a:g}, steady {b:g}": {c: float(g[c].mean()) for c in [
        *tests, *(f"ic {m}" for m in walk.MODELS)]} for (a, b), g in
        planted.groupby(["lead", "steady"])}
    large = got[got["lead"] == max(CAL["lead"])]
    # does the machinery learn at all: judged on the forecast as made
    found = {m: bool(large[f"found {m}"].mean() >= 0.75)
             if len(large) else False for m in ev.LEARNED}
    raw = noise[[f"ic as made {m}" for m in ev.LEARNED]].mean().to_dict()
    out = {"panels": len(noise), "mean_ic_as_made": raw,
           "panels_with_a_pass": float(noise["any_pass"].mean()),
           "share_p_below_0.05": float(noise["p_below_0.05"].mean()),
           "mean_ic": ic.mean().to_dict(), "sd_ic": ic.std(ddof=1).to_dict(), "t_ic": t,
           "t_ic_without_margin": (ic.mean() / error).to_dict(),
           "power": power, "largest_effect_found": found}
    out["passed"] = bool(out["panels_with_a_pass"] <= CAL["panel_limit"]
                         and max(t.values()) <= CAL["t_limit"] and all(found.values()))
    return out


# ---------------------------------------------------------------------------------- the run
def ready(overwrite: bool) -> dict:
    """Everything that must be there before real data are opened; returns the noise check."""
    from bench import prereg

    from quantdesk import data_version

    prereg.require_frozen(ID)
    if not (results_dir(PARENT_ID) / "result.json").exists():
        raise SystemExit(f"{PARENT_ID} has no result yet: this test runs after its parent")
    if not PARENT["minute_version"]:
        raise SystemExit("the parent's minute_version is not set")
    data_version.require(PARENT["minute_version"])
    path = private_dir() / "calibration.json"
    if not path.exists():
        raise SystemExit("run --stage calibrate first")
    noise = json.loads(path.read_text())
    if not noise["passed"]:
        raise SystemExit("the noise check failed: nothing run, the lead rules")
    if noise["panels"] < CAL["panels"] or noise["config"] != config_code():
        raise SystemExit("the noise check has fewer panels or other constants than the plan")
    if (results_dir() / "result.json").exists() and not overwrite:
        raise SystemExit(f"{results_dir()} holds a result")
    return noise


def stage_run(args) -> None:
    noise = ready(args.overwrite)
    from bench import guard

    got = guard.dev_panel(ID, real.fetch)
    panel = real.from_panel(got.prices, got.extra, real.half_hours(PARENT["dev_end"]))
    panel.bench = got
    seen = coverage(panel)
    if seen["problems"]:
        raise SystemExit(f"data check failed, nothing run: {seen['problems']}")
    drop_unmeasurable(panel, seen)
    result = run_panel(panel, results_dir(), private_dir(), team=args.team, real_run=True,
                       device=args.device)
    write(results_dir() / "result.json",
          {"id": ID, "parent": PARENT_ID, "exploratory": True, "tier": None, "coverage": seen,
           "calibration": noise, "notes": panel.notes, **result,
           "registry_rows": register(results_dir(), args.team)})
    say(f"written: {results_dir()}")


def register(folder: Path, team: str) -> int:
    """One row per test of the family and one per model, schedule and horizon shown beside."""
    from bench import engine, prereg, registry

    pre = prereg.load(ID)
    period = f"{pre.dev_start}:{pre.dev_end}"

    def row(hypothesis, params, note):
        return (engine.RunInfo(team=team, candidate=ID, hypothesis_id=hypothesis, purpose="dev",
                               params=params), pre.dataset, period, None, note)

    rows = [row("family", {"test": r.test}, f"{r.mean:.5f}, p {r.p:.4f}; {r.verdict}")
            for r in pd.read_csv(folder / "tests.csv").itertuples()]
    shown = pd.read_csv(folder / "models.csv")
    shown = shown[~shown["neutral"] & shown["model"].isin(walk.MODELS)]
    rows += [row("beside", {"model": r.model, "schedule": r.schedule, "h": int(r.h)},
                 f"rank correlation {r.ic:.4f}, top tenth after costs {r.top_net:.5f}")
             for r in shown.itertuples()]
    return len(registry.record_many(rows))


# --------------------------------------------------------------------------------- made up
def check(folder: Path | None = None, device: str | None = None) -> dict:
    """Every step on a small made-up panel with tiny models; nothing in it is a finding."""
    folder = folder or Path(tempfile.mkdtemp(prefix="x_rs_short_models_"))
    with small():
        g = fake.make(11, stocks=120, lead=0.01)
        panel = real.from_panel(g["prices"], g["extra"], g["minutes"])
        drop_unmeasurable(panel, coverage(panel))
        got = run_panel(panel, folder / "results", folder / "private", seeds=2, draws=300,
                        device=device)
    return {"folder": str(folder), "files": sorted(p.name for p in folder.rglob("*.*")), **got}


def timing(stocks: int = 1000, device: str | None = None) -> dict:
    """Seconds of each part of one fit at the real size and sizes of the networks."""
    g = fake.make(21, stocks=stocks)
    s = features.build(real.from_panel(g["prices"], g["extra"], g["minutes"]))
    h, data = H["headline"], walk.md.Inputs(s, walk.md.pick_device(device))
    end = s.days.searchsorted(pd.Timestamp("2019-01-01"))
    clock = time.time()
    got = walk.fit(s, data, h, end, CONFIG["seeds"])
    whole = time.time() - clock
    clock = time.time()
    walk.refresh(s, data, got, end + 21, np.random.default_rng(1))
    return {"device": str(data.device), "sample_rows": len(s), "training_rows": len(got.rows),
            "seconds": got.seconds, "whole_fit": whole, "monthly_update": time.time() - clock,
            "settings": got.settings,
            "weights": {k: v[0].weights() for k, v in got.nets.items()}}


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="made-up panel, tiny models")
    parser.add_argument("--time", action="store_true", help="made-up panel of the real size")
    parser.add_argument("--stage", choices=("calibrate", "run"))
    parser.add_argument("--device", choices=("mps", "cpu"), help="default: the GPU if there is one")
    parser.add_argument("--team", default="x_rs_short_models runner")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)
    if args.check + args.time + bool(args.stage) != 1:
        parser.error("give one of --check, --time, --stage")
    if args.check:
        print(json.dumps(plain(check(device=args.device)), indent=1))
    elif args.time:
        print(json.dumps(plain(timing(device=args.device)), indent=1))
    elif args.stage == "calibrate":
        print(json.dumps(plain(calibrate(private_dir())), indent=1))
    else:
        stage_run(args)


if __name__ == "__main__":
    main()
