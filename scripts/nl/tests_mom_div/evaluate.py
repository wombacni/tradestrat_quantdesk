"""Runs, saved paths and statistics of ``mom_div``, shared by ``run_dev.py`` and ``run_locked.py``.

A stock without 36 blocks of history takes the median residual score and is ranked with all
eligible names (clarification C19; ``residual_rank`` in the yaml).

Two versions are computed (clarification C11); they differ only in the dollar volume of the
eligibility filter. **Plain path names are the version that decides** ("traded": the dollar
volume a trader saw); the prefix ``adjvol_`` is the version as first frozen ("adjusted": adjusted
close x volume), shown beside it. A criterion passes only if both pass.

Saved files (parquet and JSON), one folder per period under
``<store>/nl_results/mom_div/<dev|locked|replication/SET>/`` (never committed):

``daily/<path>.parquet``
    index ``date``; the engine columns net, net_2x, gross, excess, excess_2x, rf, exposure,
    long, short, turnover, cost, borrow, financing, cash_income, n_pos, pre (decimals per day;
    ``net`` is after 5 bp a side, ``excess`` = net - rf). ``spy`` has net, excess, rf only.
``held/<path>.parquet``
    index ``date``, one float32 column per ticker that was ever held. Row t = weights held from
    the close of t-1, the ones that earn day t (the engine's ``held``). For ``grid_average`` the
    mean over the six cells (six equal sub-accounts).
``contributions/<path>.parquet``
    one column ``contribution`` per ticker (sum of its daily contributions, evaluation window).
``meta.json``
    settings of the runs, the pre-registration's hash, path names.
``diagnostics.json``
    missing prices, skipped orders and delistings of every engine run.
``eligibility.json``
    per year the mean number of eligible names on the fill days under both series.
``shares/<book>_*.parquet``, ``shares/<book>.json``
    whole-share runs.
``stats.json``
    the statistics (top level: the deciding version; ``adjusted``: the same for the other).

Path names: ``cell_<signal>_n<n>`` (six), ``grid_average``, ``benchmark_ew``; the same with
``adjvol_`` in front; ``five_name`` (no dollar-volume filter: one path for both versions) and
``spy``; ``delisting0_...`` and ``uncorrected_...`` (the checks, deciding version);
``validonly_...`` (development, C19 for information: the three residual cells with the other
reading of a missing residual, and the grid average of these with the deciding raw cells).
Whole-share books: ``all_cells``, ``n30``, ``adjvol_all_cells``, ``adjvol_n30``.

Folders beside ``dev/`` hold what earlier development runs made; nothing reads them.

Candidate ``multi_premium`` reads ``daily/cell_*.parquet`` and ``daily/grid_average.parquet``
(column ``net``) and the matching ``held/*.parquet`` of the ``dev`` and ``locked`` folders: the
plain names, that is the deciding version.
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for _p in (str(ROOT / "scripts" / "nl" / "data"), str(ROOT / "scripts" / "nl"), str(ROOT),
           str(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import books  # noqa: E402
import mom_signal  # noqa: E402
import nyse_calendar  # noqa: E402
import stockpanel  # noqa: E402
from bench import confirm, engine, registry, shares, stats, tier, validate  # noqa: E402

from quantdesk.validation import combo_key, json_safe  # noqa: E402

TEAM = "T3"
CANDIDATE = "mom_div"
N_BOOT = 2000
RULE = mom_signal.RULE
DECIDING = mom_signal.DECIDING
ADJUSTED = "adjvol_"    # path prefix of the version as first frozen
VALID_ONLY = "validonly_"   # path prefix of the other reading of a missing residual (C19)
VERSIONS = {"": DECIDING, ADJUSTED: "adjusted"}   # path prefix -> dollar volume of the filter


def results_root() -> Path:
    return stockpanel.store_root() / "nl_results" / CANDIDATE


def cell_name(cell: dict) -> str:
    return f"cell_{cell['signal']}_n{cell['n']}"


def run_info(hypothesis: str, purpose: str, params: dict, note: str = "",
             team: str = TEAM) -> engine.RunInfo:
    return engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id=hypothesis,
                          purpose=purpose, params=params, note=note)


def delistings(value: float | None = None) -> dict:
    return {"*": RULE["delisting_return"] if value is None else value}


# ------------------------------------------------------------------------------- the runs
def _path(result) -> dict:
    held = result.held
    used = held.columns[(held != 0).any()]
    return {"daily": result.daily.rename_axis("date"),
            "held": held[used].astype("float32").rename_axis("date"),
            "contributions": result.contributions.rename("contribution"),
            "diagnostics": {k: v for k, v in result.diagnostics.items() if k != "settings"},
            "settings": result.diagnostics["settings"]}


def volume_params(volume: str) -> dict:
    """What a registry row says about the dollar volume: named for the deciding series only, so
    that a book of the first frozen version that is run again counts as the same configuration."""
    return {"volume": volume} if volume == DECIDING else {}


def signal_params(volume: str) -> dict:
    """For books that use the ranking: also how a missing residual is ranked (C19)."""
    return {**volume_params(volume), "residual_rank": RULE["residual_rank"]}


def _grid(panel, pre, costs, info: engine.RunInfo, *, volume: str, delisting: dict,
          prefix: str = "") -> tuple[dict, engine.GridResult]:
    def cell(panel, signal, n):
        return mom_signal.mom_weights(panel, signal, n, volume=volume)

    grid = engine.run_grid(panel, cell, pre.grid, costs, cash=pre.cash, info=info,
                           missing="hold", delisting=delisting)
    out = {prefix + cell_name(c): _path(r)
           for c, r in zip(grid.cells, grid.results, strict=True)}
    out[prefix + "grid_average"] = _path(grid.average)
    return out, grid


def _valid_only(panel, pre, costs, head: engine.GridResult, team: str) -> dict:
    """Clarification C19: the first reading of a missing residual, shown once beside the deciding
    grid average. Only the residual cells differ and are run; the raw cells are those of the
    deciding grid."""
    out: dict = {}
    results = []
    for cell, result in zip(head.cells, head.results, strict=True):
        if cell["signal"] != "raw":
            params = {**signal_params(DECIDING), "residual_rank": "valid_only", **cell}
            result = engine.run_weights(
                panel, mom_signal.mom_weights(panel, **cell, residual_rank="valid_only"), costs,
                cash=pre.cash, missing="hold", delisting=delistings(),
                info=run_info("residual_valid_only", "robustness", params, team=team))
            out[VALID_ONLY + cell_name(cell)] = _path(result)
        results.append(result)
    out[VALID_ONLY + "grid_average"] = _path(engine.collect(head.cells, results).average)
    return out


def spy_path(panel) -> dict:
    """SPY total return (ext/etf_daily) on the evaluation days, no costs."""
    close = panel.extra["factors"]["SPY"].reindex(panel.prices.index)
    ret = close / close.shift(1) - 1.0
    days = panel.prices.index[(panel.prices.index >= panel.eval_start)
                              & (panel.prices.index <= panel.eval_end)]
    net, rf = ret.loc[days], panel.rf.loc[days]
    if net.isna().any():
        raise ValueError("SPY has no price on an evaluation day")
    daily = pd.DataFrame({"net": net, "excess": net - rf, "rf": rf}).rename_axis("date")
    return {"daily": daily}


def run_period(panel, pre, *, uncorrected=None, whole_shares: bool = True, team: str = TEAM,
               keep=None) -> dict:
    """All runs of one period, both versions from the one panel. ``panel``: the guard's panel (or
    a synthetic one). Purposes: on a locked panel "locked"; else "dev" for the grids and the whole
    shares and "robustness" for the comparison books and the checks. The checks (delisting 0,
    prices uncorrected) are run for the deciding version; the other reading of a missing residual
    on development only. ``keep(run)`` is called after every block, so that a failure later on
    does not lose what was computed (the locked data is read once)."""
    locked = panel.kind == "locked"
    main, extra = ("locked", "locked") if locked else ("dev", "robustness")
    costs = engine.Costs(**pre.costs)
    grid_param = {"grid": {k: list(v) for k, v in pre.grid.items()}}
    no_cost = engine.Costs(bps=0.0, financing_spread=costs.financing_spread)
    out: dict = {"paths": {}, "shares": {}, "eligibility": eligible_by_year(panel)}
    paths = out["paths"]

    def done():
        if keep is not None:
            keep(out)

    def info(hypothesis, purpose, params):
        return run_info(hypothesis, purpose, params, team=team)

    heads = {}
    for prefix, volume in VERSIONS.items():
        block, heads[prefix] = _grid(
            panel, pre, costs, info("mom_div_grid", main, signal_params(volume)),
            volume=volume, delisting=delistings(), prefix=prefix)
        paths |= block
        done()
        ew = engine.run_weights(
            panel, books.ew_weights(panel, volume=volume), no_cost, cash=pre.cash,
            info=info("benchmark_ew", extra, {**grid_param, "book": "ew", **volume_params(volume)}),
            missing="hold", delisting=delistings())
        paths[prefix + "benchmark_ew"] = _path(ew)
        done()
    five_costs = engine.Costs(bps=float(RULE["five_name_book"]["cost_bps"]),
                              borrow_bps=costs.borrow_bps,
                              financing_spread=costs.financing_spread)
    five = engine.run_weights(
        panel, books.five_name_weights(panel), five_costs, cash=pre.cash,
        info=info("five_name_book", extra, {**grid_param, "book": "five_name"}),
        missing="hold", delisting=delistings())
    paths["five_name"] = _path(five)
    paths["spy"] = spy_path(panel)
    done()

    own = signal_params(DECIDING)
    paths |= _grid(panel, pre, costs, info("delisting_zero", extra, own), volume=DECIDING,
                   delisting=delistings(0.0), prefix="delisting0_")[0]
    done()
    if uncorrected is not None:
        paths |= _grid(uncorrected, pre, costs, info("uncorrected_prices", extra, own),
                       volume=DECIDING, delisting=delistings(), prefix="uncorrected_")[0]
        done()
    if not locked:
        paths |= _valid_only(panel, pre, costs, heads[""], team)
        done()
    if whole_shares:
        for prefix, volume in VERSIONS.items():
            out["shares"] |= run_whole_shares(panel, pre, main, volume=volume, prefix=prefix,
                                              team=team)
            done()
    return out


def run_whole_shares(panel, pre, purpose: str, *, volume: str = DECIDING, prefix: str = "",
                     team: str = TEAM) -> dict:
    """The average book of all cells, and of the two cells with the smallest n, in whole shares."""
    frames = {cell_name(c): mom_signal.mom_weights(panel, **c, volume=volume)
              for c in validate.grid_cells(pre.grid)}
    smallest = min(pre.grid["n"])
    wanted = {"all_cells": list(frames.values()),
              f"n{smallest}": [f for name, f in frames.items() if name.endswith(f"_n{smallest}")]}
    member = panel.extra["member"]
    names = [c for c in panel.prices.columns if c in member.columns]
    traded = panel.extra["close_raw"].reindex(index=panel.prices.index, columns=names)
    dividends, splits = books.derive_actions(panel.prices[names], traded)
    costs = engine.Costs(**pre.costs)
    out = {}
    for label, group in wanted.items():
        book = books.average_weights(group)[names]
        params = {"grid": {k: list(v) for k, v in pre.grid.items()}, "book": label,
                  **signal_params(volume)}
        out[prefix + label] = shares.run_shares(
            traded, book, costs, rf=panel.rf, cash=pre.cash,
            capital=float(RULE["whole_shares"]["capital"]), lag=1, dividends=dividends,
            splits=splits, missing="hold", delisting=delistings(), panel=panel,
            info=run_info("whole_shares", purpose, params, team=team))
    return out


def eligible_by_year(panel) -> dict:
    """Per year: the mean number of eligible names on the fill days under each series, and how
    many of them only one of the two series lets in."""
    m = mom_signal.market_of(panel)
    rows = []
    for i, _ in mom_signal.fill_schedule(m.days):
        traded = set(mom_signal.eligible(m, i, DECIDING).tolist())
        adjusted = set(mom_signal.eligible(m, i, "adjusted").tolist())
        rows.append((nyse_calendar.next_session(m.days[i]).year, len(traded), len(adjusted),
                     len(traded - adjusted), len(adjusted - traded)))
    table = pd.DataFrame(rows, columns=["year", DECIDING, "adjusted", "only_traded",
                                        "only_adjusted"])
    return {str(year): {k: round(float(v), 1) for k, v in group.drop(columns="year").mean().items()}
            | {"fill_days": int(len(group))} for year, group in table.groupby("year")}


# ------------------------------------------------------------------------- save and load
def save(run: dict, folder: Path, meta: dict) -> None:
    for sub in ("daily", "held", "contributions"):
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
        (folder / "shares").mkdir(exist_ok=True)
        result.daily.to_parquet(folder / "shares" / f"{label}_daily.parquet")
        result.fractional.to_parquet(folder / "shares" / f"{label}_fractional.parquet")
        result.nav.to_frame().to_parquet(folder / "shares" / f"{label}_nav.parquet")
        used = result.shares.columns[(result.shares != 0).any()]
        result.shares[used].to_parquet(folder / "shares" / f"{label}_shares.parquet")
        _write_json(folder / "shares" / f"{label}.json",
                    {"comparison": result.comparison, "settings": result.diagnostics["settings"],
                     **{k: v for k, v in result.diagnostics.items() if k != "settings"}})
    _write_json(folder / "diagnostics.json", diagnostics)
    if "eligibility" in run:
        _write_json(folder / "eligibility.json", run["eligibility"])
    _write_json(folder / "meta.json",
                {**meta, "paths": sorted(run["paths"]), "settings": settings})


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
    out = {"paths": paths, "shares_summary": {}}
    for book in sorted((folder / "shares").glob("*.json")):
        saved = json.loads(book.read_text())
        out["shares_summary"][book.stem] = {
            "comparison": saved["comparison"], "settings": saved["settings"],
            "daily": pd.read_parquet(folder / "shares" / f"{book.stem}_daily.parquet")}
    if (folder / "eligibility.json").exists():
        out["eligibility"] = json.loads((folder / "eligibility.json").read_text())
    return out


def _write_json(path: Path, obj) -> None:
    path.write_text(json.dumps(json_safe(obj), indent=1, default=str) + "\n")


# ------------------------------------------------------------------------------ statistics
def describe(daily: pd.DataFrame, *, bootstrap: bool = True, ppy: int = 252,
             cost_bps: float | None = None) -> dict:
    """The figures of one path (excess Sharpe with its bootstrap interval, double cost, fall)."""
    excess, net = daily["excess"], daily["net"]
    growth = float(np.prod(1.0 + net.to_numpy()))
    out = {
        "first": str(daily.index[0].date()), "last": str(daily.index[-1].date()),
        "n_days": int(len(daily)), "sharpe": stats.sharpe(excess, ppy)["sharpe"],
        "mean_excess_ann": float(excess.mean() * ppy),
        "vol_ann": float(excess.std(ddof=1) * np.sqrt(ppy)),
        "cagr_net": growth ** (ppy / len(daily)) - 1.0 if growth > 0 else -1.0,
        "drawdown_net": stats.drawdown(net, ppy),
    }
    if bootstrap:
        out["bootstrap"] = stats.bootstrap_sharpe(excess, n_boot=N_BOOT, seed=0, ppy=ppy)
    if "excess_2x" in daily:
        out["sharpe_2x"] = stats.sharpe(daily["excess_2x"], ppy)["sharpe"]
        out["turnover"] = stats.turnover_year(daily, ppy)
        out["n_positions_mean"] = float(daily["n_pos"].mean())
        out["cost_break_even"] = stats.cost_break_even(daily, cost_bps=cost_bps, ppy=ppy)
    return out


def paired_risk(a: pd.DataFrame, b: pd.DataFrame, *, n_boot: int = N_BOOT, seed: int = 0,
                ppy: int = 252) -> dict:
    """Volatility and largest fall of ``a`` minus those of ``b`` (net returns), with a paired
    stationary block bootstrap (same blocks for both). Positive: ``b`` is the calmer one."""
    x, y = a["net"].to_numpy(float), b["net"].to_numpy(float)
    if not a.index.equals(b.index):
        raise ValueError("the two paths cover different days")
    n = len(x)
    block = max(stats.block_length(x)["block"], stats.block_length(y)["block"])
    rng = np.random.default_rng(seed)

    def vol(r):
        return r.std(axis=-1, ddof=1) * np.sqrt(ppy)

    def fall(r):
        wealth = np.cumprod(1.0 + r, axis=-1)
        peak = np.maximum(np.maximum.accumulate(wealth, axis=-1), 1.0)
        return (1.0 - wealth / peak).max(axis=-1)

    draws = {"vol": [], "max_drawdown": []}
    for low in range(0, n_boot, 200):
        starts, lengths = stats.draw_blocks(n, min(200, n_boot - low), block, rng)
        index = stats.blocks_to_indices(starts, lengths, n)
        draws["vol"].append(vol(x[index]) - vol(y[index]))
        draws["max_drawdown"].append(fall(x[index]) - fall(y[index]))
    out = {"block": float(block), "n_boot": n_boot, "seed": seed}
    for name, point in (("vol", vol(x) - vol(y)), ("max_drawdown", fall(x) - fall(y))):
        all_draws = np.concatenate(draws[name])
        lo, hi = np.quantile(all_draws, [0.025, 0.975])
        out[name] = {"difference": float(point), "lo": float(lo), "hi": float(hi),
                     "p_le_zero": float((all_draws <= 0).mean())}
    return out


def largest_weight(held: pd.DataFrame, days: pd.DatetimeIndex) -> dict:
    top = held.reindex(days).max(axis=1)
    return {"max": float(top.max()), "mean_of_daily_max": float(top.mean())}


def _alpha(excess: pd.Series, others: dict) -> dict:
    out = {name: stats.newey_west_alpha(excess, x.rename(name)) for name, x in others.items()}
    out["lower_t"] = min(v["t_alpha"] for v in out.values())
    return out


def _factor_alpha(excess: pd.Series, factors: pd.DataFrame | None) -> dict | None:
    """Regression on the French factors over the days both have."""
    if factors is None:
        return None
    both = factors.reindex(excess.index).dropna()
    out = stats.newey_west_alpha(excess.loc[both.index], both)
    return {**out, "first": str(both.index[0].date()), "last": str(both.index[-1].date())}


def french_factors(days: pd.DatetimeIndex, names: list[str]) -> pd.DataFrame:
    import loaders_factors

    table = loaders_factors.french_us_factors("daily", "all")
    return table.reindex(days)[list(names)].dropna()


def _residual_against_raw(paths: dict) -> dict:
    """C5.6: the mean of the three residual cells against the mean of the three raw cells."""
    cells = {name: p["daily"]["excess"] for name, p in paths.items() if name.startswith("cell_")}
    groups = {
        signal: [x for name, x in cells.items() if name.startswith(f"cell_{signal}_n")]
        for signal in mom_signal.SIGNALS}
    means = {signal: sum(group) / len(group) for signal, group in groups.items()}
    raw, residual = means["raw"], means["raw_plus_residual"]
    return {
        "sharpe_of_mean_series": {s: stats.sharpe(x)["sharpe"] for s, x in means.items()},
        "mean_of_cell_sharpes": {
            s: float(np.mean([stats.sharpe(x)["sharpe"] for x in groups[s]])) for s in groups},
        "mean_excess_ann": {s: float(x.mean() * 252) for s, x in means.items()},
        "residual_minus_raw": stats.bootstrap_sharpe_diff(residual, raw, n_boot=N_BOOT, seed=0),
    }


def _five_name(paths: dict) -> dict:
    mine, five = paths["grid_average"], paths["five_name"]
    days = mine["daily"].index
    return {
        "sharpe_grid_minus_five": stats.bootstrap_sharpe_diff(
            mine["daily"]["excess"], five["daily"]["excess"], n_boot=N_BOOT, seed=0),
        "risk_five_minus_grid": paired_risk(five["daily"], mine["daily"], n_boot=N_BOOT),
        "largest_weight": {
            "grid_average": largest_weight(mine["held"], days),
            "five_name": largest_weight(five["held"], days)},
    }


def _variants(paths: dict, factors: pd.DataFrame | None) -> dict:
    """The grid average of each check against the headline, and against its own benchmarks
    (the equal-weight book of the same universe where the universe differs)."""
    headline = paths["grid_average"]["daily"]["excess"]
    five = paths["five_name"]["daily"]["excess"]
    out = {}
    for prefix in ("delisting0_", "uncorrected_", VALID_ONLY):
        name = prefix + "grid_average"
        if name not in paths:
            continue
        excess = paths[name]["daily"]["excess"]
        own_ew = paths.get(prefix + "benchmark_ew", paths["benchmark_ew"])["daily"]["excess"]
        out[prefix.rstrip("_")] = {
            "sharpe_minus_headline": stats.bootstrap_sharpe_diff(excess, headline,
                                                                 n_boot=N_BOOT, seed=0),
            "sharpe_minus_five_name": stats.bootstrap_sharpe_diff(excess, five,
                                                                  n_boot=N_BOOT, seed=0),
            "alpha": _alpha(excess, {"spy": paths["spy"]["daily"]["excess"], "ew": own_ew}),
            "factor_alpha": _factor_alpha(excess, factors),
        }
    return out


def _correlations(paths: dict) -> dict:
    table = pd.DataFrame({name: paths[name]["daily"]["excess"]
                          for name in ("grid_average", "benchmark_ew", "five_name", "spy")})
    return table.corr().to_dict()


def view(paths: dict, prefix: str) -> dict:
    """The paths of one version under their plain names (the five-name book and SPY are shared)."""
    if prefix:
        own = {n[len(prefix):]: p for n, p in paths.items() if n.startswith(prefix)}
    else:
        own = {n: p for n, p in paths.items() if not n.startswith(ADJUSTED)}
    return own | {n: paths[n] for n in ("five_name", "spy")}


def version_statistics(paths: dict, described: dict, pre, *, kind: str,
                       factors: pd.DataFrame | None, registry_figures: bool) -> dict:
    """Section 4 of the protocol for one version; ``paths`` and ``described`` under plain
    names."""
    head = paths["grid_average"]
    daily = head["daily"]
    excess = daily["excess"]
    spy_x, ew_x = paths["spy"]["daily"]["excess"], paths["benchmark_ew"]["daily"]["excess"]
    cells = [n for n in paths if n.startswith("cell_")]
    cost_bps = float(pre.costs["bps"])  # the five-name book pays the same (clarification C5.5)
    out: dict = {}
    out["plateau_share"] = validate.plateau_share([described[n]["sharpe"] for n in cells])
    out["headline"] = {
        "power": stats.min_detectable_sharpe(excess, n_boot=N_BOOT),
        "year_share": stats.year_share(excess),
        "best_10_days_excess": stats.drop_best_days(excess, 10),
        "best_10_days_net": stats.drop_best_days(daily["net"], 10),
        "top_5_names": stats.top_names_share(head["contributions"], 5),
        "n_positions_mean": float(daily["n_pos"].mean()),
    }
    out["alpha"] = {name: _alpha(paths[name]["daily"]["excess"], {"spy": spy_x, "ew": ew_x})
                    for name in ("grid_average", *cells)}
    out["factor_alpha"] = {name: _factor_alpha(paths[name]["daily"]["excess"], factors)
                           for name in ("grid_average", *cells, "benchmark_ew", "five_name")}
    out["years"] = {name: stats.year_table(paths[name]["daily"]["excess"],
                                           paths[name]["daily"]["rf"])
                    for name in ("grid_average", "spy", "benchmark_ew", "five_name")}
    out["residual_against_raw"] = _residual_against_raw(paths)
    out["five_name"] = _five_name(paths)
    out["correlations"] = _correlations(paths)
    out["variants"] = _variants(paths, factors)

    if kind == "dev":
        out["subperiods"] = {}
        for first, last in RULE["development_subperiods"]:
            block = {}
            for name in ("grid_average", "spy", "benchmark_ew", "five_name"):
                part = paths[name]["daily"].loc[first:last]
                block[name] = describe(part, bootstrap=False, cost_bps=cost_bps)
                block[name]["alpha"] = None
            block["grid_average"]["alpha"] = _alpha(
                excess.loc[first:last], {"spy": spy_x.loc[first:last], "ew": ew_x.loc[first:last]})
            out["subperiods"][f"{first[:4]}-{last[:4]}"] = block
        table = pd.DataFrame({n: paths[n]["daily"]["excess"] for n in cells})
        out["pbo_reported_not_a_gate"] = stats.cscv_pbo(table)
        if registry_figures:
            out["deflated_sharpe"] = deflated(excess, [described[n]["sharpe"] for n in cells])
    return out


def statistics(run: dict, pre, *, kind: str, factors: pd.DataFrame | None,
               registry_figures: bool = True) -> dict:
    """Both versions. ``kind``: "dev" or "locked". ``factors``: daily factor returns with the
    pre-registered columns (None: skip the regression). The top level is the deciding version,
    ``adjusted`` the version as first frozen. On development also the tier inputs of both and the
    confirmatory p-value of amendment A9."""
    paths = run["paths"]
    cost_bps = float(pre.costs["bps"])
    out: dict = {"kind": kind, "candidate": CANDIDATE, "deciding": DECIDING, "paths": {}}
    for name, path in paths.items():
        out["paths"][name] = describe(path["daily"], bootstrap=True, cost_bps=cost_bps)
    for prefix in VERSIONS:
        one = view(paths, prefix)
        described = {n[len(prefix):] if prefix and n.startswith(prefix) else n: d
                     for n, d in out["paths"].items()
                     if n.startswith(ADJUSTED) == bool(prefix) or n in ("five_name", "spy")}
        block = version_statistics(one, described, pre, kind=kind, factors=factors,
                                   registry_figures=registry_figures)
        if prefix:
            out["adjusted"] = block
        else:
            out |= block
    out["traded_minus_adjusted"] = {
        name: stats.bootstrap_sharpe_diff(
            paths[name]["daily"]["excess"], paths[ADJUSTED + name]["daily"]["excess"],
            n_boot=N_BOOT, seed=0)
        for name in ("grid_average", "benchmark_ew")}
    if "eligibility" in run:
        out["eligible_by_year"] = run["eligibility"]
    books_ = _share_books(run)
    if books_:
        out["whole_shares"] = {
            label: {"comparison": one["comparison"], **describe(one["daily"], bootstrap=False)}
            for label, one in books_.items()}
    if kind == "dev" and registry_figures:
        out["tier"] = tier_inputs(paths, books_, pre, factors)
    return out


def _share_books(run: dict) -> dict:
    """The whole-share books, saved ones and those just run, in one form."""
    fresh = {label: {"comparison": r.comparison, "daily": r.daily,
                     "settings": r.diagnostics["settings"]}
             for label, r in run.get("shares", {}).items()}
    return {**run.get("shares_summary", {}), **fresh}


# ------------------------------------------------------------------------------ the bar
def _results_from_paths(paths: dict, pre) -> engine.GridResult:
    """The grid of one version in the bench's form, from the (saved) paths."""
    cells = validate.grid_cells(pre.grid)

    def result(path: dict) -> engine.Result:
        return engine.Result(
            daily=path["daily"], held=path["held"], contributions=path["contributions"],
            diagnostics={**path["diagnostics"], "settings": path["settings"]},
            info=run_info("mom_div_grid", "dev", {}, note="read back for the bar"),
            dataset=pre.dataset, ppy=path["settings"]["ppy"])

    results = [result(paths[cell_name(c)]) for c in cells]

    def table(column: str) -> pd.DataFrame:
        return pd.DataFrame({combo_key(c): r.daily[column]
                             for c, r in zip(cells, results, strict=True)})

    return engine.GridResult(cells=cells, results=results, net=table("net"),
                             excess=table("excess"), excess_2x=table("excess_2x"),
                             average=result(paths["grid_average"]))


