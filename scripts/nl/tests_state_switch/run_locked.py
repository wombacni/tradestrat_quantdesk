"""The one read of the locked period of state_switch (2019-01-02 to 2026-12-11). FOR THE READER,
who did not develop the rule; the developer never runs it on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_state_switch/run_locked.py \\
        --reader "<name>" --hash <frozen sha256 of prereg/state_switch.md> --check
    ... then the same without --check

``--check`` does everything that needs no read (hash, committed code, the development result, the
files' schemas, data check and probe on the development window, a full run on made-up data).
Without it the locked period is read ONCE: the guard logs the read before the data is loaded.
The books start as in development (31 December 2015); results count from 2 January 2019. The
momentum and index comparisons are held at development's exposure and beta (frozen, decisive) and
at this period's own (shown). Verdict: the three falsifiers and criterion 5.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import guard, prereg  # noqa: E402

from tests_state_switch import data, report, rule  # noqa: E402


def run_period(panel, pre, spec, *, team: str, frozen: dict, save=None) -> dict:
    books = report.run_books(panel, spec, grid=pre.grid, costs=report.costs_of(pre.costs, spec),
                             cash=pre.cash, form="1540", team=team, purpose="locked",
                             other_purpose="locked", frozen=frozen, on_result=save)
    return report.statistics(books, panel)


def judge(dev: dict, locked: dict) -> dict:
    """The pre-registered falsifiers on the locked period, and criterion 5."""
    f = locked["falsifiers"]
    first = dev["headline_grid_average"]["sharpe"]
    second = locked["headline_grid_average"]["sharpe"]
    return {"falsifiers": f, "a_falsifier_is_met": any(v["met"] for v in f.values()),
            "criterion_5_same_sign_and_half": bool(first * second > 0
                                                   and abs(second) >= 0.5 * abs(first)),
            "sharpe": {"development": first, "locked": second}}


def smoke_test(pre) -> None:
    panel, spec = report.made_up_members()
    if not all(p["ok"] for p in report.probe_all(panel, spec, pre.grid, "1540", cuts=4)):
        raise SystemExit("the probe fails on made-up data: nothing read")
    with tempfile.TemporaryDirectory() as tmp:
        levels = {"exposure": {"1": 0.9, "2": 0.9}, "beta": {"1": 1.0, "2": 1.0}}
        out = run_period(panel, pre, spec, team="smoke", frozen=levels,
                         save=lambda n, got: report.save_paths(Path(tmp), "smoke", n, got))
        if out["errors"]:
            raise SystemExit(f"statistics fail on made-up data: {out['errors']}; nothing read")
        report.write_json(Path(tmp) / "smoke.json", {**out, "verdict": judge(out, out)})


def preflight(pre, folder: Path, private: Path, check_only: bool) -> tuple[dict, dict]:
    state = report.code_state()
    if state["uncommitted"]:
        text = "uncommitted changes in the frozen code:\n  " + "\n  ".join(state["uncommitted"])
        if not check_only:
            raise SystemExit(text + "\nnothing read")
        print("WARNING, the read itself will refuse this: " + text)
    if any(r["kind"] == "locked" for r in prereg.locked_reads(report.CANDIDATE)):
        raise SystemExit("the locked period was already read (locked_reads.csv): nothing read")
    if not (folder / "result.json").exists():
        raise SystemExit("no development result.json: the frozen levels are missing")
    dev = json.loads((folder / "result.json").read_text())
    levels = dev.get("frozen") or {}
    for key in ("exposure", "beta"):
        if set(levels.get(key) or {}) != {"1", "2"}:
            raise SystemExit(f"the development result holds no usable frozen {key}: nothing read")
    for place in (folder, private):
        place.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=place):
            pass
    if (folder / "locked.json").exists():
        raise SystemExit("locked.json exists already: nothing read")
    data.preflight("locked")
    panel = guard.dev_panel(report.CANDIDATE, data.fetch_main)   # the loader of the read, on
    found = data.problems(data.check(panel, rule.MAIN))          # development data
    if found:
        raise SystemExit(f"the data check fails on the development window: {found}; nothing read")
    probe = report.probe_all(panel, rule.MAIN, pre.grid, "1540", cuts=4)
    if not all(p["ok"] for p in probe):
        raise SystemExit("the look-ahead probe fails on the development window: nothing read")
    smoke_test(pre)
    return state, dev


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reader", required=True, help="who reads (not the developer)")
    parser.add_argument("--hash", required=True, help="frozen sha256 of the pre-registration")
    parser.add_argument("--check", action="store_true", help="preflight only, reads nothing")
    args = parser.parse_args(argv)

    pre, _ = prereg.require_frozen(report.CANDIDATE)
    if args.hash != pre.sha256:
        raise SystemExit(f"--hash is not the frozen pre-registration ({pre.sha256[:12]}...): "
                         "nothing read")
    if not args.reader.strip():
        raise SystemExit("--reader is empty: nothing read")
    folder, private = report.results_dir(), report.private_dir()
    state, dev = preflight(pre, folder, private, args.check)
    print(f"preflight ok: commit {state['commit'][:12]}")
    if args.check:
        print("--check: nothing was read")
        return {}

    panel = guard.locked_panel(report.CANDIDATE, args.hash, data.fetch_main, args.reader)
    print(f"locked: {panel.prices.shape}, results {panel.eval_start.date()} to "
          f"{panel.eval_end.date()}")
    locked = run_period(panel, pre, rule.MAIN, team=args.reader, frozen=dev["frozen"],
                        save=lambda n, got: report.save_paths(private, "locked", n, got))
    try:
        checked = data.check(panel, rule.MAIN)
        report.write_json(private / "locked_data_check.json", checked, overwrite=True)
        locked["data_check_problems"] = data.problems(checked)
    except Exception as exc:
        locked["data_check_problems"] = [f"{type(exc).__name__}: {exc}"]
    try:
        locked["verdict"] = judge(dev, locked)
    except Exception as exc:
        locked["verdict"] = {"error": f"{type(exc).__name__}: {exc}"}
    report.write_json(folder / "locked.json", {
        "id": report.CANDIDATE, "stage": "locked", "reader": args.reader,
        "prereg_sha256": pre.sha256, "code": state, **locked})
    print(report.summary_lines("locked", locked))
    print(f"numbers: {folder}\ndaily paths: {private}")
    return locked


if __name__ == "__main__":
    main()
