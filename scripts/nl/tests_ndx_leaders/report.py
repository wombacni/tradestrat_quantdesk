"""Probes, runs, saved paths and statistics of ndx_leaders on a US member panel, shared by
run_dev.py, run_locked.py and run_replication.py so that every stage produces the same numbers.

Books (registry hypothesis id):
    board        H1                  the rule; one engine run per fill session (1, 6, 11, 16).
                                     Form single_date = session 1; form four_tranche = the mean
                                     of the four runs; headline = the mean of the two forms
    plain        C3_plain            P(d-21)/P(d-252) - 1, ten names, no band; the same forms
    index        C1_index            the index fund, bought on the first fill day
    index_beta   C2_index_at_beta    the fund at a fixed exposure, reset on session 1
    parent       C4_parent           the frozen five-name book (config/paper.yaml)
    equal        C5_equal_weight     all eligible names, reset on session 1
    shown        C6_shown_fund       SPMO from its first price, shown only
    *_d0         ..._delisting_0     board and plain with 0% for a held series that ends
"""

from __future__ import annotations

import json
import subprocess
import sys
import traceback
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from bench import confirm, engine, probes, registry, stats, tier, validate

from quantdesk.validation import json_safe

from . import data, rule

CANDIDATE = "ndx_leaders"
ROOT = Path(__file__).resolve().parents[3]
N_BOOT = 5000
SEED = 0
FROZEN_CODE = ("scripts/nl/tests_ndx_leaders", "config/research/ndx_leaders.yaml",
               "scripts/nl/bench", "scripts/nl/tests_mom_div/stockpanel.py",
               "scripts/nl/tests_mom_div/nyse_calendar.py",
               "scripts/nl/tests_mom_div/price_corrections.yaml")
SESSIONS = tuple(rule.FORMS["four_tranche"])
FORM_CELLS = [{"form": "single_date"}, {"form": "four_tranche"}]
DELISTING = {"*": float(rule.CONFIG["delisting"]["headline"])}
DELISTING_BESIDE = {"*": float(rule.CONFIG["delisting"]["beside"])}
INDEX_BPS = float(rule.CONFIG["comparisons"]["index_bps"])


@dataclass(frozen=True)
class Spec:
    """One US data set: its index fund, the first fill day, and which books exist on it."""

    name: str
    bench: str
    first_fill: str
    parent: bool = False
    shown: str | None = None
    subperiods: tuple = ()


def spec_of(name: str) -> Spec:
    one = data.SETS[name]
    ndx = one["index"] == "ndx100"
    return Spec(name, one["bench"], one["first_fill"], parent=ndx,
                shown=data.SHOWN if name == "ndx" else None,
                subperiods=tuple(tuple(p) for p in one.get("subperiods", ())))


# ----------------------------------------------------------------------------- places, files
def results_dir() -> Path:
    return registry.research_dir() / "results" / CANDIDATE


def private_dir() -> Path:
    """Daily paths: in the store of the main checkout, never in git."""
    return data.store_dir() / "nl_results" / CANDIDATE


