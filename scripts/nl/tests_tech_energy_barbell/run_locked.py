"""The one read of the locked period of tech_energy_barbell (2019-01-02 to 2026-12-18) and, after
it, the side read ``after_the_claim`` (from 2026-03-30, shown, not judged). FOR THE READER, who
did not develop the rule; the developer never runs it on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_tech_energy_barbell/run_locked.py \\
        --reader "<name>" --hash <frozen sha256 of prereg/tech_energy_barbell.md> --check
    ... then the same without --check

``--check`` does everything that needs no read (hash, committed code, the loader, the data check
and the probe on the development window, a full run on made-up data) and reads nothing. Without
it the locked period is read ONCE: the guard logs the read before the data is loaded, so a failure
counts too. A price missing in the locked years does not end the run: the position is carried
(``missing="hold"``) and counted under ``diagnostics``; the data check of those years is in the
output under ``data_check``.
Numbers: results/tech_energy_barbell/locked.json and side_after_the_claim.json; daily paths:
data/store/nl_results/tech_energy_barbell/ (never committed).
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

from bench import engine, guard, prereg  # noqa: E402

from tests_tech_energy_barbell import data, report  # noqa: E402

SIDE = "after_the_claim"


def run_period(panel, pre, uni, *, team: str, purpose: str, save=None) -> dict:
    """Every book of the locked period: the frozen grid and all comparison rows, and the pair
    held from the period's first fill."""
    books = report.run_books(
        panel, uni, grid=pre.grid, costs=engine.Costs(**pre.costs), cash=pre.cash, lag=pre.lag,
        team=team, purpose=purpose, other_purpose=purpose, period_book=True, missing="hold",
        on_result=save)
    return report.statistics(books, uni, ppy=panel.ppy, factors=panel.extra.get("factors"))


def run_side(panel, pre, uni, *, team: str, save=None) -> dict:
    """The side read: the twelve cells and the benchmark, nothing else."""
    books = report.run_books(
        panel, uni, grid=pre.grid, costs=engine.Costs(**pre.costs), cash=pre.cash, lag=pre.lag,
        team=team, purpose="robustness", other_purpose="robustness", books=("benchmark",),
        pairs=False, missing="hold", note="side read, shown, not judged",
        other_note="side read, shown, not judged", on_result=save)
    return report.statistics(books, uni, ppy=panel.ppy)


def judge(dev: dict, locked: dict, funds) -> dict:
    """The pre-registered falsifiers that the locked period decides, and criterion 5."""
    carry = report.rank_carry(dev["pairs"]["table"], locked["pairs"]["table"], funds)
    gap_dev = dev["average_against_benchmark"]["sharpe_difference"]
    gap_locked = locked["average_against_benchmark"]["sharpe_difference"]
    sharpe_dev = dev["headline_grid_average"]["sharpe"]
    sharpe_locked = locked["headline_grid_average"]["sharpe"]
    return {
        "rank_carry": carry,
        "sharpe_difference_to_benchmark": {"development": gap_dev, "locked": gap_locked},
        "falsified_not_above_benchmark_in_both": not (gap_dev > 0 and gap_locked > 0),
        "falsified_as_a_selection": not carry["sharpe"]["above_zero"],
        "criterion_5_same_sign_and_half": bool(
            sharpe_dev * sharpe_locked > 0 and abs(sharpe_locked) >= 0.5 * abs(sharpe_dev)),
        "sharpe": {"development": sharpe_dev, "locked": sharpe_locked},
    }


def smoke_test(pre) -> None:
    """The whole path on made-up data: probe, engine, statistics, verdict, saving."""
    panel, uni = report.made_up_daily(eval_start="2008-01-02")
    if not all(p["ok"] for p in report.probe_all(panel, uni, pre.grid, cuts=3)):
        raise SystemExit("the probe fails on made-up data: nothing read")
    with tempfile.TemporaryDirectory() as tmp:
        save = lambda name, got: report.save_paths(Path(tmp), "smoke", name, got)  # noqa: E731
        out = run_period(panel, pre, uni, team="smoke", purpose="locked", save=save)
        side = run_side(panel, pre, report.Universe(uni.pair, uni.pair, uni.benchmark),
                        team="smoke", save=save)
        verdict = judge(out, out, uni.funds)
        if out["errors"] or side["errors"]:
            raise SystemExit(f"statistics fail on made-up data: {out['errors']} {side['errors']}")
        report.write_json(Path(tmp) / "smoke.json", {**out, "verdict": verdict, "side": side})


