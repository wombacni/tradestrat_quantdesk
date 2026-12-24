"""Run the map x_rs_smid_map (plan: docs/research/next-level/prereg/x_rs_smid_map.md).

    export QUANTDESK_STORE=<main checkout>/data/store
    PY=<python>; RUN=scripts/nl/tests_x_rs_smid_map/run_map.py
    $PY $RUN --check               # made-up panel, every step, files into a temporary folder
    $PY $RUN --stage coverage      # real data: counts and dates only, no outcome is computed
    $PY $RUN --stage calibrate     # made-up data: noise rate and power, stored for the run
    $PY $RUN --stage run           # frozen plan only: part 1, then part 2

Statistics: docs/research/next-level/results/x_rs_smid_map/; everything by stock and the placebo
runs: data/store/nl_results/x_rs_smid_map/ (never committed). One process, two for ``calibrate``.
Dates after 31 December 2021 are refused by the loader (``data.refuse_locked``).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from tests_x_rs_onset_map.outcomes import lag_forward  # noqa: E402
from tests_x_rs_onset_map.run_map import plain, say  # noqa: E402

from tests_x_rs_smid_map import data as real  # noqa: E402
from tests_x_rs_smid_map import describe, fake, measures, stats  # noqa: E402
from tests_x_rs_smid_map.settings import CONFIG, ID, first_map  # noqa: E402

CAL = CONFIG["calibration"]
PRIVATE = ("winner_runs",)


def private_dir() -> Path:
    from quantdesk import store

    return store.root() / "nl_results" / ID


def results_dir() -> Path:
    from bench import registry

    return registry.research_dir() / "results" / ID


def write(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(value, pd.DataFrame):
        value.to_csv(path, index=False, float_format="%.6g")
    else:
        path.write_text(json.dumps(plain(value), indent=1) + "\n")


# --------------------------------------------------------------------------------- look-ahead
def view(panel: real.Panel, every_cell: bool) -> dict:
    f = measures.features(panel)
    cells = measures.all_cells(f) if every_cell else measures.base_cells(f)
    by = {c.name: c for c in cells}
    out = {"eligible": f.eligible, "momentum fifth": f.fifth, "volatility fifth": f.vol_fifth,
           "equal-weight market": measures.equal_weight(panel)[:, None]}
    for c in cells:
        mask = np.zeros(f.eligible.shape, dtype=bool)
        mask[c.t, c.i] = True
        out[c.name] = mask
    for spec in stats.TESTS.values():
        if spec.get("answer"):
            c = by[spec["cell"]]
            table = np.full(f.eligible.shape, np.nan)
            table[c.t, c.i] = measures.answer(spec["answer"], panel, f, c.t, c.i)
            out[f"answer {spec['answer']}"] = table
    return out


def probe(panel: real.Panel, cuts: int = 3, every_cell: bool = True) -> dict:
    """Prices, members, marks, filings and pay-offs after a cut are changed: nothing decided on or
    before the cut may move."""
    rng = np.random.default_rng(CONFIG["seed"])
    d, bad = panel.data, []
    n, before = len(d.days), view(panel, every_cell)
    for share in np.linspace(0.4, 0.95, cuts):
        k = int(share * n)
        shock = np.exp(rng.normal(0, 0.05, d.close.shape).cumsum(axis=0))
        shock[:k] = 1.0
        close = d.close * shock
        member, suspect = d.member.copy(), panel.suspect.copy()
        member[k:] = rng.random(member[k:].shape) < 0.5
        suspect[k:] = rng.random(suspect[k:].shape) < 0.1
        change = panel.sales_change.copy()
        change[k:] = -change[k:]
        other = replace(panel, suspect=suspect, sales_change=change, data=replace(
            d, close=close, seen=close.copy(), member=member, spy=d.spy * shock[:, 0]))
        after = view(other, every_cell)
        bad += [f"{share:.2f}: {name}" for name, a in before.items()
                if not np.array_equal(a[:k], after[name][:k],
                                      equal_nan=np.issubdtype(a.dtype, np.floating))]
    return {"ok": not bad, "cuts": cuts, "moved": bad}


# ---------------------------------------------------------------------------------- coverage
def event_counts(panel: real.Panel) -> dict:
    """Events per confirmatory test and year: complete window, a close to fill at, an answer.
    No outcome table is built."""
    f = measures.features(panel)
    cells = {c.name: c for c in measures.base_cells(f)}
    pool = f.eligible & lag_forward(f.has, 1, False)
    h = CONFIG["confirm"]["horizon"]
    ok = np.arange(len(f.year)) + 1 + h <= len(f.year) - 1
    ended = panel.end_row < len(f.year)
    out = {}
    for name, spec in stats.TESTS.items():
        c = cells[spec["cell"]]
        use = ok[c.t] & pool[c.t, c.i]
        flag = measures.answer(spec.get("answer"), panel, f, c.t, c.i)
        known = use if flag is None else use & np.isfinite(flag)
        gone = known & ended[c.i] & (panel.end_row[c.i] < c.t + 1 + h)
        row = {"events": int(known.sum()), "months": len(np.unique(f.month[c.t[known]])),
               "of_companies_gone_by_2021": int((known & ended[c.i]).sum()),
               "series_ends_inside_the_window": int(gone.sum()),
               "no_fill": int((ok[c.t] & ~pool[c.t, c.i]).sum()),
               "by_year": {int(y): int((known & (f.year[c.t] == y)).sum())
                           for y in np.unique(f.year[c.t[known]])}}
        if flag is not None:
            row |= {"yes": int((known & (flag > 0.5)).sum()),
                    "without_an_answer": int((use & ~np.isfinite(flag)).sum())}
        out[name] = row
    return out


def coverage(got: dict) -> dict:
    """Counts per year (mean of month ends) and the problems that stop a run."""
    extra = got["extra"]
    panel = real.from_panel(got["prices"], extra)
    days = got["prices"].index
    f = measures.features(panel)
    names = panel.data.names
    t = {k: extra[k][names].to_numpy() for k in ("listed", "member", "tradable", "sector",
                                                 "sales_change")}
    dead = np.isin(names, extra["ends"]["label"])
    labelled, sales = t["sector"] >= 0, np.isfinite(t["sales_change"].astype(float))
    member = t["member"].astype(bool)
    base = member & t["tradable"].astype(bool)
    month_end = f.month_end | (np.arange(len(days)) == len(days) - 1)
    years = {}
    for y in range(days[0].year, days[-1].year + 1):
        rows = month_end & (f.year == y)

        def mean(a, rows=rows):
            return round(float(a[rows].sum(axis=1).mean()), 1)

        years[y] = {"listed_and_priced": mean(t["listed"].astype(bool)),
                    "one_share_class": mean(member), "above_the_floor": mean(base),
                    "with_dated_sector": mean(base & labelled), "with_sales": mean(base & sales),
                    "eligible": mean(f.eligible), "gone_by_2021": mean(base & dead),
                    "gone_with_sector": mean(base & dead & labelled),
                    "gone_with_sales": mean(base & dead & sales),
                    "smallest_sector": int(min((np.unique(
                        t["sector"][r][f.eligible[r]], return_counts=True)[1].min()
                        for r in np.flatnonzero(rows) if f.eligible[r].any()), default=0))}
    ends = extra["ends"]
    problems = []
    if days[-1] > pd.Timestamp(CONFIG["dev_end"]):
        problems.append("a locked day is in the panel")
    if days.has_duplicates or not days.is_monotonic_increasing:
        problems.append("sessions are not unique and in order")
    last = np.where(np.isfinite(panel.data.close).any(axis=0), f.last, -1)
    unexplained = (last >= 0) & (last < len(days) - 1) & (panel.end_row >= len(days))
    if unexplained.any():
        problems.append(f"{int(unexplained.sum())} series end without a row in ends")
    if (panel.end_row[panel.end_row < len(days)] != last[panel.end_row < len(days)]).any():
        problems.append("an end is not the last close of its series")
    return {"first": str(days[0].date()), "last": str(days[-1].date()), "series": len(names),
            "versions": CONFIG["data_versions"], "years": years,
            "ends": ends.groupby([ends["available"].dt.year, "reason"]).size().unstack(
                fill_value=0).to_dict("index"),
            "suspect_member_days": {int(y): int((panel.suspect & member)[f.year == y].sum())
                                    for y in years},
            "events": event_counts(panel), "problems": problems}


# --------------------------------------------------------------------------------- calibration
def one_made_up(job: tuple) -> tuple[pd.DataFrame, pd.DataFrame]:
    seed, kind, runs, stocks = job
    with first_map():
        c = stats.Confirm(fake.panel(seed, stocks, momentum=CAL["kinds"][kind]))
        drawn = pd.DataFrame([c.placebo(k) for k in range(runs)])
        return (stats.table_of(c, drawn).assign(seed=seed, kind=kind),
                stats.power(c, drawn, CAL["effects"]).assign(seed=seed, kind=kind))


def one_described(job: tuple) -> dict:
    seed, kind, runs, stocks = job
    with first_map():
        study = describe.Study(fake.panel(5000 + seed, stocks, momentum=CAL["kinds"][kind]))
        drawn = describe.noise(study, runs)
        got = {"cells": describe.cell_table(study, drawn),
               "contrasts": describe.contrast_table(study, drawn),
               "winners": describe.winner_table(study, drawn)}
        return {"seed": seed, "kind": kind, **{
            k: v["beyond_noise"] / v["estimates"] for k, v in describe.beyond(got).items()}}


def calibrate(out: Path, panels: int, runs: int, stocks: int, processes: int,
              described: int) -> dict:
    jobs = [(s, kind, runs, stocks) for kind in CAL["kinds"] for s in range(1, panels + 1)]
    small = [(s, kind, 40, stocks) for kind in CAL["kinds"] for s in range(1, described + 1)]
    with ProcessPoolExecutor(processes) as pool:
        got = list(pool.map(one_made_up, jobs))
        say(f"{len(jobs)} made-up panels, part 1")
        part2 = pd.DataFrame(list(pool.map(one_described, small)))
        say(f"{len(small)} made-up panels, part 2")
    tests = pd.concat([a for a, _ in got], ignore_index=True)
    found = pd.concat([b for _, b in got], ignore_index=True)

    def share(col):
        return {kind: {"all": float((t[col] < 0.05).mean()), **{
            str(k): float((x[col] < 0.05).mean()) for k, x in t.groupby("test")}}
            for kind, t in tests.groupby("kind")}

    any_yes = tests.assign(y=tests["verdict"] == "confirmed").groupby(["kind", "seed"])["y"].any()
    zero = (tests["wide_low"] <= 0) & (tests["wide_high"] >= 0)
    summary = {
        "panels_per_kind": panels, "placebo_runs": runs, "limit": CAL["limit"],
        "share_p_below_0.05": share("p"), "with_placebo_p_alone": share("p_placebo"),
        "panels_with_a_false_confirmation": any_yes.groupby("kind").mean().to_dict(),
        "wide_interval_covers_zero": zero.groupby(tests["kind"]).mean().to_dict(),
        "spread_of_the_estimate": {k: x.groupby("test")["mean"].std().to_dict()
                                   for k, x in tests.groupby("kind")},
        "power_confirmed": {k: (x["verdict"] == "confirmed").groupby(
            [x["test"], x["effect"]]).mean().unstack().to_dict("index")
            for k, x in found.groupby("kind")},
        "part_2_share_beyond_noise": part2.groupby("kind")[["cells", "contrasts", "winners"]]
        .mean().to_dict("index")}
    summary["passed"] = all(v["all"] <= CAL["limit"] for v in summary["share_p_below_0.05"]
                            .values())
    write(out / "calibration_tests.csv", tests)
    write(out / "calibration.json", summary)
    return summary


# ---------------------------------------------------------------------------------------- run
def run_panel(panel: real.Panel, folder: Path, private: Path, *, variants=None, mid=None,
              placebos: int, noise_runs: int, draws: int, cuts: int) -> dict:
    """Probe, part 1 (stored before part 2 begins), part 2."""
    looked = probe(panel, cuts)
    if not looked["ok"]:
        raise SystemExit(f"look-ahead probe failed, nothing run: {looked['moved'][:8]}")
    say("look-ahead probe ok")
    c = stats.Confirm(panel)
    drawn = pd.DataFrame([c.placebo(k) for k in range(placebos)])
    tests = stats.table_of(c, drawn)
    write(folder / "tests.csv", tests)
    private.mkdir(parents=True, exist_ok=True)
    drawn.to_parquet(private / "placebo.parquet")
    write(folder / "by_volatility.csv", stats.by_volatility(c))
    write(folder / "both_ends.csv", stats.both_ends(c))
    del c
    variants = {**(variants or {}),
                "market = equal weight of members": replace(panel, data=replace(
                    panel.data, spy=measures.equal_weight(panel))),
                "suspect days at the market's return": measures.suspect_as_market(panel)}
    write(folder / "beside.csv", stats.beside(panel, variants, mid))
    say("part 1 stored")
    study = describe.Study(panel)
    tables = describe.tables(study, noise_runs, draws)
    say("part 2 done")
    for name, table in tables.items():
        if isinstance(table, pd.DataFrame):
            write((private if name in PRIVATE else folder) / f"{name}.csv", table)
    return {"probe": looked, "placebo_runs": placebos,
            "tests": tests[["test", "mean", "wide_low", "wide_high", "p", "verdict"]]
            .to_dict("records"), "beyond_noise": describe.beyond(tables),
            "sector_gap": tables["sector_gap"], "falsifiers": falsifiers(tests, tables)}


def falsifiers(tests: pd.DataFrame, tables: dict) -> dict:
    """The plan's section 7, read off the tables."""
    word = tests.set_index("test")["verdict"]
    w = tables["winners"].set_index("cell").loc["A_R_63"]
    a = tables["adapt"]
    a = a[a["form"].isin(list(CONFIG["adapt"]["every"]))]
    return {
        "owner_claim_refuted": bool(word["S4"] in ("refuted", "contradicted")),
        "owner_claim_confirmed": bool(word["S4"] == "confirmed"),
        "only_momentum": bool(word["S4"] == "confirmed" and word["S5"] != "confirmed"),
        "no_hint_confirmed": bool((word[["S1", "S2", "S3"]] != "confirmed").all()),
        "onset_does_not_find_winners": not bool(
            w["beyond_noise"] and w["best_minus_all"] > 0
            and w["best_5"] - w["all_stocks"] > w["worst_5"] - w["all_stocks"]),
        "updating_adds_nothing": not bool((a["minus_fixed_low"] > 0).any())}