def rounded(obj, digits: int = 6):
    if isinstance(obj, dict):
        return {k: rounded(v, digits) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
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


def costs_of(pre_costs: dict, spec: Spec, funds: bool = False) -> engine.Costs:
    """The pre-registered cost of the stock books; ``funds``: for the books that hold the index
    fund or the shown fund, which pay 2 bp."""
    bps: float | dict = float(pre_costs["bps"])
    if funds:
        bps = {"*": bps, spec.bench: INDEX_BPS}
        if spec.shown:
            bps[spec.shown] = INDEX_BPS
    return engine.Costs(bps=bps, borrow_bps=float(pre_costs.get("borrow_bps", 50.0)),
                        financing_spread=float(pre_costs.get("financing_spread", 0.025)))


# ---------------------------------------------------------------------------------- probes
def probe_signals(spec: Spec) -> list[tuple]:
    """``(book, parameters)`` of every signal that reads prices, and of the calendar-only ones."""
    base = {"first_fill": spec.first_fill, "bench": spec.bench}
    out = [(kind, {**base, "book_kind": kind, "session": s})
           for kind in ("board", "plain") for s in SESSIONS]
    out.append(("equal", {**base, "book_kind": "equal"}))
    if spec.parent:
        out.append(("parent", {**base, "book_kind": "parent"}))
    out.append(("index", {**base, "book_kind": "index", "exposure": 1.3}))
    return out


def probe_all(panel, spec: Spec, cuts: int = 12, books: tuple | None = None) -> list[dict]:
    """The look-ahead probe on every book. Weights only, no performance."""
    out = []
    for name, params in probe_signals(spec):
        if books is not None and name not in books:
            continue
        got = probes.lookahead(rule.signal, panel, params, cuts=cuts, seed=SEED)
        calendar = name == "index"      # fixed numbers on calendar dates: no price moves them
        shown = {k: v for k, v in params.items() if k in ("book_kind", "session")}
        out.append({"book": name, "params": shown, "passed": got.passed, "reacts": got.reacts,
                    "calendar_only": calendar, "ok": bool(got.passed and (got.reacts or calendar)),
                    "message": got.message(), "warnings": got.warnings, "errors": got.errors,
                    "reacts_to": got.reacts_to, "cuts": len(got.cuts)})
    return out


def probe_summary(rows: list[dict]) -> dict:
    return {"signals": len(rows), "all_ok": all(r["ok"] for r in rows),
            "passed": sum(r["passed"] for r in rows),
            "react_to_prices": sorted({r["book"] for r in rows if r["reacts"]}),
            "calendar_only": sorted({r["book"] for r in rows if r["calendar_only"]}),
            "warnings": sorted({w for r in rows for w in r["warnings"]}),
            "errors": sum(len(r["errors"]) for r in rows)}


# ------------------------------------------------------------------------------------ runs
@dataclass
class Forms:
    """One book in its two forms: ``sessions`` (fill session -> engine result), the grid of the
    two forms (``grid.average`` is their mean) and the decisions of the session-1 run."""

    sessions: dict
    grid: engine.GridResult
    decisions: dict

    @property
    def single(self):
        return self.grid.results[0]

    @property
    def four(self):
        return self.grid.results[1]

    @property
    def average(self):
        return self.grid.average


def _register(panel, info, result, note: str) -> None:
    """A registry row for a path that is the mean of engine runs (nothing on made-up panels)."""
    if info is not None and engine.check_run(panel, info, True):
        x = result.daily["excess"]
        engine.register_run(info, panel.dataset, x.index, x.to_numpy(), panel.ppy, note)


def run_forms(panel, market, spec: Spec, *, kind: str, costs: engine.Costs, cash: str,
              make_info, purpose: str, delisting: dict, label: str = "") -> Forms:
    """The four engine runs of one book and its two forms."""
    hypothesis = ("H1" if kind == "board" else "C3_plain") + label
    more = {} if kind == "board" else {"book": "plain_12_1"}
    sessions, decisions = {}, {}
    for s in SESSIONS:
        weights, notes = rule.book(market, s, spec.first_fill, kind=kind)
        form = "single_date" if s == 1 else "four_tranche"
        info = make_info(hypothesis, {"form": form, "fill_session": s, **more}, purpose)
        sessions[s] = engine.run_weights(panel, weights, costs, cash=cash, info=info, lag=1,
                                         missing="hold", delisting=delisting)
        decisions[s] = notes
    four_info = make_info(hypothesis, {"form": "four_tranche", **more}, purpose,
                          "mean of the four sub-accounts")
    four = engine.collect([{"fill_session": s} for s in SESSIONS],
                          [sessions[s] for s in SESSIONS], four_info).average
    _register(panel, four_info, four, "mean of the four sub-accounts (sessions 1, 6, 11, 16)")
    whole = make_info(hypothesis, {"grid": {"form": [c["form"] for c in FORM_CELLS]}, **more},
                      purpose, "mean of the two forms")
    grid = engine.collect(FORM_CELLS, [sessions[1], four], whole)
    _register(panel, whole, grid.average, "mean of the two forms")
    return Forms(sessions, grid, decisions)


def hold_from_first_price(market: rule.Market, panel, name: str, first_fill) -> pd.DataFrame:
    """100% in ``name`` from the first session-1 decision on which it has a price."""
    column = int(panel.prices.columns.get_loc(name))
    has = panel.prices[name].notna().to_numpy()
    rows = [i for i in rule.schedule(market.days, 1, market.next_session, first_fill) if has[i]]
    return rule.frame_of(market, [(rows[0], {column: 1.0})] if rows else [])


def run_books(panel, spec: Spec, *, pre_costs: dict, cash: str, team: str, purpose: str,
              other_purpose: str, betas: dict | None = None, on_result=None,
              beside: bool = True) -> dict:
    """Every book through the engine; a real panel writes one registry row per run.

    ``purpose``: of the board's rows; ``other_purpose``: of the comparison rows. ``betas``:
    {label: exposure} of the index-at-beta rows (None: none yet; :func:`add_index_at_beta`)."""
    whole = {"grid": {"form": [c["form"] for c in FORM_CELLS]}}

    def make_info(hypothesis: str, params: dict, kind: str, note: str = ""):
        if panel.kind == "synthetic":
            return None
        return engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id=hypothesis,
                              purpose=kind, params=params, note=note)

    def done(name: str, result):
        out[name] = result
        if on_result is not None:
            on_result(name, result)

    out: dict = {}
    market = rule.market_of(panel, spec.bench)
    costs = costs_of(pre_costs, spec)
    run = dict(costs=costs, cash=cash, lag=1, missing="hold", delisting=DELISTING)
    fund = {**run, "costs": costs_of(pre_costs, spec, funds=True)}
    done("board", run_forms(panel, market, spec, kind="board", costs=costs, cash=cash,
                            make_info=make_info, purpose=purpose, delisting=DELISTING))
    done("plain", run_forms(panel, market, spec, kind="plain", costs=costs, cash=cash,
                            make_info=make_info, purpose=other_purpose, delisting=DELISTING))
    done("index", engine.run_weights(
        panel, rule.index_weights(market, spec.first_fill), **fund,
        info=make_info("C1_index", {"book": spec.bench, **whole}, other_purpose)))
    done("equal", engine.run_weights(
        panel, rule.equal_weights(market, spec.first_fill), **run,
        info=make_info("C5_equal_weight", {"book": "equal_weight", **whole}, other_purpose)))
    if spec.parent:
        done("parent", engine.run_weights(
            panel, rule.parent_weights(market, spec.first_fill), **run,
            info=make_info("C4_parent", {"book": "mom_rot_ndx100_v1", **whole}, other_purpose)))
    if spec.shown and spec.shown in panel.prices.columns:
        frame = hold_from_first_price(market, panel, spec.shown, spec.first_fill)
        if len(frame):
            done("shown", engine.run_weights(
                panel, frame, **fund,
                info=make_info("C6_shown_fund", {"book": spec.shown, **whole}, other_purpose,
                               "in T-bills before its first price")))
    ended = sum(r.diagnostics.get("n_delistings", 0)
                for book in ("board", "plain") for r in out[book].sessions.values())
    out["series_ended_while_held"] = int(ended)
    if beside and ended:
        for kind in ("board", "plain"):
            done(f"{kind}_d0", run_forms(
                panel, market, spec, kind=kind, costs=costs, cash=cash, make_info=make_info,
                purpose=other_purpose, delisting=DELISTING_BESIDE, label="_delisting_0"))
    for label, exposure in (betas or {}).items():
        add_index_at_beta(out, panel, spec, label, exposure, pre_costs=pre_costs, cash=cash,
                          team=team, purpose=other_purpose, on_result=on_result)
    return out


