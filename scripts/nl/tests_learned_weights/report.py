"""Runs and numbers of learned_weights, shared by ``run_dev.py``, ``run_locked.py`` and
``run_replication.py``: the look-ahead probe, the readings in their pre-registered order, the
books through the bench engine (with their registry rows) and the made-up data of the tests.

The order is part of the rule: :func:`stop_reading` uses no return of a forecast or book and is
called first; only if it does not stop may :func:`readings` and :func:`run_books` be called.
"""

from __future__ import annotations

import json
import subprocess
from dataclasses import replace
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
from bench import engine, probes, registry, stats
from bench.panel import synthetic_panel
from tests_mom_div import nyse_calendar

from quantdesk.validation import json_safe

from . import data, rule

CANDIDATE = "learned_weights"
ROOT = Path(__file__).resolve().parents[3]
N_BOOT = int(rule.CONFIG["readings"]["bootstrap_draws"])
SEED = int(rule.CONFIG["readings"]["seed"])
STOP = rule.CONFIG["stop"]
DELISTING = rule.CONFIG["delisting"]
FROZEN_CODE = ("scripts/nl/tests_learned_weights", "config/research/learned_weights.yaml",
               "scripts/nl/bench", "scripts/nl/tests_ndx_leaders/stock_join.py",
               "scripts/nl/tests_ndx_leaders/intl_loader.py",
               "config/research/ndx_leaders.yaml", "scripts/nl/tests_mom_div/stockpanel.py",
               "scripts/nl/tests_mom_div/nyse_calendar.py", "quantdesk/risk_metrics.py")
COMPARISONS = {rule.COMPOSITE: "C1_composite", rule.MOM_ONLY: "C2_mom_alone",
               rule.EQUAL: "C3_equal_weight", rule.INDEX: "C4_index_fund"}
MADE_UP_BENCH = "SYNSPY"


# ----------------------------------------------------------------------------- places, files
def results_dir() -> Path:
    return registry.research_dir() / "results" / CANDIDATE


def private_dir() -> Path:
    """Daily paths: in the store of the main checkout, never in git."""
    return data.store_dir() / "nl_results" / CANDIDATE


def rounded(obj, digits: int = 6):
    if isinstance(obj, dict):
        return {k: rounded(v, digits) for k, v in obj.items()}
    if isinstance(obj, list):
        return [rounded(v, digits) for v in obj]
    return round(obj, digits) if isinstance(obj, float) else obj


def write_json(path: Path, obj, overwrite: bool = False) -> None:
    if path.exists() and not overwrite:
        raise FileExistsError(f"{path} exists: results are not overwritten")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rounded(json_safe(obj)), indent=1) + "\n")


def code_state() -> dict:
    """The commit and any uncommitted change in the frozen code."""
    def git(*args):
        done = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)
        if done.returncode != 0:
            raise RuntimeError(f"git {' '.join(args)}: {done.stderr.strip()}")
        return done.stdout.strip()
    return {"commit": git("rev-parse", "HEAD"),
            "uncommitted": git("status", "--porcelain", "--", *FROZEN_CODE).splitlines()}


def priors_of(pre) -> tuple:
    return tuple(pre.grid["prior_months"])


def day_text(day) -> str:
    return pd.Timestamp(day).strftime("%Y-%m-%d")


# ------------------------------------------------------------------------------- the probe
def probe(panel, priors, bench: str = rule.BENCH, cuts: int = 8) -> dict:
    """The look-ahead probe on all seven books at once (features, fits, forecasts and lists pass
    through it): changing data after a cut must leave every weights row up to the cut."""
    signal = partial(rule.probe_signal, priors=tuple(priors), bench=bench)
    got = probes.lookahead(signal, panel, {}, cuts=cuts)
    return {"ok": bool(got.ok), "passed": bool(got.passed), "reacts": bool(got.reacts),
            "message": got.message(), "cuts": got.cuts, "differences": got.differences,
            "errors": got.errors, "reacts_to": got.reacts_to, "not_probed": got.not_probed,
            "warnings": got.warnings}


# ------------------------------------------------------------------------- reading 1: the stop
def months_of(panel, market, scored, fill_rows=None) -> np.ndarray:
    """Which months belong to the panel's period: those whose realised return ends inside it."""
    ends = rule.return_days(market, scored, fill_rows)
    return np.array([day is not None and panel.eval_start <= day <= panel.eval_end
                     for day in ends], dtype=bool)