def register(folder: Path, team: str) -> int:
    from bench import engine, prereg, registry

    pre = prereg.load(ID)
    period = f"{pre.dev_start}:{pre.dev_end}"
    tests, cells, exits, adapt = (pd.read_csv(folder / f"{k}.csv")
                                  for k in ("tests", "cells", "exits", "adapt"))
    head = cells[(cells["reading"] == "e2") & (cells["horizon"] == 126)
                 & (cells["block"] != "shown")]
    rows = [("confirmatory", {"test": r.test}, f"{r.reading} after 126 sessions {r.mean:.4f}, "
             f"p {r.p:.4f}; {r.verdict}") for r in tests.itertuples()]
    rows += [("cell", {"cell": r.cell}, f"described; e2 after 126 sessions {r.mean:.4f}")
             for r in head.itertuples()]
    rows += [("exit", {"cell": r.cell}, f"described; e1 over the holding time {r.e1:.4f}")
             for r in exits.itertuples()]
    rows += [("adapt", {"setting": r.setting, "form": r.form},
              f"described; minus the fixed value {r.minus_fixed:.4f}")
             for r in adapt[adapt["form"].isin(list(CONFIG["adapt"]["every"]))].itertuples()]
    built = [(engine.RunInfo(team=team, candidate=ID, hypothesis_id=block, purpose="dev",
                             params=params), pre.dataset, period, None, note)
             for block, params, note in rows]
    return len(registry.record_many(built))