def tier_inputs(paths: dict, share_books: dict, pre, factors: pd.DataFrame | None) -> dict:
    """``bench.tier`` and ``bench.confirm`` on development, for both versions. The judgements of
    a person, the locked read, the replications and the re-implementation are not in it, so those
    criteria show as missing. A criterion holds only if it holds for BOTH versions."""
    out: dict = {}
    for prefix, volume in VERSIONS.items():
        one = view(paths, prefix)
        grid = _results_from_paths(one, pre)
        head = validate.headline(pre, grid)
        benchmark = {"equal weight": one["benchmark_ew"]["daily"]["net"],
                     "SPY": one["spy"]["daily"]["net"]}
        shares_run = None
        if prefix + "all_cells" in share_books:
            book = share_books[prefix + "all_cells"]
            shares_run = SharesPath(book, pre)
        days = head.daily.index
        given = None if factors is None else factors.reindex(days)[list(pre.factors)]
        inputs = tier.from_results(
            pre, head, grid, benchmark=benchmark, prior_confirmed=None, tradable_declared=None,
            factors=None if given is None or given.isna().any().any() else given,
            shares=shares_run)
        out[volume] = {"inputs": asdict(inputs), "check": tier.check(inputs),
                       "confirmatory_p": confirm.confirmatory_p(pre, head, benchmark=benchmark)}
    holds = {}
    for number in out[DECIDING]["check"]["criteria"]:
        both = [out[v]["check"]["criteria"][number]["passed"] for v in VERSIONS.values()]
        holds[number] = False if False in both else (None if None in both else True)
    out["passed_in_both"] = holds
    out["confirmatory_p_larger"] = max(out[v]["confirmatory_p"]["p"] for v in VERSIONS.values())
    return out