def add_index_at_beta(out: dict, panel, spec: Spec, label: str, exposure: float, *,
                      pre_costs: dict, cash: str, team: str, purpose: str,
                      on_result=None) -> None:
    """Comparison 2: the index fund at ``exposure`` (the headline's beta), the rest in T-bills,
    above 1 financed; reset on session 1."""
    market = rule.market_of(panel, spec.bench)
    info = None if panel.kind == "synthetic" else engine.RunInfo(
        team=team, candidate=CANDIDATE, hypothesis_id="C2_index_at_beta", purpose=purpose,
        params={"book": f"{spec.bench}_at_beta", "beta": round(float(exposure), 6),
                "beta_from": label, "grid": {"form": [c["form"] for c in FORM_CELLS]}})
    name = f"index_beta_{label}"
    out[name] = engine.run_weights(
        panel, rule.index_weights(market, spec.first_fill, float(exposure)),
        costs_of(pre_costs, spec, funds=True), cash=cash, info=info, lag=1, missing="hold",
        delisting=DELISTING)
    if on_result is not None:
        on_result(name, out[name])


def save_paths(folder: Path, label: str, name: str, result) -> None:
    """Daily columns, held weights and decisions of one book as parquet (never committed)."""
    folder.mkdir(parents=True, exist_ok=True)
    if isinstance(result, Forms):
        paths = {f"session_{s}": r for s, r in result.sessions.items()}
        paths |= {"single_date": result.single, "four_tranche": result.four,
                  "average": result.average}
        pd.concat({k: r.held for k, r in paths.items() if k in ("single_date", "four_tranche")},
                  axis=1).to_parquet(folder / f"{label}_{name}_held.parquet")
        pd.concat(result.decisions, names=["session"]).to_parquet(
            folder / f"{label}_{name}_decisions.parquet")
    elif isinstance(result, engine.Result):
        paths = {name: result}
    else:
        return
    pd.concat({k: r.daily for k, r in paths.items()}, axis=1).to_parquet(
        folder / f"{label}_{name}_daily.parquet")


