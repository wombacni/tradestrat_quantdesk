"""The average book of the development run as whole shares (bench.shares.run_shares), 2009-01-02
to 2018-12-31: prices as traded, dividends per share and splits, 100,000 USD, shorts included.
Run after run_dev.py and only on the lead's go.

    export QUANTDESK_STORE=.../data/store
    .venv/bin/python scripts/nl/tests_xs_premia/run_shares.py

``--rows`` takes another run's rows; the default is the latest ``dev_*`` folder.

The order rows are the ones run_dev.py saved (checked against a new computation). Prices as
traded are the source's split-adjusted closes times the ratios of all later splits (the source
also books spin-offs as splits). What the bench does not model: borrow availability, short
dividends at a different rate, hard-to-borrow fees above the pre-registered 50 bp.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, guard, prereg, shares  # noqa: E402

from tests_xs_premia import data, report, rule, run_dev  # noqa: E402

CAPITAL = rule.CONFIG["shares"]["capital"]
TOLERANCE = 5e-4     # daily total return of the rebuilt prices against adj_close


def latest_rows(folder: Path) -> Path:
    found = sorted(folder.glob(f"dev_*/{run_dev.ROWS_FILE}"))
    if not found:
        raise SystemExit(f"no {run_dev.ROWS_FILE} under {folder}: run run_dev.py first")
    return found[-1]


def check_traded(traded: dict, adj_close: pd.DataFrame) -> dict:
    """The rebuilt prices with their dividends and splits must give the returns of ``adj_close``
    as the source computes them, ratio x c(t) / (c(t-1) - d(t)) - 1 (distributions reinvested at
    the previous close); no day may carry both a split and a dividend (their order is not in the
    source). The whole-share account itself books dividends as cash on the ex-date."""
    split_day = (traded["splits"] != 1) & traded["splits"].notna()
    both = int((split_day & (traded["dividends"].fillna(0) > 0)).to_numpy().sum())
    if both:
        raise ValueError(f"{both} day(s) with a split and a dividend: check them by hand")
    close, paid = traded["close"], traded["dividends"].fillna(0)
    rebuilt = traded["splits"] * close / (close.ffill().shift(1) - paid) - 1.0
    gap = (rebuilt - adj_close.pct_change(fill_method=None)).abs()
    worst = float(np.nanmax(gap.to_numpy()))
    if not worst <= TOLERANCE:
        day, name = gap.stack().idxmax()
        raise ValueError(f"total returns of the rebuilt prices differ from adj_close by "
                         f"{worst:.2e} ({name}, {day.date()})")
    return {"max_abs_return_gap": worst, "splits": int(split_day.to_numpy().sum())}


def whole_shares(panel, pre, rows: pd.DataFrame, traded: dict, *, team: str,
                 capital: float = CAPITAL):
    names = list(panel.prices.columns)
    traded = {k: v.reindex(index=panel.prices.index, columns=names) for k, v in traded.items()}
    checked = check_traded(traded, panel.prices)
    info = None
    if panel.kind != "synthetic":
        info = engine.RunInfo(team=team, candidate=pre.id, hypothesis_id=report.HYPOTHESIS,
                              purpose="robustness",
                              params={"form": "whole_shares", "capital": capital},
                              note="average book of the 8 cells as whole shares")
    result = shares.run_shares(
        traded["close"], rows, engine.Costs(**pre.costs), rf=panel.rf, cash=pre.cash,
        capital=capital, lag=1, dividends=traded["dividends"], splits=traded["splits"],
        missing="hold", panel=None if info is None else panel, info=info)
    return result, checked


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--team", default="T4")
    parser.add_argument("--rows", type=Path, help="order rows saved by run_dev.py (latest)")
    parser.add_argument("--bulky-dir", type=Path)
    parser.add_argument("--numbers-dir", type=Path)
    args = parser.parse_args(argv)

    pre = prereg.load(report.CANDIDATE)
    default_bulky, default_numbers = report.default_dirs()
    path = args.rows or latest_rows(args.bulky_dir or default_bulky)
    tag = f"shares_{report.stamp()}"
    bulky = (args.bulky_dir or default_bulky) / tag
    numbers = (args.numbers_dir or default_numbers) / tag

    panel = guard.dev_panel(report.CANDIDATE, data.fetch_etf)
    rows = pd.read_parquet(path)
    again = report.average_rows(panel, pre.grid)
    if not (rows.index.equals(again.index) and list(rows.columns) == list(again.columns)
            and np.allclose(rows.to_numpy(), again.to_numpy(), atol=1e-10)):
        raise SystemExit(f"{path} is not what the code gives now: run run_dev.py again")

    result, checked = whole_shares(panel, pre, rows, data.etf_as_traded(pre.dev_end),
                                   team=args.team)
    report.save_results(bulky, "shares", {"whole_shares": result})
    out = {"window": [result.daily.index[0], result.daily.index[-1]],
           "rows_file": str(path), "rows_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
           "prices_check": checked, "comparison": result.comparison,
           "path": report.path_block(result.daily), "code": report.code_state(),
           "prereg_sha256": pre.sha256,
           "diagnostics": {k: v for k, v in result.diagnostics.items() if k.startswith("n_")}}
    report.write_json(numbers / "shares.json", out)
    report.write_json(bulky / "shares.json", out)
    print(f"whole shares: Sharpe {out['path']['sharpe']:.3f}, comparison {result.comparison}")
    print(f"numbers: {numbers}\ndaily path: {bulky}")
    return out


if __name__ == "__main__":
    main()
