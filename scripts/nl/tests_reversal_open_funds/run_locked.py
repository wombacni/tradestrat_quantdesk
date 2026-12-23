"""The one read of the locked period of reversal_open_funds, 2022-01-03 to 2026-12-18. FOR THE
READER, who did not develop the rule; the developer never runs it on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_reversal_open_funds/run_locked.py --reader "<name>" \\
        --hash <frozen sha256 of prereg/reversal_open_funds.md> --check
    ... then the same without --check

``--check`` reads no data. Orders come from decisions taken from the first locked session on (the
book starts flat). The equal weight and SPY-at-beta run at the levels frozen in result.json and,
for the equal weight, also at the period's own mean exposure. Numbers: result_locked.json; daily
paths: data/store/nl_results/reversal_open_funds/.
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

from bench import engine, guard, prereg, validate  # noqa: E402

from tests_reversal_open_funds import data, report, rule, synthetic  # noqa: E402


def falsifiers(out: dict) -> dict:
    against = out["against"]
    return {
        "1_next_close_locked": {"falsified": not against["next_close"]["positive"],
                                "mean_a_year": against["next_close"]["mean_a_year"],
                                "t": against["next_close"]["t"]},
        "2_equal_weight_locked": {
            "falsified": not against["twin_frozen"]["sharpe_diff"] > 0,
            "sharpe_diff_frozen_exposure": against["twin_frozen"]["sharpe_diff"],
            "sharpe_diff_own_exposure": against["twin"]["sharpe_diff"],
            "reading": "judged at the exposure frozen in development; the own-exposure figure "
                       "is shown beside it"}}


def run_window(panel, pre, frozen: dict, *, team: str, save=None, draws=None) -> dict:
    books = report.run_books(
        panel, grid=pre.grid, costs=engine.Costs(**pre.costs), cash=pre.cash, team=team,
        purpose="locked", other_purpose="locked", frozen=frozen, missing="hold", draws=draws,
        on_result=save)
    out = report.statistics(books, panel)
    head = validate.headline(pre, books["cells"])
    out["falsifiers"] = falsifiers(out)
    out["locked_sharpe"] = out["books"]["cells"]["sharpe"]
    out["deflated_sharpe_line"] = report.line_dsr(head.daily["excess"], panel.ppy) \
        if panel.kind != "synthetic" else None
    return out


def preflight(folder: Path, private: Path, check_only: bool) -> tuple[dict, dict]:
    state = report.code_state()
    if state["uncommitted"]:
        text = "uncommitted changes in the frozen code:\n  " + "\n  ".join(state["uncommitted"])
        if not check_only:
            raise SystemExit(text + "\nnothing read")
        print("WARNING, the read itself will refuse this: " + text)
    if any(r["kind"] == "locked" for r in prereg.locked_reads(report.CANDIDATE)):
        raise SystemExit("the locked period was already read (locked_reads.csv): nothing read")
    for place in (folder, private):
        place.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=place):
            pass
    if (folder / "result_locked.json").exists():
        raise SystemExit("result_locked.json exists already: nothing read")
    dev = json.loads((folder / "result.json").read_text())
    frozen = dev["frozen"]
    if set(frozen["exposure"]) != {report.key_of(c)
                                   for c in validate.grid_cells({"exit_above": [0.2, 0.5]})}:
        raise SystemExit("result.json lacks the frozen levels: nothing read")
    data.preflight()
    smoke_test(frozen)
    return state, frozen


def smoke_test(frozen: dict) -> None:
    """The whole path on made-up data."""
    panel = synthetic.panel(rule.FUNDS)
    pre, _ = prereg.require_frozen(report.CANDIDATE)
    with tempfile.TemporaryDirectory() as tmp:
        save = lambda name, got: report.save_paths(Path(tmp), "smoke", name, got)  # noqa: E731
        out = run_window(panel, pre, frozen, team="smoke", save=save, draws=20)
        report.write_json(Path(tmp) / "smoke.json", out)


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reader", required=True, help="who reads (not the developer)")
    parser.add_argument("--hash", required=True, help="frozen sha256 of the pre-registration")
    parser.add_argument("--check", action="store_true", help="preflight only, reads nothing")
    args = parser.parse_args(argv)

    pre, _ = prereg.require_frozen(report.CANDIDATE)
    if args.hash != pre.sha256:
        raise SystemExit("--hash is not the frozen pre-registration: nothing read")
    if not args.reader.strip():
        raise SystemExit("--reader is empty: nothing read")
    folder, private = report.results_dir(), report.private_dir()
    state, frozen = preflight(folder, private, args.check)
    print(f"preflight ok: commit {state['commit'][:12]}")
    if args.check:
        print("--check: nothing was read")
        return {}

    panel = guard.locked_panel(report.CANDIDATE, args.hash, data.fetch_main, args.reader)
    print(f"locked: {panel.prices.shape}, {panel.eval_start.date()} to {panel.eval_end.date()}")
    checked = data.check(panel)
    out = run_window(panel, pre, frozen, team=args.reader,
                     save=lambda name, got: report.save_paths(private, "locked", name, got))
    out = {"id": report.CANDIDATE, "stage": "locked", "reader": args.reader,
           "prereg_sha256": pre.sha256, "code": state, "data_check": checked,
           "data_problems": data.problems(checked), **out}
    report.write_json(folder / "result_locked.json", out)
    print(report.summary_lines("locked", out))
    print(f"falsifiers: {report.rounded(report.json_safe(out['falsifiers']), 4)}")
    print(f"numbers: {folder}\ndaily paths: {private}")
    return out


if __name__ == "__main__":
    main()
