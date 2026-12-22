"""Runs, saved paths, falsifiers and statistics of ``loser_eom``, shared by ``run_dev.py`` and
``run_locked.py``. Nothing here reads a file of the market: everything comes from the panel.

Saved under ``<store>/nl_results/loser_eom/<dev|locked|replication/SET>/`` (never committed):
``daily/<path>.parquet``          engine columns (net, net_2x, gross, excess, excess_2x, rf, long,
                                  short, turnover, cost, borrow, financing, cash_income, pre ...)
``held/<path>.parquet``           weights held at the start of the day, one column per name
``contributions/<path>.parquet``  sum of the daily contributions per name
``shares/<book>_*.parquet``       the whole-share accounts
``meta.json``, ``diagnostics.json``, ``stats.json``

Path names: ``cell_<losers>_<weight>_<window>`` (eight) and ``grid_average`` are the deciding
version (traded dollar volume, C11). The same with a prefix: ``adjvol_`` (dollar volume from the
adjusted close, the version as first frozen), ``delisting30_`` (delisting -30 %) and
``uncorrected_`` (prices without the corrections). ``hedge`` is SPY total return, no costs.
"""

from __future__ import annotations

import functools
import json
import sys
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for _p in (str(HERE), str(ROOT / "scripts" / "nl" / "data"), str(ROOT / "scripts" / "nl"),
           str(ROOT), str(ROOT / "scripts" / "nl" / "tests_mom_div")):
    if _p not in sys.path:
        sys.path.append(_p)

import books  # noqa: E402  (tests_mom_div: splits and dividends from the two price series)
import loser_rule as rule  # noqa: E402
import stockpanel  # noqa: E402
from bench import confirm, engine, registry, shares, stats, tier, validate  # noqa: E402

from quantdesk.validation import combo_key, json_safe  # noqa: E402

TEAM = "T3"
CANDIDATE = "loser_eom"
N_BOOT = 2000
VERSIONS = (("", "deciding"), ("adjvol_", "adjusted_volume"))   # clarification C11


def results_root() -> Path:
    return stockpanel.store_root() / "nl_results" / CANDIDATE


def cell_name(cell: dict) -> str:
    return f"cell_{cell['losers']}_{cell['weight']}_{cell['window']}"


def run_info(hypothesis: str, purpose: str, params: dict | None = None, note: str = "",
             team: str = TEAM) -> engine.RunInfo:
    return engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id=hypothesis,
                          purpose=purpose, params=params or {}, note=note)


# ------------------------------------------------------------------------------- the runs
def _path(result) -> dict:
    held = result.held
    used = held.columns[(held != 0).any()]
    return {"daily": result.daily.rename_axis("date"),
            "held": held[used].astype("float32").rename_axis("date"),
            "contributions": result.contributions.rename("contribution"),
            "diagnostics": {k: v for k, v in result.diagnostics.items() if k != "settings"},
            "settings": result.diagnostics["settings"]}


def grid_paths(panel, pre, info: engine.RunInfo, *, volume: str, delisting: float,
               prefix: str = "", hedge: str = rule.HEDGE, costs: dict | None = None) -> dict:
    """The eight cells and their average, lag 1."""
    signal = functools.partial(rule.weights, volume=volume, hedge=hedge)
    grid = engine.run_grid(panel, signal, pre.grid, engine.Costs(**(costs or pre.costs)),
                           cash=pre.cash, info=info, lag=1, missing="hold",
                           delisting={"*": delisting})
    out = {prefix + cell_name(c): _path(r)
           for c, r in zip(grid.cells, grid.results, strict=True)}
    out[prefix + "grid_average"] = _path(grid.average)
    return out


