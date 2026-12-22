"""The development run of rb_core (2005-12-01 to 2018-12-31).

    QUANTDESK_STORE=<main checkout>/data/store <python> scripts/nl/tests_rb_core/run_dev.py

Registers the rule's six cells (H1) and the extras. Statistics go to
docs/research/next-level/results/rb_core/, daily series, weights and contributions to
data/store/nl_results/rb_core/ of the main checkout (never committed).
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
from bench import guard, prereg, tier, validate  # noqa: E402

from quantdesk.validation import json_safe  # noqa: E402
from tests_rb_core import analyse, load, rule, stages  # noqa: E402

#: "DBC ... from 2007-03, when it has 252 returns": the decision date of that first order
COMMODITY_ENTRY = "2007-02-28"
#: column prefix of dev_monthly.csv to (book, cell)
MONTHLY_BOOKS = {"average": ("rule", "average"), "bench_60_40": ("bench_60_40", "single"),
                 "bench_60_bills": ("bench_60_bills", "single")}


def check_before_runs(panel, universe: rule.Universe, first_fill, entry: str) -> dict:
    """Mechanical checks made before any result: month ends of the data against the NYSE rules,
    and the first order that holds DBC. Raises if either is not as expected."""
    disagreements = load.month_end_disagreements(panel.prices.index, first_fill)
    if disagreements:
        raise RuntimeError(f"month ends of the data differ from the calendar: {disagreements}")
    rows = rule.risk_signal(universe, first_fill, rule.ASSET_SETS)(panel, "four", "sd_63")
    found = rule.commodity_entry(rows, universe)
    if found is None or str(found.date()) != entry:
        raise RuntimeError(f"first order with the commodity leg decided {found}, expected {entry}")
    return {"month_end_disagreements": disagreements, "commodity_entry_decided": entry,
            "first_decision": str(rows.index[0].date()), "decisions": len(rows)}


def write_json(path: Path, content: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(json_safe(content), indent=1) + "\n")


def dev_stage(panel, universe: rule.Universe, pre, folder: Path) -> dict:
    books, grid = stages.weights_books(panel, universe, pre.dev_start, pre, purpose="dev",
                                       note="")
    stages.save(books, stages.private_dir(), "dev", stages.private_dir())
    summary = analyse.analyse(books, trials=analyse.registry_trials(pre.id),
                              mix_rule=pre.mix["rule"], ppy=panel.ppy)
    inputs = tier.from_results(
        pre, validate.headline(pre, grid), grid,
        benchmark=books["bench_60_40"]["single"].daily["net"], prior_confirmed=None,
        tradable_declared=None, base=books["stock"]["single"].daily["excess"])
    summary["tier_inputs"] = asdict(inputs)
    write_json(folder / "dev_summary.json", summary)
    return summary


def monthly_table(books: stages.Books) -> pd.DataFrame:
    """Per calendar month the compounded daily net and excess returns of :data:`MONTHLY_BOOKS`."""
    columns = {}
    for name, (book, cell) in MONTHLY_BOOKS.items():
        daily = books[book][cell].daily
        month = daily.index.to_period("M")
        for kind in ("excess", "net"):
            columns[f"{name}_{kind}"] = (1.0 + daily[kind]).groupby(month).prod() - 1.0
    return pd.DataFrame(columns).rename_axis("month")


def write_monthly(folder: Path) -> None:
    """dev_monthly.csv from the stored development files: no run, nothing registered."""
    books = stages.load(folder, "dev", folder)
    monthly_table(books).to_csv(folder / "dev_monthly.csv")


def main() -> None:
    pre, _ = prereg.require_frozen(stages.CANDIDATE)
    panel = guard.dev_panel(stages.CANDIDATE, load.fetch_etf)
    checks = check_before_runs(panel, rule.ETF, pre.dev_start, COMMODITY_ENTRY)
    summary = dev_stage(panel, rule.ETF, pre, stages.results_dir())
    write_json(stages.results_dir() / "dev_checks.json", checks)
    write_monthly(stages.private_dir())
    average = summary["rule"]["average"]
    print(f"rule, grid average: excess Sharpe {average['sharpe']:.2f} "
          f"({average['lo']:.2f} to {average['hi']:.2f}); files in {stages.results_dir()}")


if __name__ == "__main__":
    main()
