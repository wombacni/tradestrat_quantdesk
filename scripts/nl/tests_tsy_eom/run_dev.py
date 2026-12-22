"""Step C: the development period of tsy_eom (2002-08-01 to 2018-12-31), whole grid.

    <python> scripts/nl/tests_tsy_eom/run_dev.py

Order: look-ahead probe (no performance), the 8 cells and their average (engine, lag 1), whole
shares at 100,000 USD, the labelled IEF 2 bp sensitivity, then every statistic of PROTOCOL
section 4 and of the pre-registration's "Tests" (items 1 to 4). Every configuration whose
performance is computed gets a registry row. The files go to results/tsy_eom/.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path

if __package__ in (None, ""):
    _NL = Path(__file__).resolve().parents[1]
    sys.path[:0] = [str(_NL), str(_NL.parents[1])]

import numpy as np
import pandas as pd
import yaml
from bench import engine, guard, prereg, registry, shares, stats, tier, validate

from tests_tsy_eom import CANDIDATE, HYPOTHESIS, PARAMS, analysis, data, outputs, rule
from tests_tsy_eom.run_probe import closed_month_ends, probe_cells

ROOT = Path(__file__).resolve().parents[3]
TEAM = "T1"
SENSITIVITY_IEF_BPS = float(PARAMS["sensitivity_ief_bps"])
CAPITAL = float(PARAMS["whole_shares_capital"])
NETTED_NOTE = ("one account holds the netted average of the cells' target books: on the day a "
               "later cell enters, the positions of the cells already in are set back to their "
               "target weights. This small re-targeting inside the window does not happen in "
               "the separate sub-accounts of the headline and of the cells")


def _info(purpose: str, params: dict, note: str = "") -> engine.RunInfo:
    return engine.RunInfo(team=TEAM, candidate=CANDIDATE, hypothesis_id=HYPOTHESIS,
                          purpose=purpose, params=params, note=note)


# ------------------------------------------------------------------------------ extra runs
def netted_book(panel, cells: list[dict]) -> pd.DataFrame:
    """The average of the cells' target books (each cell holds its last ordered target), one row
    on every day on which any cell orders: what one account would order for the grid average. A
    row re-targets all positions, so a position of another cell is also set back to its weight
    (the separate sub-accounts of the headline do not do this)."""
    frames = [rule.signal(panel, **cell) for cell in cells]
    days = frames[0].index
    for frame in frames[1:]:
        days = days.union(frame.index)
    targets = [frame.reindex(days).ffill().fillna(0.0) for frame in frames]
    return sum(targets) / len(targets)


def whole_shares(panel, pre, cells: list[dict], capital: float) -> shares.SharesResult:
    return shares.run_shares(
        panel.extra["close"], netted_book(panel, cells), engine.Costs(**pre.costs), rf=panel.rf,
        cash=pre.cash, capital=capital, dividends=panel.extra["dividend"],
        splits=panel.extra["split"], panel=panel,
        info=_info("dev", {"grid": dict(pre.grid)}, "netted book of all cells"))


def sensitivity_ief(panel, pre, grid, head) -> dict:
    """The grid average with IEF at 2 bp a side: labelled sensitivity, never the headline. One
    registry row (purpose robustness)."""
    net = analysis.at_ief_bps(grid, SENSITIVITY_IEF_BPS, pre.costs["bps"]["IEF"])
    excess = net - head.daily["rf"]
    boot = stats.bootstrap_sharpe(excess, n_boot=analysis.N_BOOT, seed=analysis.SEED)
    registry.record_run(
        _info("robustness", {"grid": dict(pre.grid), "ief_bps": SENSITIVITY_IEF_BPS},
              "labelled sensitivity, IEF at 2 bp a side via Result.at_cost"),
        panel.dataset, (excess.index[0].date(), excess.index[-1].date()), boot["sharpe"])
    return {"label": "IEF at 2 bp a side (sensitivity, not the headline)",
            "sharpe": boot["sharpe"], "lo": boot["lo"], "hi": boot["hi"],
            "mean_excess_ann": float(excess.mean() * 252)}


def paper_books(books_dir: Path, excess: pd.Series, rf: pd.Series, rule_name: str) -> dict:
    """Correlation and inverse-volatility mix with each paper book's lag-1 record, on the dates
    both have inside the development days. Reported, not gated (C1)."""
    config = yaml.safe_load((ROOT / "config" / "paper.yaml").read_text())
    out = {}
    for book in config["books"]:
        path = books_dir / book / "returns.csv"
        if not path.exists():
            out[book] = {"reason": "no record found"}
            continue
        total = pd.read_csv(path, parse_dates=["date"]).set_index("date")["ret"]
        days = total.index.intersection(excess.index)
        if len(days) < 3 * 252:
            out[book] = {"reason": f"only {len(days)} days in common"}
            continue
        base = total.loc[days] - rf.loc[days]
        out[book] = {"first": str(days[0].date()), "last": str(days[-1].date()),
                     **analysis.mix_gain(rule_name, base, excess.loc[days])}
    return out


# -------------------------------------------------------------------------------- the run
def run_dev(fetch: Callable, books_dir: Path | None, out_dir: Path | None = None,
            capital: float = CAPITAL) -> dict:
    pre, _ = prereg.require_frozen(CANDIDATE)
    out = outputs.prepare(out_dir)
    panel = guard.dev_panel(CANDIDATE, fetch)

    probe = probe_cells(panel, pre)  # before any performance number
    failed = [key for key, cell in probe.items() if not cell["passed"]]
    if failed:
        raise RuntimeError(f"look-ahead probe failed for {failed}: no performance is computed")

    grid = engine.run_grid(panel, rule.signal, pre.grid, engine.Costs(**pre.costs),
                           cash=pre.cash, info=_info("dev", {}))
    head = validate.headline(pre, grid)
    daily, days = head.daily, panel.prices.index
    excess, rf = daily["excess"], daily["rf"]
    cells = grid.cells
    keys = [engine.combo_key(c) for c in cells]
    k_max = max(pre.grid["k"])

    whole = whole_shares(panel, pre, cells, capital)
    cheap_ief = sensitivity_ief(panel, pre, grid, head)

    spy = panel.extra["spy"].pct_change(fill_method=None).reindex(excess.index)
    ief = panel.prices["IEF"].pct_change(fill_method=None).reindex(excess.index)
    exposure = float(daily["exposure"].mean())
    held_ief = exposure * ief + (1.0 - exposure) * rf  # total return, constant mean exposure
    inputs = tier.from_results(pre, head, grid, benchmark=held_ief, prior_confirmed=None,
                               tradable_declared=None, base=spy - rf, shares=whole, seed=0)

    grid_stats = {}
    for i, key in enumerate(keys):
        result = grid.results[i]
        windows = analysis.window_stats(result.daily["excess"], days, k_max)
        grid_stats[key] = {
            **cells[i], **analysis.path_summary(result.daily),
            "mean_window_return": windows["mean"], "window_t": windows["t"],
            "windows_positive": windows["share_positive"],
            "contributions": result.contributions.to_dict()}
    windows = analysis.window_stats(excess, days, k_max)
    spread = [stats.sharpe(grid.excess[key])["sharpe"] for key in keys]
    result = {
        "candidate": CANDIDATE, "period": "development", "frozen_hash": pre.sha256,
        "code": outputs.code_state(), "settings": head.settings, "dataset": head.dataset,
        "data_files": _data_files(),
        "timing": "planned NYSE calendar (C8); weights row dated one session before the fill "
                  "(lag 1); dates only, no signal data",
        "parameters": PARAMS,
        "closed_month_ends": closed_month_ends(days),
        "probe": probe,
        "headline": analysis.path_summary(daily),
        "grid": grid_stats,
        "plateau_share": validate.plateau_share(spread),
        "windows": windows,
        "etf_window_test": analysis.etf_window_test(panel.prices, excess.index[0],
                                                    excess.index[-1], pre.grid["k"]),
        "alpha_ief_constant_exposure": {
            "exposure": exposure, **analysis.alpha_against(excess, held_ief - rf, "IEF_const")},
        "alpha_spy": analysis.alpha_against(excess, spy - rf, "SPY"),
        "correlation": {"SPY": float(np.corrcoef(excess, spy - rf)[0, 1]),
                        "IEF": float(np.corrcoef(excess, ief - rf)[0, 1])},
        "mix_spy": analysis.mix_gain(pre.mix["rule"], spy - rf, excess),
        "mix_paper_books_reported_only": None if books_dir is None else paper_books(
            books_dir, excess, rf, pre.mix["rule"]),
        "deflated_sharpe": {
            "own_trials": inputs.dsr, "n_own": inputs.n_trials,
            "grid_cells_only": stats.dsr(excess, trial_sharpes=spread, n_trials=len(keys))["dsr"],
            "all_programme_trials": inputs.dsr_programme,
            "n_programme": inputs.n_trials_programme},
        "pbo": stats.cscv_pbo(grid.excess),
        "power": stats.min_detectable_sharpe(excess),
        "year_table": stats.year_table(excess, rf),
        "year_share": stats.year_share(excess),
        "subperiods": stats.subperiod_table(excess, k=3),
        "without_best_10_days": stats.drop_best_days(excess, 10),
        "top_names": stats.top_names_share(grid.average.contributions),
        "turnover": stats.turnover_year(daily["turnover"]),
        "cost_break_even": stats.cost_break_even(daily),
        "sensitivity_ief_2bp": cheap_ief,
        "whole_shares": {
            "note": NETTED_NOTE,
            "capital": capital, "sharpe": stats.sharpe(whole.daily["excess"])["sharpe"],
            "comparison": whole.comparison, "n_skipped": whole.diagnostics["n_skipped_orders"],
            "n_unfilled": whole.diagnostics["n_unfilled"]},
        "tier_check_development_only": tier.check(inputs),
        "diagnostics": {name: grid.average.diagnostics.get(name, 0)
                        for name in ("n_missing_prices", "n_skipped_orders", "n_delistings",
                                     "n_unfilled")},
    }
    _write(out, result, head, grid, days, keys, k_max)
    return result


def _data_files() -> dict:
    """SHA-256 of the files read, where they are the real ones."""
    try:
        etf = data.loaders_xasset.common.dataset_dir("etf_daily") / "clean" / "daily.parquet"
        return {"etf_daily": outputs.file_hash(etf), "rates": outputs.file_hash(data.rates_file())}
    except (RuntimeError, OSError):
        return {}


def _write(out: Path, result: dict, head, grid, days, keys: list[str], k_max: int) -> None:
    outputs.write_json(out / "dev.json", result)
    outputs.write_csv(out / "dev_daily.csv", head.daily)
    outputs.write_csv(out / "dev_monthly.csv", analysis.monthly_table(head.daily))
    columns = head.daily["excess"].to_frame("grid_average").join(grid.excess[keys])
    outputs.write_csv(out / "dev_windows.csv", analysis.window_frame(columns, days, k_max))
    flat = pd.DataFrame(
        [{k: v for k, v in result["grid"][key].items() if not isinstance(v, dict)}
         for key in keys])
    outputs.write_csv(out / "dev_grid.csv", flat.set_index(["k", "etf"]))
    years = pd.DataFrame(result["year_table"]).T
    years.index.name = "year"
    outputs.write_csv(out / "dev_years.csv", years)


def main() -> None:
    result = run_dev(data.etf_fetch(), ROOT / "history" / "snapshots" / "local-2026-12-21-lag1")
    head = result["headline"]
    print(f"development {head['first']} to {head['last']}: grid average Sharpe "
          f"{head['sharpe']:.2f} ({head['lo']:.2f} to {head['hi']:.2f}), double cost "
          f"{head['sharpe_double_cost']:.2f}")
    for etf, test in result["etf_window_test"].items():
        print(f"falsifier 3, {etf}: window {test['mean_inside_avg_k']:.6f} other "
              f"{test['mean_outside_avg_k']:.6f} per session:",
              "FALSIFIED" if test["falsified"] else "not met")


if __name__ == "__main__":
    main()