def stop_reading(panel, model: dict, priors) -> dict:
    """The first falsifier. Uses the forecasts only: the mean over the period's months of the
    cross-sectional rank correlation between each cell's forecast and the composite. It stops if
    the least-shrunk cell (60 months) is above the limit."""
    market, scored = model["market"], model["scored"]
    table = rule.forecast_correlations(market, scored, priors)
    table = table[months_of(panel, market, scored)]
    means = table.mean()
    cell = rule.cell_name(STOP["cell"])
    return {
        "months": int(len(table)),
        "first_month_end": day_text(table.index[0]) if len(table) else None,
        "last_month_end": day_text(table.index[-1]) if len(table) else None,
        "mean_rank_correlation_with_composite": {k: float(v) for k, v in means.items()},
        "lowest_month": {k: float(v) for k, v in table.min().items()},
        "by_year": {str(y): {k: float(v) for k, v in g.mean().items()}
                    for y, g in table.groupby(table.index.year)},
        "deciding_cell": cell, "limit": float(STOP["limit"]),
        "stop": bool(means[cell] > float(STOP["limit"])),
    }


def weights_block(model: dict, priors) -> dict:
    """Reading 3: the weights of every refit. ``share``: scaled to sum 1."""
    out = {"features": list(rule.NAMES), "fits": [], "by_prior": {}}
    for f in model["fits"]:
        out["fits"].append({"date": day_text(f["date"]), "training_months": int(f["months"]),
                            "b0": float(f["b0"]), "fallback_equal_weights": bool(f["fallback"]),
                            "mean_rank_correlation_of_feature_with_target":
                                f["mean_rank_correlation"]})
    for m in priors:
        raw = np.array([f["weights"][m] for f in model["fits"]], dtype=float)
        if not len(raw):
            continue
        total = raw.sum(axis=1, keepdims=True)
        share = np.where(total > 0, raw / np.where(total > 0, total, 1.0), np.nan)
        change = np.abs(np.diff(share, axis=0)) if len(share) > 1 else np.zeros((0, rule.K))
        out["by_prior"][str(m)] = {
            "share_by_fit": {day_text(f["date"]): dict(zip(rule.NAMES, row.tolist(), strict=True))
                             for f, row in zip(model["fits"], share, strict=True)},
            "raw_by_fit": {day_text(f["date"]): dict(zip(rule.NAMES, row.tolist(), strict=True))
                           for f, row in zip(model["fits"], raw, strict=True)},
            "share_mean": dict(zip(rule.NAMES, np.nanmean(share, axis=0).tolist(), strict=True)),
            "share_min": dict(zip(rule.NAMES, np.nanmin(share, axis=0).tolist(), strict=True)),
            "share_max": dict(zip(rule.NAMES, np.nanmax(share, axis=0).tolist(), strict=True)),
            "mean_absolute_yearly_change": dict(zip(
                rule.NAMES, (np.nanmean(change, axis=0) if len(change) else np.zeros(rule.K)
                             ).tolist(), strict=True)),
            "largest_yearly_change": float(np.nanmax(change)) if change.size else 0.0,
            "fits_with_a_zero_weight": dict(zip(rule.NAMES, (raw == 0).sum(axis=0).tolist(),
                                                strict=True)),
        }
    return out


# ------------------------------------------------------------------- readings 2 and 4: ranks
def mean_block(x: pd.Series) -> dict:
    """Mean of a monthly series with its Newey-West t and a stationary-bootstrap interval."""
    x = x.dropna()
    if len(x) < 12 or np.ptp(x.to_numpy()) == 0:
        return {"mean": float(x.mean()) if len(x) else None, "t": None, "n": int(len(x))}
    fit = stats.mean_t(x, ppy=12)
    block = stats.block_length(x)["block"]
    rng = np.random.default_rng(SEED)
    starts, lengths = stats.draw_blocks(len(x), N_BOOT, block, rng)
    draws = x.to_numpy()[stats.blocks_to_indices(starts, lengths, len(x))].mean(axis=1)
    lo, hi = np.quantile(draws, [0.025, 0.975])
    return {"mean": fit["mean"], "t": fit["t"], "p": fit["p"], "lags": fit["lags"],
            "n": fit["n_obs"], "lo": float(lo), "hi": float(hi), "block": float(block),
            "spread_monthly": float(x.std(ddof=1)),
            "share_of_draws_not_above_zero": float((draws <= 0).mean())}