def stage_run(args) -> None:
    from bench import guard

    folder, private = results_dir(), private_dir()
    if (folder / "tests.csv").exists() and not args.overwrite:
        raise SystemExit("tests.csv exists: nothing run (--overwrite for a rerun)")
    if not (private / "calibration.json").exists():
        raise SystemExit("run --stage calibrate first")
    noise = json.loads((private / "calibration.json").read_text())
    if not noise["passed"]:
        raise SystemExit("noise gives too many small p-values: nothing run, the lead rules")
    got = guard.dev_panel(ID, real.fetch)
    seen = coverage({"prices": got.prices, "extra": got.extra})
    if seen["problems"]:
        raise SystemExit(f"data check failed, nothing run: {seen['problems']}")
    say("data check ok")
    panel = real.from_panel(got.prices, got.extra)
    mid = got.extra["mid"][panel.data.names].to_numpy().astype(bool)
    free = real.from_panel(got.prices, got.extra, floor=False)
    result = run_panel(panel, folder, private, mid=mid, variants={"no floor": free},
                       placebos=CONFIG["placebo_runs"],
                       noise_runs=CONFIG["describe"]["noise_runs"],
                       draws=CONFIG["describe"]["draws"], cuts=3)
    result = {"id": ID, "exploratory": True, "tier": None, "coverage": seen,
              "calibration": noise, **result, "registry_rows": register(folder, args.team)}
    write(folder / "result.json", result)
    say(f"written: {folder}")