def hedge_path(panel, hedge: str = rule.HEDGE) -> dict:
    """The hedge (SPY total return) on the evaluation days, no costs."""
    close = panel.prices[hedge]
    ret = close / close.shift(1) - 1.0
    days = panel.prices.index[(panel.prices.index >= panel.eval_start)
                              & (panel.prices.index <= panel.eval_end)]
    net, rf = ret.loc[days], panel.rf.loc[days]
    if net.isna().any():
        raise ValueError("the hedge has no price on an evaluation day")
    return {"daily": pd.DataFrame({"net": net, "excess": net - rf, "rf": rf}).rename_axis("date")}


def average_book(frames: list[pd.DataFrame]) -> pd.DataFrame:
    """The book of the average of several cells: on every day on which any cell orders, the mean
    of each cell's last ordered target. The two windows order on different days; between its own
    orders a cell stands at its last target (its drift is rebalanced away on the other cells'
    order days, which costs a little and is the same in the fractional comparison)."""
    days = frames[0].index
    for one in frames[1:]:
        days = days.union(one.index)
    total = sum(f.reindex(days).ffill().fillna(0.0) for f in frames)
    return (total / len(frames)).rename_axis(frames[0].index.name)


def run_whole_shares(panel, pre, purpose: str, *, volume: str, hedge: str = rule.HEDGE,
                     team: str = TEAM):
    """The average book of all eight cells held in whole shares (short shares whole too)."""
    frames = [rule.weights(panel, **c, volume=volume, hedge=hedge)
              for c in validate.grid_cells(pre.grid)]
    book = average_book(frames)
    used = [c for c in book.columns if (book[c] != 0).any() or c == hedge]
    member = panel.extra["member"]
    stocks = [c for c in used if c in member.columns]
    traded = panel.extra["close_raw"].reindex(index=panel.prices.index, columns=stocks)
    traded[hedge] = panel.extra["spy_close"].reindex(panel.prices.index)
    names = list(traded.columns)
    dividends, splits = books.derive_actions(panel.prices[names], traded)
    params = {"grid": {k: list(v) for k, v in pre.grid.items()}, "book": "all_cells",
              "volume": volume}
    return shares.run_shares(
        traded, book[names], engine.Costs(**pre.costs), rf=panel.rf, cash=pre.cash,
        capital=float(rule.RULE["whole_shares"]["capital"]), lag=1, dividends=dividends,
        splits=splits, missing="hold",
        delisting={"*": rule.RULE["delisting_return"]}, panel=panel,
        info=run_info("loser_eom_whole_shares", purpose, params, team=team))


def run_period(panel, pre, *, uncorrected=None, whole_shares: bool = True, team: str = TEAM,
               hedge: str = rule.HEDGE, keep=None) -> dict:
    """All runs of one period. On a locked panel every row has the purpose "locked"; else the
    deciding grid and its whole shares are "dev" and all others "robustness". ``keep(run)`` is
    called after every block (the locked data is read once)."""
    locked = panel.kind == "locked"
    main, extra = ("locked", "locked") if locked else ("dev", "robustness")
    zero = rule.RULE["delisting_return"]
    out: dict = {"paths": {}, "shares": {}}
    paths = out["paths"]

    def done():
        if keep is not None:
            keep(out)

    def info(hypothesis, purpose, volume, note):
        return run_info(hypothesis, purpose, {"volume": volume}, note, team)

    deciding, beside = rule.DECIDING_VOLUME, rule.BESIDE_VOLUME
    paths |= grid_paths(panel, pre, info("loser_eom_grid", main, deciding,
                                         "deciding: traded dollar volume (C11)"),
                        volume=deciding, delisting=zero, hedge=hedge)
    paths["hedge"] = hedge_path(panel, hedge)
    done()
    paths |= grid_paths(panel, pre, info("loser_eom_adjusted_volume", extra, beside,
                                         "C11: the version as first frozen, shown beside"),
                        volume=beside, delisting=zero, prefix="adjvol_", hedge=hedge)
    done()
    paths |= grid_paths(panel, pre, info("loser_eom_delisting30", extra, deciding,
                                         "delisting -30%"),
                        volume=deciding, delisting=rule.RULE["delisting_return_beside"],
                        prefix="delisting30_", hedge=hedge)
    done()
    if uncorrected is not None:
        paths |= grid_paths(uncorrected, pre, info("loser_eom_uncorrected", extra, deciding,
                                                   "no price corrections"),
                            volume=deciding, delisting=zero, prefix="uncorrected_",
                            hedge=hedge)
        done()
    if whole_shares:
        for label, volume, purpose in (("all_cells", rule.DECIDING_VOLUME, main),
                                       ("adjvol_all_cells", rule.BESIDE_VOLUME, extra)):
            out["shares"][label] = run_whole_shares(panel, pre, purpose, volume=volume,
                                                    hedge=hedge, team=team)
            done()
    return out


