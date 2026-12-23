"""mom_fill: the development run and the one read of the whole span (there is no locked period:
the periods of the pre-registration are one reading).

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_mom_fill/run.py --probe-only           # data check and probe to 2022
    <python> scripts/nl/tests_mom_fill/run.py                        # development, to 2022
    <python> scripts/nl/tests_mom_fill/run.py --read --reader <name> # whole span, once

The development run takes forms a to d at the base cost (4 registry rows); the read takes every
form at both costs (16 rows): 20 rows, the cap of the pre-registration. The read goes through
``guard.locked_panel`` (the only way to the whole span), so it is logged and cannot be repeated.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, guard, prereg, registry  # noqa: E402

from tests_mom_fill import data, report, rule  # noqa: E402

CODE = ("scripts/nl/tests_mom_fill", "config/research/mom_fill.yaml", "scripts/nl/bench",
        "quantdesk/minute_store.py")
DEV_FORMS = ("a", "b", "c", "d")


def results_dir() -> Path:
    return registry.research_dir() / "results" / data.ID


def code_state() -> dict:
    def git(*args):
        return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True,
                              check=True).stdout.strip()
    return {"commit": git("rev-parse", "HEAD"),
            "uncommitted": git("status", "--porcelain", "--", *CODE).splitlines()}


def rounded(obj, digits: int = 6):
    if isinstance(obj, dict):
        return {str(k): rounded(v, digits) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [rounded(v, digits) for v in obj]
    if isinstance(obj, float):
        return round(obj, digits)
    return obj.item() if hasattr(obj, "item") else obj


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rounded(obj), indent=1) + "\n")


def register(panel, daily, forms, costs) -> int:
    """One row per form and cost (params name the cell; the grid is empty)."""
    infos, series = [], []
    for name in forms:
        for bps in costs:
            infos.append(engine.RunInfo(team=data.TEAM, candidate=data.ID, hypothesis_id="M1",
                                        purpose=panel.kind,
                                        params={"form": name, "cost_bps": bps},
                                        note="measurement of fill timing"))
            series.append(daily[f"{name}_{bps}bp"])
    engine.check_run(panel, infos[0], True, infos)
    for info, net in zip(infos, series, strict=True):
        excess = net - panel.rf.reindex(net.index)
        engine.register_run(info, panel.dataset, net.index, excess.to_numpy(), panel.ppy)
    return len(infos)


def checks(panel) -> dict:
    checked = data.check(panel)
    checked["problems"] = data.problems(checked)
    checked["probe"] = report.probe(panel)
    if checked["problems"] or not checked["probe"]["ok"]:
        raise SystemExit(f"check or probe failed, no performance computed: {checked}")
    print("data check and probe ok", checked, flush=True)
    return checked


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--probe-only", action="store_true")
    mode.add_argument("--read", action="store_true")
    parser.add_argument("--reader", help="with --read: who reads (not the developer)")
    args = parser.parse_args(argv)
    if args.read and not args.reader:
        parser.error("--read needs --reader")
    pre, frozen = prereg.require_frozen(data.ID)
    folder = results_dir()
    suffix = "_locked" if args.read else ""

    if args.probe_only:
        checks(guard.dev_panel(data.ID, data.fetch))
        return
    if (folder / f"result{suffix}.json").exists():
        raise SystemExit(f"result{suffix}.json exists: nothing run")
    state = code_state()
    if state["uncommitted"]:
        raise SystemExit(f"uncommitted code, nothing run: {state['uncommitted']}")

    panel = guard.dev_panel(data.ID, data.fetch)      # also tries the loader before a read
    checked = checks(panel)
    forms, costs = DEV_FORMS, rule.CONFIG["cost_bps"][:1]
    if args.read:
        panel = guard.locked_panel(data.ID, pre.sha256, data.fetch, args.reader)
        checked = checks(panel)
        forms, costs = report.FORMS, rule.CONFIG["cost_bps"]
    out, daily = report.evaluate(panel, forms, costs)
    checked["paper_job_match"] = report.paper_match(panel, report.all_picks(panel)[0])
    checked["parent_reproduction"] = report.parent_reproduction(panel)
    rows = register(panel, daily, forms, costs)
    private = data.store_dir() / "nl_results" / data.ID
    private.mkdir(parents=True, exist_ok=True)
    daily.to_parquet(private / f"daily_{panel.kind}.parquet")
    write_json(folder / f"data_check{suffix}.json", checked)
    write_json(folder / f"result{suffix}.json", {
        "id": data.ID, "stage": "whole span, one read" if args.read else "development",
        "prereg_sha256": pre.sha256, "frozen_commit": frozen["commit"], "code": state,
        **out, "registry_rows": rows})
    base = rounded(out[f"cost_{costs[0]}bp"], 4)
    for key, value in base.items():
        print(key, value)
    for key in ("levels_qqq", "fills", "names", "gaps", "falsified_timing_does_not_matter",
                "opening_orders_condition_met"):
        print(key, rounded(out[key], 4))
    print("checks", checked)


if __name__ == "__main__":
    main()
