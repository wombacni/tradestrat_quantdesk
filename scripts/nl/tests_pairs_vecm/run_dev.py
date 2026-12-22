"""Development run of ``pairs_vecm``, 3 January 2005 to 30 December 2016. **Only when the lead
says so**: it computes performance and writes registry rows (team T7).

    QUANTDESK_STORE=<store> <python> scripts/nl/tests_pairs_vecm/run_dev.py
    QUANTDESK_STORE=<store> <python> scripts/nl/tests_pairs_vecm/run_dev.py --stats-only

The whole set in one go: the twelve cells and their average through the bench (purpose "dev",
the average with its own row), the distance method ("robustness"), the whole-share book ("dev"),
the counts and tables. Saved under ``<store>/nl_results/pairs_vecm/dev/`` (file format in
``evaluate.py``). ``--stats-only`` recomputes ``stats.json`` from the saved files: no data is
read through the guard and no registry row is written.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tests_pairs_vecm import data, evaluate  # noqa: E402


def statistics_of(run: dict, pre, folder: Path) -> dict:
    days = run["paths"][evaluate.AVERAGE]["daily"].index
    factors = evaluate.french_factors(days, pre.factors)
    numbers = evaluate.statistics(run, pre, kind="dev", factors=factors)
    evaluate.write_stats(folder, numbers)
    return numbers


def summary(numbers: dict) -> None:
    for name, one in numbers["paths"].items():
        sharpe = "     -" if one["sharpe"] is None else f"{one['sharpe']:6.2f}"
        print(f"{name:28s} sharpe {sharpe}  cagr {one['cagr_net']:7.2%}  vol "
              f"{one['vol_ann']:6.2%}  max drawdown {one['drawdown_net']['depth']:7.2%}")
    print(f"plateau share {numbers['plateau_share']:.2f}; largest difference between bench and "
          f"ledger {numbers['bench_against_ledger']:.1e}")


def main(argv=None) -> None:
    from bench import guard, prereg

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--stats-only", action="store_true")
    args = parser.parse_args(argv)
    pre, _ = prereg.require_frozen(evaluate.CANDIDATE)
    folder = evaluate.results_root() / "dev"
    if args.stats_only:
        summary(statistics_of(evaluate.load(folder), pre, folder))
        return
    started = time.time()
    panel = guard.dev_panel(evaluate.CANDIDATE, data.fetch_stocks)
    meta = {"prereg_sha256": pre.sha256, "period": "dev",
            "eval_start": str(panel.eval_start.date()), "eval_end": str(panel.eval_end.date()),
            "team": evaluate.TEAM}
    run = evaluate.run_period(panel, pre, cache=evaluate.results_root() / "cache",
                              keep=lambda out: evaluate.save(out, folder, meta))
    print(f"runs done and saved in {time.time() - started:.0f} s: {folder}")
    summary(statistics_of(run, pre, folder))
    print(f"all done in {time.time() - started:.0f} s")


if __name__ == "__main__":
    main()