# ------------------------------------------------------------------------------- statistics
def cagr(returns: pd.Series, ppy: int) -> float:
    """Compound return a year of a path of simple returns."""
    return float(np.prod(1.0 + returns.to_numpy()) ** (ppy / len(returns)) - 1.0)


def invested(daily: pd.DataFrame) -> pd.DataFrame:
    """``daily`` from the first day a position is held."""
    held = (daily["exposure"] > 0).to_numpy()
    if not held.any():
        raise ValueError("the book never holds a position")
    return daily.iloc[int(np.argmax(held)):]


def path_block(daily: pd.DataFrame, ppy: int) -> dict:
    """Excess Sharpe with its bootstrap interval, compound returns, largest loss, turnover."""
    x = daily["excess"]
    boot = stats.bootstrap_sharpe(x, n_boot=N_BOOT, seed=SEED, ppy=ppy)
    fall = stats.drawdown(daily["net"])
    return {
        "sharpe": boot["sharpe"], "lo": boot["lo"], "hi": boot["hi"], "block": boot["block"],
        "sharpe_double_cost": stats.sharpe(daily["excess_2x"], ppy)["sharpe"],
        "cagr": cagr(daily["net"], ppy), "cagr_double_cost": cagr(daily["net_2x"], ppy),
        "mean_excess_a_year": float(x.mean() * ppy),
        "volatility": float(x.std(ddof=1) * np.sqrt(ppy)),
        "largest_loss": fall["depth"], "peak": fall["peak"], "trough": fall["trough"],
        "recovery": fall["recovery"],
        "longest_under_water_days": fall["longest_underwater_days"],
        "turnover_a_year": float(daily["turnover"].mean() * ppy),
        "cost_a_year": float(daily["cost"].mean() * ppy),
        "mean_exposure": float(daily["exposure"].mean()),
        "first": daily.index[0], "last": daily.index[-1], "n": len(daily),
    }


def mean_interval(x: pd.Series, ppy: int, block: float | None = None) -> dict:
    """Mean of a daily series a year with a stationary block bootstrap interval (95%)."""
    v = x.to_numpy(dtype=float)
    used = stats.block_length(v)["block"] if block is None else float(block)
    rng = np.random.default_rng(SEED)
    starts, lengths = stats.draw_blocks(len(v), N_BOOT, used, rng)
    total = np.concatenate([[0.0], np.cumsum(np.concatenate([v, v]))])
    sums = (total.take(starts + lengths) - total.take(starts)).sum(axis=1)
    draws = sums / len(v) * ppy
    lo, hi = np.quantile(draws, [0.025, 0.975])
    return {"mean_a_year": float(v.mean() * ppy), "lo": float(lo), "hi": float(hi),
            "share_of_draws_not_above_zero": float((draws <= 0).mean()), "block": used,
            "t": stats.mean_t(x, ppy=ppy)["t"], "n": len(v)}


def versus(y: pd.DataFrame, x: pd.DataFrame, name: str, ppy: int) -> dict:
    """``y`` against ``x`` on the same days: paired Sharpe difference (bootstrap), the daily
    return difference at base and double cost with its interval, alpha and beta of y on x."""
    if not y.index.equals(x.index):
        raise ValueError("the two paths cover different days")
    gap = stats.bootstrap_sharpe_diff(y["excess"], x["excess"], n_boot=N_BOOT, seed=SEED, ppy=ppy)
    spread = y["net"] - x["net"]
    fit = stats.newey_west_alpha(y["excess"], x["excess"].rename(name), ppy=ppy)
    return {
        "against": name,
        "sharpe_difference": gap["diff"], "lo": gap["lo"], "hi": gap["hi"],
        "cagr_difference": cagr(y["net"], ppy) - cagr(x["net"], ppy),
        "return_difference": mean_interval(spread, ppy),
        "return_difference_double_cost": mean_interval(y["net_2x"] - x["net_2x"], ppy),
        "tracking_error": float(spread.std(ddof=1) * np.sqrt(ppy)),
        "correlation": float(np.corrcoef(y["net"], x["net"])[0, 1]),
        "alpha_a_year": fit["alpha_ann"], "t_alpha": fit["t_alpha"], "p_alpha": fit["p_alpha"],
        "beta": fit["betas"][name], "r2": fit["r2"], "lags": fit["lags"],
    }


