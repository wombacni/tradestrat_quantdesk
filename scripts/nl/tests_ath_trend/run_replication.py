"""The one read of the replication set ``five_foreign_indices`` of ath_trend (bars from
2006-01-02, results from 2011-03-01 to 2026-12-18). FOR THE READER; the developer never runs it
on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_ath_trend/run_replication.py \\
        --reader "<name>" --hash <frozen sha256 of prereg/ath_trend.md> --check
    ... then the same without --check

``--check`` does everything that needs no read (hash, committed code, a full run on made-up
data) and reads nothing. The set is a panel of survivors: it can falsify, it cannot confirm.
Each pooled book writes one registry row; the country parts are saved beside it in
data/store/nl_results/ath_trend/ (never committed). Numbers: results/ath_trend/replication.json.
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import pandas as pd  # noqa: E402
from bench import guard, prereg  # noqa: E402

from tests_ath_trend import data, report  # noqa: E402

SET = "five_foreign_indices"


def save(private: Path, books: dict) -> None:
    private.mkdir(parents=True, exist_ok=True)
    grid = books["cells"]
    paths = {f"stop_atr={c['stop_atr']}": r.daily for c, r in zip(grid.cells, grid.results,
                                                                 strict=True)}
    paths |= {"average": grid.average.daily, "equal": books["equal"].daily,
              "momentum": books["momentum"].daily, "tight": books["tight"].daily}
    pd.concat(paths, axis=1).to_parquet(private / "foreign_daily.parquet")
    pd.concat({f"stop_atr={c['stop_atr']}": r.trades for c, r in zip(grid.cells, grid.results,
                                                                    strict=True)},
              names=["cell"]).reset_index(level=0).to_parquet(private / "foreign_trades.parquet")
    pd.concat({f"{name}|{code}": d for name, parts in books["parts"].items()
               if not name.startswith("placebo") for code, d in parts.items()},
              axis=1).to_parquet(private / "foreign_country_parts.parquet")


def smoke_test(pre) -> None:
    panel = report.made_up_foreign()
    books = report.run_foreign(panel, pre, team="smoke", purpose="replication", seeds=2)
    out = report.foreign_statistics(books, panel)
    if out["errors"]:
        raise SystemExit(f"the reading fails on made-up data: {out['errors']}")
    with tempfile.TemporaryDirectory() as tmp:
        save(Path(tmp), books)
        report.write_json(Path(tmp) / "smoke.json", out)


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reader", required=True, help="who reads (not the developer)")
    parser.add_argument("--hash", required=True, help="frozen sha256 of the pre-registration")
    parser.add_argument("--check", action="store_true", help="preflight only, reads nothing")
    args = parser.parse_args(argv)

    pre, _ = prereg.require_frozen(report.CANDIDATE)
    if args.hash != pre.sha256:
        raise SystemExit(f"--hash is not the frozen pre-registration ({pre.sha256[:12]}...): "
                         "nothing read")
    if not args.reader.strip():
        raise SystemExit("--reader is empty: nothing read")
    folder, private = report.results_dir(), report.private_dir()
    state = report.code_state()
    if state["uncommitted"]:
        text = "uncommitted changes in the frozen code:\n  " + "\n  ".join(state["uncommitted"])
        if not args.check:
            raise SystemExit(text + "\nnothing read")
        print("WARNING, the read itself will refuse this: " + text)
    if any(r["kind"] == "replication" for r in prereg.locked_reads(report.CANDIDATE)):
        raise SystemExit("the replication set was already read (locked_reads.csv): nothing read")
    if (folder / "replication.json").exists():
        raise SystemExit("replication.json exists already: nothing read")
    for place in (folder, private):
        place.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=place):
            pass
    smoke_test(pre)
    print(f"preflight ok: commit {state['commit'][:12]}")
    if args.check:
        print("--check: nothing was read")
        return {}

    panel = guard.replication_panel(report.CANDIDATE, args.hash, SET, data.fetch_intl,
                                    args.reader)
    books = report.run_foreign(panel, pre, team=args.reader, purpose="replication")
    out = report.foreign_statistics(books, panel)
    try:   # the read is spent: nothing after it may lose the statistics
        save(private, books)
    except Exception as exc:
        out["save"] = {"error": f"{type(exc).__name__}: {exc}"}
    report.write_json(folder / "replication.json", {
        "id": report.CANDIDATE, "stage": "replication", "set": SET, "reader": args.reader,
        "prereg_sha256": pre.sha256, "code": state, **out})
    head = out["headline_grid_average"]
    print(f"foreign set, {out['window'][0].date()} to {out['window'][1].date()}: Sharpe "
          f"{head['sharpe']:.3f} ({head['lo']:.3f} to {head['hi']:.3f}), compound "
          f"{head['cagr']:.2%}")
    print(f"falsifier 4: {out.get('falsifier_4')}")
    print(f"numbers: {folder}")
    return out


if __name__ == "__main__":
    main()