# ------------------------------------------------------------------------------- falsifier 3
def stock_returns(close: np.ndarray) -> np.ndarray:
    """Return since the last close, 0 on a day without one (the engine's convention)."""
    filled = pd.DataFrame(close).ffill().to_numpy()
    out = np.zeros_like(filled)
    out[1:] = filled[1:] / filled[:-1] - 1.0
    out[~np.isfinite(close) | ~np.isfinite(out)] = 0.0
    return out


def window_effect(panel, window: str, *, volume: str = rule.DECIDING_VOLUME,
                  hedge: str = rule.HEDGE) -> dict:
    """Falsifier 3 (C5.11): gross, constant month weights, losers minus SPY, mean of the four
    loser x weight books; the window's sessions against the other sessions of the same month.

    ``within``: per month mean(window) - mean(other days), then the mean over months with its
    Newey-West and plain t. ``pooled``: one daily regression on a window dummy.
    """
    m = rule.market_of(panel, volume)
    ret = stock_returns(m.close)
    hedge_ret = stock_returns(panel.prices[[hedge]].to_numpy(dtype=float))[:, 0]
    combos = [(b, w) for b in rule.BUCKETS for w in rule.WEIGHTINGS]
    daily, flags, monthly = [], [], {}
    for month in pd.period_range(panel.eval_start.to_period("M"),
                                 panel.eval_end.to_period("M"), freq="M"):
        month_of = [next(rule.month_books(m, b, w, window, first=month, last=month), None)
                    for b, w in combos]
        if any(x is None or not len(x.held) for x in month_of):
            continue
        rows = np.flatnonzero((m.days >= max(month.start_time, panel.eval_start))
                              & (m.days <= min(month.end_time, panel.eval_end)))
        losers = sum(ret[np.ix_(rows, x.held)] @ x.weights for x in month_of) / len(month_of)
        x = pd.Series(losers - hedge_ret[rows], index=m.days[rows])
        inside = x.index.isin(month_of[0].window.earning)
        if not inside.any() or inside.all():
            continue
        daily.append(x)
        flags.append(pd.Series(inside, index=x.index))
        monthly[month.to_timestamp("M")] = (x[inside].mean(), x[~inside].mean())
    table = pd.DataFrame(monthly, index=["inside", "outside"]).T
    table["difference"] = table["inside"] - table["outside"]
    d = table["difference"]
    x, inside = pd.concat(daily), pd.concat(flags)
    newey = stats.mean_t(d, ppy=12)
    return {
        "window": window, "months": int(len(d)), "days": int(len(x)),
        "days_inside": int(inside.sum()),
        "within": {"mean_inside": float(table["inside"].mean()),
                   "mean_outside": float(table["outside"].mean()),
                   "difference": float(d.mean()), "t_newey_west": newey["t"],
                   "t_plain": float(d.mean() / d.std(ddof=1) * np.sqrt(len(d))),
                   "lags_months": newey["lags"]},
        "pooled": stats.window_against_rest(x, inside),
        "lower": bool(d.mean() < 0),
        "monthly": table,
    }


