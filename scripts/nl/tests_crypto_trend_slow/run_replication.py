"""The one read of the replication set ``other_kraken_coins`` (and, with ``--side``, the two side
reads of the parent's sets, description only). For the READER, not for the developer.

    QUANTDESK_STORE=<store> <python> scripts/nl/tests_crypto_trend_slow/run_replication.py \
        READER FROZEN_HASH --check
    ... then the same without --check, then once more with --side

``--check`` loads the coins only to the day before the set's start (the warm-up: loader and day
stamps, no signal, no return) and runs the path on made-up prices.
"""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
for _p in (str(ROOT / "scripts" / "nl"), str(ROOT)):
    if _p in sys.path:
        sys.path.remove(_p)
    sys.path.insert(0, _p)

from bench import guard, prereg, registry  # noqa: E402
from tests_crypto_trend import data as parent_data  # noqa: E402
from tests_crypto_trend import run_dev as parent  # noqa: E402

from tests_crypto_trend_slow import data, rule, run_dev, run_locked  # noqa: E402

SET = "other_kraken_coins"
SIDE = {"btc_before_the_paper_again": "btc_before_the_paper", "old_coins_again": "old_coins"}


def read(runner: run_dev.Runner, *, with_holding: bool) -> dict:
    """The rule (and holding) on one set."""
    pre, panel = runner.pre, runner.panel
    head = runner.grid("rule", pre.grid["n"])
    days = head.average.daily.index
    books = {n: rule.book(panel, n) for n in pre.grid["n"]}
    out = {
        "period": [parent.day(days[0]), parent.day(days[-1])], "dataset": panel.dataset,
        "coins": list(panel.prices.columns), "rule": run_dev.measures(head),
        "days_without_trade": parent.days_without_trade(panel, days),
        "liquidity": parent.liquidity_report(panel, books, head.average.held, days),
        "orders": parent.order_report(books, head.average),
    }
    if with_holding:
        hold = runner.holding("holding")
        out["holding"] = run_dev.measures(hold)
        out["rule_vs_holding"] = run_dev.compare(head, hold)
        a, b = out["rule"]["sharpe"]["sharpe"], out["holding"]["sharpe"]["sharpe"]
        out["falsifier_replication"] = bool(not a > b)
    return out


def smoke_test(pre) -> None:
    panel = run_locked.made_up(("SYNAAA", "SYNBBB", "SYNCCC"))
    with tempfile.TemporaryDirectory() as tmp:
        parent.write_json(Path(tmp) / "smoke.json",
                          read(run_dev.Runner(panel, pre, Path(tmp)), with_holding=True))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("reader", help="name of the reader, not the developer")
    parser.add_argument("frozen_hash", help="sha256 of the frozen pre-registration")
    parser.add_argument("--check", action="store_true", help="preflight only, reads nothing")
    parser.add_argument("--side", action="store_true", help="the two side reads instead")
    args = parser.parse_args(argv)
    store = os.environ.get("QUANTDESK_STORE")
    if not store:
        raise SystemExit("set QUANTDESK_STORE to the data store")
    pre, _ = prereg.require_frozen(run_dev.CANDIDATE)
    run_locked.check_common(pre, args.frozen_hash, args.reader, args.check)
    folder = run_dev.results_dir()
    base = Path(store) / "nl_results" / run_dev.CANDIDATE
    target = folder / ("side_reads.json" if args.side else f"replication_{SET}.json")
    one = next(r for r in pre.replication if r.name == SET)
    if target.exists():
        raise SystemExit(f"{target} exists already: nothing read")
    if not args.side and any(r["kind"] == "replication"
                             for r in prereg.locked_reads(run_dev.CANDIDATE)):
        raise SystemExit("the replication set was already read: nothing read")
    run_locked.rates_reach(one.end)
    smoke_test(pre)

    if args.check:
        before = pd.Timestamp(one.start) - pd.Timedelta(days=1)
        found: dict = {}
        loaded = data.other_fetch(report=found)(None, before)
        print(f"{loaded['prices'].shape[1]} coins to {before.date()}: {list(found)}")
        print("longest gap in days:",
              {c: v["longest_gap_days"] for c, v in found.items() if v["longest_gap_days"] > 5})
        print("stamp mismatches:", {c: v["mismatches"] for c, v in found.items()
                                    if v["mismatches"]})
        print("--check: nothing of the replication period was read")
        return

    report = {"candidate": pre.id, "reader": args.reader, "prereg_sha256": pre.sha256,
              "written": registry.utc_now(), "loader_sha256": parent_data.LOADER_SHA256,
              "sets": {}}
    if args.side:
        for side, name in SIDE.items():
            found = {}
            panel = guard.side_panel(pre.id, side,
                                     parent_data.make_fetch(name, report=found))
            report["sets"][side] = {**read(run_dev.Runner(panel, pre, base / side),
                                           with_holding=False), "data": found}
            parent.write_json(target, report)
    else:
        found = {}
        panel = guard.replication_panel(pre.id, args.frozen_hash, SET,
                                        data.other_fetch(report=found), args.reader)
        run_dev.probe_all(panel, {f"rule n={n}": (rule.signal, {"n": n}) for n in pre.grid["n"]}
                          | {"holding": (rule.holding, {})}, need_reaction=False)
        report["sets"][SET] = {**read(run_dev.Runner(panel, pre, base / SET), with_holding=True),
                               "data": found}
        parent.write_json(target, report)
    for name, entry in report["sets"].items():
        s = entry["rule"]["sharpe"]
        print(f"{name}: rule Sharpe {s['sharpe']:.2f} [{s['lo']:.2f}, {s['hi']:.2f}]"
              + (f", holding {entry['holding']['sharpe']['sharpe']:.2f}, falsifier "
                 f"{entry['falsifier_replication']}" if "holding" in entry else ""))
    print(f"written: {target}; commit registry.csv and locked_reads.csv now")


if __name__ == "__main__":
    main()