def preflight(pre, folder: Path, private: Path, check_only: bool) -> dict:
    """Everything that can fail without a read. Raises before the read."""
    state = report.code_state()
    if state["uncommitted"]:
        text = "uncommitted changes in the frozen code:\n  " + "\n  ".join(state["uncommitted"])
        if not check_only:
            raise SystemExit(text + "\nnothing read")
        print("WARNING, the read itself will refuse this: " + text)
    if any(r["kind"] == "locked" for r in prereg.locked_reads(report.CANDIDATE)):
        raise SystemExit("the locked period was already read (locked_reads.csv): nothing read")
    if not (folder / "result.json").exists():
        raise SystemExit("no development result.json: the ranks of the pairs cannot be compared")
    for place in (folder, private):   # both writable, checked before the read
        place.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=place):
            pass
    for name in ("locked.json", f"side_{SIDE}.json"):
        if (folder / name).exists():
            raise SystemExit(f"{name} exists already: nothing read")
    panel = guard.dev_panel(report.CANDIDATE, data.fetch_check)   # the loader of the read, on
    found = data.problems(data.check(panel))                      # development data
    if found:
        raise SystemExit(f"the data check fails on the development window: {found}; nothing read")
    probe = report.probe_all(panel, report.FUNDS, pre.grid, cuts=4)
    if not all(p["ok"] for p in probe):
        raise SystemExit("the look-ahead probe fails on the development window: nothing read")
    if not len(data.tbill_rates(pre.locked_end).loc[str(pre.locked_start):]):
        raise SystemExit("the T-bill rates do not reach the locked period: nothing read")
    smoke_test(pre)
    return state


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
    state = preflight(pre, folder, private, args.check)
    print(f"preflight ok: commit {state['commit'][:12]}")
    if args.check:
        print("--check: nothing was read")
        return {}
    meta = {"id": report.CANDIDATE, "reader": args.reader, "prereg_sha256": pre.sha256,
            "code": state}
    dev = json.loads((folder / "result.json").read_text())

    panel = guard.locked_panel(report.CANDIDATE, args.hash, data.fetch_check, args.reader)
    print(f"locked: {panel.prices.shape}, results {panel.eval_start.date()} to "
          f"{panel.eval_end.date()}")
    locked = run_period(
        panel, pre, report.FUNDS, team=args.reader, purpose="locked",
        save=lambda name, got: report.save_paths(private, "locked", name, got))
    try:   # the data check of the whole history, the locked years included: reported, not a stop
        checked = data.check(panel)
        report.write_json(private / "locked_data_check.json", checked, overwrite=True)
        locked["data_check"] = {"window": checked["window"], "sessions": checked["sessions"],
                                "problems": data.problems(checked)}
    except Exception as exc:
        locked["data_check"] = {"error": f"{type(exc).__name__}: {exc}"}
    try:
        locked["verdict"] = judge(dev, locked, report.FUNDS.funds)
    except Exception as exc:   # the read is spent: the statistics must not be lost
        locked["verdict"] = {"error": f"{type(exc).__name__}: {exc}"}
    report.write_json(folder / "locked.json", {**meta, "stage": "locked", **locked})
    print(report.summary_lines("locked", locked))

    side_panel = guard.side_panel(report.CANDIDATE, SIDE, data.fetch_side)
    side = run_side(
        side_panel, pre, report.Universe(report.FUNDS.pair, report.FUNDS.pair,
                                         report.FUNDS.benchmark), team=args.reader,
        save=lambda name, got: report.save_paths(private, f"side_{SIDE}", name, got))
    report.write_json(folder / f"side_{SIDE}.json", {**meta, "stage": f"side read {SIDE}", **side})
    print(report.summary_lines(SIDE, side))
    print(f"numbers: {folder}\ndaily paths: {private}")
    return {"locked": locked, "side": side}


if __name__ == "__main__":
    main()
