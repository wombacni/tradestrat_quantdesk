"""Development run of turning_point_lev: SPY from 1994-02-01 and QQQ from 2000-04-03, both to
2018-12-31.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_turning_point_lev/run_dev.py

Order: the data check (stop if it fails), the look-ahead probe (stop if it fails), then per fund
the four cells and the comparison rows, each with its registry row (SPY cells: purpose dev;
everything else: robustness). Numbers go to docs/research/next-level/results/turning_point_lev/,
daily paths and the full data check to data/store/nl_results/turning_point_lev/ of the main
checkout (never committed). ``result.json`` holds the constants k and b that the locked run uses.
"""

from __future__ import annotations

import argparse
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, guard, prereg  # noqa: E402

from tests_turning_point_lev import data, report, rule  # noqa: E402


def data_check(private: Path) -> dict:
    """The check of the development window; the full table stays outside git."""
    checked = data.check_funds(guard.dev_panel(report.CANDIDATE, data.fetch_funds_check))
    report.write_json(private / "dev_data_check.json", checked, overwrite=True)
    funds = checked["funds"]
    return {
        **{k: v for k, v in checked.items() if k != "funds"},
        "first_price": {name: f["first"] for name, f in funds.items()},
        "rows": {name: f["rows"] for name, f in funds.items()},
        "jump_days_above_15_percent": {n: len(f["jumps"]) for n, f in funds.items() if f["jumps"]},
        "dividend_share_a_year": {name: f["dividend_share_a_year"] for name, f in funds.items()},
        "problems": data.fund_problems(checked),
    }


def run_funds(panel, pre, symbols, *, team: str, headline_purpose: str, other_purpose: str,
              constants: dict | None = None, own_calendar: bool = False, tier: bool = False,
              keep_going: bool = False, save=None) -> dict:
    """Every row of every fund, and its statistics: ``{symbol: statistics}``. The first symbol
    is the headline (its cells carry ``headline_purpose``; with ``tier`` also the bench's tier
    inputs). ``constants``: ``{symbol: {cell key: {"k", "b"}}}`` frozen in development.
    ``keep_going`` (a one-time read): a fund that fails is recorded with its error and the
    others still run."""
    out, done = {}, {}
    for n, symbol in enumerate(symbols):       # every run first: the tier inputs count them all
        first = n == 0
        try:
            done[symbol] = report.run_instrument(
                panel, symbol, grid=dict(pre.grid), costs=engine.Costs(**pre.costs),
                cash=pre.cash, lag=pre.lag, team=team,
                purpose=headline_purpose if first else other_purpose,
                other_purpose=other_purpose,
                constants=None if constants is None else constants[symbol],
                own_calendar=own_calendar, exchange=rule.FUND_EXCHANGE,
                note="" if first else "beside the headline, against its own index")
            if save is not None:
                save(done[symbol])
        except Exception as exc:
            if not keep_going:
                raise
            print(f"RUN OF {symbol} FAILED:\n{traceback.format_exc()}", file=sys.stderr)
            out[symbol] = {"instrument": symbol, "errors": ["run"],
                           "error": f"{type(exc).__name__}: {exc}"}
    for n, symbol in enumerate(symbols):
        if symbol in done:
            out[symbol] = report.statistics(done[symbol], ppy=panel.ppy,
                                            factors=panel.extra.get("factors"),
                                            pre=pre if n == 0 and tier else None)
    return {symbol: out[symbol] for symbol in symbols}


def frozen_constants(instruments: dict) -> dict:
    """``{symbol: {cell key: {"k", "b"}}}`` as the locked run reads them."""
    return {symbol: {key: {"k": c["k"], "b": c["b"]} for key, c in stat["constants"].items()}
            for symbol, stat in instruments.items()}


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--team", default="turning_point developer")
    parser.add_argument("--overwrite", action="store_true", help="replace an earlier result.json")
    args = parser.parse_args(argv)

    pre, frozen = prereg.require_frozen(report.CANDIDATE)
    folder, private = report.results_dir(), report.private_dir()
    if (folder / "result.json").exists() and not args.overwrite:
        raise SystemExit("result.json exists: nothing run (--overwrite for a rerun)")

    checked = data_check(private)
    if checked["problems"]:
        raise SystemExit(f"data check failed, nothing run: {checked['problems']}")
    print(f"data check ok: {checked['sessions']} sessions from {checked['window'][0]}")

    panel = guard.dev_panel(report.CANDIDATE, data.fetch_funds)
    probe = report.probe_all(panel, data.FUNDS, pre.grid, rule.FUND_EXCHANGE)
    report.write_json(folder / "probes.json", probe, overwrite=True)
    failed = [p for p in probe if not p["ok"]]
    if failed:
        for p in failed:
            print(f"PROBE FAILED {p['symbol']} {p['row']} {p['params']}: {p['message']}")
        raise SystemExit("look-ahead probe failed: no performance is computed")
    print(f"probe ok for {len(probe)} rows")

    instruments = run_funds(
        panel, pre, data.FUNDS, team=args.team, headline_purpose="dev",
        other_purpose="robustness", tier=True,
        save=lambda books: report.save_paths(private, "dev", books))
    out = {"id": report.CANDIDATE, "stage": "development", "prereg_sha256": pre.sha256,
           "frozen_commit": frozen["commit"], "code": report.code_state(),
           "headline_instrument": data.FUNDS[0], "data_check": checked,
           "probe": report.probe_summary(probe),
           "frozen_constants": frozen_constants(instruments),
           "growth_interval_below_zero_in_development":
               report.growth_below_zero(instruments[data.FUNDS[0]]),
           "instruments": instruments}
    report.write_json(folder / "result.json", out, overwrite=args.overwrite)
    for name, stat in instruments.items():
        print(report.summary_lines(f"development {name}", stat))
    print(f"numbers: {folder}\ndaily paths: {private}")
    return out


if __name__ == "__main__":
    main()
