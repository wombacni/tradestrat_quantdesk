"""Run the map x_rs_short_map (plan: docs/research/next-level/prereg/x_rs_short_map.md).

    export QUANTDESK_STORE=<main checkout>/data/store
    PY=<python>; RUN=scripts/nl/tests_x_rs_short_map/run_map.py
    $PY $RUN --check               # made-up panel, every step, files into a temporary folder
    $PY $RUN --stage half_hours    # real data: cut the minute bars once (no outcome)
    $PY $RUN --stage coverage      # real data: counts and dates only, no outcome is computed
    $PY $RUN --stage calibrate     # made-up data: noise rate and power, stored for the run
    $PY $RUN --stage run           # frozen plan only: part 1, then parts 2 and 3

Statistics: docs/research/next-level/results/x_rs_short_map/; arrays by stock: the store, under
nl_results/x_rs_short_map/ (never committed). Dates after 31 December 2021 are refused by the
loaders (``data.refuse_locked``).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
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

from tests_x_rs_short_map import data as real  # noqa: E402
from tests_x_rs_short_map import evaluate, fake  # noqa: E402
from tests_x_rs_short_map.settings import CONFIG, ID  # noqa: E402

CAL = CONFIG["calibration"]


def say(text: str) -> None:
    print(time.strftime("%H:%M:%S"), text, flush=True)


def plain(x):
    if isinstance(x, dict):
        return {str(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    if isinstance(x, (np.floating, float)):
        return None if not np.isfinite(x) else float(x)
    if isinstance(x, (np.integer, np.bool_)):
        return x.item()
    return x


def results_dir() -> Path:
    from bench import registry

    return registry.research_dir() / "results" / ID


def write(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(plain(obj), indent=1) + "\n")


# ----------------------------------------------------------------------------------- coverage
def coverage(panel: real.Panel) -> dict:
    """Counts only: eligible stocks, minute coverage by liquidity third and year, events."""
    rows = evaluate.event_rows(panel)
    years = panel.days.year.to_numpy()
    out = {"first": str(panel.days[0].date()), "last": str(panel.days[-1].date()),
           "series": len(panel.names), "event_days": len(rows), "years": {}, "problems": []}
    covered = None if panel.hn is None else panel.hn >= CONFIG["minutes"]["covered_session"]
    for y in np.unique(years[rows]):
        d = years == y
        e = panel.eligible[d]
        one = {"eligible_a_day": float(e.sum(axis=1).mean()),
               "gone_by_the_end": float((e & (panel.end_row < len(panel.days))[None, :])
                                        .sum(axis=1).mean())}
        if covered is not None:
            for g, name in enumerate(("low", "mid", "high")):
                use = e & (panel.third[d] == g)
                one[f"minutes_covered_{name}"] = (float(covered[d][use].mean()) if use.any()
                                                  else None)
        out["years"][int(y)] = one
    if covered is not None:
        low = panel.eligible & (panel.third == 0)
        low[: rows[0]] = False                               # development days only
        share = float(covered[low].mean()) if low.any() else 0.0
        out["lowest_third_covered"] = share
        out["lowest_third_measurable"] = share >= CONFIG["minutes"]["third_measurable"]
    count = panel.eligible[rows].sum(axis=1)
    out["thin_event_days"] = {str(panel.days[r].date()): int(n)
                              for r, n in zip(rows, count, strict=True)
                              if n < np.median(count) / 3}
    if len(out["thin_event_days"]) > 3:
        out["problems"].append("more than three event days have fewer than a third of the "
                               "usual number of eligible stocks")
    return out


def drop_unmeasurable(panel: real.Panel, seen: dict) -> None:
    """The plan: below the stated coverage the lowest third takes no part in the minute blocks."""
    if panel.hn is not None and not seen.get("lowest_third_measurable", True):
        panel.notes["lowest third"] = "minute blocks not measurable"


# -------------------------------------------------------------------------------------- parts
def run_panel(panel: real.Panel, folder: Path, runs: int, draws: int, team: str | None = None,
              real_run: bool = False) -> dict:
    folder.mkdir(parents=True, exist_ok=True)
    prepared = evaluate.prepare(panel)
    table = evaluate.evaluate(prepared, runs=runs, draws=draws)
    table.to_csv(folder / "tests.csv", index=False)
    say("part 1 stored")
    out = {"cells": len(table), "passes": table.loc[table["verdict"] != "open", "cell"].tolist(),
           "share_p_below_0.05": float((table["p"] < 0.05).mean()),
           "by_family": {k: {"cells": len(g), "in_set": int(g["in_set"].sum()),
                             "passes": int((g["verdict"] == "passes").sum()),
                             "mean": float(g["mean"].mean())}
                         for k, g in table.groupby("family")}}
    out["a2_average"] = evaluate.family_average(prepared, "A2", draws)
    from tests_x_rs_short_map import books, describe

    out["described"] = describe.run(prepared, folder, draws=draws, table=table)
    say("part 2 done")
    out["tradable"] = books.run(prepared, table, folder, draws=draws, team=team,
                                register=real_run)
    say("part 3 done")
    out["falsifiers"] = falsifiers(table, out)
    return out


def falsifiers(t: pd.DataFrame, out: dict) -> dict:
    a2 = t[t["family"] == "A2"]
    b = t[t["family"] == "B"]
    passed = b[b["verdict"] != "open"]
    twins = {"steady_h": "steady_d"}
    minute_only = any(r.minute and not ((passed["block"] == twins.get(r.block, "")) &
                                        (passed["window"] == r.window) &
                                        (passed["horizon"] == r.horizon)).any()
                      for r in passed.itertuples())
    entry = out["described"].get("entry_1530_better", False)
    books = out["tradable"].get("books", [])
    return {"owner_claim_short": (not (a2["verdict"] == "passes").any()
                                  or out["a2_average"]["wide_high"] < 0),
            "how_earned_does_not_matter": not b["in_set"].any(),
            "minutes_add_nothing": not (minute_only or entry),
            "no_passing_cell_tradable": not any(x.get("survives") for x in books),
            "updating_adds_nothing": not out["tradable"].get("updating_beats_fixed", False)}


def register(folder: Path, team: str) -> int:
    from bench import engine, prereg, registry

    pre = prereg.load(ID)
    period = f"{pre.dev_start}:{pre.dev_end}"
    t = pd.read_csv(folder / "tests.csv")
    built = [(engine.RunInfo(team=team, candidate=ID, hypothesis_id=r.family, purpose="dev",
                             params={"cell": r.cell}), pre.dataset, period, None,
              f"{r.reading} {r.mean:.5f}, p {r.p:.4f}; {r.verdict}") for r in t.itertuples()]
    return len(registry.record_many(built))


# ---------------------------------------------------------------------------------- calibrate
def one_panel(job) -> dict:
    seed, stocks, runs, lead, steady = job
    g = fake.make(seed, stocks=stocks, lead=lead, steady=steady)
    panel = real.from_panel(g["prices"], g["extra"], g["minutes"])
    t = evaluate.evaluate(evaluate.prepare(panel), runs=runs,
                          draws=CAL["bootstrap_draws"], seed=seed)
    a2 = t[(t["family"] == "A2")]
    b = t[(t["family"] == "B") & (t["block"] == "steady_d")]
    return {"seed": seed, "lead": lead, "steady": steady,
            "p_below": float((t["p"] < 0.05).mean()),
            "any_pass": bool((t["verdict"] != "open").any()),
            "a2_pass": bool((a2["verdict"] == "passes").any()),
            "b_pass": bool((b["verdict"] == "passes").any())}


def calibrate(folder: Path, panels: int, runs: int, stocks: int, processes: int) -> dict:
    jobs = [(1000 + k, stocks, runs, 0.0, 0.0) for k in range(panels)]
    power = CAL["power_panels"]
    for e in CAL["effects"]:
        jobs += [(5000 + k, stocks, runs, e, 0.0) for k in range(power)]
        jobs += [(7000 + k, stocks, runs, 0.0, e) for k in range(power)]
    with ProcessPoolExecutor(processes) as pool:
        got = pd.DataFrame(list(pool.map(one_panel, jobs)))
    noise = got[(got["lead"] == 0) & (got["steady"] == 0)]
    out = {"panels": panels, "power_panels": power, "placebo_runs": runs,
           "bootstrap_draws": CAL["bootstrap_draws"], "stocks": stocks,
           "share_p_below_0.05": float(noise["p_below"].mean()),
           "panels_with_a_pass": float(noise["any_pass"].mean()),
           "power_a2": {str(e): float(got.loc[got["lead"] == e, "a2_pass"].mean())
                        for e in CAL["effects"]},
           "power_block": {str(e): float(got.loc[got["steady"] == e, "b_pass"].mean())
                           for e in CAL["effects"]}}
    out["passed"] = (out["share_p_below_0.05"] <= CAL["limit"]
                     and out["panels_with_a_pass"] <= CAL["panel_limit"])
    folder.mkdir(parents=True, exist_ok=True)
    got.to_csv(folder / "calibration_panels.csv", index=False)
    write(folder / "calibration.json", out)
    return out


# -------------------------------------------------------------------------------------- stages
def real_panel(end, minutes: bool = True, guarded: bool = False) -> tuple[real.Panel, dict]:
    if guarded:
        from bench import guard

        got = guard.dev_panel(ID, real.fetch)
        prices, extra, own = got.prices, got.extra, got
    else:
        got = real.fetch(None, end)
        prices, extra, own = got["prices"], got["extra"], None
    panel = real.from_panel(prices, extra, real.half_hours(end) if minutes else None)
    panel.bench = own
    return panel, extra


def stage_half_hours(args) -> None:
    from quantdesk import data_version

    if CONFIG["minute_version"]:
        data_version.require(CONFIG["minute_version"])
    panel, _ = real_panel(args.end, minutes=False)
    got = real.build_half_hours(panel.names, panel.days, args.end, say)
    say(f"half-hours stored; without minute bars: {len(got['missing'])} of {len(panel.names)}")


def stage_run(args) -> None:
    from quantdesk import data_version

    private = real.cache_dir()
    if not (private / "calibration.json").exists():
        raise SystemExit("run --stage calibrate first")
    noise = json.loads((private / "calibration.json").read_text())
    if not noise["passed"]:
        raise SystemExit("noise gives too many small p-values: nothing run, the lead rules")
    if not CONFIG["minute_version"]:
        raise SystemExit("minute_version is not set: amend the plan and the config first")
    data_version.require(CONFIG["minute_version"])
    folder = results_dir()
    if (folder / "result.json").exists() and not args.overwrite:
        raise SystemExit(f"{folder} holds a result")
    panel, _ = real_panel(args.end, guarded=True)
    seen = coverage(panel)
    if seen["problems"]:
        raise SystemExit(f"data check failed, nothing run: {seen['problems']}")
    drop_unmeasurable(panel, seen)
    say("data check ok")
    result = run_panel(panel, folder, STATS["placebo_runs"], STATS["bootstrap_draws"],
                       team=args.team, real_run=True)
    result = {"id": ID, "exploratory": True, "tier": None, "coverage": seen,
              "calibration": noise, "notes": panel.notes, **result,
              "registry_rows": register(folder, args.team)}
    write(folder / "result.json", result)
    say(f"written: {folder}")


STATS = CONFIG["stats"]


def check(keep: Path | None = None) -> dict:
    """The whole run on a small made-up panel."""
    folder = keep or Path(tempfile.mkdtemp(prefix="x_rs_short_map_"))
    g = fake.make(11, stocks=300, lead=0.004)
    panel = real.from_panel(g["prices"], g["extra"], g["minutes"])
    seen = coverage(panel)
    drop_unmeasurable(panel, seen)
    got = run_panel(panel, folder / "results", runs=40, draws=200)
    files = sorted(p.name for p in (folder / "results").iterdir())
    return {"folder": str(folder), "files": files, "coverage": seen, **got}


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="made-up panel, temporary folder")
    parser.add_argument("--stage", choices=("half_hours", "coverage", "calibrate", "run"))
    parser.add_argument("--end", default=CONFIG["dev_end"],
                        help="last day of data; later than 2021-12-31 is refused")
    parser.add_argument("--panels", type=int, default=CAL["panels"])
    parser.add_argument("--processes", type=int, default=2, choices=(1, 2, 3, 4))
    parser.add_argument("--team", default="x_rs_short_map runner")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)
    if args.check == bool(args.stage):
        parser.error("give either --check or --stage")
    real.refuse_locked(args.end)
    if args.check:
        print(json.dumps(plain(check()), indent=1))
    elif args.stage == "half_hours":
        stage_half_hours(args)
    elif args.stage == "coverage":
        print(json.dumps(plain(coverage(real_panel(args.end)[0])), indent=1))
    elif args.stage == "calibrate":
        print(json.dumps(plain(calibrate(real.cache_dir(), args.panels, CAL["placebo_runs"],
                                         CAL["stocks"], args.processes)), indent=1))
    else:
        stage_run(args)


if __name__ == "__main__":
    main()
