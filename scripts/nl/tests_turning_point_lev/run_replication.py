"""The one read of each replication set of turning_point_lev, the side read, and the
pre-registered verdict over the ten replication series. FOR THE READER, who did not develop the
rule; the developer never runs it on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_turning_point_lev/run_replication.py \\
        --reader "<name>" --hash <frozen sha256 of prereg/turning_point_lev.md> --check
    ... then the same without --check

Sets (one read each, logged by the guard before the data is loaded, so a failure counts too):
us_market_1927_1968, nasdaq_composite_1972_1999, nasdaq_100_1986_1999, non_us_before_1995 (seven
indices, each on its own sessions). After them the side read us_market_1969_1992 (purpose
robustness, inside the paper's sample). ``--sets`` runs some of them; a set that was read is
skipped. ``--check`` reads nothing: hash, committed code, dates and shapes of every loader (no
return is computed), a full run on made-up data.

Per series: the four cells, the index at 1 times, constant leverage at each cell's mean exposure
within the series, and the 200-day rule at both scales (11 registry rows, purpose replication).
A series that fails is recorded with its error and the others still run. Numbers:
results/turning_point_lev/replication_<set>.json, side_us_market_1969_1992.json and, from all
sets on disk, replication.json (the verdict). Daily paths:
data/store/nl_results/turning_point_lev/ (never committed).
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, guard, prereg  # noqa: E402

from tests_turning_point_lev import data, report  # noqa: E402

SETS = tuple(data.SETS)


def run_set(panel, pre, symbols, *, team: str, purpose: str, label: str, note: str = "",
            save=None) -> dict:
    """Every series of one set on its own sessions: ``{"series": {symbol: statistics}}``."""
    grid = dict(panel.grid or pre.grid)
    out: dict = {"window": [panel.eval_start, panel.eval_end], "series": {}}
    for symbol in symbols:
        try:
            books = report.run_instrument(
                panel, symbol, grid=grid, costs=engine.Costs(**pre.costs), cash=pre.cash,
                lag=pre.lag, team=team, purpose=purpose, other_purpose=purpose, with_b=False,
                with_financing=False, own_calendar=True, note=note)
            if save is not None:
                save(books)
            out["series"][symbol] = report.statistics(books, ppy=panel.ppy)
            print(report.summary_lines(label, out["series"][symbol]))
        except Exception as exc:   # the read is spent: the other series must not be lost
            print(f"RUN OF {symbol} FAILED:\n{traceback.format_exc()}", file=sys.stderr)
            out["series"][symbol] = {"instrument": symbol, "errors": ["run"],
                                     "error": f"{type(exc).__name__}: {exc}"}
    try:
        out["data_check"] = data.check_series(panel)
    except Exception as exc:
        out["data_check"] = {"error": f"{type(exc).__name__}: {exc}"}
    return out


def pooled(folder: Path) -> dict:
    """The verdict from every replication set on disk and the development result."""
    series, missing = {}, []
    for name in SETS:
        path = folder / f"replication_{name}.json"
        if not path.exists():
            missing.append(name)
            continue
        for symbol, stat in json.loads(path.read_text())["series"].items():
            if stat["errors"]:
                missing.append(f"{name}: {symbol} ({stat['errors']})")
            else:
                series[symbol] = stat
    dev = json.loads((folder / "result.json").read_text())
    out = report.verdict(series, dev["instruments"][dev["headline_instrument"]])
    out["missing"] = missing
    return out


def smoke_test(pre) -> None:
    """The whole path on made-up data: several indices with holidays of their own, the
    statistics, the verdict, saving."""
    panel, names = report.made_up_indices()
    funds, fund_names = report.made_up_funds()
    with tempfile.TemporaryDirectory() as tmp:
        got = run_set(panel, pre, names, team="smoke", purpose="replication", label="smoke",
                      save=lambda books: report.save_paths(Path(tmp), "smoke", books))
        failed = {n: s["errors"] for n, s in got["series"].items() if s["errors"]}
        if failed:
            raise SystemExit(f"statistics fail on made-up data: {failed}")
        dev = report.statistics(report.run_instrument(
            funds, fund_names[0], grid=dict(pre.grid), costs=engine.Costs(**pre.costs),
            cash=pre.cash, lag=pre.lag, team="smoke", purpose="dev",
            other_purpose="robustness"), ppy=funds.ppy)
        report.write_json(Path(tmp) / "smoke.json", got)
        saved = json.loads((Path(tmp) / "smoke.json").read_text())
        verdict = report.verdict(saved["series"], dev)
        if verdict["loss_claim"] not in ("holds", "undecided", "falsified"):
            raise SystemExit("the verdict fails on made-up data")


def preflight(pre, folder: Path, private: Path, wanted, check_only: bool) -> dict:
    """Everything that can fail without a read. Raises before the first read."""
    state = report.code_state()
    if state["uncommitted"]:
        text = "uncommitted changes in the frozen code:\n  " + "\n  ".join(state["uncommitted"])
        if not check_only:
            raise SystemExit(text + "\nnothing read")
        print("WARNING, the read itself will refuse this: " + text)
    if not (folder / "result.json").exists():
        raise SystemExit("no development result.json: the growth falsifier needs it")
    for place in (folder, private):
        place.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=place):
            pass
    sets = {r.name: r for r in pre.replication}
    if set(sets) != set(SETS):
        raise SystemExit(f"the pre-registered sets {sorted(sets)} are not those of the config")
    for name in wanted:
        if (folder / f"replication_{name}.json").exists():
            raise SystemExit(f"replication_{name}.json exists already: nothing read")
        shape = data.coverage(name, sets[name].end)     # dates and shapes only
        absent = [s for s in data.SETS[name] if s not in shape["series"]]
        if absent:
            raise SystemExit(f"{name}: the loader gives no {absent}: nothing read")
        print(f"loader ok: {json.dumps(shape)}")
    smoke_test(pre)
    return state


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reader", required=True, help="who reads (not the developer)")
    parser.add_argument("--hash", required=True, help="frozen sha256 of the pre-registration")
    parser.add_argument("--check", action="store_true", help="preflight only, reads nothing")
    parser.add_argument("--sets", nargs="*", default=list(SETS), choices=SETS)
    parser.add_argument("--no-side", action="store_true", help="leave the side read out")
    args = parser.parse_args(argv)

    pre, _ = prereg.require_frozen(report.CANDIDATE)
    if args.hash != pre.sha256:
        raise SystemExit(f"--hash is not the frozen pre-registration ({pre.sha256[:12]}...): "
                         "nothing read")
    if not args.reader.strip():
        raise SystemExit("--reader is empty: nothing read")
    folder, private = report.results_dir(), report.private_dir()
    read = {r["dataset"] for r in prereg.locked_reads(report.CANDIDATE)
            if r["kind"] == "replication"}
    by_name = {r.name: r for r in pre.replication}
    wanted = [n for n in args.sets if by_name[n].dataset not in read]
    for name in sorted(set(args.sets) - set(wanted)):
        print(f"{name}: already read (locked_reads.csv), skipped")
    state = preflight(pre, folder, private, wanted, args.check)
    print(f"preflight ok: commit {state['commit'][:12]}")
    if args.check:
        print("--check: nothing was read")
        return {}
    meta = {"id": report.CANDIDATE, "reader": args.reader, "prereg_sha256": pre.sha256,
            "code": state}

    for name in wanted:
        panel = guard.replication_panel(report.CANDIDATE, args.hash, name, data.fetch_of(name),
                                        args.reader)
        print(f"{name}: {panel.prices.shape}, results {panel.eval_start.date()} to "
              f"{panel.eval_end.date()}")
        got = run_set(panel, pre, data.SETS[name], team=args.reader, purpose="replication",
                      label=name,
                      save=lambda books, n=name: report.save_paths(private, f"rep_{n}", books))
        report.write_json(folder / f"replication_{name}.json",
                          {**meta, "stage": "replication", "set": name, **got})

    side_path = folder / f"side_{data.SIDE}.json"
    if not args.no_side and not side_path.exists():
        panel = guard.side_panel(report.CANDIDATE, data.SIDE, data.fetch_of(data.SIDE))
        got = run_set(panel, pre, [data.MARKET], team=args.reader, purpose="robustness",
                      label=data.SIDE, note="side read, inside the paper's sample",
                      save=lambda books: report.save_paths(private, f"side_{data.SIDE}", books))
        report.write_json(side_path, {**meta, "stage": "side read", "set": data.SIDE, **got})

    verdict = pooled(folder)
    report.write_json(folder / "replication.json", {**meta, "stage": "replication verdict",
                                                    **verdict}, overwrite=True)
    print(f"verdict: loss claim {verdict['loss_claim']} (a: {verdict['a_loss_readings']}, "
          f"{verdict['series_holding']} of {verdict['series']} series; b: sign test p "
          f"{verdict['b_sign_test']['p_one_sided']:.3f} on {verdict['b_sign_test']['clusters']} "
          f"clusters); growth interval below zero: {verdict['growth_interval_below_zero']}; "
          f"missing: {verdict['missing']}")
    print(f"numbers: {folder}\ndaily paths: {private}")
    return verdict


if __name__ == "__main__":
    main()