def factor_block(daily: pd.DataFrame, factors: pd.DataFrame | None, ppy: int) -> dict:
    """Newey-West alpha against the pre-registered factors, on the days that have them."""
    if factors is None or factors.empty:
        return {"error": "no factor data"}
    x = factors.reindex(daily.index).dropna()
    fit = stats.newey_west_alpha(daily["excess"].loc[x.index], x, ppy=ppy)
    return {"alpha_a_year": fit["alpha_ann"], "t_alpha": fit["t_alpha"], "p_alpha": fit["p_alpha"],
            "betas": fit["betas"], "r2": fit["r2"], "n": fit["n_obs"],
            "days_without_factors": int(len(daily) - len(x)), "last_factor_day": x.index[-1]}


def sessions_block(forms: Forms, ppy: int) -> dict:
    """Reading (d): the four sub-accounts, and their range."""
    rows = {}
    for s, result in forms.sessions.items():
        d = result.daily
        rows[str(s)] = {"sharpe": stats.sharpe(d["excess"], ppy)["sharpe"],
                        "cagr": cagr(d["net"], ppy),
                        "largest_loss": stats.drawdown(d["net"])["depth"],
                        "turnover_a_year": float(d["turnover"].mean() * ppy)}
    sharpe = [r["sharpe"] for r in rows.values()]
    growth = [r["cagr"] for r in rows.values()]
    return {"sessions": rows, "sharpe_range": [min(sharpe), max(sharpe)],
            "cagr_range": [min(growth), max(growth)],
            "sharpe_spread": max(sharpe) - min(sharpe), "cagr_spread": max(growth) - min(growth)}


def monthly_turnover(daily: pd.DataFrame) -> pd.Series:
    return daily["turnover"].groupby(daily.index.to_period("M")).sum()


def turnover_block(board: Forms, plain: Forms, ppy: int) -> dict:
    """Reading (a) and falsifier 1: turnover and cost a year of the headline against plain
    momentum in the same two forms; the paired monthly difference with a bootstrap interval."""
    out = {}
    for name, book in (("board", board), ("plain", plain)):
        out[name] = {form: {"turnover_a_year": float(r.daily["turnover"].mean() * ppy),
                            "cost_a_year": float(r.daily["cost"].mean() * ppy)}
                     for form, r in (("single_date", book.single), ("four_tranche", book.four),
                                     ("average", book.average))}
    gap = (monthly_turnover(board.average.daily) - monthly_turnover(plain.average.daily))
    rng = np.random.default_rng(SEED)
    values = gap.to_numpy()
    draws = rng.choice(values, size=(N_BOOT, len(values)), replace=True).mean(axis=1) * 12
    lo, hi = np.quantile(draws, [0.025, 0.975])
    out["monthly_difference"] = {"mean_a_year": float(values.mean() * 12), "lo": float(lo),
                                 "hi": float(hi), "months": len(values),
                                 "months_board_lower": int((values < 0).sum())}
    out["falsifier_turnover_not_lower"] = bool(
        not out["board"]["average"]["turnover_a_year"] < out["plain"]["average"]["turnover_a_year"])
    return out


def realised_betas(forms: Forms, index_daily: pd.DataFrame) -> pd.DataFrame:
    """Reading (b), per session-1 decision with a complete window: the forecast B and the
    realised R, the slope of the single-date form's daily net return on the index fund's over the
    126 sessions after the fill day."""
    daily = forms.single.daily
    y, x = daily["net"].to_numpy(), index_daily["net"].reindex(daily.index).to_numpy()
    span = int(rule.BETA["realised_sessions"])
    rows = []
    for day, note in forms.decisions[SESSIONS[0]].iterrows():
        if pd.isna(note["fill"]) or note["fill"] not in daily.index:
            continue                                     # filled before the window, or never
        fill = int(daily.index.get_loc(note["fill"]))    # row of F
        first, last = fill + 1, fill + span
        if last >= len(daily) or not np.isfinite(note["forecast_beta"]):
            continue
        xs, ys = x[first : last + 1], y[first : last + 1]
        xm = xs - xs.mean()
        rows.append({"date": day, "forecast": float(note["forecast_beta"]),
                     "realised": float(xm @ (ys - ys.mean()) / (xm @ xm))})
    return pd.DataFrame(rows, columns=["date", "forecast", "realised"]).set_index("date")


