"""The one read of the locked period and of the two replication sets. For the READER, not for the
developer.

    QUANTDESK_STORE=<store> <python> scripts/nl/tests_crypto_trend/run_locked.py READER FROZEN_HASH

READER: your name (not the developer). FROZEN_HASH: the sha256 of the pre-registration in
``prereg/frozen.csv``. Everything that can fail is checked before the first read is logged; each
read happens once (``bench.guard``) and the script stops at the first failure, leaving the other
sets unread. ``--sets`` runs a subset. Writes ``results/crypto_trend/locked.json`` and daily series
to ``<store>/nl_results/crypto_trend/<set>/``.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
for _p in (str(ROOT), str(ROOT / "scripts" / "nl")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bench import guard, prereg, registry, stats  # noqa: E402

from tests_crypto_trend import data, rule, run_dev  # noqa: E402

SETS = ("locked", "btc_before_the_paper", "old_coins")
FROZEN_PATHS = ("scripts/nl/tests_crypto_trend", "config/research/crypto_trend.yaml")


def fetch_set(name: str) -> str:
    """The name in :data:`data.SETS` of the coins of one read."""
    return "main" if name == "locked" else name


def end_of(pre, name: str):
    return pre.locked_end if name == "locked" else \
        next(r.end for r in pre.replication if r.name == name)


def code_changes(commit: str = "HEAD", root: Path = ROOT) -> list[str]:
    """Files of this candidate's code that differ from ``commit`` (changed, new or untracked).
    The loaders in scripts/nl/data are pinned by hash in the output instead."""
    def git(*args: str) -> list[str]:
        done = subprocess.run(["git", "-C", str(root), *args, "--", *FROZEN_PATHS],
                              capture_output=True, text=True, check=True)
        return done.stdout.split()

    return sorted({*git("diff", "--name-only", commit),
                   *git("ls-files", "--others", "--exclude-standard")})


def preflight(pre, frozen_hash: str, sets, *, rates: pd.Series,
              sources: dict | None = None, changed: list[str] | None = None) -> None:
    """Raise before anything is logged: wrong hash, unset sources, short T-bill file, or code that
    is not the frozen code."""
    problems = []
    if frozen_hash != pre.sha256:
        problems.append(f"frozen hash {frozen_hash[:12]!r} is not the pre-registration "
                        f"({pre.sha256[:12]})")
    coins = sorted({c for s in sets for c in data.SETS[fetch_set(s)]})
    absent = data.missing_sources(coins, sources)
    if absent:
        problems.append(f"no data source set for {absent}")
    age = pd.Timedelta(days=data.MAX_RATE_AGE_DAYS)
    for name in sets:
        end = pd.Timestamp(end_of(pre, name))
        if not len(rates) or end - rates.index[-1] > age:
            problems.append(f"the T-bill file does not reach {end.date()} ({name})")
    if changed:
        problems.append(f"the code is not the committed code: "
                        f"{changed}")
    if problems:
        raise SystemExit("nothing read. " + "; ".join(problems))


def read_set(pre, name: str, panel, *, spy: pd.Series | None, out_dir: Path,
             dev_report: dict | None) -> dict:
    """Probe, run and evaluate one set; ``panel`` comes from the guard (tests: synthetic)."""
    purpose = "locked" if name == "locked" else "replication"
    probe = run_dev.probe_all(panel, pre.grid, need_reaction=False)
    grid, head, bench, extra, record = run_dev.run_sleeve(panel, pre, purpose, out_dir / name)
    files = run_dev.save_series(out_dir / name, grid, bench, extra)  # before any statistic
    entry = {"purpose": purpose, "dataset": panel.dataset, "engine": record, "probe": probe}
    entry |= run_dev.evaluate(pre, panel, grid, head, bench, extra)
    trend = entry["grid_average"]["sharpe"]["sharpe"]
    holding = entry["holding"]["sharpe"]["sharpe"]
    entry["t_mean_excess"] = stats.mean_t(head.daily["excess"], ppy=run_dev.PPY)
    entry["above_holding"] = bool(trend > holding)  # the literal benchmark decides (C10.3)
    entry[f"above_{run_dev.EXTRA}"] = bool(trend > entry[run_dev.EXTRA]["sharpe"]["sharpe"])
    if name == "locked":
        if spy is not None:
            entry["vs_spy"] = run_dev.sessions_report(head, bench, spy, pre.mix["weight"])
        if dev_report is not None:
            dev = dev_report["grid_average"]["sharpe"]["sharpe"]
            entry["against_development"] = {
                "development_sharpe": dev, "locked_sharpe": trend,
                "same_sign": bool(dev * trend > 0), "at_least_half": bool(trend >= 0.5 * dev)}
    entry["files"] = files
    return entry


def falsifier_1(done: dict) -> dict:
    """"Sharpe not above the volatility-sized holding in both replication sets" falsifies; read
    strictly (C4.11): the trend book must be above in BOTH."""
    above = {n: done[n]["above_holding"] for n in SETS[1:] if n in done}
    falsified = True if not all(above.values()) else (False if len(above) == 2 else None)
    return {"above_holding": above, "falsified": falsified}


def execute(pre, sets, *, panel_for: Callable, spy: pd.Series | None, out_dir: Path,
            json_path: Path, reader: str, frozen_hash: str,
            dev_report: dict | None = None) -> dict:
    """``panel_for(name) -> (panel, data report)``. The JSON is written after every set and keeps
    the sets of earlier calls; the first failure is recorded and ends the run."""
    report = json.loads(json_path.read_text()) if json_path.exists() else {
        "candidate": run_dev.CANDIDATE, "sets": {}}
    report |= {"reader": reader, "frozen_hash": frozen_hash, "written": registry.utc_now(),
               "ppy": run_dev.PPY, "notes": run_dev.NOTES,
               "loader_sha256": data.LOADER_SHA256}
    report.pop("failed", None)
    for position, name in enumerate(sets):
        try:
            panel, found = panel_for(name)
            entry = read_set(pre, name, panel, spy=spy, out_dir=out_dir, dev_report=dev_report)
        except Exception as exc:
            report["failed"] = {"set": name, "error": f"{type(exc).__name__}: {exc}",
                                "not_run": list(sets[position + 1:])}
            run_dev.write_json(json_path, report)
            raise
        report["sets"][name] = {**entry, "data": found}
        report["falsifier_1"] = falsifier_1(report["sets"])
        run_dev.write_json(json_path, report)
    return report


def guarded_panel(pre, frozen_hash: str, reader: str) -> Callable:
    """``panel_for`` of the real reads: each call is logged in locked_reads.csv and happens once."""
    def panel_for(name: str):
        found: dict = {}
        fetch = data.make_fetch(fetch_set(name), report=found)
        if name == "locked":
            return guard.locked_panel(pre.id, frozen_hash, fetch, reader), found
        return guard.replication_panel(pre.id, frozen_hash, name, fetch, reader), found

    return panel_for


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("reader", help="name of the reader, not the developer")
    parser.add_argument("frozen_hash", help="sha256 of the frozen pre-registration")
    parser.add_argument("--sets", nargs="+", choices=SETS, default=list(SETS))
    args = parser.parse_args(argv)
    store = os.environ.get("QUANTDESK_STORE")
    if not store:
        raise SystemExit("set QUANTDESK_STORE to the data store")

    pre, _ = prereg.require_frozen(run_dev.CANDIDATE)
    sets = [s for s in SETS if s in args.sets]
    preflight(pre, args.frozen_hash, sets, rates=data.load_rates(),
              changed=code_changes())  # frozen = committed; the pre-registration has its own hash
    data.loader_module("loaders_crypto")  # an import error must show before a read is logged
    spy = data.load_spy(pre.locked_end) if "locked" in sets else None
    results = registry.research_dir() / "results" / run_dev.CANDIDATE
    dev = results / "dev.json"
    report = execute(
        pre, sets, panel_for=guarded_panel(pre, args.frozen_hash, args.reader), spy=spy,
        out_dir=Path(store) / "nl_results" / run_dev.CANDIDATE, json_path=results / "locked.json",
        reader=args.reader, frozen_hash=args.frozen_hash,
        dev_report=json.loads(dev.read_text()) if dev.exists() else None)
    for name, entry in report["sets"].items():
        sharpe = entry["grid_average"]["sharpe"]
        print(f"{name}: Sharpe {sharpe['sharpe']:.2f} [{sharpe['lo']:.2f}, {sharpe['hi']:.2f}], "
              f"holding {entry['holding']['sharpe']['sharpe']:.2f}")
    print("falsifier 1:", report.get("falsifier_1"))
    print(f"written: {results / 'locked.json'} (config {rule.CONFIG.name}); commit registry.csv "
          "and locked_reads.csv now")


if __name__ == "__main__":
    main()
