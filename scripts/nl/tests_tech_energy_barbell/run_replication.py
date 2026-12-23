"""The one read of the replication set ``french_12_industries_1926_1998`` of
tech_energy_barbell: 50% BusEq and 50% Enrgy of the French 12 industries, reset at each year end,
against the market (Mkt-RF plus RF), July 1926 to November 1998, monthly. FOR THE READER, who did
not develop the rule; the developer never runs it on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_tech_energy_barbell/run_replication.py \\
        --reader "<name>" --hash <frozen sha256 of prereg/tech_energy_barbell.md> --check
    ... then the same without --check

Timing as pre-registered for this set: lag 0, the December row is filled at the December close
and earns from January; the first purchase is made at the end of June 1926, one row before the
first return. Cost 5 basis points on the traded value. Rows: the pair (H1), the market, the 66
pairs, the pair never reset and its two parts; all carry the registry purpose "replication",
because the bench takes no other on a replication panel (the pre-registration calls the pairs
and the never-reset book "robustness": the note of each row says so). The series are French data:
daily paths go to data/store/nl_results/tech_energy_barbell/, only numbers into the repository.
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
from bench import engine, guard, prereg, stats  # noqa: E402

from tests_tech_energy_barbell import data, report  # noqa: E402

SET = "french_12_industries_1926_1998"
ROBUSTNESS = "robustness row of the pre-registration"
TABLES = (f"{data.FRENCH['file']}__{data.FRENCH['table']}",
          "f-f_research_data_factors__factors_monthly")


def run_set(panel, one, uni, *, team: str, save=None) -> dict:
    """The pair, the market, the 66 pairs, the never-reset book; then the numbers."""
    books = report.run_books(
        panel, uni, grid=dict(one.grid or {}), costs=engine.Costs(bps=data.FRENCH["bps"]),
        cash=one.cash, lag=one.lag, team=team, purpose="replication",
        other_purpose="replication", books=report.FRENCH_BOOKS, missing="hold",
        other_note=ROBUSTNESS, on_result=save)
    out = report.statistics(books, uni, ppy=panel.ppy)
    report.attempt(out, "data_check", lambda: data.check_french(panel))
    pair = books["cells"].average.daily
    gap = out["average_against_benchmark"]
    report.attempt(out, "criterion_6_t_of_mean_excess",
                lambda: stats.mean_t(pair["excess"], ppy=panel.ppy)["t"])
    report.attempt(out, "falsifier_return_minus_market_not_positive", lambda: {
        "mean_return_difference_a_year": gap["mean_return_difference_a_year"],
        "t": gap["t_mean_difference"], "cagr_difference": gap["cagr_difference"],
        "falsified_by_mean": not gap["mean_return_difference_a_year"] > 0,
        "falsified_by_compound_return": not gap["cagr_difference"] > 0})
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
    """Everything that can fail without a read; no return of the set is loaded."""
    state = report.code_state()
    if state["uncommitted"]:
        text = "uncommitted changes in the frozen code:\n  " + "\n  ".join(state["uncommitted"])
        if not check_only:
            raise SystemExit(text + "\nnothing read")
        print("WARNING, the read itself will refuse this: " + text)
    if any(r["kind"] == "replication" for r in prereg.locked_reads(report.CANDIDATE)):
        raise SystemExit("the replication set was already read (locked_reads.csv): nothing read")
    if (folder / "replication.json").exists():
        raise SystemExit("replication.json exists already: nothing read")
    for place in (folder, private):
        place.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=place):
            pass
    listed = loaders_factors.french_tables().set_index("table")   # the list of tables only
    for name in TABLES:
        if name not in listed.index:
            raise SystemExit(f"French table {name} is not in the store: nothing read")
        if str(listed.loc[name, "first"])[:10] > str(one.start):
            raise SystemExit(f"{name} starts after {one.start}: nothing read")
    smoke_test(one)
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
    one = {r.name: r for r in pre.replication}[SET]
    folder, private = report.results_dir(), report.private_dir()
    state = preflight(one, folder, private, args.check)
    print(f"preflight ok: commit {state['commit'][:12]}")
    if args.check:
        print("--check: nothing was read")
        return {}

    panel = guard.replication_panel(report.CANDIDATE, args.hash, SET, data.fetch_french,
                                    args.reader)
    print(f"{SET}: {panel.prices.shape}, results {panel.eval_start.date()} to "
          f"{panel.eval_end.date()}")
    out = run_set(panel, one, report.FRENCH, team=args.reader,
                  save=lambda name, got: report.save_paths(private, "replication", name, got))
    # yearly returns of the French market are the source's own series: they stay outside git
    report.write_json(private / "replication_years.json", {"years": out.pop("years", None)},
                      overwrite=True)
    report.write_json(folder / "replication.json", {
        "id": report.CANDIDATE, "stage": f"replication {SET}", "reader": args.reader,
        "prereg_sha256": pre.sha256, "code": state, **out})
    print(report.summary_lines(SET, out))
    print(f"numbers: {folder}\ndaily paths: {private}")
    return out


if __name__ == "__main__":
    main()