class SharesPath:
    """A saved whole-share run in the shape ``bench.tier`` reads."""

    def __init__(self, book: dict, pre):
        self.comparison, self.daily = book["comparison"], book["daily"]
        self.diagnostics = {"settings": book["settings"]}
        self.dataset, self.ppy, self.held = pre.dataset, book["settings"]["ppy"], None
        self.info = run_info("whole_shares", "dev", {}, note="read back for the bar")


def deflated(excess: pd.Series, cell_sharpes: list[float]) -> dict:
    """Deflated Sharpe on the registry's own trials (checks and comparison books included, as the
    registry counts them), on the grid alone, and on all trials of the programme."""
    own, own_sharpes = registry.own_trials(CANDIDATE), registry.own_trial_sharpes(CANDIDATE)
    every, total = registry.trial_sharpes(), registry.count_trials()
    out = {"grid_only": stats.dsr(excess, trial_sharpes=cell_sharpes, n_trials=len(cell_sharpes))}
    if own and len(own_sharpes) > 1:
        out["own_registry"] = stats.dsr(excess, trial_sharpes=own_sharpes, n_trials=own)
    if total and len(every) > 1:
        out["programme"] = stats.dsr(excess, trial_sharpes=every, n_trials=total)
    return out


def write_stats(folder: Path, numbers: dict) -> None:
    _write_json(folder / "stats.json", numbers)
