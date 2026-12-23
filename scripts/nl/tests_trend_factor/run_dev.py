"""Development run of trend_factor: returns 2005-01-03 to 2018-12-31.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_trend_factor/run_dev.py --check   (data check and probe only)
    <python> scripts/nl/tests_trend_factor/run_dev.py

Order (fixed by the pre-registration): data check; look-ahead probe (stop if either fails);
1. and 2. monthly rank correlations of both forecasts and of momentum with the realised return,
paired differences, then the same after momentum is taken out; 3. coefficients and what the books
buy; 4. turnover; 5. last, the books. Development counts neither for nor against. Numbers go to
docs/research/next-level/results/trend_factor/, daily paths and the full data check to
data/store/nl_results/trend_factor/ (never committed).
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import guard, prereg  # noqa: E402

from tests_trend_factor import data, report, rule  # noqa: E402

BIASED = ("development period: failed companies are missing (survivors only before 2014); it "
          "counts neither for nor against, the locked period judges")


def data_check(panel, private: Path) -> dict:
    checked = data.check(panel, data.last_join())
    report.write_json(private / "dev_data_check.json", checked, overwrite=True)
    return {**checked, "problems": data.problems(checked)}


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--team", default="trend_factor developer")
    parser.add_argument("--cuts", type=int, default=8, help="cut dates of the look-ahead probe")
    parser.add_argument("--overwrite", action="store_true", help="replace an earlier result.json")
    parser.add_argument("--check", action="store_true",
                        help="data check and look-ahead probe only: no reading, no registry row")
    args = parser.parse_args(argv)

    pre, frozen = prereg.require_frozen(report.CANDIDATE)
    folder, private = report.results_dir(), report.private_dir()
    if (folder / "result.json").exists() and not args.overwrite:
        raise SystemExit("result.json exists: nothing run (--overwrite for a rerun)")

    clock = time.time()
    panel = guard.dev_panel(report.CANDIDATE, data.fetch)
    print(f"panel: {panel.prices.shape}, {time.time() - clock:.0f} s")
    checked = data_check(panel, private)
    brief = {k: checked[k] for k in ("columns", "decision_days_with_eligible_names",
                                     "first_decision_day", "eligible_min", "eligible_median",
                                     "eligible_max")}
    print(brief)
    print("year ends:", checked["year_ends"])
    print("signal spread:", checked["signal_spread"])
    if checked["problems"]:
        raise SystemExit(f"data check failed, nothing run: {checked['problems']}")

    clock = time.time()
    probe = report.probe(panel, cuts=args.cuts)
    report.write_json(folder / "probes.json", probe, overwrite=True)
    if not probe["ok"]:
        raise SystemExit(f"look-ahead probe failed, no performance: {probe['message']}")
    print(f"probe ok ({probe['message']}), {time.time() - clock:.0f} s")
    if args.check:
        print("--check: no reading was made")
        return {"data_check": checked, "probe": probe}

    books, model = rule.us_books(panel)
    months = report.months_of(panel, model["market"], model["scored"])
    out = {"id": report.CANDIDATE, "stage": "development", "prereg_sha256": pre.sha256,
           "frozen_commit": frozen["commit"], "code": report.code_state(),
           "period": [report.day_text(panel.eval_start), report.day_text(panel.eval_end)],
           "label": BIASED, "data_check": checked,
           "probe": {k: probe[k] for k in ("ok", "message", "cuts", "reacts_to", "warnings")}}
    table = report.rank_table(panel, model)
    private.mkdir(parents=True, exist_ok=True)
    table.to_parquet(private / "dev_rank_correlations.parquet")
    report.coefficient_table(model).to_parquet(private / "dev_coefficients.parquet")
    out["rank_correlations"] = report.rank_block(table)
    out["falsifiers_in_development_do_not_count"] = report.falsifiers(out["rank_correlations"])
    report.write_json(folder / "readings_1_to_2.json",
                      {k: out[k] for k in ("id", "stage", "prereg_sha256", "period", "label",
                                           "rank_correlations")}, overwrite=True)
    print(report.summary_lines("development, rank correlations", out))
    out["coefficients"] = report.coefficient_block(model, months)
    out["what_the_books_buy"] = report.holdings_block(model, months)
    out["turnover"] = report.turnover_block(model, months)

    save = lambda name, got: report.save_paths(private, "dev", name, got)  # noqa: E731
    out["books"], out["registry_rows"] = report.books_reading(
        panel, books, pre, team=args.team, purpose="dev", other_purpose="robustness", save=save)
    report.write_json(folder / "result.json", out, overwrite=args.overwrite)
    print(report.summary_lines("development", out))
    print(f"numbers: {folder}\ndaily paths: {private}")
    return out


if __name__ == "__main__":
    main()