def check(keep: Path | None = None) -> dict:
    """The whole run on a small made-up panel."""
    folder = keep or Path(tempfile.mkdtemp(prefix="x_rs_smid_map_"))
    panel = fake.panel(11, stocks=400)
    mid = np.zeros(panel.data.close.shape, dtype=bool)
    mid[:, ::2] = True
    got = run_panel(panel, folder / "results", folder / "private", mid=mid, placebos=50,
                    noise_runs=10, draws=200, cuts=2)
    files = sorted(p.name for p in (folder / "results").iterdir())
    return {"folder": str(folder), "files": files, **got}


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="made-up panel, temporary folder")
    parser.add_argument("--stage", choices=("coverage", "calibrate", "run"))
    parser.add_argument("--end", default=CONFIG["dev_end"],
                        help="last day of data (coverage); later than 2021-12-31 is refused")
    parser.add_argument("--panels", type=int, default=CAL["panels"])
    parser.add_argument("--described", type=int, default=20, help="calibrate: panels for part 2")
    parser.add_argument("--processes", type=int, default=2, choices=(1, 2))
    parser.add_argument("--out", type=Path, help="calibrate: other folder")
    parser.add_argument("--team", default="x_rs_smid_map runner")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)
    if args.check == bool(args.stage):
        parser.error("give either --check or --stage")
    real.refuse_locked(args.end)
    with first_map():
        if args.check:
            print(json.dumps(plain(check()), indent=1))
        elif args.stage == "coverage":
            print(json.dumps(plain(coverage(real.fetch(None, args.end))), indent=1))
        elif args.stage == "calibrate":
            print(json.dumps(plain(calibrate(args.out or private_dir(), args.panels,
                                             CAL["placebo_runs"], CAL["stocks"], args.processes,
                                             args.described)), indent=1))
        else:
            stage_run(args)


if __name__ == "__main__":
    main()
