"""The one read of the locked period and of the futures replication set of xs_premia, with the
frozen code. FOR THE READER (someone who did not develop it); the developer never runs it on real
data.

    export QUANTDESK_STORE=.../data/store
    .venv/bin/python scripts/nl/tests_xs_premia/run_locked.py \\
        --reader "<your name>" --hash <frozen sha256 of prereg/xs_premia.md> --check
    ... then the same without --check

``--check`` runs everything that needs no read (hash, committed code, loader hashes, sources, a
full run on made-up data) and reads nothing. Without it each set in ``--sets`` is read ONCE: the
guard logs the read before the data is loaded, so a failure counts too. The run stops at the first
failure and leaves the other set unread. Daily paths are saved as soon as each run is done.
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, guard, prereg  # noqa: E402

from tests_xs_premia import data, futures_rule, made_up, report, rule  # noqa: E402

SETS = ("locked", "futures")
FUTURES_CHECK_END = "1989-12-29"  # warm-up only: the set's results begin in 1990


def panel_for(name: str, frozen_hash: str, reader: str):
    """The one read of set ``name``: (panel, the futures loader or None)."""
    if name == "locked":
        return guard.locked_panel(report.CANDIDATE, frozen_hash, data.fetch_etf, reader), None
    loaded = futures_rule.FuturesData()   # terms are read here, before the read is logged
    return guard.replication_panel(report.CANDIDATE, frozen_hash, name, loaded, reader), loaded


def check_futures() -> dict:
    """Load the futures sources cut before the set's start: shapes only."""
    loaded = futures_rule.FuturesData()
    got = loaded(None, pd.Timestamp(FUTURES_CHECK_END))
    prices = got["prices"]
    if list(prices.columns) != list(futures_rule.MARKETS) or set(loaded.contracts) != set(
            futures_rule.MARKETS) or set(loaded.specs) != set(futures_rule.MARKETS):
        raise ValueError(f"futures sources: unexpected markets {prices.shape}")
    if prices.index[-1] > pd.Timestamp(FUTURES_CHECK_END):
        raise ValueError("futures sources: not cut")
    return {"sessions": int(len(prices)), "markets": int(prices.shape[1])}


def smoke_test(pre) -> None:
    """The whole path on made-up data, both forms: signals, engines, statistics, saving."""
    rng = np.random.default_rng(1)

    def made_series(index):
        frame = pd.DataFrame(rng.normal(0.0002, 0.008, (len(index), len(data.FACTORS))),
                             index=index, columns=list(data.FACTORS))
        return frame["mkt_rf"].rename("spy"), frame

    with tempfile.TemporaryDirectory() as tmp:
        panel = made_up.etf_panel(days=1500, late=[(4, 400), (11, 700)],
                                  eval_start=made_up.days_of(1500)[1300])
        etf = report.run_etf(panel, pre, team="smoke", purpose="locked",
                             signal_fn=partial(rule.signal, buckets=made_up.BUCKETS))
        loaded = made_up.futures_loader(made_up.contract_frames(days=900))
        days = made_up.days_of(900)
        fut_panel = made_up.futures_panel(loaded, days[-1], eval_start=days[500])
        fut = futures_rule.run_grid(
            fut_panel, loaded, pre.grid, info=None,
            signal_fn=partial(futures_rule.signal, buckets=made_up.BUCKETS))
        for label, result, kind, index in (("locked", etf, "locked", panel.prices.index),
                                           ("futures", fut, "replication", days)):
            report.save_paths(Path(tmp), label, result)
            spy, factors = made_series(index)
            out = report.statistics(pre, result, kind=kind, spy=spy, factors=factors,
                                    buckets=made_up.BUCKETS)
            if out["errors"]:
                raise SystemExit(f"statistics fail on made-up data: {out['errors']}; "
                                 "nothing read")
            report.write_json(Path(tmp) / f"{label}.json", out)
        report.book_facts(panel, pre.grid, partial(rule.etf_book, buckets=made_up.BUCKETS))
        report.book_facts(fut_panel, pre.grid,
                          partial(futures_rule.futures_book, buckets=made_up.BUCKETS))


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
    state["sources"] = data.check_sources(rates_needed=pre.locked_end)
    if "futures" in sets:
        state["sources"]["futures"] = check_futures()
    smoke_test(pre)
    return state


def evaluate(pre, name: str, panel, loaded, reader: str, bulky: Path, numbers: Path,
             meta: dict) -> dict:
    if name == "locked":
        kind, buckets, grid = "locked", rule.ETF_BUCKETS, pre.grid
        book_fn = rule.etf_book
        result = report.run_etf(panel, pre, team=reader, purpose="locked")
    else:
        kind, buckets = "replication", rule.FUTURES_BUCKETS
        grid = next(r.grid for r in pre.replication if r.name == name)
        book_fn = futures_rule.futures_book
        info = engine.RunInfo(team=reader, candidate=pre.id, hypothesis_id=report.HYPOTHESIS,
                              purpose="replication", params={})

        def keep(cell, one):  # each cell is saved at once: the read is spent
            label = f"{name}_cell_{'_'.join(cell.values())}"
            report.save_results(bulky, label, {engine.combo_key(cell): one}, cells=[cell])

        result = futures_rule.run_grid(panel, loaded, grid, info=info, on_result=keep)
    report.save_paths(bulky, name, result, from_first_fill_too=name == "futures")
    spy = factors = None
    try:
        spy = data.spy_excess(panel.eval_end)
        factors = data.us_factors(panel.eval_end)
    except Exception as exc:  # the read is spent: the other statistics must not be lost
        print(f"REFERENCE SERIES FAILED: {type(exc).__name__}: {exc}", file=sys.stderr)
    out = report.statistics(pre, result, kind=kind, spy=spy, factors=factors, buckets=buckets)
    try:
        out["books"] = report.book_facts(panel, grid, book_fn)
        if loaded is not None:
            out["unlinked_rolls"] = [u for u in loaded.unlinked
                                     if u["date"] <= str(panel.eval_end.date())]
    except Exception as exc:
        out["books"] = {"error": f"{type(exc).__name__}: {exc}"}
        out["errors"].append("books")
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
    print(f"loader sha256: {state['loaders_sha256']}")
    if args.check:
        print("--check: nothing was read")
        return {}
    meta = {"reader": args.reader, "prereg_sha256": pre.sha256, "code": state}
    out = {}
    for name in args.sets:
        panel, loaded = panel_for(name, args.hash, args.reader)
        print(f"{name}: {panel.prices.shape}, results {panel.eval_start.date()} to "
              f"{panel.eval_end.date()}")
        out[name] = evaluate(pre, name, panel, loaded, args.reader, bulky, numbers, meta)
    print(f"numbers: {numbers}\ndaily paths and held weights: {bulky}")
    return out


if __name__ == "__main__":
    main()
