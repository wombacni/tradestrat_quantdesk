"""The one read of each replication set of state_switch. FOR THE READER, who did not develop the
rule; the developer never runs it on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_state_switch/run_replication.py --set <name> \\
        --reader "<name>" --hash <frozen sha256 of prereg/state_switch.md> --check
    ... then the same without --check; once per set

Sets: survivor_years_2008_2015 and published_winners_1972_2007, both in the next-day form (every
fill at the close of the session after the signal; main difference: switch against the filter).
Neither counts for criterion 6. ``--check`` reads nothing: hash, committed code, file schemas and
a full run of the set's code on made-up data.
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

from bench import guard, prereg  # noqa: E402

from tests_state_switch import data, report, rule  # noqa: E402

SETS = {data.SET_SURVIVORS: data.fetch_survivors, data.SET_PUBLISHED: data.fetch_published}


def run_set(panel, pre, spec, *, team: str, save=None) -> dict:
    books = report.run_books(panel, spec, grid=pre.grid, costs=report.costs_of(pre.costs, spec),
                             cash=pre.cash, form="next_day", team=team, purpose="replication",
                             other_purpose="replication", on_result=save)
    out = report.statistics(books, panel)
    out["counts_for_criterion_6"] = False
    return out


def smoke_test(pre, name: str) -> None:
    if name == data.SET_PUBLISHED:
        panel, spec = report.made_up_published()
    else:
        panel, spec = report.made_up_members(minute=False)
    if not all(p["ok"] for p in report.probe_all(panel, spec, pre.grid, "next_day", cuts=8)):
        raise SystemExit("the probe fails on made-up data: nothing read")
    with tempfile.TemporaryDirectory() as tmp:
        out = run_set(panel, pre, spec, team="smoke",
                      save=lambda n, got: report.save_paths(Path(tmp), "smoke", n, got))
        if out["errors"]:
            raise SystemExit(f"statistics fail on made-up data: {out['errors']}; nothing read")
        report.write_json(Path(tmp) / "smoke.json", out)


def preflight(pre, one, folder: Path, private: Path, check_only: bool) -> dict:
    state = report.code_state()
    if state["uncommitted"]:
        text = "uncommitted changes in the frozen code:\n  " + "\n  ".join(state["uncommitted"])
        if not check_only:
            raise SystemExit(text + "\nnothing read")
        print("WARNING, the read itself will refuse this: " + text)
    if any(r["kind"] == "replication" and r["dataset"] == one.dataset
           for r in prereg.locked_reads(report.CANDIDATE)):
        raise SystemExit(f"{one.name} was already read (locked_reads.csv): nothing read")
    if (folder / f"replication_{one.name}.json").exists():
        raise SystemExit(f"replication_{one.name}.json exists already: nothing read")
    for place in (folder, private):
        place.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=place):
            pass
    data.preflight(one.name)
    smoke_test(pre, one.name)
    return state


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--set", required=True, choices=tuple(SETS), dest="name")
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
    one = {r.name: r for r in pre.replication}[args.name]
    folder, private = report.results_dir(), report.private_dir()
    state = preflight(pre, one, folder, private, args.check)
    print(f"preflight ok: commit {state['commit'][:12]}")
    if args.check:
        print("--check: nothing was read")
        return {}

    panel = guard.replication_panel(report.CANDIDATE, args.hash, args.name, SETS[args.name],
                                    args.reader)
    spec = rule.spec_of(args.name)
    out = run_set(panel, pre, spec, team=args.reader,
                  save=lambda n, got: report.save_paths(private, f"replication_{args.name}", n,
                                                        got))
    if spec.winners is None:
        try:
            out["data_check_problems"] = data.problems(data.check(panel, spec, minute=False))
        except Exception as exc:
            out["data_check_problems"] = [f"{type(exc).__name__}: {exc}"]
    report.write_json(folder / f"replication_{args.name}.json", {
        "id": report.CANDIDATE, "stage": f"replication {args.name}", "reader": args.reader,
        "prereg_sha256": pre.sha256, "code": state, **out})
    print(report.summary_lines(args.name, out))
    print(f"numbers: {folder}\ndaily paths: {private}")
    return out


if __name__ == "__main__":
    main()
