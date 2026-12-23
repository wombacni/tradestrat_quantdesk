"""The one read of the locked period of season_sectors (2019-01-02 to 2026-12-18). FOR THE
READER, who did not develop the rule; the developer never runs it on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_season_sectors/run_locked.py \\
        --reader "<name>" --hash <frozen sha256 of prereg/season_sectors.md> --check
    ... then the same without --check

``--check`` does everything that needs no read (hash, committed code, the loader and the probe on
the development window, a full run on made-up data) and reads nothing. Without it the locked
period is read ONCE: the guard logs the read before the data is loaded, so a failure counts too.
Numbers: results/season_sectors/locked.json; daily paths: data/store/nl_results/season_sectors/
(never committed).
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

from tests_season_sectors import data, report  # noqa: E402


def run_period(panel, pre, uni, *, team: str, purpose: str, save=None) -> dict:
    """Every book of the locked period: the frozen grid and all comparison rows."""
    books = report.run_books(
        panel, uni, grid=pre.grid, costs=pre.costs, cash=pre.cash,
        lag=pre.lag, team=team, purpose=purpose, other_purpose=purpose, missing="hold",
        on_result=save)
    return report.statistics(books, uni, ppy=panel.ppy, factors=panel.extra.get("factors"))


def judge(dev: dict, locked: dict) -> dict:
    """The pre-registered falsifiers that the two fund periods decide, and criterion 5."""
    def gap(out: dict, key: str) -> float:
        return out[key]["sharpe_difference"]

    mix = {"development": gap(dev, "average_against_mix"),
           "locked": gap(locked, "average_against_mix")}
    placebo = {"development": gap(dev, "average_against_reverse"),
               "locked": gap(locked, "average_against_reverse")}
    sharpe = {"development": dev["headline_grid_average"]["sharpe"],
              "locked": locked["headline_grid_average"]["sharpe"]}
    beats_mix = all(v > 0 for v in mix.values())
    return {
        "sharpe_difference_to_mix": mix,
        "falsifier_1_not_above_mix_in_both": not beats_mix,
        "condition_beats_all_year_mix_in_development_and_locked": beats_mix,
        "sharpe_difference_to_reverse": placebo,
        "falsifier_3_reverse_as_good_in_either": not all(v > 0 for v in placebo.values()),
        "season_spread": {"development": dev["season_spread"]["whole"],
                          "locked": locked["season_spread"]["whole"]},
        "criterion_5_same_sign_and_half": bool(
            sharpe["development"] * sharpe["locked"] > 0
            and abs(sharpe["locked"]) >= 0.5 * abs(sharpe["development"])),
        "sharpe": sharpe,
    }


def smoke_test(pre) -> None:
    """The whole path on made-up data: probe, engine, statistics, verdict, saving."""
    panel, uni = report.made_up_daily(eval_start="2008-01-02")
    if not all(p["ok"] for p in report.probe_all(panel, uni, pre.grid, cuts=3)):
        raise SystemExit("the probe fails on made-up data: nothing read")
    with tempfile.TemporaryDirectory() as tmp:
        save = lambda name, got: report.save_paths(Path(tmp), "smoke", name, got)  # noqa: E731
        out = run_period(panel, pre, uni, team="smoke", purpose="locked", save=save)
        if out["errors"]:
            raise SystemExit(f"statistics fail on made-up data: {out['errors']}")
        report.write_json(Path(tmp) / "smoke.json", {**out, "verdict": judge(out, out)})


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
        raise SystemExit("no development result.json: the two periods cannot be compared")
    for place in (folder, private):   # both writable, checked before the read
        place.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=place):
            pass
    if (folder / "locked.json").exists():
        raise SystemExit("locked.json exists already: nothing read")
    panel = guard.dev_panel(report.CANDIDATE, data.fetch)   # the loader, on development data
    probe = report.probe_all(panel, report.FUNDS, pre.grid)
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

    panel = guard.locked_panel(report.CANDIDATE, args.hash, data.fetch, args.reader)
    print(f"locked: {panel.prices.shape}, results {panel.eval_start.date()} to "
          f"{panel.eval_end.date()}")
    locked = run_period(
        panel, pre, report.FUNDS, team=args.reader, purpose="locked",
        save=lambda name, got: report.save_paths(private, "locked", name, got))
    try:
        locked["verdict"] = judge(dev, locked)
    except Exception as exc:   # the read is spent: the statistics must not be lost
        locked["verdict"] = {"error": f"{type(exc).__name__}: {exc}"}
    locked["registry_rows"] = report.registry_rows()
    report.write_json(folder / "locked.json", {**meta, "stage": "locked", **locked})
    print(report.summary_lines("locked", locked))
    print(f"numbers: {folder}\ndaily paths: {private}")
    return locked


if __name__ == "__main__":
    main()