def falsifier3(panel, *, volume: str = rule.DECIDING_VOLUME, hedge: str = rule.HEDGE) -> dict:
    """Both window definitions. Falsified if the window mean is not lower in either of them."""
    out = {w: window_effect(panel, w, volume=volume, hedge=hedge) for w in rule.WINDOWS}
    return {"windows": out, "falsified": not all(v["lower"] for v in out.values())}


def falsifier2(paths: dict) -> dict:
    """The grid average at double cost, per version of the dollar volume. Decides on the EXCESS
    return (net minus T-bill); the net return is shown beside it."""
    out = {}
    for label, prefix in (("deciding", ""), ("adjusted_volume", "adjvol_")):
        daily = paths[prefix + "grid_average"]["daily"]
        out[label] = {
            "net_2x_mean_ann": float(daily["net_2x"].mean() * 252),
            "excess_2x_mean_ann": float(daily["excess_2x"].mean() * 252),
            "excess_2x_sharpe": stats.sharpe(daily["excess_2x"])["sharpe"],
            "holds": bool(daily["excess_2x"].mean() > 0),
        }
    out["falsified"] = not all(v["holds"] for v in out.values())
    return out


# ------------------------------------------------------------------------------ save and load
def _write_json(path: Path, obj) -> None:
    path.write_text(json.dumps(json_safe(obj), indent=1, default=str) + "\n")


def save(run: dict, folder: Path, meta: dict) -> None:
    for sub in ("daily", "held", "contributions", "shares"):
        (folder / sub).mkdir(parents=True, exist_ok=True)
    diagnostics, settings = {}, {}
    for name, path in run["paths"].items():
        path["daily"].to_parquet(folder / "daily" / f"{name}.parquet")
        if "held" in path:
            path["held"].to_parquet(folder / "held" / f"{name}.parquet")
            path["contributions"].to_frame().to_parquet(
                folder / "contributions" / f"{name}.parquet")
            diagnostics[name], settings[name] = path["diagnostics"], path["settings"]
    for label, result in run.get("shares", {}).items():
        result.daily.to_parquet(folder / "shares" / f"{label}_daily.parquet")
        result.fractional.to_parquet(folder / "shares" / f"{label}_fractional.parquet")
        result.nav.to_frame().to_parquet(folder / "shares" / f"{label}_nav.parquet")
        used = result.shares.columns[(result.shares != 0).any()]
        result.shares[used].to_parquet(folder / "shares" / f"{label}_shares.parquet")
        _write_json(folder / "shares" / f"{label}.json",
                    {"comparison": result.comparison,
                     **{k: v for k, v in result.diagnostics.items()}})
    for window, one in run.get("falsifier3_monthly", {}).items():
        one.to_parquet(folder / f"falsifier3_{window}.parquet")
    _write_json(folder / "diagnostics.json", diagnostics)
    _write_json(folder / "meta.json",
                {**meta, "paths": sorted(run["paths"]), "settings": settings,
                 "shares": sorted(run.get("shares", {}))})


def load(folder: Path) -> dict:
    """The saved runs of one period, so that statistics can be recomputed without a new read."""
    meta = json.loads((folder / "meta.json").read_text())
    diagnostics = json.loads((folder / "diagnostics.json").read_text())
    paths = {}
    for name in meta["paths"]:
        one = {"daily": pd.read_parquet(folder / "daily" / f"{name}.parquet")}
        if (folder / "held" / f"{name}.parquet").exists():
            one["held"] = pd.read_parquet(folder / "held" / f"{name}.parquet")
            one["contributions"] = pd.read_parquet(
                folder / "contributions" / f"{name}.parquet")["contribution"]
            one["diagnostics"] = diagnostics[name]
            one["settings"] = meta["settings"][name]
        paths[name] = one
    books_ = {}
    for label in meta.get("shares", []):
        saved = json.loads((folder / "shares" / f"{label}.json").read_text())
        books_[label] = {"comparison": saved["comparison"], "settings": saved["settings"],
                         "daily": pd.read_parquet(folder / "shares" / f"{label}_daily.parquet")}
    return {"paths": paths, "shares_summary": books_}


