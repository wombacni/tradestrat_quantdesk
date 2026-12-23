"""The one read of the locked period of trend_factor (2019-01-02 to 2026-12-11). FOR THE READER,
who did not develop the rule; the developer never runs it on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_trend_factor/run_locked.py \\
        --reader "<name>" --hash <frozen sha256 of prereg/trend_factor.md> --check
    ... then the same without --check

``--check`` does everything that needs no read (hash, committed code, the development result, the
loader, data check and probe on the development window, the whole path on made-up data) and reads
nothing. Without it the locked period is read ONCE (the guard logs the read before the data is
loaded). Readings in the registered order; verdict from falsifiers 1 to 3 (4 and 5 need
``run_replication.py``). Numbers: results/trend_factor/locked.json, which also carries the monthly
US coefficients the foreign set needs.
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

from tests_trend_factor import data, report, rule  # noqa: E402


def coefficients_json(model: dict) -> dict:
    table = report.coefficient_table(model)
    return {report.day_text(day): {cell: {str(lag): float(row[(cell, lag)])
                                          for lag in rule.LAGS} for cell in rule.CELLS}
            for day, row in table.iterrows()}


def run_period(panel, pre, *, team: str, purpose: str, bench: str = rule.BENCH,
               save=None) -> dict:
    books, model = rule.us_books(panel, bench)
    months = report.months_of(panel, model["market"], model["scored"])
    out: dict = {"period": [report.day_text(panel.eval_start), report.day_text(panel.eval_end)]}
    table = report.rank_table(panel, model)
    out["rank_correlations"] = report.rank_block(table)
    out["coefficients"] = report.coefficient_block(model, months)
    out["what_the_books_buy"] = report.holdings_block(model, months)
    out["turnover"] = report.turnover_block(model, months)
    out["books"], out["registry_rows"] = report.books_reading(
        panel, books, pre, team=team, purpose=purpose, other_purpose=purpose, save=save)
    out["coefficients_by_decision_day"] = coefficients_json(model)
    out["monthly_table"] = table
    return out


def judge(dev: dict, locked: dict) -> dict:
    ranks = locked["rank_correlations"]
    found = report.falsifiers(ranks)
    gap = ranks["minus_momentum"]["forecast"]
    if any(found.values()):
        outcome = "falsified in the locked period"
    elif gap["t"] is not None and gap["t"] >= 2.0:
        outcome = "pass if not falsified by the replication sets"
    else:
        outcome = "tie if not falsified by the replication sets"
    head_dev = dev["books"]["headline_grid_average"]["sharpe"]
    head = locked["books"]["headline_grid_average"]["sharpe"]
    pick = lambda b: {k: b.get(k) for k in ("mean", "t", "lo", "hi")}        # noqa: E731
    return {
        "outcome": outcome, "falsifiers_1_to_3": found,
        "forecast_locked": pick(ranks["forecast"]),
        "momentum_locked": pick(ranks[rule.MOM]),
        "difference_locked": pick(gap),
        "after_momentum_locked": pick(ranks["after_momentum"]["forecast"]),
        "criterion_5_same_sign_and_half": bool(head_dev * head > 0
                                               and abs(head) >= 0.5 * abs(head_dev)),
        "sharpe": {"development": head_dev, "locked": head},
        "what_follows": "not blind, tier capped at B; no outcome changes a paper book",
    }


def smoke_test(pre) -> None:
    panel = report.made_up_trend()
    if not report.probe(panel, report.MADE_UP_BENCH, cuts=2)["ok"]:
        raise SystemExit("the probe fails on made-up data: nothing read")
    with tempfile.TemporaryDirectory() as tmp:
        save = lambda name, got: report.save_paths(Path(tmp), "smoke", name, got)  # noqa: E731
        first = run_period(panel, pre, team="smoke", purpose="locked",
                           bench=report.MADE_UP_BENCH, save=save)
        second = run_period(report.later_period(panel, "2010-01-04"), pre, team="smoke",
                            purpose="locked", bench=report.MADE_UP_BENCH, save=save)
        for one in (first, second):
            one.pop("monthly_table")
            if one["books"]["errors"]:
                raise SystemExit(f"statistics fail on made-up data: {one['books']['errors']}")
        report.write_json(Path(tmp) / "smoke.json", {**second, "verdict": judge(first, second)})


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
    for place in (folder, private):
        place.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=place):
            pass
    if (folder / "locked.json").exists():
        raise SystemExit("locked.json exists already: nothing read")
    panel = guard.dev_panel(report.CANDIDATE, data.fetch)
    found = data.problems(data.check(panel, data.last_join()))
    if found:
        raise SystemExit(f"the data check fails on the development window: {found}; nothing read")
    if not report.probe(panel, cuts=3)["ok"]:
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
    join = data.last_join()
    print(f"locked: {panel.prices.shape}, results {panel.eval_start.date()} to "
          f"{panel.eval_end.date()}")
    locked = run_period(
        panel, pre, team=args.reader, purpose="locked",
        save=lambda name, got: report.save_paths(private, "locked", name, got))
    try:
        locked.pop("monthly_table").to_parquet(private / "locked_rank_correlations.parquet")
    except Exception as exc:   # the read is spent: the numbers must not be lost
        locked["monthly_table_error"] = f"{type(exc).__name__}: {exc}"
    try:
        checked = data.check(panel, join)
        report.write_json(private / "locked_data_check.json", checked, overwrite=True)
        locked["data_check"] = {**checked, "problems": data.problems(checked)}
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
