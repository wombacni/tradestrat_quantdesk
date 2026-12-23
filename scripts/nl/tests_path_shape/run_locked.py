"""The one read of the locked period of path_shape (2019-01-02 to 2026-12-11). FOR THE READER, who
did not develop the rule; the developer never runs it on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_path_shape/run_locked.py --reader "<name>" \\
        --hash <frozen sha256 of prereg/path_shape.md> --check
    ... then the same without --check

``--check`` does everything that needs no read (hash, committed code, the development result, the
loader, data check and probe on the development window, the whole path on made-up data). The read
is logged by the guard before the data is loaded and is made ONCE. Verdict: falsifier 2 (the
learned rank correlation not positive, or not above momentum's), falsifier 3 (nothing left after
momentum), a pass needs t of 2 or more on learned minus momentum. Numbers:
results/path_shape/locked.json; daily paths: data/store/nl_results/path_shape/.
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

from tests_path_shape import data, report, rule  # noqa: E402


def run_period(panel, pre, *, team: str, purpose: str, bench: str = rule.BENCH,
               save=None) -> dict:
    """Every reading of one period in the registered order."""
    priors = report.priors_of(pre)
    books, model = rule.us_books(panel, priors, bench)
    months = report.months_of(panel, model["market"], model["scored"])
    out: dict = {"period": [report.day_text(panel.eval_start), report.day_text(panel.eval_end)]}
    out["stop_reading"] = report.stop_reading(panel, model, priors)
    table = report.rank_table(panel, model, priors)
    out["rank_correlations"] = report.rank_block(table, priors)
    out["weights"] = report.weights_block(model, priors, months)
    out["turnover"] = report.turnover_block(model, priors, months)
    out["books"], out["registry_rows"] = report.books_reading(
        panel, books, pre, team=team, purpose=purpose, other_purpose=purpose, save=save,
        factors=panel.extra.get("factors"), bench=bench)
    out["monthly_table"] = table
    return out


def judge(locked: dict) -> dict:
    ranks = locked["rank_correlations"]
    own, mom = ranks["learned"], ranks["mom"]
    gap, after = ranks["paired"]["learned_minus_mom"], ranks["after_momentum"]["learned"]
    f2 = not (own["mean"] > 0 and gap["mean"] > 0)
    f3 = not after["mean"] > 0
    if f2 or f3:
        outcome = "falsified in the locked period"
    elif gap["t"] is not None and gap["t"] >= 2.0:
        outcome = "pass if not falsified abroad (run_replication.py --set foreign)"
    else:
        outcome = "tie if not falsified abroad (run_replication.py --set foreign)"
    return {"outcome": outcome,
            "falsifier_2_not_positive_or_not_above_momentum": f2,
            "falsifier_3_nothing_left_after_momentum": f3,
            "learned": {"mean": own["mean"], "t": own["t"]},
            "momentum": {"mean": mom["mean"], "t": mom["t"]},
            "learned_minus_momentum": {"mean": gap["mean"], "t": gap["t"]},
            "after_momentum": {"mean": after["mean"], "t": after["t"]},
            "what_follows": "not blind, tier capped at B; no outcome changes a paper book"}


def smoke_test(pre) -> None:
    panel = report.made_up_us(last="2019-12-31", eval_start="2016-01-04")
    priors = report.priors_of(pre)
    bench = report.BENCH_MADE_UP
    if not report.probe(panel, priors, bench, cuts=2)["ok"]:
        raise SystemExit("the probe fails on made-up data: nothing read")
    with tempfile.TemporaryDirectory() as tmp:
        save = lambda n, g: report.save_paths(Path(tmp), "smoke", n, g)          # noqa: E731
        one = run_period(panel, pre, team="smoke", purpose="locked", bench=bench, save=save)
        one.pop("monthly_table")
        if one["books"]["errors"]:
            raise SystemExit(f"statistics fail on made-up data: {one['books']['errors']}")
        report.write_json(Path(tmp) / "smoke.json", {**one, "verdict": judge(one)})


def preflight(pre, folder: Path, private: Path, check_only: bool) -> dict:
    state = report.code_state()
    if state["uncommitted"]:
        text = "uncommitted changes in the frozen code:\n  " + "\n  ".join(state["uncommitted"])
        if not check_only:
            raise SystemExit(text + "\nnothing read")
        print("WARNING, the read itself will refuse this: " + text)
    if any(r["kind"] == "locked" for r in prereg.locked_reads(report.CANDIDATE)):
        raise SystemExit("the locked period was already read (locked_reads.csv): nothing read")
    if not (folder / "result.json").exists():
        raise SystemExit("no development result.json: nothing read")
    dev = json.loads((folder / "result.json").read_text())
    if dev.get("stop_reading", {}).get("stop") or "rank_correlations" not in dev:
        raise SystemExit("the development run stopped at the first falsifier: nothing read")
    for place in (folder, private):
        place.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=place):
            pass
    if (folder / "locked.json").exists():
        raise SystemExit("locked.json exists already: nothing read")
    panel = guard.dev_panel(report.CANDIDATE, data.fetch)    # the loader of the read
    found = data.problems(data.check(panel, data.LAST_JOIN()))
    if found:
        raise SystemExit(f"the data check fails on the development window: {found}")
    if not report.probe(panel, report.priors_of(pre), cuts=3)["ok"]:
        raise SystemExit("the look-ahead probe fails on the development window: nothing read")
    smoke_test(pre)
    return state


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reader", required=True)
    parser.add_argument("--hash", required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    pre, _ = prereg.require_frozen(report.CANDIDATE)
    if args.hash != pre.sha256:
        raise SystemExit(f"--hash is not the frozen pre-registration ({pre.sha256[:12]}...)")
    if not args.reader.strip():
        raise SystemExit("--reader is empty: nothing read")
    folder, private = report.results_dir(), report.private_dir()
    state = preflight(pre, folder, private, args.check)
    print(f"preflight ok: commit {state['commit'][:12]}")
    if args.check:
        print("--check: nothing was read")
        return {}

    panel = guard.locked_panel(report.CANDIDATE, args.hash, data.fetch, args.reader)
    join = data.LAST_JOIN()
    locked = run_period(panel, pre, team=args.reader, purpose="locked",
                        save=lambda n, g: report.save_paths(private, "locked", n, g))
    for key, how in (("monthly", lambda: locked.pop("monthly_table").to_parquet(
            private / "locked_rank_correlations.parquet")),
                     ("data_check", lambda: data.check(panel, join)),
                     ("verdict", lambda: judge(locked))):
        try:      # the read is spent: the numbers must not be lost
            got = how()
            if got is not None:
                locked[key] = got
        except Exception as exc:
            locked[key] = {"error": f"{type(exc).__name__}: {exc}"}
    report.write_json(folder / "locked.json", {
        "id": report.CANDIDATE, "stage": "locked", "reader": args.reader,
        "prereg_sha256": pre.sha256, "code": state, **locked})
    print(report.summary_lines("locked", locked))
    print(f"verdict: {locked['verdict']}\nnumbers: {folder}")
    return locked


if __name__ == "__main__":
    main()