def write_stats(folder: Path, numbers: dict, name: str = "stats.json") -> None:
    folder.mkdir(parents=True, exist_ok=True)
    _write_json(folder / name, numbers)


# ------------------------------------------------------------------------------ statistics
def describe(daily: pd.DataFrame, *, n_boot: int | None = None, ppy: int = 252) -> dict:
    n_boot = n_boot or N_BOOT
    excess, net = daily["excess"], daily["net"]
    growth = float(np.prod(1.0 + net.to_numpy()))
    out = {
        "first": str(daily.index[0].date()), "last": str(daily.index[-1].date()),
        "n_days": int(len(daily)), "sharpe": stats.sharpe(excess, ppy)["sharpe"],
        "mean_excess_ann": float(excess.mean() * ppy),
        "vol_ann": float(excess.std(ddof=1) * np.sqrt(ppy)),
        "cagr_net": growth ** (ppy / len(daily)) - 1.0 if growth > 0 else -1.0,
        "drawdown_net": stats.drawdown(net, ppy),
        "drawdown_excess": stats.drawdown(excess, ppy),
        "bootstrap": stats.bootstrap_sharpe(excess, n_boot=n_boot, seed=0, ppy=ppy),
    }
    if "excess_2x" in daily:
        out["sharpe_2x"] = stats.sharpe(daily["excess_2x"], ppy)["sharpe"]
        out["turnover"] = stats.turnover_year(daily, ppy)
        out["cost_break_even"] = stats.cost_break_even(daily, ppy=ppy)
        for column in ("cost", "borrow", "financing", "cash_income"):
            out[f"{column}_ann"] = float(daily[column].mean() * ppy)
        out["share_of_days_invested"] = float((daily["long"] > 0).mean())
    return out


def deflated(excess: pd.Series, cell_sharpes: list[float]) -> dict:
    """Deflated Sharpe on the grid alone, on the candidate's registry rows (checks included, as
    the registry counts them) and on all trials of the programme."""
    out = {"grid_only": stats.dsr(excess, trial_sharpes=cell_sharpes, n_trials=len(cell_sharpes))}
    own, own_sharpes = registry.own_trials(CANDIDATE), registry.own_trial_sharpes(CANDIDATE)
    if own and len(own_sharpes) > 1:
        out["own_registry"] = stats.dsr(excess, trial_sharpes=own_sharpes, n_trials=own)
    every, total = registry.trial_sharpes(), registry.count_trials()
    if total and len(every) > 1:
        out["programme"] = stats.dsr(excess, trial_sharpes=every, n_trials=total)
    return out


def decomposition(path: dict, ppy: int = 252) -> dict:
    """Mean a year of the parts of the excess return, and of the two legs. ``legs``: SPY is its
    price return less its trading cost; the losers are their price return less borrow and trading
    cost (the engine's contributions)."""
    d = path["daily"]
    parts = {"price_long_and_short": d["gross"] - d["cash_income"],
             "cash_income": d["cash_income"], "financing": -d["financing"],
             "borrow": -d["borrow"], "trading_cost": d["net"] - d["pre"], "tbill": -d["rf"]}
    out = {name: float(x.mean() * ppy) for name, x in parts.items()}
    out["excess"] = float(d["excess"].mean() * ppy)
    contrib = path["contributions"]
    hedge = [c for c in contrib.index if c == rule.HEDGE or c.endswith("_" + rule.HEDGE)]
    out["legs"] = {"spy": float(contrib[hedge].sum() * ppy / len(d)),
                   "losers": float(contrib.drop(labels=hedge).sum() * ppy / len(d))}
    return out