def rank_block(table: pd.DataFrame, priors) -> dict:
    """Readings 2 and 4 from the monthly rank correlations of one period."""
    cells = [rule.cell_name(m) for m in priors]
    out = {"months": int(len(table)),
           "first_return_end": day_text(table.index[0]) if len(table) else None,
           "last_return_end": day_text(table.index[-1]) if len(table) else None,
           "stocks_per_month_median": float(table["n"].median()) if len(table) else None}
    if len(table) < 12:
        return out | {"error": "fewer than 12 months"}
    for name in ("learned", rule.COMPOSITE, rule.MOM_ONLY, *cells):
        out[name] = mean_block(table[name])
    out["learned_minus_composite"] = mean_block(table["learned"] - table[rule.COMPOSITE])
    out["cells_minus_composite"] = {c: mean_block(table[c] - table[rule.COMPOSITE])
                                    for c in cells}
    out["after_momentum"] = {
        "learned": mean_block(table["learned_ex_mom"]),
        rule.COMPOSITE: mean_block(table[f"{rule.COMPOSITE}_ex_mom"]),
        "learned_minus_composite": mean_block(table["learned_ex_mom"]
                                              - table[f"{rule.COMPOSITE}_ex_mom"]),
    }
    out["correlation_of_the_two_monthly_series"] = float(
        np.corrcoef(table["learned"], table[rule.COMPOSITE])[0, 1])
    return out


def rank_table(panel, model: dict, priors) -> pd.DataFrame:
    """The monthly rank correlations of the panel's period (reading 2 and 4; uses returns)."""
    market, scored = model["market"], model["scored"]
    table = rule.rank_correlations(scored, rule.realised_returns(market, scored), priors)
    return table[(table.index >= panel.eval_start) & (table.index <= panel.eval_end)]


# -------------------------------------------------------------------------------- the books
def run_books(panel, books: dict[str, pd.DataFrame], pre, *, team: str, purpose: str,
              other_purpose: str, costs: engine.Costs | None = None, delisting=None,
              note: str = "", on_result=None) -> dict:
    """Every book through the engine, one registry row each on real data: the three cells
    (``purpose``), the comparison rows (``other_purpose``). Returns the results by name and the
    grid of the cells (``grid``: its ``average`` is the headline)."""
    priors = priors_of(pre)
    costs = costs or engine.Costs(**pre.costs)
    delisting = {"*": float(DELISTING["headline"])} if delisting is None else delisting
    real = panel.kind != "synthetic"
    run = partial(engine.run_weights, panel, costs=costs, cash=pre.cash, lag=pre.lag,
                  missing="hold", delisting=delisting, register=real)
    out, cells, results = {}, [], []
    for m in priors:
        name = rule.cell_name(m)
        info = engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id="H1",
                              purpose=purpose, params={"prior_months": m}, note=note)
        out[name] = run(books[name], info=info)
        cells.append({"prior_months": m})
        results.append(out[name])
        if on_result:
            on_result(name, out[name])
    whole = engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id="H1", purpose=purpose,
                           params={"grid": dict(pre.grid)}, note=note)
    out["grid"] = engine.collect(cells, results, whole)
    for name, hypothesis in COMPARISONS.items():
        if name not in books:
            continue
        info = engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id=hypothesis,
                              purpose=other_purpose, note=note,
                              params={"book": name, "grid": dict(pre.grid)})
        out[name] = run(books[name], info=info)
        if on_result:
            on_result(name, out[name])
    return out


def delisted_while_held(result) -> list:
    return list(result.diagnostics.get("delistings", []))