def beta_block(board: Forms, plain: Forms, index_daily: pd.DataFrame) -> dict:
    """Mean and mean absolute error of the forecast beta, the board against plain momentum; the
    paired difference of the absolute errors with a bootstrap in blocks of six decisions (the
    realised windows of 126 sessions overlap)."""
    tables = {"board": realised_betas(board, index_daily),
              "plain": realised_betas(plain, index_daily)}
    out = {}
    for name, t in tables.items():
        err = t["realised"] - t["forecast"]
        out[name] = {"decisions": len(t), "mean_forecast": float(t["forecast"].mean()),
                     "mean_realised": float(t["realised"].mean()),
                     "sd_realised": float(t["realised"].std(ddof=1)) if len(t) > 1 else None,
                     "mean_error": float(err.mean()),
                     "mean_absolute_error": float(err.abs().mean()),
                     "correlation": float(np.corrcoef(t["forecast"], t["realised"])[0, 1])
                     if len(t) > 2 else None}
    days = tables["board"].index.intersection(tables["plain"].index)
    gap = ((tables["board"].loc[days, "realised"] - tables["board"].loc[days, "forecast"]).abs()
           - (tables["plain"].loc[days, "realised"] - tables["plain"].loc[days, "forecast"]).abs()
           ).to_numpy()
    if len(gap) > 12:
        rng = np.random.default_rng(SEED)
        block = int(rule.BETA["block"]) // 21
        starts, lengths = stats.draw_blocks(len(gap), N_BOOT, block, rng)
        total = np.concatenate([[0.0], np.cumsum(np.concatenate([gap, gap]))])
        draws = (total.take(starts + lengths) - total.take(starts)).sum(axis=1) / len(gap)
        lo, hi = np.quantile(draws, [0.025, 0.975])
        out["absolute_error_board_minus_plain"] = {
            "mean": float(gap.mean()), "lo": float(lo), "hi": float(hi), "decisions": len(gap),
            "block_decisions": block}
    return out


def contribution_block(books: dict) -> dict:
    """Reading (c): share of the summed contributions that the five largest names supply."""
    out = {}
    for name, result in (("board", books["board"].average), ("plain", books["plain"].average),
                         ("parent", books.get("parent"))):
        if result is None:
            continue
        got = stats.top_names_share(result.contributions, 5)
        out[name] = {"top_share": got["top_share"],
                     "share_of_gross_gains": got["share_of_gross_gains"],
                     "names_with_a_contribution": int((result.contributions != 0).sum()),
                     "top_names": list(got["top_names"])}
    return out


def diagnostics_block(books: dict) -> dict:
    keys = ("n_missing_prices", "n_skipped_orders", "n_unfilled", "n_delistings")
    out = {}
    for name, book in books.items():
        results = list(book.sessions.values()) if isinstance(book, Forms) else [book]
        if not all(isinstance(r, engine.Result) for r in results):
            continue
        found = {k: int(sum(r.diagnostics.get(k, 0) for r in results)) for k in keys}
        ended = [d for r in results for d in r.diagnostics.get("delistings", [])]
        out[name] = {**found, "ended": sorted({(d["instrument"], d["date"]) for d in ended})}
    return out


def year_block(paths: dict[str, pd.DataFrame], ppy: int) -> dict:
    tables = {name: stats.year_table(d["excess"], d["rf"], ppy=ppy) for name, d in paths.items()}
    years = sorted({y for t in tables.values() for y in t})
    return {y: {name: t[y]["return"] for name, t in tables.items() if y in t} for y in years}


def attempt(out: dict, key: str, how) -> None:
    """A block that fails is recorded with its error; the others are still computed (a one-time
    read must not be lost to one statistic)."""
    try:
        out[key] = how()
    except Exception as exc:
        out[key] = {"error": f"{type(exc).__name__}: {exc}"}
        out["errors"].append(key)
        print(f"STATISTIC {key} FAILED:\n{traceback.format_exc()}", file=sys.stderr)