def _grid_result(paths: dict, pre, prefix: str) -> engine.GridResult:
    """The grid of one version in the bench's form, from the paths of a run or from saved ones."""
    cells = validate.grid_cells(pre.grid)

    def result(path: dict) -> engine.Result:
        return engine.Result(
            daily=path["daily"], held=path["held"], contributions=path["contributions"],
            diagnostics={**path["diagnostics"], "settings": path["settings"]},
            info=run_info("loser_eom_grid", "dev", note="read back for the bar"),
            dataset=pre.dataset if path["settings"]["kind"] != "synthetic" else "synthetic",
            ppy=path["settings"]["ppy"])

    results = [result(paths[prefix + cell_name(c)]) for c in cells]

    def table(column: str) -> pd.DataFrame:
        return pd.DataFrame({combo_key(c): r.daily[column]
                             for c, r in zip(cells, results, strict=True)})

    return engine.GridResult(cells=cells, results=results, net=table("net"),
                             excess=table("excess"), excess_2x=table("excess_2x"),
                             average=result(paths[prefix + "grid_average"]))


def tier_inputs(paths: dict, books_: dict, pre, factors: pd.DataFrame | None) -> dict:
    """``bench.tier`` and the confirmatory p-value of amendment A9 (benchmark SPY) on development,
    for both versions. A person's judgements, the locked read, the replications and the
    re-implementation are not in it, so those criteria show as missing. A criterion holds only if
    it holds for BOTH versions (C11)."""
    out: dict = {}
    spy = paths["hedge"]["daily"]["net"]
    for prefix, label in VERSIONS:
        grid = _grid_result(paths, pre, prefix)
        head = validate.headline(pre, grid)
        book = books_.get(prefix + "all_cells")
        whole = None if book is None else SimpleNamespace(
            comparison=book["comparison"], daily=book["daily"], held=None,
            diagnostics={"settings": book["settings"]}, ppy=book["settings"]["ppy"],
            dataset=head.dataset,
            info=run_info("loser_eom_whole_shares", "dev", note="read back for the bar"))
        given = None if factors is None else factors.reindex(head.daily.index)[list(pre.factors)]
        inputs = tier.from_results(
            pre, head, grid, benchmark={"SPY": spy}, prior_confirmed=None,
            tradable_declared=None, shares=whole,
            factors=None if given is None or given.isna().any().any() else given)
        out[label] = {"inputs": asdict(inputs), "check": tier.check(inputs),
                      "confirmatory_p": confirm.confirmatory_p(pre, head,
                                                               benchmark={"SPY": spy})}
    both = {}
    for number in out["deciding"]["check"]["criteria"]:
        each = [out[label]["check"]["criteria"][number]["passed"] for _, label in VERSIONS]
        both[number] = False if False in each else (None if None in each else True)
    out["passed_in_both"] = both
    out["confirmatory_p_larger"] = max(out[label]["confirmatory_p"]["p"] for _, label in VERSIONS)
    return out