def run_beside(panel, books: dict[str, pd.DataFrame], pre, *, team: str, purpose: str,
               costs: engine.Costs | None = None, delisting=None, on_result=None):
    """The headline once more with the other delisting return (0%): one run on the average of the
    three cells' weights, one registry row."""
    priors = priors_of(pre)
    frames = [books[rule.cell_name(m)] for m in priors]
    mean = sum(frames) / len(frames)
    info = engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id="H1_delisting_beside",
                          purpose=purpose, note="a held series that ends returns 0% (beside)",
                          params={"grid": dict(pre.grid),
                                  "delisting": float(DELISTING["beside"])})
    got = engine.run_weights(
        panel, mean, costs or engine.Costs(**pre.costs), cash=pre.cash, lag=pre.lag,
        missing="hold", info=info, register=panel.kind != "synthetic",
        delisting={"*": float(DELISTING["beside"])} if delisting is None else delisting)
    if on_result:
        on_result("beside", got)
    return got


def save_paths(folder: Path, label: str, name: str, result) -> None:
    """Daily columns and held weights of one book as parquet (never in git)."""
    folder.mkdir(parents=True, exist_ok=True)
    result.daily.to_parquet(folder / f"{label}_{name}_daily.parquet")
    held = result.held.loc[:, (result.held != 0).any(axis=0)]
    held.to_parquet(folder / f"{label}_{name}_held.parquet")


# --------------------------------------------------------------- readings 5 and 6: the books
def cagr(returns: pd.Series, ppy: int) -> float:
    return float(np.prod(1.0 + returns.to_numpy()) ** (ppy / len(returns)) - 1.0)


def path_block(daily: pd.DataFrame, ppy: int) -> dict:
    """Excess Sharpe with its bootstrap interval, compound returns, largest loss, turnover."""
    x = daily["excess"]
    boot = stats.bootstrap_sharpe(x, n_boot=N_BOOT, seed=SEED, ppy=ppy)
    fall = stats.drawdown(daily["net"])
    trades = daily["turnover"]
    months = max(int((trades > 0).sum()), 1)
    return {
        "sharpe": boot["sharpe"], "lo": boot["lo"], "hi": boot["hi"], "block": boot["block"],
        "sharpe_double_cost": stats.sharpe(daily["excess_2x"], ppy)["sharpe"],
        "cagr": cagr(daily["net"], ppy), "cagr_double_cost": cagr(daily["net_2x"], ppy),
        "mean_excess_a_year": float(x.mean() * ppy),
        "volatility": float(x.std(ddof=1) * np.sqrt(ppy)),
        "largest_loss": fall["depth"], "peak": fall["peak"], "trough": fall["trough"],
        "turnover_one_way_per_fill": float(trades.sum() / 2.0 / months),
        "turnover_one_way_a_year": float(trades.sum() / 2.0 / len(daily) * ppy),
        "cost_a_year": float(daily["cost"].sum() / len(daily) * ppy),
        "mean_positions": float(daily["n_pos"].mean()),
        "first": day_text(daily.index[0]), "last": day_text(daily.index[-1]), "n": len(daily),
    }


def versus(y: pd.DataFrame, x: pd.DataFrame, name: str, ppy: int) -> dict:
    """``y`` against ``x`` on the same days: paired Sharpe difference (bootstrap), difference of
    the compound returns, Newey-West t of the mean return difference, alpha of y on x."""
    gap = stats.bootstrap_sharpe_diff(y["excess"], x["excess"], n_boot=N_BOOT, seed=SEED, ppy=ppy)
    spread = y["net"] - x["net"]
    mean = stats.mean_t(spread, ppy=ppy)
    fit = stats.newey_west_alpha(y["excess"], x["excess"].rename(name), ppy=ppy)
    return {
        "against": name,
        "sharpe_difference": gap["diff"], "lo": gap["lo"], "hi": gap["hi"],
        "share_of_draws_not_above": gap["p_le_zero"], "block": gap["block"],
        "cagr_difference": cagr(y["net"], ppy) - cagr(x["net"], ppy),
        "mean_return_difference_a_year": mean["mean_ann"], "t_mean_difference": mean["t"],
        "tracking_error": float(spread.std(ddof=1) * np.sqrt(ppy)),
        "correlation": float(np.corrcoef(y["net"], x["net"])[0, 1]),
        "alpha_a_year": fit["alpha_ann"], "t_alpha": fit["t_alpha"], "p_alpha": fit["p_alpha"],
        "beta": fit["betas"][name],
    }