def headline_beta(books: dict, spec: Spec, ppy: int) -> float:
    """The slope of the headline's daily excess return on the index fund's."""
    y, x = books["board"].average.daily, books["index"].daily
    return float(stats.newey_west_alpha(y["excess"], x["excess"].rename(spec.bench),
                                        ppy=ppy)["betas"][spec.bench])


def statistics(books: dict, spec: Spec, *, ppy: int, factors: pd.DataFrame | None = None,
               pre=None) -> dict:
    """All numbers of one evaluation window. ``pre``: the pre-registration, where the tier inputs
    of the bench are wanted (development)."""
    board, plain = books["board"], books["plain"]
    head, index = board.average.daily, books["index"].daily
    out: dict = {"set": spec.name, "window": [head.index[0], head.index[-1]], "n": len(head),
                 "ppy": ppy, "settings": board.single.diagnostics["settings"], "errors": []}
    attempt(out, "headline", lambda: path_block(head, ppy))
    attempt(out, "forms", lambda: {"single_date": path_block(board.single.daily, ppy),
                                   "four_tranche": path_block(board.four.daily, ppy)})
    attempt(out, "index", lambda: {"name": spec.bench, **path_block(index, ppy)})
    attempt(out, "headline_against_index", lambda: versus(head, index, spec.bench, ppy))
    attempt(out, "alpha_factors", lambda: factor_block(head, factors, ppy))
    attempt(out, "plain", lambda: {"average": path_block(plain.average.daily, ppy),
                                   "single_date": path_block(plain.single.daily, ppy),
                                   "four_tranche": path_block(plain.four.daily, ppy)})
    attempt(out, "headline_against_plain",
            lambda: versus(head, plain.average.daily, "plain_12_1", ppy))
    for name in ("equal", "parent"):
        if name in books:
            attempt(out, name, lambda n=name: path_block(books[n].daily, ppy))
            attempt(out, f"headline_against_{name}",
                    lambda n=name: versus(head, books[n].daily, n, ppy))
    for name in [k for k in books if k.startswith("index_beta_")]:
        attempt(out, name, lambda n=name: {
            "exposure": float(books[n].info.params["beta"]) if books[n].info else None,
            **path_block(books[n].daily, ppy)})
        attempt(out, f"headline_against_{name}",
                lambda n=name: versus(head, books[n].daily, n, ppy))
    if "shown" in books:
        def late():
            own = invested(books["shown"].daily)
            same = {"headline": head.loc[own.index], "index": index.loc[own.index]}
            return {**path_block(own, ppy),
                    "same_days": {k: {"sharpe": stats.sharpe(d["excess"], ppy)["sharpe"],
                                      "cagr": cagr(d["net"], ppy)} for k, d in same.items()}}
        attempt(out, "shown", late)
    attempt(out, "turnover", lambda: turnover_block(board, plain, ppy))
    attempt(out, "beta_forecast", lambda: beta_block(board, plain, index))
    attempt(out, "top_five", lambda: contribution_block(books))
    attempt(out, "tranches", lambda: {"board": sessions_block(board, ppy),
                                      "plain": sessions_block(plain, ppy)})
    attempt(out, "beta_of_headline_on_index", lambda: headline_beta(books, spec, ppy))
    out["series_ended_while_held"] = books.get("series_ended_while_held", 0)
    for kind in ("board", "plain"):
        if f"{kind}_d0" in books:
            attempt(out, f"{kind}_delisting_0",
                    lambda k=kind: path_block(books[f"{k}_d0"].average.daily, ppy))
    paths = {"headline": head, "single_date": board.single.daily,
             "four_tranche": board.four.daily, "plain": plain.average.daily, "index": index}
    paths |= {n: books[n].daily for n in ("equal", "parent") if n in books}
    attempt(out, "years", lambda: year_block(paths, ppy))
    if spec.subperiods:
        attempt(out, "subperiods", lambda: {
            name: stats.subperiod_table(d["excess"], boundaries=[p[0] for p in spec.subperiods[1:]],
                                        ppy=ppy)
            for name, d in (("headline", head), ("plain", plain.average.daily),
                            ("index", index))})
    attempt(out, "diagnostics", lambda: diagnostics_block(books))
    def eligible():
        notes = board.decisions[SESSIONS[0]]
        count = notes.loc[notes["fill"].isin(head.index), "eligible"]
        return {"min": int(count.min()), "median": float(count.median()),
                "max": int(count.max()), "decisions": int(len(count))}
    attempt(out, "eligible_names", eligible)
    if pre is not None:
        line = validate.headline(pre, board.grid)
        def tiers():
            inputs = tier.from_results(
                pre, line, board.grid, benchmark=index["net"], prior_confirmed=None,
                tradable_declared=None,
                factors=None if factors is None else factors.reindex(line.daily.index))
            checked = tier.check(inputs)
            out["tier_check_development_only"] = {
                "tier_so_far": checked["tier"], "failed": checked["failed"],
                "missing": checked["missing"], "max_tier": checked["max_tier"],
                "criteria": {str(n): {"passed": c["passed"], "sentence": c["sentence"]}
                             for n, c in checked["criteria"].items()}}
            return asdict(inputs)
        attempt(out, "tier_inputs", tiers)
        attempt(out, "confirmatory_p", lambda: confirm.confirmatory_p(
            pre, line, benchmark=index["net"]))
        attempt(out, "min_detectable_sharpe",
                lambda: stats.min_detectable_sharpe(head["excess"], ppy=ppy, seed=SEED))
    return out


