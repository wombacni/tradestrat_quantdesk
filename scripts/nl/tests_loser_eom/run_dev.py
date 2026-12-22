"""Development run of ``loser_eom``, 3 January 2005 to 31 December 2018. Only when the lead says
so: it computes performance and writes registry rows (team T3).

    QUANTDESK_STORE=<store> <python> scripts/nl/tests_loser_eom/run_dev.py
    QUANTDESK_STORE=<store> <python> scripts/nl/tests_loser_eom/run_dev.py --stats-only

What it runs: the look-ahead probe first (it stops here if a cell fails); the eight cells and
their average with the deciding (traded) dollar volume (purpose "dev"), the same with the
adjusted-close dollar volume, with a delisting return of -30 % and without the price corrections
("robustness"), the whole-share books, falsifiers 2 and 3 and the statistics. Saved under
``<store>/nl_results/loser_eom/dev/``. ``--stats-only`` recomputes ``stats.json`` from the
saved files: no data is read through the guard and no registry row is written.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for _p in (str(HERE), str(ROOT / "scripts" / "nl" / "data"), str(ROOT / "scripts" / "nl"),
           str(ROOT), str(ROOT / "scripts" / "nl" / "tests_mom_div")):
    if _p not in sys.path:
        sys.path.append(_p)

import loser_data  # noqa: E402
import loser_eval  # noqa: E402
import loser_rule  # noqa: E402
from bench import guard, prereg  # noqa: E402


def probe_first() -> None:
    """The look-ahead probe in its own process (its memory is gone before the runs start);
    raises if a case fails."""
    subprocess.run([sys.executable, str(HERE / "run_probes.py")], check=True)


def statistics_of(run: dict, pre, folder: Path) -> dict:
    days = run["paths"]["grid_average"]["daily"].index
    factors = loser_eval.french_factors(days, pre.factors)
    numbers = loser_eval.statistics(run, pre, kind="dev", factors=factors)
    saved = folder / "falsifier3.json"
    if saved.exists():
        numbers["falsifier3"] = json.loads(saved.read_text())
    loser_eval.write_stats(folder, numbers)
    return numbers


def falsifier3_of(panel, folder: Path) -> dict:
    out, monthly = {}, {}
    for label, volume in (("deciding", loser_rule.DECIDING_VOLUME),
                          ("adjusted_volume", loser_rule.BESIDE_VOLUME)):
        one = loser_eval.falsifier3(panel, volume=volume)
        for window, result in one["windows"].items():
            monthly[f"{label}_{window}"] = result.pop("monthly")
        out[label] = one
    out["falsified"] = out["deciding"]["falsified"] or out["adjusted_volume"]["falsified"]
    folder.mkdir(parents=True, exist_ok=True)
    for name, table in monthly.items():
        table.to_parquet(folder / f"falsifier3_{name}.parquet")
    loser_eval.write_stats(folder, out, "falsifier3.json")
    return out


def summary(numbers: dict) -> None:
    for name, one in numbers["paths"].items():
        print(f"{name:52s} sharpe {one['sharpe']:6.2f}  excess {one['mean_excess_ann']:7.2%}  "
              f"vol {one['vol_ann']:6.2%}  max drawdown {one['drawdown_net']['depth']:7.2%}")
    for label in ("deciding", "adjusted_volume"):
        block = numbers[label]
        alpha = block["alpha_spy"]["grid_average" if label == "deciding"
                                   else "adjvol_grid_average"]
        print(f"{label}: plateau {block['plateau_share']:.2f}, alpha {alpha['alpha_ann']:.2%} "
              f"(t {alpha['t_alpha']:.2f}, needed {block['alpha_t_needed']})")
    print("falsifier 2:", numbers["falsifier2"])
    for label in ("deciding", "adjusted_volume"):
        one = numbers["tier"][label]
        print(f"tier inputs {label}: tier {one['check']['tier']} on what is measured, failed "
              f"{one['check']['failed']}, missing {one['check']['missing']}, "
              f"A9 p {one['confirmatory_p']['p']:.4f}")
    if "falsifier3" in numbers:
        for label in ("deciding", "adjusted_volume"):
            for window, one in numbers["falsifier3"][label]["windows"].items():
                w = one["within"]
                print(f"falsifier 3 {label} {window}: {w['difference'] * 1e4:.2f} bp a day, "
                      f"t {w['t_newey_west']:.2f}")


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--stats-only", action="store_true")
    args = parser.parse_args(argv)
    pre, _ = prereg.require_frozen(loser_eval.CANDIDATE)
    folder = loser_eval.results_root() / "dev"
    if args.stats_only:
        summary(statistics_of(loser_eval.load(folder), pre, folder))
        return
    started = time.time()
    probe_first()
    panel = guard.dev_panel(loser_eval.CANDIDATE, loser_data.fetch)
    uncorrected = guard.dev_panel(loser_eval.CANDIDATE, loser_data.fetch_uncorrected)
    meta = {"prereg_sha256": pre.sha256, "period": "dev",
            "eval_start": str(panel.eval_start.date()), "eval_end": str(panel.eval_end.date()),
            "team": loser_eval.TEAM}
    run = loser_eval.run_period(panel, pre, uncorrected=uncorrected,
                                keep=lambda out: loser_eval.save(out, folder, meta))
    print(f"runs done and saved in {time.time() - started:.0f} s: {folder}")
    falsifier3_of(panel, folder)
    summary(statistics_of(run, pre, folder))
    print(f"all done in {time.time() - started:.0f} s")


if __name__ == "__main__":
    main()
