"""The one read of the locked period (2019-01-02 to 2026-12-18), by someone who did not develop
the strategy.

    <python> scripts/nl/tests_rb_core/run_locked.py --reader NAME --frozen-hash HASH
    <python> scripts/nl/tests_rb_core/run_locked.py --analyse-only

The read is logged before the data is loaded and cannot be repeated. The daily files are written
right after the simulation, so a later failure of the statistics is repaired with --analyse-only,
which reads those files and no data.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bench import guard, prereg  # noqa: E402

from tests_rb_core import analyse, load, rule, stages  # noqa: E402
from tests_rb_core.run_dev import write_json  # noqa: E402

PPY = 252


def check_ready(folder: Path, frozen_hash: str, pre) -> None:
    """Everything that could fail for a reason known before the read."""
    if not stages.complete(stages.private_dir(), "dev", stages.private_dir()):
        raise RuntimeError("development files are missing: run_dev comes first")
    if stages.exists(stages.private_dir(), "locked", stages.private_dir()):
        raise RuntimeError("locked files exist already: the period was read (--analyse-only)")
    if frozen_hash != pre.sha256:
        raise RuntimeError("that is not the frozen pre-registration's hash")
    load.ready_etf()


def finish(books: stages.Books, pre, folder: Path, ppy: int) -> dict:
    """Statistics of the locked files, with the development files for the joint interval."""
    summary = analyse.analyse(books, trials=analyse.registry_trials(pre.id),
                              mix_rule=pre.mix["rule"], ppy=ppy)
    dev = stages.load(stages.private_dir(), "dev", stages.private_dir())
    summary["development_plus_locked"] = {
        "rule": analyse.joined(dev["rule"]["average"], books["rule"]["average"], ppy)}
    write_json(folder / "locked_summary.json", summary)
    return summary


def locked_stage(panel, universe: rule.Universe, pre, folder: Path, reader: str) -> dict:
    books, _ = stages.weights_books(panel, universe, pre.dev_start, pre, purpose="locked",
                                    note=f"reader {reader}")
    stages.save(books, stages.private_dir(), "locked", stages.private_dir())
    # recorded, not raised: the read cannot be repeated
    write_json(folder / "locked_checks.json", {"month_end_disagreements":
               load.month_end_disagreements(panel.prices.index, pre.dev_start)})
    return finish(books, pre, folder, panel.ppy)


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description="The one read of the locked period.")
    parser.add_argument("--reader")
    parser.add_argument("--frozen-hash")
    parser.add_argument("--analyse-only", action="store_true")
    args = parser.parse_args(argv)
    pre, _ = prereg.require_frozen(stages.CANDIDATE)
    folder = stages.results_dir()
    if args.analyse_only:
        books = stages.load(stages.private_dir(), "locked", stages.private_dir())
        summary = finish(books, pre, folder, PPY)
    else:
        if not (args.reader and args.frozen_hash):
            parser.error("--reader and --frozen-hash are needed")
        check_ready(folder, args.frozen_hash, pre)
        panel = guard.locked_panel(stages.CANDIDATE, args.frozen_hash, load.fetch_etf,
                                   args.reader)
        summary = locked_stage(panel, rule.ETF, pre, folder, args.reader)
    average = summary["rule"]["average"]
    print(f"rule, grid average, locked: excess Sharpe {average['sharpe']:.2f} "
          f"({average['lo']:.2f} to {average['hi']:.2f}); files in {folder}")
    return summary


if __name__ == "__main__":
    main()