def statistics(run: dict, pre, *, kind: str, factors: pd.DataFrame | None,
               n_boot: int | None = None, registry_figures: bool = True) -> dict:
    """Section 4 of the protocol. ``kind``: "dev" or "locked". ``factors``: daily factor returns
    with the pre-registered columns (None: no factor regression)."""
    n_boot = n_boot or N_BOOT
    paths = run["paths"]
    out: dict = {"kind": kind, "candidate": CANDIDATE,
                 "paths": {n: describe(p["daily"], n_boot=n_boot) for n, p in paths.items()}}
    hedge = paths["hedge"]["daily"]["excess"]
    for prefix, label in VERSIONS:
        head = paths[prefix + "grid_average"]
        daily = head["daily"]
        excess = daily["excess"]
        cells = [prefix + "cell_" + n for n in
                 (f"{c['losers']}_{c['weight']}_{c['window']}"
                  for c in validate.grid_cells(pre.grid))]
        sharpes = [out["paths"][n]["sharpe"] for n in cells]
        stocks = head["contributions"].drop(labels=[rule.HEDGE], errors="ignore")
        alpha = {n: stats.newey_west_alpha(paths[n]["daily"]["excess"], hedge.rename("spy"))
                 for n in [prefix + "grid_average", *cells]}
        block = {
            "plateau_share": validate.plateau_share(sharpes),
            "power": stats.min_detectable_sharpe(excess, n_boot=n_boot),
            "year_share": stats.year_share(excess),
            "best_10_days_excess": stats.drop_best_days(excess, 10),
            "best_10_days_net": stats.drop_best_days(daily["net"], 10),
            "top_5_names": stats.top_names_share(head["contributions"], 5),
            "top_5_stocks_without_hedge": stats.top_names_share(stocks, 5),
            "years": stats.year_table(excess, daily["rf"]),
            "correlation_with_spy": float(np.corrcoef(excess, hedge.reindex(excess.index))[0, 1]),
            "decomposition_ann": decomposition(head),
            "alpha_spy": alpha,
            "alpha_t_needed": pre.alpha_t,
            "alpha_t_passes": bool(alpha[prefix + "grid_average"]["t_alpha"] >= pre.alpha_t),
        }
        if factors is not None:
            both = factors.reindex(excess.index).dropna()
            fit = stats.newey_west_alpha(excess.loc[both.index], both)
            block["factor_alpha"] = {**fit, "first": str(both.index[0].date()),
                                     "last": str(both.index[-1].date())}
        if kind == "dev":
            block["subperiods"] = {}
            for first, last in rule.RULE["development_subperiods"]:
                part = daily.loc[first:last]
                if len(part) < 60:  # no such years in these data
                    continue
                one = describe(part, n_boot=n_boot)
                one["alpha_spy"] = stats.newey_west_alpha(part["excess"],
                                                          hedge.loc[first:last].rename("spy"))
                block["subperiods"][f"{first[:4]}-{last[:4]}"] = one
            table = pd.DataFrame({n: paths[n]["daily"]["excess"] for n in cells})
            block["pbo_reported_not_a_gate"] = stats.cscv_pbo(table)
            if registry_figures:
                block["deflated_sharpe"] = deflated(excess, sharpes)
        out[label] = block
    head_x = paths["grid_average"]["daily"]["excess"]
    out["variants_minus_deciding"] = {
        prefix.rstrip("_"): stats.bootstrap_sharpe_diff(
            paths[prefix + "grid_average"]["daily"]["excess"], head_x, n_boot=n_boot, seed=0)
        for prefix in ("adjvol_", "delisting30_", "uncorrected_")
        if prefix + "grid_average" in paths}
    if kind == "dev":  # the falsifiers are read on the development period
        out["falsifier2"] = falsifier2(paths)
    books_ = run.get("shares_summary") or {
        label: {"comparison": r.comparison, "daily": r.daily,
                "settings": r.diagnostics["settings"]}
        for label, r in run.get("shares", {}).items()}
    if kind == "dev" and registry_figures:
        out["tier"] = tier_inputs(paths, books_, pre, factors)
    out["whole_shares"] = {label: {"comparison": one["comparison"],
                                   **describe(one["daily"], n_boot=n_boot)}
                           for label, one in books_.items()}
    out["diagnostics"] = {
        name: {k: v for k, v in p["diagnostics"].items() if k.startswith("n_")}
        for name, p in paths.items() if "diagnostics" in p}
    return out


def french_factors(days: pd.DatetimeIndex, names: list[str]) -> pd.DataFrame:
    """The four factors of the pre-registration: FF3 and momentum (Carhart)."""
    import loaders_factors

    table = pd.concat([loaders_factors.french_us_factors("daily", "ff3"),
                       loaders_factors.french_us_factors("daily", "mom")], axis=1)
    return table.reindex(days)[list(names)].dropna()
