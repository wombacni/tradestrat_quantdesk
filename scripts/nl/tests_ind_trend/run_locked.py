"""The one read of the locked period and of each replication set of ind_trend, with the frozen
code. FOR THE READER (someone who did not develop it); the developer never runs it on real data.

    export QUANTDESK_STORE=.../data/store
    .venv/bin/python scripts/nl/tests_ind_trend/run_locked.py \\
        --reader "<your name>" --hash <frozen sha256 of prereg/ind_trend.md> --check
    ... then the same without --check

``--check`` runs everything that needs no read (hash, committed code, sources, a full run on
made-up data) and reads nothing. Without it each set in ``--sets`` is read ONCE: the guard logs
the read before the data is loaded, so a failure counts too. The run stops at the first failure
and leaves the other sets unread. Daily paths are saved as soon as each run is done.
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import guard, prereg  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402

from tests_ind_trend import data, report  # noqa: E402

SETS = ("locked", "us_1946_1999", "country_indices")


def panel_for(name: str, frozen_hash: str, reader: str):
    """The one read of set ``name``."""
    if name == "locked":
        return guard.locked_panel(report.CANDIDATE, frozen_hash, data.fetch_us, reader)
    fetch = data.fetch_countries if name == "country_indices" else data.fetch_us
    return guard.replication_panel(report.CANDIDATE, frozen_hash, name, fetch, reader)


def made_up_panel(days: int = 700, columns: int = 6, seed: int = 0):
    """A synthetic panel with the shape of the real ones (prices, rf, market level)."""
    index = pd.bdate_range("2000-01-03", periods=days)
    draws = np.random.default_rng(seed).normal(0.0003, 0.015, (days, columns))
    returns = pd.DataFrame(draws, index=index, columns=[f"SYN{i}" for i in range(columns)])
    return synthetic_panel(data.chain(returns), pd.Series(0.00008, index=index),
                           extra={"market": data.chain(returns.mean(axis=1).to_frame("m"))["m"]},
                           eval_start=index[300])


def smoke_test(pre) -> None:
    """The whole path on made-up data: signal, engine, statistics, saving."""
    panel = made_up_panel()
    with tempfile.TemporaryDirectory() as tmp:
        results = report.run_all(
            panel, pre, team="smoke", purpose="locked", b1_grid=dict(pre.grid),
            on_result=lambda name, got: report.save_paths(Path(tmp), name, got))
        rng = np.random.default_rng(1)
        fake = pd.Series(rng.normal(0.0003, 0.01, len(panel.prices)), panel.prices.index)
        out = report.statistics(pre, results, spy_total=fake, mkt_rf=fake - panel.rf)
        if out["errors"]:
            raise SystemExit(f"statistics fail on made-up data: {out['errors']}; nothing read")
        report.write_json(Path(tmp) / "smoke.json", out)


def preflight(pre, sets: list[str], bulky: Path, numbers: Path) -> dict:
    """Everything that can fail without reading anything. Raises before the first read."""
    state = report.code_state()
    if state["uncommitted"]:
        raise SystemExit("uncommitted changes in the frozen code, nothing read:\n  "
                         + "\n  ".join(state["uncommitted"]))
    done = {(r["kind"], r["dataset"]) for r in prereg.locked_reads(report.CANDIDATE)}
    for name in sets:
        key = ("locked", pre.dataset) if name == "locked" else (
            "replication", next(r.dataset for r in pre.replication if r.name == name))
        if key in done:
            raise SystemExit(f"{name} was already read (locked_reads.csv): nothing read")
    for folder in (bulky.parent, numbers.parent):   # both writable, checked before a read
        folder.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=folder):
            pass
    ends = [r.end for r in pre.replication if r.name == "country_indices"]
    state["sources"] = data.check_sources(ends[0])
    smoke_test(pre)
    return state


def evaluate(pre, name: str, panel, reader: str, bulky: Path, numbers: Path, meta: dict) -> dict:
    purpose = "locked" if name == "locked" else "replication"
    results = report.run_all(
        panel, pre, team=reader, purpose=purpose, b1_grid=dict(pre.grid),
        on_result=lambda run, got: report.save_paths(bulky, f"{name}_{run}", got))
    spy = mkt = None
    try:
        spy = data.spy_total(panel.eval_end)
        mkt = data.us_mkt_rf(panel.eval_end)
    except Exception as exc:  # the read is spent: the other statistics must not be lost
        print(f"BENCHMARK SERIES FAILED: {type(exc).__name__}: {exc}", file=sys.stderr)
    out = report.statistics(pre, results, spy_total=spy, mkt_rf=mkt)
    out |= meta
    report.write_json(numbers / f"{name}.json", out)
    report.write_json(bulky / f"{name}.json", out)
    print(report.summary_lines(name, out))
    return out


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reader", required=True, help="who reads (not the developer)")
    parser.add_argument("--hash", required=True, help="frozen sha256 of the pre-registration")
    parser.add_argument("--sets", nargs="+", choices=SETS, default=list(SETS))
    parser.add_argument("--check", action="store_true", help="preflight only, reads nothing")
    parser.add_argument("--bulky-dir", type=Path)
    parser.add_argument("--numbers-dir", type=Path)
    args = parser.parse_args(argv)

    pre, _ = prereg.require_frozen(report.CANDIDATE)
    if args.hash != pre.sha256:
        raise SystemExit(f"--hash is not the frozen pre-registration ({pre.sha256[:12]}...): "
                         "nothing read")
    if not args.reader.strip():
        raise SystemExit("--reader is empty: nothing read")
    default_bulky, default_numbers = report.default_dirs()
    tag = f"read_{report.stamp()}"
    bulky = (args.bulky_dir or default_bulky) / tag
    numbers = (args.numbers_dir or default_numbers) / tag

    state = preflight(pre, args.sets, bulky, numbers)
    print(f"preflight ok: commit {state['commit'][:12]}, sources {state['sources']}")
    if args.check:
        print("--check: nothing was read")
        return {}
    meta = {"reader": args.reader, "prereg_sha256": pre.sha256, "code": state}
    out = {}
    for name in args.sets:
        panel = panel_for(name, args.hash, args.reader)
        print(f"{name}: {panel.prices.shape}, results {panel.eval_start.date()} to "
              f"{panel.eval_end.date()}")
        out[name] = evaluate(pre, name, panel, args.reader, bulky, numbers, meta)
    print(f"numbers: {numbers}\ndaily paths and held weights: {bulky}")
    return out


if __name__ == "__main__":
    main()
