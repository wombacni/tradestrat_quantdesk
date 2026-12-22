"""The one read of a replication set, by someone who did not develop the strategy.

    <python> scripts/nl/tests_rb_core/run_replication.py --set us_before_etfs|uk \
        --reader NAME --frozen-hash HASH
    <python> scripts/nl/tests_rb_core/run_replication.py --set NAME --analyse-only

The daily files and the event lists (rolls, skipped orders) are derived from French and futures
data: they go to data/store/nl_results/rb_core/ of the main checkout (never committed). Into
the repository only summary numbers: replication_<set>_summary.json and, once both sets are read,
replication_falsification.json.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bench import guard, prereg  # noqa: E402

from tests_rb_core import analyse, load, rule, stages  # noqa: E402
from tests_rb_core.run_dev import write_json  # noqa: E402

PPY = 252
SETS = {"us_before_etfs": (rule.US_BEFORE_ETFS, load.fetch_us_before_etfs),
        "uk": (rule.UK, load.fetch_uk)}


def check_ready(daily_dir: Path, name: str, frozen_hash: str, pre) -> None:
    """Everything that could fail for a reason known before the read."""
    if stages.exists(daily_dir, name, daily_dir):
        raise RuntimeError(f"files of {name} exist already: the set was read (--analyse-only)")
    if frozen_hash != pre.sha256:
        raise RuntimeError("that is not the frozen pre-registration's hash")
    load.ready_replication()
    daily_dir.mkdir(parents=True, exist_ok=True)


def events_path(daily_dir: Path, name: str) -> Path:
    return daily_dir / f"{name}_events.json"


def event_counts(events: dict) -> dict:
    """Numbers of rolls, skipped and unfilled orders by book and cell, and the unlinked rolls."""
    return {"by_book": {book: {cell: {kind: len(rows) for kind, rows in lists.items()}
                               for cell, lists in cells.items()}
                        for book, cells in events["books"].items()},
            "unlinked_rolls": events["unlinked_rolls"]}


def finish(books: stages.Books, events: dict, name: str, pre, folder: Path, ppy: int) -> dict:
    """Statistics of one set, without any series: only summary numbers."""
    summary = analyse.analyse(books, trials=analyse.registry_trials(pre.id),
                              mix_rule=pre.mix["rule"], ppy=ppy)
    del summary["benchmarks"]["stock"]["year_table"]  # the source's market returns by year
    summary["events"] = event_counts(events)
    write_json(folder / f"replication_{name}_summary.json", summary)
    write_falsification(folder, [r.name for r in pre.replication])
    return summary


def write_falsification(folder: Path, names: list[str]) -> dict | None:
    """The falsifier "excess Sharpe not above 60/40 in either replication set", read strictly
    (C2.3): above in both, else falsified. Written once every set is read."""
    files = {n: folder / f"replication_{n}_summary.json" for n in names}
    if not all(f.exists() for f in files.values()):
        return None
    sets = {}
    for name, path in files.items():
        summary = json.loads(path.read_text())
        rule_sharpe = summary["rule"]["average"]["sharpe"]
        bench = summary["benchmarks"]["bench_60_40"]["sharpe"]
        sets[name] = {"rule_sharpe": rule_sharpe, "bench_60_40_sharpe": bench,
                      "above": bool(rule_sharpe > bench)}
    above = [s["above"] for s in sets.values()]
    out = {"sets": sets, "above_in_both": all(above), "above_in_at_least_one": any(above),
           "falsified_strict_reading_c2": not all(above)}
    write_json(folder / "replication_falsification.json", out)
    return out


def replication_stage(panel, universe: rule.Universe, one, pre, daily_dir: Path, folder: Path,
                      reader: str) -> dict:
    """``one``: the replication set of the pre-registration (its start, grid and cash)."""
    books, events = stages.mixed_books(panel, universe, one.start, one.grid, cash=one.cash,
                                       purpose="replication", note=f"reader {reader}")
    stages.save(books, daily_dir, one.name, daily_dir)
    write_json(events_path(daily_dir, one.name), events)
    return finish(books, events, one.name, pre, folder, panel.ppy)


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description="The one read of a replication set.")
    parser.add_argument("--set", required=True, choices=sorted(SETS))
    parser.add_argument("--reader")
    parser.add_argument("--frozen-hash")
    parser.add_argument("--analyse-only", action="store_true")
    args = parser.parse_args(argv)
    pre, _ = prereg.require_frozen(stages.CANDIDATE)
    one = {r.name: r for r in pre.replication}[args.set]
    universe, fetch = SETS[args.set]
    folder, daily_dir = stages.results_dir(), stages.private_dir()
    if args.analyse_only:
        events = json.loads(events_path(daily_dir, one.name).read_text())
        books = stages.load(daily_dir, one.name, daily_dir)
        summary = finish(books, events, one.name, pre, folder, PPY)
    else:
        if not (args.reader and args.frozen_hash):
            parser.error("--reader and --frozen-hash are needed")
        check_ready(daily_dir, one.name, args.frozen_hash, pre)
        panel = guard.replication_panel(stages.CANDIDATE, args.frozen_hash, one.name, fetch,
                                        args.reader)
        summary = replication_stage(panel, universe, one, pre, daily_dir, folder, args.reader)
    average = summary["rule"]["average"]
    bench = summary["benchmarks"]["bench_60_40"]
    print(f"{one.name}: excess Sharpe {average['sharpe']:.2f}, 60/40 {bench['sharpe']:.2f}; "
          f"summary in {folder}")
    return summary


if __name__ == "__main__":
    main()