def summary_lines(name: str, out: dict) -> str:
    """A short print of the headline figures."""
    lines = [f"--- {name}: {out['window'][0].date()} to {out['window'][1].date()}, {out['n']} "
             f"days; failed blocks: {out['errors']}"]

    def line(label: str, p: dict):
        if "error" not in p:
            lines.append(f"{label:22s} excess Sharpe {p['sharpe']:.3f} ({p['lo']:.3f} to "
                         f"{p['hi']:.3f}), compound {p['cagr']:.2%}, largest loss "
                         f"{p['largest_loss']:.1%}, turnover {p['turnover_a_year']:.2f}")
    line("headline", out["headline"])
    for form, p in out.get("forms", {}).items():
        if isinstance(p, dict):
            line(form, p)
    line("index", out["index"])
    if "error" not in out.get("plain", {"error": 1}):
        line("plain 12-1", out["plain"]["average"])
    for key in ("equal", "parent", *[k for k in out if k.startswith("index_beta_")]):
        if key in out and isinstance(out[key], dict):
            line(key, out[key])
    return "\n".join(lines)


# ------------------------------------------------------- made-up data (tests and --check runs)
def made_up_us(first: str = "2009-01-02", last: str = "2014-12-31", eval_start: str = "2011-03-01",
               names: int = 40, seed: int = 0):
    """``(panel, spec)`` with the shape of a US member panel: NYSE sessions, ``names`` stocks
    with a gap, a late start, an early end and a penny stock, the index fund, T-bill, factors."""
    from bench.panel import synthetic_panel
    from tests_mom_div import nyse_calendar

    days = nyse_calendar.planned_sessions(first, last)
    rng = np.random.default_rng(seed)
    market = rng.normal(0.0004, 0.01, len(days))
    own = rng.normal(0.0002, 0.015, (len(days), names))
    load = rng.uniform(0.6, 1.5, names)
    labels = [f"SYN{k:02d}" for k in range(names)]
    prices = pd.DataFrame(50.0 * np.exp(np.cumsum(market[:, None] * load + own, axis=0)),
                          index=days, columns=labels)
    prices.iloc[700:704, 3] = np.nan                    # a short gap
    prices.iloc[len(days) - 400 :, 5] = np.nan          # a series that ends
    prices.iloc[:300, 7] = np.nan                       # a late start
    member = pd.DataFrame(True, index=days, columns=labels)
    member.iloc[:800, 9] = False
    member.iloc[1000:, 11] = False
    raw = prices.copy()
    raw["SYN02"] = 3.0                                  # under the price floor
    prices["SYN_QQQ"] = 100.0 * np.exp(np.cumsum(market))
    factors = pd.DataFrame(rng.normal(0.0, 0.006, (len(days), len(data.FACTORS))), index=days,
                           columns=list(data.FACTORS))
    rf = pd.Series(0.00008, index=days)
    panel = synthetic_panel(prices, rf, extra={"member": member, "close_raw": raw,
                                               "factors": factors, "tbill": rf.rename("tbill")},
                            eval_start=eval_start)
    return panel, Spec("made_up", "SYN_QQQ", eval_start, parent=True)
