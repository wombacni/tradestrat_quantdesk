"""The one run of mom_fill (no locked period: this run is the read, lead's ruling of 23 Dec 2026).

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_mom_fill/run.py --probe-only   # data check and probes to 2022
    <python> scripts/nl/tests_mom_fill/run.py                # the read, once
    <python> scripts/nl/tests_mom_fill/run.py --recompute    # reader: again, nothing written

The read goes through ``guard.locked_panel`` because only that gives the whole span; the line in
``locked_reads.csv`` names the developer as reader and says so. ``--recompute`` loads the same
data without guard and registry and compares with result.json.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, guard, prereg, registry  # noqa: E402

from tests_mom_fill import data, report, rule  # noqa: E402

CODE = ("scripts/nl/tests_mom_fill", "config/research/mom_fill.yaml", "scripts/nl/bench",
        "quantdesk/minute_store.py")
READER = "developer of mom_fill, the single run (no locked period, lead's ruling 23 Dec 2026)"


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


def register(panel, daily) -> int:
    """One row per form and cost (params name the cell; the grid is empty)."""
    infos, series = [], []
    for name in report.FORMS:
        for bps in rule.CONFIG["cost_bps"]:
            infos.append(engine.RunInfo(team=data.TEAM, candidate=data.ID, hypothesis_id="M1",
                                        purpose="locked",
                                        params={"form": name, "cost_bps": bps},
                                        note="measurement, whole span May 2018 to Dec 2026"))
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
    mode.add_argument("--recompute", action="store_true")
    args = parser.parse_args(argv)
    pre, frozen = prereg.require_frozen(data.ID)
    folder = results_dir()

    if args.recompute:
        got = data.fetch(None, pre.locked_end)
        panel = SimpleNamespace(prices=got["prices"], rf=got["rf"], extra=got["extra"])
        out, _ = report.evaluate(panel)
        stored = json.loads((folder / "result.json").read_text())
        fresh = json.loads(json.dumps(rounded(out)))
        differ = [k for k in fresh if fresh[k] != stored.get(k)]
        print(json.dumps(fresh["cost_5bp"]["b_minus_a"]), json.dumps(
            fresh["cost_5bp"]["c_minus_a"]))
        print("identical to result.json" if not differ else f"DIFFERENT in {differ}")
        return

    if (folder / "result.json").exists():
        raise SystemExit("result.json exists: nothing run")
    if args.probe_only:
        checks(guard.dev_panel(data.ID, data.fetch))
        return

    state = code_state()
    if state["uncommitted"]:
        raise SystemExit(f"uncommitted code, nothing run: {state['uncommitted']}")
    checks(guard.dev_panel(data.ID, data.fetch))      # the loader is tried before the read
    panel = guard.locked_panel(data.ID, pre.sha256, data.fetch, READER)
    checked = checks(panel)
    out, daily = report.evaluate(panel)
    checked["paper_job_match"] = report.paper_match(panel, report.all_picks(panel)[0])
    checked["parent_reproduction"] = report.parent_reproduction(panel)
    rows = register(panel, daily)
    private = data.store_dir() / "nl_results" / data.ID
    private.mkdir(parents=True, exist_ok=True)
    daily.to_parquet(private / "daily.parquet")
    write_json(folder / "data_check.json", checked)
    write_json(folder / "result.json", {
        "id": data.ID, "stage": "measurement, one run", "prereg_sha256": pre.sha256,
        "frozen_commit": frozen["commit"], "code": state, **out, "registry_rows": rows})
    base = rounded(out["cost_5bp"], 4)
    for key in ("b_minus_a", "c_minus_a", "c_minus_b", "d_minus_b", "shifts_minus_a", "levels"):
        print(key, base[key])
    for key in ("levels_qqq", "fills", "names", "gaps", "falsified_timing_does_not_matter",
                "opening_orders_condition_met"):
        print(key, rounded(out[key], 4))
    print("checks", checked)


if __name__ == "__main__":
    main()
