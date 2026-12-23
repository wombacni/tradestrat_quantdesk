"""Development run of ndx_leaders, 2013-02-01 to 2018-12-31.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_ndx_leaders/run_dev.py [--stage check|probe|run] [--overwrite]

Order: the data check (stop if it fails), the look-ahead probe of every book (stop if it fails),
then the books: the board on fill sessions 1, 6, 11 and 16 and its two forms (registry purpose
dev), plain momentum, the index fund, the equal weight, the parent, SPMO (purpose robustness), and
last the index fund at the headline's beta, which is frozen here for the locked period.
``--stage check`` and ``--stage probe`` stop after their step and compute no performance.
Numbers go to docs/research/next-level/results/ndx_leaders/, daily paths, holdings and the full
data check to data/store/nl_results/ndx_leaders/ of the main checkout (never committed).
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
from bench import guard, prereg  # noqa: E402

from tests_ndx_leaders import data, report, stock_join  # noqa: E402

SPEC = report.spec_of("ndx")


def data_check(panel, private: Path, end) -> dict:
    """The check of the development panel; the full table stays outside git."""
    joined = stock_join.joined_panel(data.SETS["ndx"]["index"], end, root=data.store_dir(),
                                     drop_labels=data.SECOND_CLASSES)
    checked = data.check_us(panel, SPEC.bench, SPEC.first_fill, joined)
    joined.sources.to_csv(private / "dev_sources.csv", index=False)
    joined.missing.to_csv(private / "dev_members_without_series.csv", index=False)
    report.write_json(private / "dev_data_check.json", checked, overwrite=True)
    return {**checked, "problems": data.problems(checked)}


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--team", default="ndx_leaders developer")
    parser.add_argument("--stage", choices=("check", "probe", "run"), default="run")
    parser.add_argument("--cuts", type=int, default=12, help="cut dates of the probe per book")
    parser.add_argument("--overwrite", action="store_true", help="replace an earlier result.json")
    args = parser.parse_args(argv)

    pre, frozen = prereg.require_frozen(report.CANDIDATE)
    folder, private = report.results_dir(), report.private_dir()
    private.mkdir(parents=True, exist_ok=True)
    if args.stage == "run" and (folder / "result.json").exists() and not args.overwrite:
        raise SystemExit("result.json exists: nothing run (--overwrite for a rerun)")

    panel = guard.dev_panel(report.CANDIDATE, data.fetch_ndx)
    print(f"panel: {panel.prices.shape}, {panel.prices.index[0].date()} to "
          f"{panel.prices.index[-1].date()}, results from {panel.eval_start.date()}")
    checked = data_check(panel, private, pd.Timestamp(pre.dev_end))
    report.write_json(folder / "data_check.json", checked, overwrite=True)
    if checked["problems"]:
        raise SystemExit(f"data check failed, nothing run: {checked['problems']}")
    members = checked["members"]
    print(f"data check ok: {members['decisions']} decisions, eligible names "
          f"{members['eligible_min']} to {members['eligible_max']}")
    if args.stage == "check":
        return checked

    probe = report.probe_all(panel, SPEC, cuts=args.cuts)
    report.write_json(folder / "probes.json", probe, overwrite=True)
    failed = [p for p in probe if not p["ok"]]
    for p in failed:
        print(f"PROBE FAILED {p['book']} {p['params']}: {p['message']}")
    if failed:
        raise SystemExit("look-ahead probe failed: no performance is computed")
    print(f"probe ok for {len(probe)} signals")
    if args.stage == "probe":
        return {"probe": report.probe_summary(probe)}

    save = lambda name, got: report.save_paths(private, "dev", name, got)  # noqa: E731
    books = report.run_books(panel, SPEC, pre_costs=pre.costs, cash=pre.cash, team=args.team,
                             purpose="dev", other_purpose="robustness", on_result=save)
    beta = report.headline_beta(books, SPEC, panel.ppy)
    report.add_index_at_beta(books, panel, SPEC, "development", beta, pre_costs=pre.costs,
                             cash=pre.cash, team=args.team, purpose="robustness", on_result=save)
    out = {"id": report.CANDIDATE, "stage": "development", "prereg_sha256": pre.sha256,
           "frozen_commit": frozen["commit"], "code": report.code_state(),
           "frozen_beta_for_the_locked_period": beta,
           "data_check": {k: checked[k] for k in ("sessions", "members", "delisted_set_agreement",
                                                  "listed_jumps_delisted_set",
                                                  "member_intervals_without_series")},
           "probe": report.probe_summary(probe)}
    out |= report.statistics(books, SPEC, ppy=panel.ppy, factors=panel.extra["factors"], pre=pre)
    report.write_json(folder / "result.json", out, overwrite=args.overwrite)
    print(report.summary_lines("development", out))
    print(f"numbers: {folder}\ndaily paths: {private}")
    return out


if __name__ == "__main__":
    main()
