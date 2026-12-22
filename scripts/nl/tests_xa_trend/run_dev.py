"""Development period of xa_trend (2008-01-02 to 2018-12-31): registered runs, files, statistics.

    python scripts/nl/tests_xa_trend/run_dev.py

Series and weights go to the main checkout's data/store/nl_results/xa_trend/ (not committed),
``dev_stats.json`` to results/xa_trend/.
"""

from __future__ import annotations

import dataclasses
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tests_xa_trend  # noqa: E402, F401  (first: puts bench, loaders and this worktree on the path)

# isort: split
from bench import confirm, engine, guard, prereg, tier, validate  # noqa: E402

from tests_xa_trend import analysis, load, output, stages  # noqa: E402
from tests_xa_trend.settings import load_settings  # noqa: E402


def bench_inputs(pre, stage, grid) -> dict:
    """The bench's own numbers for the development criteria (a cross-check, no verdict)."""
    inputs = tier.from_results(
        pre, validate.headline(pre, grid), grid, benchmark=stage.daily["static"]["net"],
        prior_confirmed=None, tradable_declared=None, base=stage.base_excess)
    return dataclasses.asdict(inputs)


def main() -> dict:
    pre, _ = prereg.require_frozen(stages.CANDIDATE)
    settings = load_settings()
    stages.check_prereg(settings, pre)
    fetch = load.etf_fetch(settings.universes["broad31"].markets)
    panel = guard.dev_panel(stages.CANDIDATE, fetch)
    stage, grid = stages.etf_stage(panel, settings, pre.grid, engine.Costs(**pre.costs),
                                   pre.cash, name="dev", purpose="dev")
    folder, private = output.repo_folder(), output.private_folder()
    output.save_stage(stage, private)
    summary = analysis.analyse(stage, mix_rule=pre.mix["rule"],
                               classes=settings.universes["broad31"].classes,
                               n_boot=settings.n_boot, seed=settings.seed,
                               dsr_candidate=stages.CANDIDATE)
    summary["bench"] = bench_inputs(pre, stage, grid)
    spy = stage.base_excess + stage.daily["average"]["rf"]  # total return, amendment A9
    summary["confirmatory_p"] = confirm.confirmatory_p(pre, validate.headline(pre, grid), spy=spy)
    summary["falsifiers"] = analysis.falsifiers(summary, None, None)
    folder.mkdir(parents=True, exist_ok=True)
    output.write_json(folder / "dev_stats.json", summary)
    print(f"statistics written to {folder}, series to {private}")
    return summary


if __name__ == "__main__":
    main()
