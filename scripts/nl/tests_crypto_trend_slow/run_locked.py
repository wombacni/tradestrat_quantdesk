"""The one read of the locked period. For the READER, not for the developer.

    QUANTDESK_STORE=<store> <python> scripts/nl/tests_crypto_trend_slow/run_locked.py \
        READER FROZEN_HASH --check
    ... then the same without --check

``--check`` reads nothing of the locked period: hash, committed code, the development result, the
loader and the probe on development data, a full run on made-up prices. Writes
``results/crypto_trend_slow/locked.json`` and daily paths to
``<store>/nl_results/crypto_trend_slow/locked/``.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
for _p in (str(ROOT / "scripts" / "nl"), str(ROOT)):
    if _p in sys.path:
        sys.path.remove(_p)
    sys.path.insert(0, _p)

from bench import guard, prereg, registry  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402
from tests_crypto_trend import data as parent_data  # noqa: E402
from tests_crypto_trend import run_dev as parent  # noqa: E402

from tests_crypto_trend_slow import data, run_dev  # noqa: E402

CODE_PATHS = ("scripts/nl/tests_crypto_trend_slow", "scripts/nl/tests_crypto_trend",
              "config/research/crypto_trend_slow.yaml", "config/research/crypto_trend.yaml")


def code_changes(root: Path = ROOT) -> list[str]:
    """Code files that differ from HEAD (changed, new or untracked)."""
    def git(*args: str) -> list[str]:
        done = subprocess.run(["git", "-C", str(root), *args, "--", *CODE_PATHS],
                              capture_output=True, text=True, check=True)
        return done.stdout.split()

    return sorted({*git("diff", "--name-only", "HEAD"),
                   *git("ls-files", "--others", "--exclude-standard")})


def made_up(coins=("SYNBTC", "SYNETH"), days: int = 900, seed: int = 3):
    rng = np.random.default_rng(seed)
    index = pd.date_range("2016-01-01", periods=days, freq="D", name="date")
    prices = pd.DataFrame(
        {c: 100.0 * np.exp(np.cumsum(rng.normal(0.001, 0.04, days))) for c in coins}, index=index)
    volume = pd.DataFrame(1e7, index=index, columns=prices.columns)
    return synthetic_panel(prices, ppy=365, extra={"dollar_volume": volume})


def smoke_test(pre) -> None:
    """The whole path of a main period on made-up prices (no registry, a throw-away folder)."""
    with tempfile.TemporaryDirectory() as tmp:
        runner = run_dev.Runner(made_up(), pre, Path(tmp))
        books = run_dev.main_books(runner)
        out = run_dev.evaluate(pre, runner.panel, books, spy=None)
        parent.write_json(Path(tmp) / "smoke.json", out)


def check_common(pre, frozen_hash: str, reader: str, check_only: bool) -> list[str]:
    """Hash, reader and committed code; raises before anything is logged."""
    if frozen_hash != pre.sha256:
        raise SystemExit(f"hash is not the frozen pre-registration ({pre.sha256[:12]}): "
                         "nothing read")
    if not reader.strip():
        raise SystemExit("reader is empty: nothing read")
    changed = code_changes()
    if changed and not check_only:
        raise SystemExit(f"the code is not the committed code: {changed}; nothing read")
    if changed:
        print(f"WARNING, the read itself will refuse this: uncommitted {changed}")
    return changed


def rates_reach(end) -> None:
    rates = parent_data.load_rates()
    age = pd.Timedelta(days=parent_data.MAX_RATE_AGE_DAYS)
    if not len(rates) or pd.Timestamp(end) - rates.index[-1] > age:
        raise SystemExit(f"the T-bill file does not reach {end}: nothing read")


def with_development(facts: dict, dev: dict) -> dict:
    """The falsifiers that need both periods (cost: both; loss: either; weekday: both)."""
    d = dev["falsifier_facts"]
    return {
        "cost": bool(facts["cost_not_below_matched_parent"]
                     and d["cost_not_below_matched_parent"]),
        "cost_either_period": bool(facts["cost_not_below_matched_parent"]
                                   or d["cost_not_below_matched_parent"]),
        "loss": bool(facts["loss_deeper_by_more_than_limit"]
                     or d["loss_deeper_by_more_than_limit"]),
        "weekday_form": bool(facts["weekday_lower_by_more_than_limit"]
                             and d["weekday_lower_by_more_than_limit"]),
    }


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("reader", help="name of the reader, not the developer")
    parser.add_argument("frozen_hash", help="sha256 of the frozen pre-registration")
    parser.add_argument("--check", action="store_true", help="preflight only, reads nothing")
    args = parser.parse_args(argv)
    store = os.environ.get("QUANTDESK_STORE")
    if not store:
        raise SystemExit("set QUANTDESK_STORE to the data store")
    pre, _ = prereg.require_frozen(run_dev.CANDIDATE)
    check_common(pre, args.frozen_hash, args.reader, args.check)
    folder = run_dev.results_dir()
    out_dir = Path(store) / "nl_results" / run_dev.CANDIDATE / "locked"
    if any(r["kind"] == "locked" for r in prereg.locked_reads(run_dev.CANDIDATE)):
        raise SystemExit("the locked period was already read: nothing read")
    if not (folder / "result.json").exists() or (folder / "locked.json").exists():
        raise SystemExit("result.json missing or locked.json already there: nothing read")
    dev = json.loads((folder / "result.json").read_text())
    rates_reach(pre.locked_end)
    out_dir.mkdir(parents=True, exist_ok=True)
    spy = parent_data.load_spy(pre.locked_end)
    panel = guard.dev_panel(run_dev.CANDIDATE, data.dev_fetch(pre.dev_start))
    run_dev.probe_all(panel, run_dev.probe_books(pre), cuts=3)
    smoke_test(pre)
    print("preflight ok")
    if args.check:
        print("--check: the locked period was not read")
        return

    found: dict = {}
    panel = guard.locked_panel(pre.id, args.frozen_hash, data.locked_fetch(report=found),
                               args.reader)
    run_dev.probe_all(panel, run_dev.probe_books(pre), need_reaction=False)
    runner = run_dev.Runner(panel, pre, out_dir)
    books = run_dev.main_books(runner)
    report = {"candidate": pre.id, "reader": args.reader, "prereg_sha256": pre.sha256,
              "written": registry.utc_now(), "data": found,
              "loader_sha256": parent_data.LOADER_SHA256}
    report |= run_dev.evaluate(pre, panel, books, spy=spy)
    saved = Path(store) / "nl_results" / "crypto_trend" / "locked" / "trend_daily.parquet"
    try:  # reported only: the read is spent
        report["parent_reproduction"] = {
            "max_net_gap": run_dev.parent_path_gap(books["parent"], saved)}
    except Exception as exc:
        report["parent_reproduction"] = {"error": f"{type(exc).__name__}: {exc}"}
    report["falsifiers"] = with_development(report["falsifier_facts"], dev)
    report["deflated_sharpe"] = run_dev.deflated_sharpe(books)
    parent.write_json(folder / "locked.json", report)
    print(run_dev.summary(report))
    print("falsifiers:", report["falsifiers"])
    print(f"written: {folder / 'locked.json'}; commit registry.csv and locked_reads.csv now")


if __name__ == "__main__":
    main()
