"""The ONE read of one futures replication set, by someone who did not develop the strategy.

    python scripts/nl/tests_xa_trend/run_replication.py --reader NAME --hash SHA256 \
        --set futures_before_etfs        (or futures_many_markets)

Series and weights go to the main checkout's data/store/nl_results/xa_trend/ (not committed); only
JSON statistics go into the repo. When the development summary and both sets exist, the
falsifiers are written.
Before the read is logged every file, roll and cost and the signal levels are tried (nothing is
computed from them). ``dry_run.py`` runs this file on the real calendar with random returns.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tests_xa_trend  # noqa: E402, F401  (first: puts bench, loaders and this worktree on the path)

# isort: split
from bench import guard, prereg  # noqa: E402

from tests_xa_trend import analysis, load, output, stages  # noqa: E402
from tests_xa_trend.settings import load_settings  # noqa: E402

SETS = ("futures_before_etfs", "futures_many_markets")
NOTES = ("Futures returns are excess returns: rf = 0 and cash earns nothing.",
         "A foreign contract earns its local return: the currency effect on the P&L is second "
         "order and ignored; ticks and fee are in the contract's currency.",
         "Signal levels carry moves on dates outside the reference calendar to the next day "
         "with a price; a roll that cannot be linked has return 0 in the signal.")


def roll_summary(stage) -> dict:
    """Counts per series and, for the static mix (it holds every market), the dates."""
    keys = ("missing_prices", "skipped_orders", "rolls", "postponed_rolls")
    counts = {}
    for series, diag in stage.diagnostics.items():
        if "rolls" in diag:
            counts[series] = {k: len(diag[k]) for k in keys}
            counts[series]["stale_closes"] = sum(r["stale_close"] for r in diag["rolls"])
    static = stage.diagnostics["static"]
    return {"counts": counts,
            "static_postponed": [(r["date"], r["instrument"]) for r in static["postponed_rolls"]],
            "static_stale_close": [(r["date"], r["instrument"]) for r in static["rolls"]
                                   if r["stale_close"]]}


def write_falsifiers(folder: Path) -> None:
    first, second = (output.read_summary(folder, f"replication_{s}") for s in SETS)
    development = output.read_summary(folder, "dev")
    if development and first and second:
        output.write_json(folder / "falsifiers.json",
                          analysis.falsifiers(development, first, second))


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reader", required=True)
    parser.add_argument("--hash", required=True, help="SHA-256 of the frozen pre-registration")
    parser.add_argument("--set", required=True, choices=SETS, dest="name")
    args = parser.parse_args(argv)
    pre, _ = prereg.require_frozen(stages.CANDIDATE)
    settings = load_settings()
    stages.check_prereg(settings, pre)
    one = next(r for r in pre.replication if r.name == args.name)
    marks = settings.benchmarks["futures"]
    markets = list(dict.fromkeys(
        [*settings.universes[args.name].markets, marks.base, *marks.sixty_forty]))
    folder, private = output.repo_folder(), output.private_folder()
    # Everything that can fail without computing a result is tried before the one-time read.
    for path in (folder, private):
        path.mkdir(parents=True, exist_ok=True)
    specs = load.futures_specs(markets, load.carver_config(), settings.ticks_per_side)
    calendar = load.calendar_until(settings.calendar_market, one.end, load.read_market)
    contracts, held = load.contract_frames(markets, calendar, load.read_market)
    unlinked = load.unlinked_rolls(markets, calendar, load.read_market)
    fetch = load.futures_fetch(markets, settings.calendar_market, load.read_market)
    load.preflight_futures(fetch, markets, calendar, one.end)
    panel = guard.replication_panel(stages.CANDIDATE, args.hash, args.name, fetch, args.reader)
    stage = stages.futures_stage(panel, settings, args.name, one.grid, contracts, held, specs,
                                 name=f"replication_{args.name}", purpose="replication")
    output.save_stage(stage, private)
    summary = analysis.analyse(stage, mix_rule=pre.mix["rule"],
                               classes=settings.universes[args.name].classes,
                               n_boot=settings.n_boot, seed=settings.seed, dsr_candidate=None)
    summary["rolls"] = roll_summary(stage)
    summary["unlinked_rolls"] = unlinked
    summary["notes"] = list(NOTES)
    output.write_json(folder / f"{stage.name}_stats.json", summary)
    write_falsifiers(folder)
    print(f"summary written to {folder}, series to {private}")
    return summary


if __name__ == "__main__":
    main()
