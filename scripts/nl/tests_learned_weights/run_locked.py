"""The one read of the locked period of learned_weights (2019-01-02 to 2026-12-11). FOR THE
READER, who did not develop the rule; the developer never runs it on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_learned_weights/run_locked.py \\
        --reader "<name>" --hash <frozen sha256 of prereg/learned_weights.md> --check
    ... then the same without --check

``--check`` does everything that needs no read (hash, committed code, the development result, the
loader, data check and probe on the development window, the whole path on made-up data) and reads
nothing. It refuses if the development run stopped at the first falsifier: then the locked period
stays unread. Without ``--check`` the locked period is read ONCE (the guard logs the read before
the data is loaded). The refits go on each year end; the readings come in the registered order;
the verdict (pass, hurts, tie) is written with them. The foreign set is read afterwards with
``run_replication.py``, which takes the fitted weights from ``locked.json``.
Numbers: results/learned_weights/locked.json; daily paths: data/store/nl_results/learned_weights/.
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

from tests_learned_weights import data, report, rule  # noqa: E402


def run_period(panel, pre, *, team: str, purpose: str, bench: str = rule.BENCH,
               save=None) -> dict:
    """Every reading of one period in the registered order (the stop statistic is reported, the
    decision to stop was the development period's)."""
    priors = report.priors_of(pre)
    books, model = rule.us_books(panel, priors, bench)
    out: dict = {"period": [report.day_text(panel.eval_start), report.day_text(panel.eval_end)]}
    out["stop_reading"] = report.stop_reading(panel, model, priors)
    out["weights"] = report.weights_block(model, priors)
    table = report.rank_table(panel, model, priors)
    out["rank_correlations"] = report.rank_block(table, priors)
    ran = report.run_books(panel, books, pre, team=team, purpose=purpose,
                           other_purpose=purpose, on_result=save)
    out["books"] = report.book_block(ran, panel.ppy, panel.extra.get("factors"))
    ended = sum(len(report.delisted_while_held(ran[rule.cell_name(m)])) for m in priors)
    out["books"]["series_that_ended_while_held"] = ended
    if ended:
        beside = report.run_beside(panel, books, pre, team=team, purpose=purpose, on_result=save)
        report.attempt(out["books"], "headline_with_delisting_at_zero",
                       lambda: report.path_block(beside.daily, panel.ppy))
    out["monthly_table"] = table
    return out


def judge(dev: dict, locked: dict) -> dict:
    """The registered outcome as far as the US data decide it, and the falsifiers."""
    gap_dev = dev["rank_correlations"]["learned_minus_composite"]
    gap = locked["rank_correlations"]["learned_minus_composite"]
    after = locked["rank_correlations"]["after_momentum"]["learned"]
    if gap["t"] >= 2.0 and gap_dev["mean"] > 0:
        outcome = "pass if the difference abroad is positive (run_replication.py), else tie"
    elif gap["t"] <= -2.0:
        outcome = "learning hurts"
    else:
        outcome = "tie"
    head_dev = dev["books"]["headline_grid_average"]["sharpe"]
    head = locked["books"]["headline_grid_average"]["sharpe"]
    return {
        "outcome": outcome,
        "difference_development": {"mean": gap_dev["mean"], "t": gap_dev["t"]},
        "difference_locked": {"mean": gap["mean"], "t": gap["t"], "lo": gap["lo"],
                              "hi": gap["hi"]},
        "falsified_difference_not_positive_in_both": not (gap_dev["mean"] > 0
                                                          and gap["mean"] > 0),
        "falsified_nothing_left_after_momentum": not after["mean"] > 0,
        "after_momentum_locked": {"mean": after["mean"], "t": after["t"]},
        "criterion_5_same_sign_and_half": bool(head_dev * head > 0
                                               and abs(head) >= 0.5 * abs(head_dev)),
        "sharpe": {"development": head_dev, "locked": head},
        "what_follows": ("only a pass leads to a separate pre-registration that tilts the "
                         "leaders board's weights; every other outcome settles that board at "
                         "equal weights"),
    }


def smoke_test(pre) -> None:
    """The whole path on made-up data: probe, readings, engine, verdict, saving."""
    panel = report.made_up_us(low_vol_premium=0.001)
    priors = report.priors_of(pre)
    if not report.probe(panel, priors, report.MADE_UP_BENCH, cuts=2)["ok"]:
        raise SystemExit("the probe fails on made-up data: nothing read")
    with tempfile.TemporaryDirectory() as tmp:
        save = lambda name, got: report.save_paths(Path(tmp), "smoke", name, got)  # noqa: E731
        first = run_period(panel, pre, team="smoke", purpose="locked",
                           bench=report.MADE_UP_BENCH, save=save)
        second = run_period(report.later_period(panel, "2009-01-02"), pre, team="smoke",
                            purpose="locked", bench=report.MADE_UP_BENCH, save=save)
        for one in (first, second):
            one.pop("monthly_table")
            if one["books"]["errors"]:
                raise SystemExit(f"statistics fail on made-up data: {one['books']['errors']}")
        report.write_json(Path(tmp) / "smoke.json", {**second, "verdict": judge(first, second)})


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
        raise SystemExit("no development result.json: nothing read")
    dev = json.loads((folder / "result.json").read_text())
    if dev.get("stop_reading", {}).get("stop") or "rank_correlations" not in dev:
        raise SystemExit("the development run stopped at the first falsifier (learning changes "
                         "nothing): the locked period stays unread")
    for place in (folder, private):   # both writable, checked before the read
        place.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=place):
            pass
    if (folder / "locked.json").exists():
        raise SystemExit("locked.json exists already: nothing read")
    panel = guard.dev_panel(report.CANDIDATE, data.fetch)     # the loader of the read, on
    found = data.problems(data.check(panel, dict(data.LAST_JOIN)))   # development data
    if found:
        raise SystemExit(f"the data check fails on the development window: {found}; nothing read")
    if not report.probe(panel, report.priors_of(pre), cuts=3)["ok"]:
        raise SystemExit("the look-ahead probe fails on the development window: nothing read")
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
    dev = json.loads((folder / "result.json").read_text())

    panel = guard.locked_panel(report.CANDIDATE, args.hash, data.fetch, args.reader)
    join = dict(data.LAST_JOIN)
    print(f"locked: {panel.prices.shape}, results {panel.eval_start.date()} to "
          f"{panel.eval_end.date()}")
    locked = run_period(
        panel, pre, team=args.reader, purpose="locked",
        save=lambda name, got: report.save_paths(private, "locked", name, got))
    try:
        locked.pop("monthly_table").to_parquet(private / "locked_rank_correlations.parquet")
    except Exception as exc:   # the read is spent: the numbers must not be lost
        locked["monthly_table_error"] = f"{type(exc).__name__}: {exc}"
    try:   # the data check of the whole history, the locked years included: reported, not a stop
        checked = data.check(panel, join)
        report.write_json(private / "locked_data_check.json", checked, overwrite=True)
        locked["data_check"] = {"sessions": checked["sessions"], "members": checked["members"],
                                "listed_jumps_delisted_set": len(
                                    checked.get("listed_jumps_delisted_set", [])),
                                "problems": data.problems(checked)}
    except Exception as exc:
        locked["data_check"] = {"error": f"{type(exc).__name__}: {exc}"}
    try:
        locked["verdict"] = judge(dev, locked)
    except Exception as exc:
        locked["verdict"] = {"error": f"{type(exc).__name__}: {exc}"}
    report.write_json(folder / "locked.json", {
        "id": report.CANDIDATE, "stage": "locked", "reader": args.reader,
        "prereg_sha256": pre.sha256, "code": state, **locked})
    print(report.summary_lines("locked", locked))
    print(f"verdict: {locked['verdict']}")
    print(f"numbers: {folder}\ndaily paths: {private}")
    return locked


if __name__ == "__main__":
    main()
