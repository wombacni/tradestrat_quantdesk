"""Development run of ``mom_div``, 3 January 2005 to 31 December 2021. Only when the lead says so:
it computes performance and writes registry rows (team T3).

    QUANTDESK_STORE=<store> <python> scripts/nl/tests_mom_div/run_dev.py
    QUANTDESK_STORE=<store> <python> scripts/nl/tests_mom_div/run_dev.py --stats-only

The whole set in one go. Two versions of the eligibility filter's dollar volume (clarification
C11): the traded one, which decides, and the adjusted one as first frozen; for each the six cells
and their average (purpose "dev"), the equal-weight benchmark ("robustness") and the whole-share
books. Once the five-name book. For the deciding version the grid with a delisting return of 0,
the grid without the price corrections, and the residual cells with the other reading of a missing
residual (C19), all "robustness". Saved under ``<store>/nl_results/mom_div/dev/``; the file format
is described in ``evaluate.py``. ``--stats-only`` recomputes ``stats.json`` from the saved files:
no data is read through the guard and no registry row is written.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for _p in (str(ROOT / "scripts" / "nl" / "data"), str(ROOT / "scripts" / "nl"), str(ROOT),
           str(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import evaluate  # noqa: E402
import stockpanel  # noqa: E402
from bench import guard, prereg  # noqa: E402


def statistics_of(run: dict, pre, folder: Path) -> dict:
    days = run["paths"]["grid_average"]["daily"].index
    factors = evaluate.french_factors(days, pre.factors)
    numbers = evaluate.statistics(run, pre, kind="dev", factors=factors)
    evaluate.write_stats(folder, numbers)
    return numbers


def summary(numbers: dict) -> None:
    for name, one in numbers["paths"].items():
        fall = one["drawdown_net"]["depth"]
        print(f"{name:42s} sharpe {one['sharpe']:6.2f}  cagr {one['cagr_net']:7.2%}  vol "
              f"{one['vol_ann']:6.2%}  max drawdown {fall:7.2%}")
    print(f"plateau share {numbers['plateau_share']:.2f} "
          f"(adjusted {numbers['adjusted']['plateau_share']:.2f})")


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--stats-only", action="store_true")
    args = parser.parse_args(argv)
    pre, _ = prereg.require_frozen(evaluate.CANDIDATE)
    folder = evaluate.results_root() / "dev"
    if args.stats_only:
        summary(statistics_of(evaluate.load(folder), pre, folder))
        return
    started = time.time()
    panel = guard.dev_panel(evaluate.CANDIDATE, stockpanel.fetch)
    uncorrected = guard.dev_panel(evaluate.CANDIDATE, stockpanel.fetch_uncorrected)
    meta = {"prereg_sha256": pre.sha256, "period": "dev",
            "eval_start": str(panel.eval_start.date()), "eval_end": str(panel.eval_end.date()),
            "team": evaluate.TEAM}
    run = evaluate.run_period(panel, pre, uncorrected=uncorrected,
                              keep=lambda out: evaluate.save(out, folder, meta))
    print(f"runs done and saved in {time.time() - started:.0f} s: {folder}")
    summary(statistics_of(run, pre, folder))
    print(f"all done in {time.time() - started:.0f} s")


if __name__ == "__main__":
    main()
