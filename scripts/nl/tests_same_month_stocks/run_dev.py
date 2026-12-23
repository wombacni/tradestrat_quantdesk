"""Development run of same_month_stocks, fills from 2005-01-31, results to 2018-12-31.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_same_month_stocks/run_dev.py --probe-only    # no performance
    <python> scripts/nl/tests_same_month_stocks/run_dev.py

Order: the data check (stop if it fails), the look-ahead probe of every book (stop if it fails),
then rule A's two cells and rule B (registry purpose dev) and the comparison books, the lag-0 run,
the whole-share run and the run with the delisted set (purpose robustness), each with its
registry row. ``--probe-only`` stops after the probes and writes no registry row.
Numbers go to docs/research/next-level/results/same_month_stocks/, daily paths, the monthly rank
correlations and the full data check to data/store/nl_results/same_month_stocks/ of the main
checkout (never committed).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import pandas as pd  # noqa: E402
from bench import engine, guard, prereg  # noqa: E402

from tests_same_month_stocks import data, report, rule  # noqa: E402

DELISTED_BOOKS = ("rule_a", "off_season", "equal_weight")


def stock_stage(panel, pre, *, team: str, purpose: str, other: str, label: str, private: Path,
                tier_pre=None) -> tuple[dict, pd.DataFrame, dict]:
    """Every run of the store books and their numbers: ``(books, rank correlations, numbers)``.
    ``purpose``: of rule A and rule B; ``other``: of the comparison and robustness rows."""
    costs = engine.Costs(**pre.costs)
    save = lambda name, got: report.save_paths(private, label, name, got)  # noqa: E731
    books = report.run_books(panel, grid=pre.grid, costs=costs, cash=pre.cash, lag=pre.lag,
                             team=team, purpose=purpose, other_purpose=other, on_result=save)
    ranks = report.ranks_in(rule.rank_correlations(panel), panel.eval_start)
    ranks.to_parquet(private / f"{label}_rank_correlations.parquet")
    out = report.statistics(books, ppy=panel.ppy, ranks=ranks,
                            factors=panel.extra.get("factors"), pre=tier_pre)
    later = pd.Timestamp(rule.CONFIG["shown_separately_from"])
    if panel.eval_start < later < panel.eval_end:
        report.attempt(out, f"from_{later.year}", lambda: report.statistics(
            books, ppy=panel.ppy, ranks=ranks, window=(later, None)))

    def lag0() -> dict:
        got = report.run_lag0(panel, grid=pre.grid, costs=costs, cash=pre.cash, team=team,
                              purpose=other, on_result=save)
        return {name: report.path_block(report.daily_of(book), panel.ppy)
                for name, book in got.items()}

    def whole_shares() -> dict:
        got = report.run_whole_shares(panel, grid=pre.grid, costs=costs, cash=pre.cash,
                                      lag=pre.lag, team=team, purpose=other, on_result=save)
        return report.shares_block(got, {"rule_a": books["rule_a"].average.daily,
                                         "rule_b": books["rule_b"].daily}, panel.ppy)

    report.attempt(out, "lag_0_upper_bound", lag0)   # a robustness run that fails is recorded
    report.attempt(out, "whole_shares", whole_shares)   # and does not lose the books above
    return books, ranks, out


def delisted_stage(panel, pre, store_books: dict, store_ranks: pd.DataFrame, *, team: str,
                   purpose: str, label: str, private: Path) -> dict:
    """Robustness run (b) and, on the same days, the books without the delisted names."""
    costs = engine.Costs(**pre.costs)
    first = rule.CONFIG["delisted_run"]["first_fill"]
    books = report.run_delisted(
        panel, grid=pre.grid, costs=costs, cash=pre.cash, lag=pre.lag, team=team,
        purpose=purpose,
        on_result=lambda name, got: report.save_paths(private, label, name, got))
    ranks = rule.rank_correlations(panel, first_fill=first, delisted=True)
    ranks.to_parquet(private / f"{label}_delisted_rank_correlations.parquet")
    days = report.invested(report.daily_of(books["rule_a"])).index
    window = (days[0], days[-1])
    out: dict = {"errors": [], "window": list(window), "first_fill": str(first)}
    report.attempt(out, "with_delisted_set", lambda: report.statistics(
        {n: books[n] for n in DELISTED_BOOKS}, ppy=panel.ppy, ranks=ranks, window=window))
    report.attempt(out, "store_only_same_days", lambda: report.statistics(
        {n: store_books[n] for n in DELISTED_BOOKS}, ppy=panel.ppy, ranks=store_ranks,
        window=window))
    report.attempt(out, "rule_a_with_minus_30_percent_on_ended_series", lambda: report.path_block(
        report.daily_of(books["rule_a_harsh"]).loc[window[0]:window[1]], panel.ppy))
    report.attempt(out, "diagnostics", lambda: report.diagnostics_block(books))

    def changes():
        gaps = {}
        for key in ("rule_a_against_equal_weight", "rule_a_against_off_season"):
            a = out["with_delisted_set"][key]["mean_return_difference_a_year"]
            b = out["store_only_same_days"][key]["mean_return_difference_a_year"]
            gaps[key] = {"with_delisted_set": a, "store_only": b, "sign_changes": a * b < 0}
        return gaps
    report.attempt(out, "differences_with_and_without", changes)
    return out


def data_checks(panel, private: Path, label: str) -> dict:
    """The data check without and with the delisted set; the full tables stay outside git."""
    checked = data.check(panel)
    with_set = data.check(panel, delisted=True)
    report.write_json(private / f"{label}_data_check.json",
                      {"store": checked, "with_delisted_set": with_set}, overwrite=True)
    added = data.LAST_ADDED[0] if data.LAST_ADDED else pd.DataFrame()
    if len(added):
        added.to_csv(private / f"{label}_delisted_names.csv", index=False)
    return {**checked, "problems": data.problems(checked) + data.problems(with_set),
            "delisted_set": {
                "series_added": int(len(added)),
                "series_with_marked_days": int((added["marked_days"] > 0).sum())
                if len(added) else 0,
                "eligible_by_year": {y: v["eligible_median"]
                                     for y, v in with_set["eligible_by_year"].items()}}}


def probe_everything(panel, pre, cuts: int = 12) -> list[dict]:
    """The look-ahead probe of every book: the two registered rules at ``cuts`` dates, the
    comparison books and the three books of the run with the delisted set at half as many (they
    share the code that makes the eligible set and the signals)."""
    fewer = max(cuts // 2, 2)
    rules = ("rule_a", "rule_b")
    others = tuple(n for n in (*report.GRIDS, *report.SINGLES) if n not in rules)
    probe = report.probe_all(panel, pre.grid, books=rules, cuts=cuts)
    print(f"probe: {len(probe)} registered rules done", flush=True)
    probe += report.probe_all(panel, pre.grid, books=others, cuts=fewer)
    print(f"probe: {len(probe)} store books done", flush=True)
    more = report.probe_all(panel, pre.grid, books=DELISTED_BOOKS, cuts=fewer,
                            first_fill=rule.CONFIG["delisted_run"]["first_fill"], delisted=True)
    for row in more:
        row["book"] = "delisted_" + row["book"]
    return probe + more


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--team", default="same_month developer")
    parser.add_argument("--probe-only", action="store_true",
                        help="data check and look-ahead probes only: no performance, no row")
    parser.add_argument("--overwrite", action="store_true", help="replace an earlier result.json")
    args = parser.parse_args(argv)

    pre, frozen = prereg.require_frozen(report.CANDIDATE)
    folder, private = report.results_dir(), report.private_dir()
    private.mkdir(parents=True, exist_ok=True)
    if (folder / "result.json").exists() and not (args.overwrite or args.probe_only):
        raise SystemExit("result.json exists: nothing run (--overwrite for a rerun)")

    panel = guard.dev_panel(report.CANDIDATE, data.fetch)
    checked = data_checks(panel, private, "dev")
    if checked["problems"]:
        raise SystemExit(f"data check failed, nothing run: {checked['problems']}")
    print(f"data check ok: {checked['sessions']} sessions, {checked['decisions']} decisions, "
          f"at least {checked['eligible_min']} eligible stocks", flush=True)

    probe = probe_everything(panel, pre)
    report.write_json(folder / "probes.json", probe, overwrite=True)
    failed = [p for p in probe if not p["ok"]]
    if failed:
        for p in failed:
            print(f"PROBE FAILED {p['book']} {p['params']}: {p['message']}")
        raise SystemExit("look-ahead probe failed: no performance is computed")
    print(f"probe ok for {len(probe)} books", flush=True)
    if args.probe_only:
        print("--probe-only: no performance computed, no registry row written")
        return {}

    books, ranks, numbers = stock_stage(panel, pre, team=args.team, purpose="dev",
                                        other="robustness", label="dev", private=private,
                                        tier_pre=pre)
    print(report.summary_lines("development", numbers), flush=True)
    out = {"id": report.CANDIDATE, "stage": "development", "prereg_sha256": pre.sha256,
           "frozen_commit": frozen["commit"], "code": report.code_state(),
           "data_check": checked, "probe": report.probe_summary(probe), **numbers}
    report.attempt(out, "robustness_with_delisted_set", lambda: delisted_stage(
        panel, pre, books, ranks, team=args.team, purpose="robustness", label="dev",
        private=private))
    report.write_json(folder / "result.json", out, overwrite=args.overwrite)
    print(f"numbers: {folder}\ndaily paths: {private}")
    return out


if __name__ == "__main__":
    main()
