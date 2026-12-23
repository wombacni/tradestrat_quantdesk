"""The one read of a replication set of ndx_gold_mix: ``nasdaq_gold_1971_2004`` (the Nasdaq
Composite, then the Nasdaq-100, with gold) or ``market_gold_1971_2004`` (the French market
return with gold), month ends from 31 August 1971 to 31 October 2004. FOR THE READER, who did
not develop the rule; the developer never runs it on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_ndx_gold_mix/run_replication.py --set nasdaq_gold_1971_2004 \\
        --reader "<name>" --hash <frozen sha256 of prereg/ndx_gold_mix.md> --check
    ... then the same without --check, then both again for --set market_gold_1971_2004

Timing as pre-registered: monthly steps, lag 1. The targets are constants, so a row dated one
month earlier is filled at the last value before the reset month; the first fill is the second
month end (30 September 1971) and results count from October 1971. Costs 2 basis points a side,
financing at RF plus 2.5%. Rows: the twelve plain cells (H1), the twelve 1.3 cells, the index,
gold, the index with T-bills at each exposure's volatility (k from the set's own years, in
sample) and the mix never reset; all carry the registry purpose "replication", because the bench
takes no other on a replication panel (the note of each row says what it is).

``--check`` reads no price: it checks hash, code, that every month has its inputs (dates only)
and runs the whole path on made-up data. At the read the month-end gold fixings are compared
with the World Bank monthly average (levels; listed, the average is never a price). The series
are licensed or unclear in rights: paths go to data/store/nl_results/ndx_gold_mix/, only numbers
into the repository, and the year table of the index stays outside git.
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, guard, prereg, stats  # noqa: E402

from tests_ndx_gold_mix import data, report  # noqa: E402

ROBUSTNESS = "1.3 family or comparison row of the pre-registration"
PLAIN, LEVERED = report.PLAIN, report.LEVERED


def run_set(panel, one, uni, *, team: str, save=None) -> dict:
    """Every book of one set, then the numbers, the sub-periods and the falsifiers."""
    books = report.run_books(
        panel, uni, grid=dict(one.grid), costs=engine.Costs(**one.costs), cash=one.cash,
        lag=one.lag, team=team, purpose="replication", other_purpose="replication",
        other_note=ROBUSTNESS, on_result=save)
    out = report.statistics(books, uni, ppy=panel.ppy)
    days = pd.DatetimeIndex(out["window"])
    paths = {"mix_1x": books["cells"].average.daily, "mix_13": books["cells_13"].average.daily,
             "index": books["benchmark"].daily, "gold": books["gold"].daily,
             "never_reset": books["never_reset"].daily}
    paths = {name: d.loc[days[0]:days[1]] for name, d in paths.items()}
    long = data.LONG
    periods = [*long["sub_periods"], [long["also_from"], str(days[1].date())]]
    report.attempt(out, "sub_periods", lambda: report.sub_period_block(paths, periods, panel.ppy))
    report.attempt(out, "from_1975", lambda: {
        label: report.versus(paths[f"mix_{label}"].loc[long["also_from"]:],
                             paths["index"].loc[long["also_from"]:], uni.benchmark, panel.ppy)
        for label in (PLAIN, LEVERED)})
    report.attempt(out, "criterion_6_t_of_mean_excess",
                   lambda: stats.mean_t(paths["mix_1x"]["excess"], ppy=panel.ppy)["t"])
    report.attempt(out, "verdict", lambda: {
        "falsified_sharpe_not_above_index": out["falsifiers"]["sharpe_1x_not_above_index"],
        "falsified_as_a_rebalancing_claim": out["falsifiers"]["reset_not_above_never_reset"],
        "sharpe_difference_1x_to_index": out["falsifiers"]["sharpe_difference_1x_to_index"],
        "gain_average_against_never_reset":
            out["falsifiers"]["gain_average_against_never_reset"],
        "shown_not_judged_loss_13_larger_than_index":
            out["falsifiers"]["loss_13_larger_than_index"]})
    return out


def smoke_test(one) -> None:
    """The whole path on made-up monthly data."""
    panel, uni = report.made_up_monthly()
    with tempfile.TemporaryDirectory() as tmp:
        out = run_set(panel, one, uni, team="smoke",
                      save=lambda name, got: report.save_paths(Path(tmp), "smoke", name, got))
        if out["errors"]:
            raise SystemExit(f"statistics fail on made-up data: {out['errors']}; nothing read")
        report.write_json(Path(tmp) / "smoke.json", out)


def preflight(one, folder: Path, private: Path, check_only: bool) -> dict:
    """Everything that can fail without a read; no price of the set is loaded."""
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
    covered = data.real_long_coverage()          # dates only
    if data.coverage_problems(covered):
        raise SystemExit(f"months without input: {data.coverage_problems(covered)}; nothing read")
    smoke_test(one)
    return {**state, "coverage": covered}


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--set", required=True, choices=sorted(data.LONG_FETCH), dest="name")
    parser.add_argument("--reader", required=True, help="who reads (not the developer)")
    parser.add_argument("--hash", required=True, help="frozen sha256 of the pre-registration")
    parser.add_argument("--check", action="store_true", help="preflight only, reads no price")
    args = parser.parse_args(argv)

    pre, _ = prereg.require_frozen(report.CANDIDATE)
    if args.hash != pre.sha256:
        raise SystemExit(f"--hash is not the frozen pre-registration ({pre.sha256[:12]}...): "
                         "nothing read")
    if not args.reader.strip():
        raise SystemExit("--reader is empty: nothing read")
    one = {r.name: r for r in pre.replication}[args.name]
    folder, private = report.results_dir(), report.private_dir()
    state = preflight(one, folder, private, args.check)
    print(f"preflight ok: commit {state['commit'][:12]}; months with fewer than "
          f"{data.MIN_FIXINGS} fixings: {state['coverage']['months_with_few_fixings']}")
    if args.check:
        print("--check: no price was read")
        return {}

    panel = guard.replication_panel(report.CANDIDATE, args.hash, args.name,
                                    data.LONG_FETCH[args.name], args.reader)
    print(f"{args.name}: {panel.prices.shape}, results {panel.eval_start.date()} to "
          f"{panel.eval_end.date()}")
    out = run_set(panel, one, report.LONG, team=args.reader,
                  save=lambda name, got: report.save_paths(private, args.name, name, got))
    report.attempt(out, "gold_fixing_against_world_bank_average", data.real_gold_against_average)
    # yearly returns of the index and of gold are the sources' own series: they stay outside git
    report.write_json(private / f"{args.name}_years.json", {"years": out.pop("years", None)},
                      overwrite=True)
    report.write_json(folder / f"replication_{args.name}.json", {
        "id": report.CANDIDATE, "stage": f"replication {args.name}", "reader": args.reader,
        "prereg_sha256": pre.sha256, "code": state, **out})
    print(report.summary_lines(args.name, out))
    print(f"verdict: {out['verdict']}")
    print(f"numbers: {folder}\ndaily paths: {private}")
    return out


if __name__ == "__main__":
    main()
