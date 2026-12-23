"""The one read of each replication set of season_sectors. FOR THE READER, who did not develop
the rule; the developer never runs it on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_season_sectors/run_replication.py --set <name> \\
        --reader "<name>" --hash <frozen sha256 of prereg/season_sectors.md> --check
    ... then the same without --check; once for each of the three sets

``french_49_paper_lists``    the paper's own strategy on the monthly French 49 industries, July
                             1926 to October 2026, as return series (lag 0, 10 bp in the first
                             month after a switch): the reproduction of Table 6, then the season
                             spread by sub-period. The years from 2007 are the evidence.
``french_17_named_sectors``  the fund rule as written (engine, lag 1, 5 bp) on the daily French
                             17 industries: the six sectors the paper names; the largest loss.
``global_sector_funds``      the fund rule on six iShares global sector funds from October 2006.

Every row carries the registry purpose "replication", because the bench takes no other on a
replication panel. The French series stay outside git: daily and monthly paths and the yearly
returns go to data/store/nl_results/season_sectors/, only statistics into the repository.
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

import loaders_factors  # noqa: E402
import loaders_xasset as xa  # noqa: E402
import pandas as pd  # noqa: E402
from bench import guard, prereg  # noqa: E402

from tests_season_sectors import data, report  # noqa: E402

CFG = report.CFG
FRENCH_FACTORS = {"monthly": "f-f_research_data_factors__factors_monthly",
                  "daily": "f-f_research_data_factors_daily__factors_daily"}
SETS = {
    "french_49_paper_lists": {
        "fetch": data.fetch_french_49, "uni": report.FRENCH_49, "series": True,
        "periods": report.SUB_PERIODS, "private_years": True,
        "tables": (f"{CFG['french_49']['file']}__{CFG['french_49']['table']}",
                   FRENCH_FACTORS["monthly"])},
    "french_17_named_sectors": {
        "fetch": data.fetch_french_17, "uni": report.FRENCH_17, "series": False,
        "periods": report.SUB_PERIODS, "private_years": True,
        "tables": (f"{CFG['french_17']['file']}__{CFG['french_17']['table']}",
                   FRENCH_FACTORS["daily"])},
    "global_sector_funds": {
        "fetch": data.fetch_global, "uni": report.GLOBAL, "series": False, "periods": None,
        "private_years": False, "tables": ()},
}


def run_set(panel, one, plan: dict, *, team: str, uni=None, save=None) -> dict:
    """Every row of one set, then its numbers and what the pre-registration reads from it."""
    uni = plan["uni"] if uni is None else uni
    grid = dict(one.grid or {})
    if plan["series"]:
        books = report.run_series_books(
            panel, uni, grid=grid, switch_cost=float(CFG["french_49"]["switch_cost"]),
            cash=one.cash, lag=one.lag, team=team, purpose="replication", on_result=save)
    else:
        books = report.run_books(
            panel, uni, grid=grid, costs=report.costs_of(dict(one.costs), uni), cash=one.cash,
            lag=one.lag, team=team, purpose="replication", other_purpose="replication",
            books=report.SET_BOOKS, on_result=save)
    out = report.statistics(books, uni, ppy=panel.ppy, periods=plan["periods"])
    if plan["series"]:
        report.attempt(out, "reproduction_of_table_6",
                       lambda: report.reproduction_block(books["cells"], panel.ppy))
    report.attempt(out, "readings", lambda: readings(out, plan))
    return out


def readings(out: dict, plan: dict) -> dict:
    """Criterion 6 on the season spread (not on the return above bills), and falsifier 2."""
    spread = out["season_spread"]
    judged = spread["after_sample_2007_on"] if plan["periods"] else spread["whole"]
    got = {"judged_on": "after_sample_2007_on" if plan["periods"] else "whole set",
           "season_spread_a_year": judged["mean_a_year"], "t": judged["t"], "n": judged["n"],
           "criterion_6_same_sign_and_t_1_5": bool(judged["mean_a_year"] > 0
                                                   and judged["t"] >= 1.5)}
    if plan["series"]:
        got["falsifier_2_not_positive_after_the_sample"] = not judged["mean_a_year"] > 0
        got["condition_season_spread_positive_after_2006"] = bool(judged["mean_a_year"] > 0)
    return got


def smoke_test(one, plan: dict) -> None:
    """The whole path of the set on made-up data."""
    if plan["series"]:
        panel, uni = report.made_up_monthly(plan["uni"], first="1985-07-31", months=420)
    else:
        panel, uni = report.made_up_daily(plan["uni"], first="2003-01-02", last="2012-12-31")
    with tempfile.TemporaryDirectory() as tmp:
        out = run_set(panel, one, plan, team="smoke", uni=uni,
                      save=lambda name, got: report.save_paths(Path(tmp), "smoke", name, got))
        if out["errors"]:
            raise SystemExit(f"statistics fail on made-up data: {out['errors']}; nothing read")
        report.write_json(Path(tmp) / "smoke.json", out)


def preflight(name: str, one, plan: dict, folder: Path, private: Path, check_only: bool) -> dict:
    """Everything that can fail without a read; no return of the set is loaded."""
    state = report.code_state()
    if state["uncommitted"]:
        text = "uncommitted changes in the frozen code:\n  " + "\n  ".join(state["uncommitted"])
        if not check_only:
            raise SystemExit(text + "\nnothing read")
        print("WARNING, the read itself will refuse this: " + text)
    if any(r["kind"] == "replication" and r["dataset"] == one.dataset
           for r in prereg.locked_reads(report.CANDIDATE)):
        raise SystemExit(f"{name} was already read (locked_reads.csv): nothing read")
    if (folder / f"replication_{name}.json").exists():
        raise SystemExit(f"replication_{name}.json exists already: nothing read")
    for place in (folder, private):
        place.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=place):
            pass
    if plan["tables"]:
        listed = loaders_factors.french_tables().set_index("table")   # the list of tables only
        for table in plan["tables"]:
            if table not in listed.index:
                raise SystemExit(f"French table {table} is not in the store: nothing read")
            if str(listed.loc[table, "first"])[:10] > str(one.start):
                raise SystemExit(f"{table} starts after {one.start}: nothing read")
    else:
        meta = xa.load_etf_meta().set_index("ticker")                 # first and last bar only
        for fund in data.GLOBAL_FUNDS:
            if fund not in meta.index or pd.Timestamp(meta.loc[fund, "first"]) \
                    > pd.Timestamp(one.start):
                raise SystemExit(f"{fund} has no price by {one.start}: nothing read")
        if not len(data.tbill_rates(one.end).loc[str(one.start):]):
            raise SystemExit("the T-bill rates do not reach the set: nothing read")
    smoke_test(one, plan)
    return state


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--set", required=True, choices=sorted(SETS), dest="name")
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
    one, plan = {r.name: r for r in pre.replication}[args.name], SETS[args.name]
    folder, private = report.results_dir(), report.private_dir()
    state = preflight(args.name, one, plan, folder, private, args.check)
    print(f"preflight ok: commit {state['commit'][:12]}")
    if args.check:
        print("--check: nothing was read")
        return {}

    panel = guard.replication_panel(report.CANDIDATE, args.hash, args.name, plan["fetch"],
                                    args.reader)
    print(f"{args.name}: {panel.prices.shape}, results {panel.eval_start.date()} to "
          f"{panel.eval_end.date()}")
    label = f"replication_{args.name}"
    out = run_set(panel, one, plan, team=args.reader,
                  save=lambda book, got: report.save_paths(private, label, book, got))
    if plan["private_years"]:   # yearly returns of French portfolios are the source's series
        report.write_json(private / f"{label}_years.json", {"years": out.pop("years", None)},
                          overwrite=True)
    out["registry_rows"] = report.registry_rows()
    report.write_json(folder / f"{label}.json", {
        "id": report.CANDIDATE, "stage": f"replication {args.name}", "reader": args.reader,
        "prereg_sha256": pre.sha256, "code": state, **out})
    print(report.summary_lines(args.name, out))
    print(f"numbers: {folder}\ndaily paths: {private}")
    return out


if __name__ == "__main__":
    main()
