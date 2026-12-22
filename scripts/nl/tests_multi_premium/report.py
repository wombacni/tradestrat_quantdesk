"""Statistics of multi_premium, from the files a run saved and nothing else (``--stats-only``).

A run folder holds ``daily_<run>.parquet`` (date, cell, engine columns; cell "average" is the
grid average), ``bench.parquet`` (spy total return, rf), ``sleeves.parquet`` (net of each input),
``factors.parquet``, ``shares_grid.parquet`` and ``meta.json``.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from bench import confirm, prereg, registry, stats, validate

from quantdesk.validation import json_safe
from tests_multi_premium import CANDIDATE, PARAMS

N_BOOT = 2000
PPY = 252
AVERAGE = "average"
SIX = ("rb_core", "xa_trend", "mom_div", "crypto_trend", "tsy_eom", "muni_cef_january")
BOOK_RUNS = ("grid", "sixty_forty", "spy", "k1_alone", "passed_only", "passed_only_core",
             "without_gold", "k4_share_cost")


def read_daily(folder: Path, run: str) -> dict[str, pd.DataFrame]:
    """``{cell or "average": daily frame}`` of one saved run."""
    table = pd.read_parquet(folder / f"daily_{run}.parquet")
    return {cell: part.drop(columns="cell").set_index("date")
            for cell, part in table.groupby("cell", sort=False)}


def runs_in(folder: Path) -> list[str]:
    return sorted(p.stem.removeprefix("daily_") for p in folder.glob("daily_*.parquet"))


def read_dated(folder: Path, name: str) -> pd.DataFrame:
    """A saved table with a ``date`` column, on those dates."""
    table = pd.read_parquet(folder / f"{name}.parquet").set_index("date")
    table.index = pd.DatetimeIndex(table.index)
    return table


def _varies(x: pd.Series) -> bool:
    return bool(np.ptp(x.to_numpy()) > 0)


def path_stats(daily: pd.DataFrame) -> dict:
    """What is reported for every path. A path with a constant excess return (T-bills) has no
    Sharpe (C17.10)."""
    net, excess = daily["net"], daily["excess"]
    wealth = float((1.0 + net).prod())
    out = {"first": str(daily.index[0].date()), "last": str(daily.index[-1].date()),
           "days": len(daily), "total_return": wealth - 1.0,
           "cagr": wealth ** (PPY / len(daily)) - 1.0,
           "volatility": float(net.std(ddof=1) * np.sqrt(PPY)),
           "drawdown": stats.drawdown(net, ppy=PPY),
           "turnover": stats.turnover_year(daily, ppy=PPY),
           "exposure_mean": float(daily["exposure"].mean()),
           "exposure_max": float(daily["exposure"].max()),
           "debit_days": int((daily["financing"] > 0).sum())}
    if not _varies(excess):
        return {**out, "sharpe": None, "note": "no Sharpe: the excess return is constant"}
    return {**out,
            "sharpe": stats.bootstrap_sharpe(excess, n_boot=N_BOOT, ppy=PPY),
            "sharpe_2x": stats.bootstrap_sharpe(daily["excess_2x"], n_boot=N_BOOT, ppy=PPY),
            "year_table": stats.year_table(excess, daily["rf"], ppy=PPY),
            "subperiods": stats.subperiod_table(excess, k=3, ppy=PPY),
            "best_10_days": stats.drop_best_days(excess, 10),
            "min_detectable": stats.min_detectable_sharpe(excess, ppy=PPY, n_boot=N_BOOT)}


def against(head: pd.Series, base: pd.Series, mix: bool = True) -> dict:
    """``head`` against ``base``, both daily excess returns on the same days: Newey-West alpha,
    the paired bootstrap of the Sharpe difference, and the gain of the inverse-volatility mix
    from the first day on which its weights are the rule's (as ``bench.tier``)."""
    out = {"difference": stats.bootstrap_sharpe_diff(head, base, n_boot=N_BOOT, ppy=PPY),
           "alpha": stats.newey_west_alpha(head, base, ppy=PPY),
           "correlation": float(head.corr(base))}
    if mix:
        mixed = stats.mix_with_base(base, head, rule="inverse_vol")
        start = mixed["n_warmup"]
        out["mix_gain"] = stats.bootstrap_sharpe_diff(
            mixed["mix"].iloc[start:], base.iloc[start:], n_boot=N_BOOT, ppy=PPY)
        out["mix_from"] = str(base.index[start].date())
    return out


def sleeve_excess(folder: Path, days: pd.DatetimeIndex) -> pd.DataFrame:
    """Excess return of the six sleeves on the book's days; NaN before a sleeve exists."""
    net = read_dated(folder, "sleeves").reindex(days)
    rf = read_dated(folder, "bench")["rf"].reindex(days)
    return net[list(SIX)].sub(rf, axis=0)


def correlations(excess: pd.DataFrame) -> dict:
    """Correlation matrix on the days on which all six exist, and the effective number of bets
    (C17.14): n squared over the sum of the squared entries, which is (sum of the eigenvalues)
    squared over the sum of their squares."""
    common = excess.dropna()
    matrix = common.corr()
    return {"first": str(common.index[0].date()), "days": len(common),
            "matrix": {a: {b: float(matrix.at[a, b]) for b in matrix} for a in matrix},
            "effective_number_of_bets": float(len(matrix) ** 2 / (matrix.to_numpy() ** 2).sum()),
            "sleeves": len(matrix)}


