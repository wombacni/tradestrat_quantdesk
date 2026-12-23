"""The one read of the replication set ``sectors_countries_1999_2007``: the nine sector and seven
country funds, 1999-01-04 to 2007-12-31, each from its first bar. FOR THE READER.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_reversal_open_funds/run_replication.py --reader "<name>" \\
        --hash <frozen sha256> --check
    ... then the same without --check

Both cells, the next-close form and the equal weight of the 16 funds (those with a price) at each
cell's mean exposure in the set. Statistic, as pre-registered: the Newey-West t of the daily
difference between the cells' average and the average of those equal weights (falsifier 3).
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, guard, prereg  # noqa: E402

from tests_reversal_open_funds import data, report, synthetic  # noqa: E402


def run_set(panel, one, *, team: str, save=None) -> dict:
    books = report.run_books(
        panel, grid=dict(one.grid), costs=engine.Costs(**one.costs), cash=one.cash, team=team,
        purpose="replication", other_purpose="replication", full=False, missing="hold",
        on_result=save)
    out = report.statistics(books, panel)
    gap = out["against"]["twin"]
    out["statistic"] = {"difference_a_year": gap["mean_a_year"], "t": gap["t"],
                        "ci95": gap["ci95"], "positive": gap["positive"]}
    out["falsifier_3"] = {"falsified": not gap["positive"]}
    out["data_check"] = data.check(panel)
    return out


def preflight(one, folder: Path, private: Path, check_only: bool) -> dict:
    state = report.code_state()
    if state["uncommitted"]:
        text = "uncommitted changes in the frozen code:\n  " + "\n  ".join(state["uncommitted"])
        if not check_only:
            raise SystemExit(text + "\nnothing read")
        print("WARNING, the read itself will refuse this: " + text)
    if any(r["kind"] == "replication" and r["dataset"] == one.dataset
           for r in prereg.locked_reads(report.CANDIDATE)):
        raise SystemExit("this set was already read (locked_reads.csv): nothing read")
    for place in (folder, private):
        place.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=place):
            pass
    if (folder / f"replication_{one.name}.json").exists():
        raise SystemExit(f"replication_{one.name}.json exists already: nothing read")
    if (one.lag, one.execution, one.ppy) != (1, None, 252):
        raise SystemExit("the set is not registered at lag 1: nothing read")
    data.preflight()
    smoke_test(one)
    return state


def smoke_test(one) -> None:
    panel = synthetic.panel(data.REP_FUNDS, late=True)
    with tempfile.TemporaryDirectory() as tmp:
        save = lambda name, got: report.save_paths(Path(tmp), "smoke", name, got)  # noqa: E731
        report.write_json(Path(tmp) / "smoke.json",
                          run_set(panel, one, team="smoke", save=save))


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
    one = {r.name: r for r in pre.replication}[data.SET_REP]
    folder, private = report.results_dir(), report.private_dir()
    state = preflight(one, folder, private, args.check)
    print(f"preflight ok: commit {state['commit'][:12]}")
    if args.check:
        print("--check: nothing was read")
        return {}

    panel = guard.replication_panel(report.CANDIDATE, args.hash, one.name, data.fetch_replication,
                                    args.reader)
    print(f"{one.name}: {panel.prices.shape}, {panel.eval_start.date()} to "
          f"{panel.eval_end.date()}")
    out = run_set(panel, one, team=args.reader,
                  save=lambda name, got: report.save_paths(private, one.name, name, got))
    out = {"id": report.CANDIDATE, "stage": f"replication {one.name}", "reader": args.reader,
           "prereg_sha256": pre.sha256, "code": state, **out}
    report.write_json(folder / f"replication_{one.name}.json", out)
    print(report.summary_lines(one.name, out))
    print(f"statistic: {report.rounded(report.json_safe(out['statistic']), 4)}")
    print(f"numbers: {folder}\ndaily paths: {private}")
    return out


if __name__ == "__main__":
    main()