def factor_block(daily: pd.DataFrame, factors: pd.DataFrame | None, ppy: int) -> dict:
    """Newey-West alpha against the pre-registered factors, on the days that have them."""
    if factors is None or factors.empty:
        return {"error": "no factor data"}
    x = factors.reindex(daily.index).dropna()
    fit = stats.newey_west_alpha(daily["excess"].loc[x.index], x, ppy=ppy)
    return {"alpha_a_year": fit["alpha_ann"], "t_alpha": fit["t_alpha"], "p_alpha": fit["p_alpha"],
            "betas": fit["betas"], "n": fit["n_obs"],
            "days_without_factors": int(len(daily) - len(x))}


def attempt(out: dict, key: str, how) -> None:
    """A number that fails must not lose the others (a spent read cannot be repeated)."""
    try:
        out[key] = how()
    except Exception as exc:
        out.setdefault("errors", {})[key] = f"{type(exc).__name__}: {exc}"


def book_block(ran: dict, ppy: int, factors: pd.DataFrame | None = None) -> dict:
    """Readings 5 and 6 from the engine results of :func:`run_books`."""
    out: dict = {"errors": {}}
    head = ran["grid"].average.daily
    attempt(out, "headline_grid_average", lambda: path_block(head, ppy))
    out["books"] = {}
    for name, got in ran.items():
        if name == "grid":
            continue
        attempt(out["books"], name, lambda got=got: path_block(got.daily, ppy))
    out["headline_against"] = {}
    for name in COMPARISONS:
        if name in ran:
            attempt(out["headline_against"], name,
                    lambda name=name: versus(head, ran[name].daily, name, ppy))
    attempt(out, "alpha_against_factors", lambda: factor_block(head, factors, ppy))
    attempt(out, "year_table", lambda: stats.year_table(head["net"], head["rf"], ppy))
    out["diagnostics"] = {name: {k: (len(v) if isinstance(v, list) else v)
                                 for k, v in got.diagnostics.items() if k != "settings"}
                          for name, got in ran.items() if name != "grid"}
    out["note"] = ("return rows: not decidable by this sample (87 to 350 years for an edge of the "
                   "size the literature suggests)")
    return out


def summary_lines(stage: str, out: dict) -> str:
    """A few lines for the terminal, in the order of the readings."""
    lines = [f"--- learned_weights, {stage} ---"]
    stop = out.get("stop_reading")
    if stop:
        text = ", ".join(f"{k} {v:.3f}"
                         for k, v in stop["mean_rank_correlation_with_composite"].items())
        lines.append(f"1 forecast correlation with the composite over {stop['months']} months: "
                     f"{text}; stop: {stop['stop']}")
    ranks = out.get("rank_correlations")
    if ranks and "learned_minus_composite" in ranks:
        gap = ranks["learned_minus_composite"]
        lines.append(f"2 rank correlation: learned {ranks['learned']['mean']:.4f}, composite "
                     f"{ranks[rule.COMPOSITE]['mean']:.4f}, difference {gap['mean']:.4f} "
                     f"(t {gap['t']:.2f}, {gap['lo']:.4f} to {gap['hi']:.4f})")
        after = ranks["after_momentum"]
        lines.append(f"4 after 12-1 momentum: learned {after['learned']['mean']:.4f} "
                     f"(t {after['learned']['t']:.2f}), composite "
                     f"{after[rule.COMPOSITE]['mean']:.4f}")
    books = out.get("books")
    if books and "headline_grid_average" in books:
        head = books["headline_grid_average"]
        lines.append(f"6 book (grid average): Sharpe {head['sharpe']:.2f} ({head['lo']:.2f} to "
                     f"{head['hi']:.2f}), CAGR {head['cagr']:.2%}, largest loss "
                     f"{head['largest_loss']:.1%}, one-way turnover a fill "
                     f"{head['turnover_one_way_per_fill']:.1%}")
        for name, gap in books.get("headline_against", {}).items():
            if isinstance(gap, dict) and "sharpe_difference" in gap:
                lines.append(f"  against {name}: Sharpe difference {gap['sharpe_difference']:.2f}"
                             f" ({gap['lo']:.2f} to {gap['hi']:.2f})")
    return "\n".join(lines)