def risk_shares(folder: Path, excess: pd.DataFrame, cells: list[dict]) -> dict:
    """Per sleeve its average share and its average contribution to the variance of the book,
    cov(c_k, p) / var(p), with c_k = weight after the close of t-1 times the sleeve's excess
    return on t (mean over the cells; an overlay's weight is its multiple) and p their sum.
    Netting, the cap, drift inside a sleeve and costs are not in this proxy."""
    table = pd.read_parquet(folder / "shares_grid.parquet")
    after = {vol: part.set_index("date") for vol, part in
             table[table["kind"] == "after"].drop(columns="kind").groupby("vol")}
    after = {vol: frame.drop(columns="vol") for vol, frame in after.items()}
    days = excess.index
    share, part = 0.0, 0.0
    for cell in cells:
        weights = after[cell["vol"]].shift(1).reindex(days)
        weights = weights.reindex(columns=SIX, fill_value=0.0).fillna(0.0)
        share = share + weights / len(cells)
        overlays = PARAMS["overlays"] if cell["overlays"] == "with" else {}
        for name, multiple in overlays.items():
            weights[name] = multiple
        part = part + weights * excess.fillna(0.0) / len(cells)
    total = part.sum(axis=1)
    out = {name: {"average_share": float(share[name].mean()),
                  "risk_contribution": float(part[name].cov(total) / total.var())}
           for name in SIX}
    for name, multiple in PARAMS["overlays"].items():
        out[name].update(average_share=None, overlay_multiple=float(multiple))  # no share
    return out


def factor_regression(head: pd.Series, factors: pd.DataFrame) -> dict:
    """French market, size, value, momentum, profitability, investment, and HYG minus IEF."""
    both = pd.concat([head.rename("book"), factors], axis=1, join="inner").dropna()
    fit = stats.newey_west_alpha(both["book"], both[list(factors.columns)], ppy=PPY)
    return {**fit, "days_without_factors": int(len(head) - len(both))}


def deflated(head: pd.Series, cell_sharpes: list[float]) -> dict:
    """Deflated Sharpe on the candidate's own registered trials and on the programme's (counted
    as ``bench.tier.from_results`` does), and on the grid's cells alone."""
    n_cells = len(cell_sharpes)
    n_own = max(n_cells, registry.own_trials(CANDIDATE) or 0)
    spread = cell_sharpes if n_own == n_cells else registry.own_trial_sharpes(CANDIDATE)
    every, n_every = registry.trial_sharpes(), registry.count_trials()
    return {"own": stats.dsr(head, trial_sharpes=spread, n_trials=n_own, ppy=PPY),
            "grid_only": stats.dsr(head, trial_sharpes=cell_sharpes, n_trials=n_cells, ppy=PPY),
            "programme": stats.dsr(head, trial_sharpes=every, n_trials=n_every, ppy=PPY)
            if len(every) > 1 else None}


def stats_of(folder: str | Path) -> dict:
    """Every statistic of a run folder, written to ``stats.json``."""
    folder = Path(folder)
    meta = json.loads((folder / "meta.json").read_text())
    pre = prereg.load(CANDIDATE)
    runs = {run: read_daily(folder, run) for run in runs_in(folder)}
    out: dict = {"paths": {run: {cell: path_stats(daily) for cell, daily in paths.items()}
                           for run, paths in runs.items()}}
    for unknown in ("turnover", "exposure_mean", "exposure_max", "debit_days"):
        out["paths"]["k1_alone"][AVERAGE][unknown] = None  # returns only, no positions
    grid = runs["grid"]
    head = grid[AVERAGE]["excess"]
    days = head.index
    cells = meta["cells"]
    cell_sharpes = [out["paths"]["grid"][k]["sharpe"]["sharpe"] for k in grid if k != AVERAGE]
    out["plateau_share"] = validate.plateau_share(cell_sharpes)
    out["deflated_sharpe"] = deflated(head, cell_sharpes)
    out["pbo"] = f"not applicable ({len(cell_sharpes)} cells)"
    bench = read_dated(folder, "bench")
    spy = (bench["spy"] - bench["rf"]).reindex(days).rename("SPY")
    others = {"sixty_forty": runs["sixty_forty"][AVERAGE]["excess"].rename("sixty_forty"),
              "SPY": spy, "k1_alone": runs["k1_alone"][AVERAGE]["excess"].rename("k1_alone")}
    out["against"] = {name: against(head, base, mix=name != "k1_alone")
                      for name, base in others.items()}
    book_sharpe = out["paths"]["grid"][AVERAGE]["sharpe"]["sharpe"]
    k1_sharpe = out["paths"]["k1_alone"][AVERAGE]["sharpe"]["sharpe"]
    out["falsifier_1_this_period"] = {"book": book_sharpe, "k1_alone": k1_sharpe,
                                      "above": bool(book_sharpe > k1_sharpe)}
    excess = sleeve_excess(folder, days)
    out["sleeves"] = {"correlations": correlations(excess),
                      "shares": risk_shares(folder, excess, cells)}
    path = validate.Headline("grid_average", grid[AVERAGE][list(validate.DAILY_COLUMNS)], None,
                             meta["settings"], meta["dataset"], PPY, meta["settings"]["lag"],
                             CANDIDATE)
    if meta["settings"]["kind"] == "dev":
        out["confirmatory"] = confirm.confirmatory_p(pre, path, spy=bench["spy"])
    if (folder / "factors.parquet").exists():
        out["factor_regression"] = factor_regression(head, read_dated(folder, "factors"))
    else:
        out["factor_regression"] = {"missing": meta.get("factors_error", "not saved")}
    out["cap"] = meta["cap"]
    out["orders_per_month"] = meta.get("orders_per_month")
    (folder / "stats.json").write_text(json.dumps(json_safe(out), indent=1) + "\n")
    return out
