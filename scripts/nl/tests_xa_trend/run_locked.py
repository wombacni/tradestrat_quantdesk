"""The ONE read of the locked period 2019-01-02 to 2026-12-18, by someone who did not develop it.

    python scripts/nl/tests_xa_trend/run_locked.py --reader NAME --hash FROZEN_SHA256

Before the read is logged the loader is tried over the whole period (files, T-bill, dates;
nothing is computed from the prices). Then the frozen grid with its extras is run. Series and
weights go to the main checkout's data/store/nl_results/xa_trend/ (not committed) and are saved
before any statistic, so that a failure in the statistics never needs a second read
(``output.load_stage`` + ``analysis.analyse``); ``locked_stats.json`` goes to results/xa_trend/.
``dry_run.py`` runs this file on random returns.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tests_xa_trend  # noqa: E402, F401  (first: puts bench, loaders and this worktree on the path)

# isort: split
from bench import engine, guard, prereg  # noqa: E402

from tests_xa_trend import analysis, load, output, stages  # noqa: E402
from tests_xa_trend.settings import load_settings  # noqa: E402


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reader", required=True)
    parser.add_argument("--hash", required=True, help="SHA-256 of the frozen pre-registration")
    args = parser.parse_args(argv)
    pre, _ = prereg.require_frozen(stages.CANDIDATE)
    settings = load_settings()
    stages.check_prereg(settings, pre)
    costs = engine.Costs(**pre.costs)
    markets = settings.universes["broad31"].markets
    fetch = load.etf_fetch(markets)
    folder, private = output.repo_folder(), output.private_folder()
    # Everything that can fail without computing a result is tried before the one-time read.
    for path in (folder, private):
        path.mkdir(parents=True, exist_ok=True)
    load.preflight_etf(fetch, markets, pre.locked_end, settings.nyse)
    panel = guard.locked_panel(stages.CANDIDATE, args.hash, fetch, args.reader)
    stage, _ = stages.etf_stage(panel, settings, pre.grid, costs, pre.cash, name="locked",
                                purpose="locked")
    output.save_stage(stage, private)
    summary = analysis.analyse(stage, mix_rule=pre.mix["rule"],
                               classes=settings.universes["broad31"].classes,
                               n_boot=settings.n_boot, seed=settings.seed, dsr_candidate=None)
    output.write_json(folder / "locked_stats.json", summary)
    print(f"statistics written to {folder}, series to {private}")
    return summary


if __name__ == "__main__":
    main()
