"""Development run of stockbond_flow (team T5), 2002-08-01 to 2023-03-17, via guard.dev_panel.

    <python> scripts/nl/tests_stockbond_flow/run_dev.py              # self-test on made-up data
    <python> scripts/nl/tests_stockbond_flow/run_dev.py --execute    # real data, after review

Order: probes (stop if not ok), then the 6 cells and their average at lag 1, the lag-0 upper bound
(robustness), the whole-share run of the average book (robustness), then the statistics. Writes
results/stockbond_flow/{probe.json, dev.json, dev_daily_headline.csv}.
"""

from __future__ import annotations

import argparse
import json
import sys
from functools import partial
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
for _p in (str(ROOT / "scripts" / "nl"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bench import engine, guard, prereg, registry, shares, stats, validate  # noqa: E402

from quantdesk.validation import json_safe  # noqa: E402
from tests_stockbond_flow import data, probe, report, rule  # noqa: E402

TEAM, CANDIDATE = "T5", probe.CANDIDATE
LAG0_LABEL = ("UPPER BOUND, not tradable: the same calendar legs with data through F and the fill "
              "at the close of F (the headline has data through F-1)")
CAPITAL = 100_000.0


def info(hypothesis: str, purpose: str, **params) -> engine.RunInfo:
    return engine.RunInfo(team=TEAM, candidate=CANDIDATE, hypothesis_id=hypothesis,
                          purpose=purpose, params=params)


def cell_name(cell: dict) -> str:
    return f"{cell['leg']}_{cell['bond']}"


def whole_shares(panel, cells: list[dict], costs, cash: str):
    """The average book of all cells in whole shares from 100,000 USD, at traded prices."""
    close, dividend = data.etf_traded(panel.prices.index[-1])
    close = close.reindex(panel.prices.index)
    dividend = dividend.reindex(panel.prices.index).fillna(0.0)
    names = [rule.column(panel, a) for a in data.ETFS]
    close.columns, dividend.columns = names, names
    book = rule.average_book(panel, cells)
    return shares.run_shares(
        close, book, costs, rf=panel.rf, cash=cash, capital=CAPITAL, dividends=dividend,
        panel=panel, info=info("H1-whole-shares-average-book", "robustness", capital=CAPITAL,
                               book="average of all cells"))


def main() -> dict:
    out_dir = probe.out_dir()
    pre = prereg.load(CANDIDATE)
    panel = guard.dev_panel(CANDIDATE, data.fetch_etf)
    probes_out = probe.main(panel)  # before any performance number
    if not probes_out["ok"] or not probes_out["calendar_all_dates"]["ok"]:
        raise SystemExit(f"probe not ok: see {out_dir / 'probe.json'}; nothing was computed")

    costs = engine.Costs(**pre.costs)
    grid = engine.run_grid(panel, rule.signal, pre.grid, costs, cash=pre.cash,
                           info=info("H1", "dev"))
    head = validate.headline(pre, grid)
    lag0 = engine.run_grid(panel, partial(rule.signal, lag=0), pre.grid, costs, cash=pre.cash,
                           info=info("H1-lag0-upper-bound", "robustness", lag=0), lag=0)
    cells = grid.cells
    whole = whole_shares(panel, cells, costs, pre.cash)

    factors = report.factor_frame(panel)
    by_cell = {cell_name(c): r for c, r in zip(cells, grid.results, strict=True)}
    cell_sharpes = [stats.sharpe(r.daily["excess"])["sharpe"] for r in grid.results]
    headline = report.path_stats(head.daily, factors)
    start, end = panel.eval_start, panel.eval_end
    orders = {}
    for c in cells:
        rows = rule.signal(panel, **c)
        inside = rows.index[(rows.index >= start) & (rows.index < end)]
        orders[cell_name(c)] = {"order_days": len(inside), "first": str(rows.index[0].date())}
    factor_t = headline["alpha"]["SPY_IEF_rev5"]["t_alpha"]
    interval = headline["sharpe"]
    result = {
        "candidate": CANDIDATE, "team": TEAM, "generated": registry.utc_now(),
        "head_commit": probe.head_commit(), "code_sha256": probe.code_hashes(),
        "prereg_sha256": pre.sha256, "lag": 1,
        "settings": grid.results[0].diagnostics["settings"],
        "period": [str(start.date()), str(end.date())],
        "headline": "grid average of the 6 cells, lag 1, net of costs, excess of T-bill",
        "grid_average": headline,
        "cells": {name: report.path_stats(r.daily, factors) for name, r in by_cell.items()},
        "plateau_share": validate.plateau_share(cell_sharpes),
        "contributions_sum_of_daily_returns": grid.average.contributions.to_dict(),
        "top_5_names": stats.top_names_share(grid.average.contributions, k=5),
        "orders": orders,
        "lag0_upper_bound": {
            "label": LAG0_LABEL,
            "grid_average": report.path_stats(validate.headline(pre, lag0).daily, factors),
            "cells": {cell_name(c): report.sharpe_block(r.daily)
                      for c, r in zip(lag0.cells, lag0.results, strict=True)}},
        "whole_shares": {
            "capital": CAPITAL, "book": "mean of the 6 cells' books, netted across cells",
            "sharpe": report.sharpe_block(whole.daily),
            "comparison_with_fractional_weights_same_book": whole.comparison,
            "turnover_year": stats.turnover_year(whole.daily)["turnover_year"],
            "end_nav": float(whole.nav.iloc[-1]),
            "mean_long": float(whole.daily["long"].mean()),
            "mean_short": float(whole.daily["short"].mean())},
        "deflated_sharpe": report.dsr_block(head.daily["excess"], cell_sharpes, CANDIDATE),
        "trials": {"own": registry.own_trials(CANDIDATE), "programme": registry.count_trials()},
        "rev5_days_without_five_returns": factors.attrs["rev5_incomplete"],
        "falsified_if_development": {
            "interval of the grid average includes zero or lies below":
                {"lo": interval["lo"], "hi": interval["hi"], "triggered": not interval["lo"] > 0},
            "alpha t below 2 against SPY, IEF and rev5":
                {"t": factor_t, "triggered": not factor_t >= 2.0}},
        "diagnostics_missing_or_skipped": {
            name: {k: r.diagnostics[k] for k in ("n_missing_prices", "n_skipped_orders",
                                                 "n_unfilled")}
            for name, r in by_cell.items()},
    }
    daily = head.daily.copy()
    for name, r in by_cell.items():
        daily[f"excess_{name}"] = r.daily["excess"]
    out_dir.mkdir(parents=True, exist_ok=True)
    daily.rename_axis("date").to_csv(out_dir / "dev_daily_headline.csv", float_format="%.10g",
                                     date_format="%Y-%m-%d")
    (out_dir / "dev.json").write_text(json.dumps(json_safe(result), indent=1) + "\n")
    return result


def summary(result: dict) -> str:
    g = result["grid_average"]
    lines = [f"grid average: Sharpe {g['sharpe']['sharpe']:.3f} [{g['sharpe']['lo']:.3f}, "
             f"{g['sharpe']['hi']:.3f}], double cost {g['sharpe']['sharpe_2x']:.3f}"]
    lines += [f"  alpha vs {k}: t = {v['t_alpha']:.2f}" for k, v in g["alpha"].items()]
    lines += [f"  {name}: Sharpe {c['sharpe']['sharpe']:.3f}"
              for name, c in result["cells"].items()]
    return "\n".join(lines)


def self_test() -> None:
    """The whole run on made-up data in a temporary folder: nothing real is read or written."""
    from tests_stockbond_flow import synthetic

    with synthetic.sandbox() as root:
        result = main()
        print(f"self-test ok on made-up data ({root}): {len(result['cells'])} cells, "
              f"{result['trials']['own']} own trials registered there")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true", help="run on the real development data")
    if parser.parse_args().execute:
        pd.options.display.width = 120
        print(summary(main()))
    else:
        self_test()
