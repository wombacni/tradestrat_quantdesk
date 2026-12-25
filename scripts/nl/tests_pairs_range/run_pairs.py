"""Run pairs_range (plan: docs/research/next-level/prereg/pairs_range.md).

    export QUANTDESK_STORE=<main checkout>/data/store
    PY=<python>; RUN=scripts/nl/tests_pairs_range/run_pairs.py
    $PY $RUN --check               # made-up panel, every step, files into a temporary folder
    $PY $RUN --stage coverage      # real data: counts and dates only, no result of any pair
    $PY $RUN --stage calibrate     # made-up data: noise rate and power, stored for the run
    $PY $RUN --stage minutes       # real data: cut three prices a session (no outcome)
    $PY $RUN --stage run           # frozen plan only

Statistics: docs/research/next-level/results/pairs_range/; trades and daily paths: the store, under
nl_results/pairs_range/ (never committed). Dates after 31 December 2021 are refused by the loaders.
"""

from __future__ import annotations

import argparse
import hashlib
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
for _p in (ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from tests_pairs_range import data as real  # noqa: E402
from tests_pairs_range import evaluate, fake, formation  # noqa: E402
from tests_pairs_range.settings import CONFIG, ID  # noqa: E402

CAL = CONFIG["calibration"]


def say(text: str) -> None:
    print(time.strftime("%H:%M:%S"), text, flush=True)


def plain(x):
    if isinstance(x, dict):
        return {str(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    if isinstance(x, (np.floating, float)):
        return round(float(x), 6) if np.isfinite(x) else None
    if isinstance(x, (np.integer, np.bool_)):
        return x.item()
    return x


def write(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(plain(obj), indent=1) + "\n")


def code_state() -> dict:
    """What a calibration belongs to: a hash of this folder's code (tests aside) and of the config
    without the version of the minute archive, which is written in later and is not used on
    made-up data; and the commit the work tree stands on."""
    import subprocess

    h = hashlib.sha256()
    for p in sorted(Path(__file__).parent.glob("*.py")):
        if not p.name.startswith("test_"):
            h.update(p.name.encode() + p.read_bytes())
    kept = {k: v for k, v in CONFIG.items() if k != "minute_version"}
    h.update(json.dumps(kept, sort_keys=True, default=str).encode())
    commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True,
                            text=True, check=False).stdout.strip()
    return {"sha256": h.hexdigest(), "on_commit": commit}


# ------------------------------------------------------------------------------------- coverage
def coverage(panel: real.Panel, minute_names: set | None = None) -> dict:
    """Counts and dates only. ``minute_names``: stocks that have minute bars today."""
    rows = formation.formation_rows(panel.days, 1)
    n, years = panel.n, panel.days.year.to_numpy()
    have = None if minute_names is None else np.array([x in minute_names for x in panel.names])
    table = []
    for f in rows:
        for window in CONFIG["grid"]["window"]:
            ok = formation.usable(panel, f, window)
            for family in formation.FAMILIES:
                got = formation.form(panel, int(f), window, family, stop=int(f) + 1)
                legs = (got.x,) if family == "peers" else (got.x, got.y)
                near = np.zeros(len(got.x), dtype=bool)
                both = np.ones(len(got.x), dtype=bool)
                for j in legs:
                    near |= (panel.end_row[j] <= f + 126) & (panel.end_row[j] < len(panel.days))
                    both &= True if have is None else have[j]
                x, y = formation.candidates(panel, f, window, family)
                table.append({
                    "year": int(years[min(f + 1, len(years) - 1)]), "window": window,
                    "family": family, "usable": int(ok.sum()),
                    "may_be_short": int((ok & panel.short_ok[f, :n]).sum()),
                    "with_narrow_industry": int((ok & (panel.fine[f] >= 0)).sum()),
                    **got.counts,
                    "candidates_both_minutes": None if have is None else int(
                        (have[x] & (True if family == "peers" else have[y])).sum()),
                    "watched_both_minutes": None if have is None else int(both.sum()),
                    "watched_leg_ends_in_126": int(near.sum())})
    t = pd.DataFrame(table)
    numbers = [c for c in t.columns if c not in ("year", "window", "family")]
    first = int(panel.days.searchsorted(pd.Timestamp(CONFIG["first_signal"])))
    w = evaluate.World(panel)
    problems = []
    if t.loc[t["family"] == "industry", "candidates"].min() < CONFIG["formation"]["list"]:
        problems.append("a month has fewer industry candidates than the list is long")
    listed = panel.member[first:].any(axis=0)
    return {"first": str(panel.days[0].date()), "last": str(panel.days[-1].date()),
            "formations": len(rows), "stocks_listed": int(listed.sum()),
            "stocks_ended": int((listed & (panel.end_row[:n] < len(panel.days) - 1)).sum()),
            "stocks_with_minute_bars_today": None if have is None else int(
                (listed & have[:n]).sum()),
            "class_pairs_in_the_data": len(panel.classes),
            "mean_per_formation": {
                f"{fam}, window {win}": g[numbers].mean().to_dict()
                for (fam, win), g in t.groupby(["family", "window"], sort=False)},
            "industry_by_year": {
                int(y): g[numbers].mean().to_dict() for y, g in
                t[(t["family"] == "industry") & (t["window"] == 252)].groupby("year")},
            "least_candidates": t.groupby("family")["candidates"].min().to_dict(),
            "range_days": evaluate.range_days(w, first), "problems": problems}


# ------------------------------------------------------------------------------------ calibrate
def one_panel(job: tuple) -> dict:
    kind, seed, stocks, gap, quiet, draws = job
    more = {"bill": 0.0} if kind == "noise" else {}
    panel = fake.panel(fake.make(seed, stocks=stocks, gap=gap, quiet_gap=quiet, **more))
    got = evaluate.run(panel, draws=draws, seed=seed, lean=True, free=kind == "noise")
    t = got["tests"]
    return {"kind": kind, "seed": seed, "gap": gap, "quiet_gap": quiet,
            **{f"p_{k}": v["p"] for k, v in t.items()},
            **{f"passes_{k}": v["passes"] for k, v in t.items()},
            "sharpe": got["headline"]["sharpe"], "low": got["headline"]["low"],
            "before_costs": got["headline"]["before_costs"],
            "route_A": got["routes"]["A"], "route_B": got["routes"]["B"]}


def jobs_of(panels: int, power: int, stocks: int, draws: int) -> list[tuple]:
    """Noise without any cost and with a T-bill of zero (the hardest form: a cost, or the
    interest the long side gives up, would hide a positive bias); planted pairs
    with the plan's costs; planted pairs whose gap is three times as wide in quiet markets."""
    out = [("noise", 1000 + k, stocks, 0.0, 1.0, draws) for k in range(panels)]
    for e in CAL["effects"]:
        out += [("pairs", 3000 + k, stocks, e, 1.0, draws) for k in range(power)]
    return out + [("range", 5000 + k, stocks, CAL["effects"][0], 3.0, draws)
                  for k in range(power)]


def calibrate(folder: Path, panels: int, power: int, stocks: int, draws: int,
              processes: int) -> dict:
    jobs, state = jobs_of(panels, power, stocks, draws), code_state()
    rows = []
    with ProcessPoolExecutor(processes) as pool:
        for i, r in enumerate(pool.map(one_panel, jobs), 1):
            rows.append(r)
            if i % 10 == 0:
                say(f"  {i}/{len(jobs)} panels")
    got = pd.DataFrame(rows)
    names = [f"p_{k}" for k in evaluate.TESTS if k != "T8"]    # one made-up class pair: no test
    noise, planted = got[got["kind"] == "noise"], got[got["kind"] != "noise"]
    p = noise[names]
    found = [f"passes_{k}" for k in evaluate.TESTS]
    if code_state()["sha256"] != state["sha256"]:
        raise SystemExit("the code changed while the check ran: nothing written")
    out = {"code_state": state, "panels": panels, "power_panels": power,
           "stocks": stocks, "draws": draws,
           "share_p_below_0.05": float((p < 0.05).to_numpy().mean()),
           "by_test": {k[2:]: float((p[k] < 0.05).mean()) for k in names},
           "panels_with_a_pass": float(noise[found].any(axis=1).mean()),
           "headline_interval_above_zero": float((noise["low"].astype(float) > 0).mean()),
           "mean_sharpe": float(noise["sharpe"].mean()),
           "routes_opened": {k: float(noise[f"route_{k}"].mean()) for k in "AB"},
           "power": {f"{kind} {gap:g}": {
               **{k[7:]: float(g[k].mean()) for k in found},
               "headline_interval_above_zero": float((g["low"].astype(float) > 0).mean()),
               **{f"route_{k}": float(g[f"route_{k}"].mean()) for k in "AB"},
               "sharpe": float(g["sharpe"].mean()),
               "sharpe_before_costs": float(g["before_costs"].mean())}
               for (kind, gap), g in planted.groupby(["kind", "gap"])}}
    out["passed"] = bool(out["share_p_below_0.05"] <= CAL["limit"]
                         and out["panels_with_a_pass"] <= CAL["panel_limit"])
    folder.mkdir(parents=True, exist_ok=True)
    got.to_csv(folder / "calibration_panels.csv", index=False)
    write(folder / "calibration.json", out)
    return out


# --------------------------------------------------------------------------------------- stages
def real_panel(end, minutes: bool, guarded: bool = False) -> real.Panel:
    if guarded:
        from bench import guard

        own = guard.dev_panel(ID, real.fetch)
        prices, extra, rf = own.prices, own.extra, own.rf
    else:
        got = real.fetch(None, end)
        prices, extra, rf, own = got["prices"], got["extra"], got["rf"], None
    panel = real.from_panel(prices, extra, rf, real.minute_prices(end) if minutes else None)
    panel.bench = own
    return panel


def stage_coverage(args) -> dict:
    from quantdesk import minute_store

    panel = real_panel(args.end, minutes=False)
    return coverage(panel, set(minute_store.tickers(source="alpaca")))


def stage_minutes(args) -> dict:
    from quantdesk import data_version

    if not CONFIG["minute_version"]:
        raise SystemExit("minute_version is not set: amend the plan and the config first")
    data_version.require(CONFIG["minute_version"])
    panel = real_panel(args.end, minutes=False)
    got = real.build_minutes(panel.names[: panel.n], panel.days, args.end, say)
    return {"stocks": got["stocks"], "without_minute_bars": len(got["missing"])}


def stage_run(args) -> None:
    from bench import prereg, registry

    prereg.require_frozen(ID)                      # refuses before any data is opened
    noise = real.cache_dir() / "calibration.json"
    if not noise.exists():
        raise SystemExit("run --stage calibrate first")
    noise = json.loads(noise.read_text())
    if not noise["passed"]:
        raise SystemExit("noise gives too many small p-values: nothing run, the lead rules")
    if noise["code_state"]["sha256"] != code_state()["sha256"]:
        raise SystemExit("the noise check belongs to other code: run --stage calibrate again")
    if not CONFIG["minute_version"]:
        raise SystemExit("minute_version is not set: amend the plan and the config first")
    folder = registry.research_dir() / "results" / ID
    if (folder / "result.json").exists():
        raise SystemExit(f"{folder} holds a result")
    panel = real_panel(args.end, minutes=True, guarded=True)
    seen = coverage(panel)
    if seen["problems"]:
        raise SystemExit(f"data check failed, nothing run: {seen['problems']}")
    say("data check ok")
    got = evaluate.run(panel, team=args.team, register=True)
    period = f"{CONFIG['first_signal']}:{CONFIG['dev_end']}"
    register_tests(got["tests"], args.team, prereg.load(ID).dataset, period)
    write(folder / "result.json", {"id": ID, "coverage": seen, "calibration": noise, **got})
    say(f"written: {folder}")


def register_tests(tests: dict, team: str, dataset: str, period: str) -> None:
    """One row per confirmatory test beside the engine's own rows of every book."""
    from bench import engine, registry

    registry.record_many([
        (engine.RunInfo(team=team, candidate=ID, hypothesis_id=k, purpose="robustness",
                        params={"test": k}), dataset, period, None,
         f"{t['text']}: p {t['p']:.4f}; {'passes' if t['passes'] else 'does not pass'}")
        for k, t in tests.items()])


def check(folder: Path | None = None) -> dict:
    """The whole run on a small made-up panel."""
    folder = folder or Path(tempfile.mkdtemp(prefix=f"{ID}_"))
    panel = fake.panel(fake.make(11, stocks=200, gap=0.03))
    seen = coverage(panel, set(panel.names[: panel.n : 2]))
    got = evaluate.run(panel, draws=200)
    write(folder / "result.json", {"id": ID, "made_up": True, "coverage": seen, **got})
    return {"folder": str(folder), "problems": seen["problems"], "falsifiers": got["falsifiers"],
            "tests": {k: {"p": t["p"], "passes": t["passes"]} for k, t in got["tests"].items()},
            "books": sorted([*got["books"], *got["beside"]])}


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="made-up panel, temporary folder")
    parser.add_argument("--stage", choices=("coverage", "calibrate", "minutes", "run"))
    parser.add_argument("--end", default=CONFIG["dev_end"],
                        help="last day of data; later than 2021-12-31 is refused")
    parser.add_argument("--panels", type=int, default=CAL["panels"])
    parser.add_argument("--power-panels", type=int, default=CAL["power_panels"])
    parser.add_argument("--stocks", type=int, default=CAL["stocks"])
    parser.add_argument("--processes", type=int, default=2, choices=(1, 2, 3, 4))
    parser.add_argument("--folder", type=Path, help="calibrate, check: write here instead")
    parser.add_argument("--team", default="pairs_range runner")
    args = parser.parse_args(argv)
    if args.check == bool(args.stage):
        parser.error("give either --check or --stage")
    real.refuse_locked(args.end)
    if args.check:
        out = check(args.folder)
    elif args.stage == "coverage":
        out = stage_coverage(args)
    elif args.stage == "minutes":
        out = stage_minutes(args)
    elif args.stage == "calibrate":
        out = calibrate(args.folder or real.cache_dir(), args.panels, args.power_panels,
                        args.stocks, CONFIG["stats"]["bootstrap_draws"], args.processes)
    else:
        return stage_run(args)
    print(json.dumps(plain(out), indent=1))


if __name__ == "__main__":
    main()