# ------------------------------------------------------------------------- the foreign set
def table_from_json(weights: dict, priors) -> pd.DataFrame:
    """The fitted US weights (``weights_block``) as the table the forecasts read."""
    rows = {}
    for m in priors:
        for day, row in weights["by_prior"][str(m)]["raw_by_fit"].items():
            rows.setdefault(pd.Timestamp(day), {}).update(
                {(m, name): float(row[name]) for name in rule.NAMES})
    out = pd.DataFrame.from_dict(rows, orient="index").sort_index()
    out.columns = pd.MultiIndex.from_tuples(out.columns, names=["prior_months", "feature"])
    return out


def foreign_delisting(panel) -> dict:
    """The return of a held foreign series on the day after its last price: by the class of the
    data sheet's list of holes (rulings M1 and M2 of ``tech_momentum``), 30% loss where the list
    does not name the end."""
    classes = rule.FOREIGN["hole_returns"]
    out = {"*": float(classes["unknown"])}
    last = {name: panel.prices[name].last_valid_index() for name in panel.prices.columns}
    for hole in panel.extra["holes"].to_dict("records"):
        base = f"{hole['country']}{rule.SEP}{hole['ticker']}"
        for name, day in last.items():
            plain = name.removeprefix("SYN")              # made-up panels carry the prefix
            if (plain == base or plain.startswith(base + "#")) and day == hole["last_bar"]:
                out[name] = float(classes[hole["class"]])
    return out


def feature_signs(tables: dict) -> dict:
    """Each feature's own mean rank correlation abroad: pooled and per country."""
    out = {"pooled": {name: mean_block(tables["pooled_features"][name]) for name in rule.NAMES}}
    out["by_country"] = {code: {name: float(table[name].mean()) for name in rule.NAMES}
                         for code, table in tables["features"].items()}
    return out


# ------------------------------------------------------------------------------ made-up data
def made_up_us(first: str = "2000-01-03", last: str = "2011-12-30", n: int = 130, seed: int = 0,
               low_vol_premium: float = 0.0, eval_start: str = "2006-01-03"):
    """A synthetic US panel in the layout of ``data.fetch``: ``n`` stocks named SYN000.., the
    index fund SYNSPY, members that join late or leave, a few illiquid or cheap names, one series
    that ends early. ``low_vol_premium``: a planted daily drift per unit of volatility rank
    (calm stocks rise), for the tests of the fit."""
    days = nyse_calendar.planned_sessions(first, last)
    rng = np.random.default_rng(seed)
    market = rng.normal(0.0003, 0.010, len(days))
    beta = rng.uniform(0.5, 1.5, n)
    sigma = rng.uniform(0.008, 0.030, n)
    order = np.argsort(np.argsort(sigma)) / (n - 1)          # 0 = calmest
    drift = low_vol_premium * (0.5 - order)
    noise = rng.normal(0.0, 1.0, (len(days), n)) * sigma
    returns = drift + np.outer(market, beta) + noise
    names = [f"SYN{i:03d}" for i in range(n)]
    level = rng.uniform(20.0, 80.0, n) * np.cumprod(1.0 + returns, axis=0)
    prices = pd.DataFrame(level, index=days, columns=names)
    prices.iloc[: len(days) // 3, 5] = np.nan                # a late listing
    prices.iloc[-len(days) // 4 :, 6] = np.nan               # a series that ends
    member = pd.DataFrame(True, index=days, columns=names)
    member.iloc[: len(days) // 2, 7] = False                 # joins the index later
    member.iloc[-len(days) // 3 :, 8] = False                # leaves the index
    raw = prices.copy()
    raw[names[9]] = raw[names[9]] / raw[names[9]].iloc[0] * 3.0     # below 5 USD at the start
    dollar = pd.DataFrame(rng.uniform(3e7, 3e8, (len(days), n)), index=days, columns=names)
    dollar[names[10]] = 1e7                                  # too thin
    prices[MADE_UP_BENCH] = 100.0 * np.cumprod(1.0 + market)
    rf = pd.Series(0.00008, index=days)
    for table in (prices, member, raw, dollar):
        table.index.name = "date"
    return synthetic_panel(prices, rf, extra={"member": member, "close_raw": raw,
                                              "dollar_volume": dollar},
                           eval_start=eval_start)


def later_period(panel, eval_start: str):
    """The same made-up panel with a later first reported day (the locked period of a test)."""
    return replace(panel, eval_start=pd.Timestamp(eval_start), token=None)
