"""Probes, runs and statistics of state_switch, shared by run_dev.py, run_locked.py and
run_replication.py so that every stage produces the same numbers.

Books of one evaluation window (registry hypothesis id):
    cells           H1_1540 / H1_next_day  the switch, one cell per confirm_closes
    core            C1_index               the state index bought once and held
    momentum        C2_momentum            the momentum list alone (part one)
    reversal        C3_reversal            the reversal funds alone, every day (part two)
    filter          C4_filter              the list while ON, T-bills while OFF
    qqq_switch      C5_index_switch        the index while ON, the reversal funds while OFF
    mom_level       C6_momentum_level      the list at the switch's mean exposure (development)
    beta_level      C6_index_beta          the index at the switch's beta (development)
    *_own           C6_*_own               the same at this window's own values (locked period)
    next_day        C7_next_day            the switch in the next-day form (main set only)
    *_d0            C8_delisting_0         switch, filter, momentum with 0% for an ended series
"""

from __future__ import annotations

import subprocess
from dataclasses import asdict, replace
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
from bench import confirm, engine, intraday, probes, registry, stats, tier, validate
from tests_dip_overlay import report as base

from . import data, rule

CANDIDATE = data.ID
ROOT = Path(__file__).resolve().parents[3]
FROZEN_CODE = ("scripts/nl/tests_state_switch", "config/research/state_switch.yaml",
               "scripts/nl/bench", "scripts/nl/tests_dip_overlay",
               "config/research/dip_overlay.yaml", "scripts/nl/tests_ndx_leaders",
               "config/research/ndx_leaders.yaml", "scripts/nl/tests_mom_div/stockpanel.py",
               "scripts/nl/tests_mom_div/nyse_calendar.py",
               "scripts/nl/tests_mom_div/price_corrections.yaml")
DELISTING = {"*": float(rule.CONFIG["delisting"]["headline"])}
BESIDE = {"*": float(rule.CONFIG["delisting"]["beside"])}
LINE_TRIALS = int(rule.CONFIG["line_trials_before"])
WITHOUT = tuple(int(y) for y in rule.CONFIG["without_years"])
EXECUTION = {"1540": "intraday_1540", "next_day": None}

write_json, rounded, attempt, save_paths = base.write_json, base.rounded, base.attempt, \
    base.save_paths


def results_dir() -> Path:
    return registry.research_dir() / "results" / CANDIDATE


def private_dir() -> Path:
    """Daily paths: in the store of the main checkout, never in git."""
    return data.store_dir() / "nl_results" / CANDIDATE


def code_state() -> dict:
    def git(*args):
        done = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)
        if done.returncode != 0:
            raise RuntimeError(f"git {' '.join(args)}: {done.stderr.strip()}")
        return done.stdout.strip()
    return {"commit": git("rev-parse", "HEAD"),
            "uncommitted": git("status", "--porcelain", "--", *FROZEN_CODE).splitlines()}


def costs_of(pre_costs: dict, spec: rule.Spec) -> engine.Costs:
    """The pre-registered costs: the stock cost for the members (and the published decile), the
    fund cost for the index and the reversal funds."""
    table = pre_costs["bps"]
    bps = {"*": float(table["stocks"])}
    for name in (spec.state, *spec.names):
        bps[name] = float(table["SPY"] if name.endswith(("SPY", "GSPC")) else table["QQQ"])
    return engine.Costs(bps=bps, borrow_bps=float(pre_costs["borrow_bps"]),
                        financing_spread=float(pre_costs["financing_spread"]))


def key_of(cell: dict) -> str:
    return str(int(cell["confirm_closes"]))


# ---------------------------------------------------------------------------------- probes
def probe_all(panel, spec: rule.Spec, grid: dict, form: str, cuts: int = 24) -> list[dict]:
    """The look-ahead probe on every book that is run. Weights only, no performance. Books that
    read the 15:40 bars: ``intraday.probe``; the others: ``probes.lookahead`` on the daily data
    alone. ``hold`` and ``level`` hold fixed numbers on calendar dates and cannot react."""
    out = []
    cells = validate.grid_cells(grid)
    books = [("switch", form, c) for c in cells] + [("qqq_switch", form, c) for c in cells]
    books += [("reversal", form, {})]
    if form == "1540":
        books += [("switch", "next_day", c) for c in cells]
    books += [("filter", "next_day", c) for c in cells]
    books += [("momentum", "next_day", {}), ("hold", "next_day", {}),
              ("level", "next_day", {"level": 0.9})]
    daily = panel.with_prices(panel.prices.copy(),
                              {k: v.copy() for k, v in panel.extra.items()
                               if k not in ("bars", "closes")})
    for i, (book, one, params) in enumerate(books):
        signal = partial(rule.signal, book=book, form=one, spec=spec)
        if rule.lag_of(book, one) == 0:
            got = intraday.probe(signal, panel, params, closes=panel.extra["closes"],
                                 stamp="start", cuts=cuts, seed=i)
        else:
            got = probes.lookahead(signal, daily, params, cuts=max(cuts // 4, 3), seed=i)
        # fixed numbers on calendar dates (the published decile is always held)
        calendar = book in ("hold", "level") or (book == "momentum" and spec.winners is not None)
        out.append({"book": book, "form": one, "params": params, "passed": got.passed,
                    "reacts": got.reacts, "calendar_only": calendar,
                    "ok": bool(got.passed and (got.reacts or calendar)), "message": got.message(),
                    "warnings": got.warnings, "errors": got.errors[:5],
                    "n_errors": len(got.errors), "cuts": len(got.cuts)})
    return out


def probe_summary(rows: list[dict]) -> dict:
    return {"books": len(rows), "all_ok": all(r["ok"] for r in rows),
            "react": sorted({f"{r['book']}/{r['form']}" for r in rows if r["reacts"]}),
            "calendar_only": sorted({r["book"] for r in rows if r["calendar_only"]}),
            "warnings": sorted({w for r in rows for w in r["warnings"]}),
            "errors": sum(r["n_errors"] for r in rows)}


def intraday_ok(rows: list[dict]) -> bool:
    cells = [r for r in rows if r["book"] == "switch" and r["form"] == "1540"]
    return bool(cells) and all(r["ok"] for r in cells)


# ------------------------------------------------------------------------------------ runs
def exposure_of(daily: pd.DataFrame) -> float:
    """Mean start-of-day exposure over every day of the window, days in T-bills included."""
    return round(float(daily["exposure"].mean()), 6)


def run_books(panel, spec: rule.Spec, *, grid: dict, costs: engine.Costs, cash: str, form: str,
              team: str, purpose: str, other_purpose: str, frozen: dict | None = None,
              on_result=None) -> dict:
    """Every book of one evaluation window through the engine; a real panel writes one registry
    row per run. ``form``: the form of the books with the reversal. ``frozen``: {"exposure":
    {cell: level}, "beta": {cell: level}} of development, for the locked period."""
    synthetic = panel.kind == "synthetic"
    cells = validate.grid_cells(grid)
    out: dict = {"form": form, "spec": spec}

    def info(hypothesis: str, params: dict, kind: str):
        if synthetic:
            return None
        return engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id=hypothesis,
                              purpose=kind, params=params)

    def run(book, hypothesis, params, one_form=form, delisting=DELISTING, confirm_closes=1,
            level=1.0):
        lag = rule.lag_of(book, one_form)
        return engine.run_weights(
            panel, rule.weights(panel, spec, book, confirm=confirm_closes, form=one_form,
                                level=level),
            costs, cash=cash, lag=lag, execution=EXECUTION[one_form] if lag == 0 else None,
            missing="hold", delisting=delisting, info=info(hypothesis, params, other_purpose))

    def per_cell(book, hypothesis, one_form=form, delisting=DELISTING, levels=None, **more):
        return [run(book, hypothesis, {**c, "book": book, "form": one_form, **more,
                                       **({} if levels is None else {"level": levels[key_of(c)]})},
                    one_form, delisting, c["confirm_closes"],
                    1.0 if levels is None else levels[key_of(c)]) for c in cells]

    def done(name, result):
        out[name] = result
        if on_result is not None:
            on_result(name, result)

    lag = rule.lag_of("switch", form)
    done("cells", engine.run_grid(
        panel, partial(rule.signal, book="switch", form=form, spec=spec), grid, costs, cash=cash,
        lag=lag, execution=EXECUTION[form] if lag == 0 else None, missing="hold",
        delisting=DELISTING, info=info(f"H1_{form}", {"form": form}, purpose)))
    switch = out["cells"].results
    done("core", run("hold", "C1_index", {"book": "hold"}, "next_day"))
    done("momentum", run("momentum", "C2_momentum", {"book": "momentum"}, "next_day"))
    done("reversal", run("reversal", "C3_reversal", {"book": "reversal", "form": form}))
    done("filter", per_cell("filter", "C4_filter", "next_day"))
    done("qqq_switch", per_cell("qqq_switch", "C5_index_switch"))
    core = out["core"].daily
    own_exposure = {key_of(c): exposure_of(r.daily) for c, r in zip(cells, switch, strict=True)}
    own_beta = {key_of(c): base.beta_on(r.daily, core) for c, r in zip(cells, switch, strict=True)}
    out["own"] = {"exposure": own_exposure, "beta": own_beta}
    out["frozen"] = out["own"] if frozen is None else frozen

    def index_level(levels, hypothesis):
        return [run("level", hypothesis, {**c, "book": "index", "level": levels[key_of(c)]},
                    "next_day", level=levels[key_of(c)]) for c in cells]

    done("mom_level", per_cell("momentum", "C6_momentum_level", "next_day",
                               levels=out["frozen"]["exposure"]))
    done("beta_level", index_level(out["frozen"]["beta"], "C6_index_beta"))
    if frozen is not None:
        done("mom_level_own", per_cell("momentum", "C6_momentum_level_own", "next_day",
                                       levels=own_exposure))
        done("beta_level_own", index_level(own_beta, "C6_index_beta_own"))
    if form == "1540":
        done("next_day", engine.run_grid(
            panel, partial(rule.signal, book="switch", form="next_day", spec=spec), grid, costs,
            cash=cash, lag=1, missing="hold", delisting=DELISTING,
            info=info("C7_next_day", {"form": "next_day"}, other_purpose)))
    if spec.winners is None:
        done("switch_d0", per_cell("switch", "C8_delisting_0", delisting=BESIDE, delisting_r=0.0))
        done("filter_d0", per_cell("filter", "C8_delisting_0", "next_day", BESIDE,
                                   delisting_r=0.0))
        done("momentum_d0", run("momentum", "C8_delisting_0",
                                {"book": "momentum", "delisting_r": 0.0}, "next_day", BESIDE))
    return out


# ------------------------------------------------------------------------------ statistics
def daily_of(books: dict, name: str) -> pd.DataFrame:
    """The daily frame of a book: the average of its cells where it has them."""
    got = books[name]
    if isinstance(got, engine.GridResult):
        return got.average.daily
    if isinstance(got, list):
        return base.mean_daily(got)
    return got.daily


def block(daily: pd.DataFrame, ppy: int) -> dict:
    return {**base.path_block(daily, ppy), "mean_exposure_all_days": exposure_of(daily)}


def state_block(panel, spec: rule.Spec, confirm_closes: int, daily: pd.DataFrame,
                paths: dict[str, pd.DataFrame]) -> dict:
    """Time in each state on the days of the window. The position held on day i was set at the
    close of i-1 from the state of the closes through i-2."""
    state = rule.state_of(panel, spec, confirm_closes).shift(2).reindex(daily.index)
    if state.isna().any():
        raise ValueError("the state does not cover the window")
    off = state < 0.5
    invested = daily["exposure"] > 0
    by_year = {}
    for year in sorted(set(daily.index.year)):
        days = off.index[(off.index.year == year) & off.to_numpy()]
        by_year[str(year)] = {"sessions_off": int(len(days)),
                              "invested_off": int(invested.loc[days].sum()),
                              **{f"return_on_off_days_{k}":
                                 float((1 + v["net"].loc[days]).prod() - 1)
                                 for k, v in paths.items()}}
    return {"share_of_sessions_on": float((~off).mean()),
            "share_of_sessions_off": float(off.mean()),
            "share_of_sessions_off_and_invested": float((off & invested).mean()),
            "share_of_off_sessions_invested": float(invested[off].mean()) if off.any() else None,
            "switches": int((off.astype(int).diff().abs() == 1).sum()),
            "sessions_off": int(off.sum()), "by_year": by_year}


def without_years(books: dict, ppy: int) -> dict:
    """The main readings on the days outside the calendar years left out."""
    average = daily_of(books, "cells")
    keep = ~average.index.year.isin(list(WITHOUT))
    part = {n: daily_of(books, n).loc[keep] for n in ("cells", "momentum", "filter", "core")}
    return {"years_left_out": [y for y in WITHOUT if y in set(average.index.year)],
            "n": int(keep.sum()),
            "paths": {n: {"cagr": base.cagr(d["net"], ppy),
                          "sharpe": stats.sharpe(d["excess"], ppy)["sharpe"],
                          "largest_loss": stats.drawdown(d["net"])["depth"]}
                      for n, d in part.items()},
            "switch_minus_filter": base.difference_block(part["cells"], part["filter"], ppy),
            "switch_minus_momentum": base.difference_block(part["cells"], part["momentum"], ppy)}


def falsifiers(out: dict) -> dict:
    """The three falsifiers of the pre-registration on one window's numbers (they are decided on
    the locked period; in development they are a reading)."""
    switch, mom, filt = out["headline_grid_average"], out["momentum"], out["filter"]
    return {
        "1_compound_not_above_filter_at_double_cost": {
            "met": bool(switch["cagr_double_cost"] <= filt["cagr_double_cost"]),
            "switch": switch["cagr_double_cost"], "filter": filt["cagr_double_cost"]},
        "2_largest_loss_not_smaller_than_momentum": {
            "met": bool(abs(switch["largest_loss"]) >= abs(mom["largest_loss"])),
            "switch": switch["largest_loss"], "momentum": mom["largest_loss"]},
        "3_sharpe_not_above_momentum": {
            "met": bool(switch["sharpe"] <= mom["sharpe"]),
            "switch": switch["sharpe"], "momentum": mom["sharpe"]},
    }


def with_registered_cost_names(grid: engine.GridResult, pre) -> engine.GridResult:
    """The bench's tier step compares a run's cost table with the front matter's key by key, and
    this file names the stock cost "stocks" where ``engine.Costs`` needs "*". Returns a copy of
    the grid that carries the front matter's table, only if the run's table says the same costs.
    No number of any path changes."""
    registered = pre.costs["bps"]
    expected = {"*": float(registered["stocks"]),
                **{k: float(registered[k]) for k in ("SPY", "QQQ")}}

    def relabel(result):
        settings = result.diagnostics["settings"]
        if settings["bps"] != expected:
            raise ValueError(f"the run's costs {settings['bps']} are not the registered ones")
        diagnostics = {**result.diagnostics, "settings": {**settings, "bps": dict(registered)}}
        return replace(result, diagnostics=diagnostics)

    return replace(grid, results=[relabel(r) for r in grid.results],
                   average=relabel(grid.average))


def statistics(books: dict, panel, *, pre=None, probe_ok: bool | None = None) -> dict:
    """All numbers of one evaluation window. ``pre``: the pre-registration, where the tier inputs
    of the bench are wanted (development)."""
    ppy, spec = panel.ppy, books["spec"]
    grid = books["cells"]
    cells, average = grid.cells, grid.average.daily
    core = books["core"].daily
    out: dict = {"window": [average.index[0], average.index[-1]], "n": len(average), "ppy": ppy,
                 "form": books["form"], "settings": grid.results[0].diagnostics["settings"],
                 "levels": {"frozen": books["frozen"], "own": books["own"]}, "errors": []}
    attempt(out, "headline_grid_average", lambda: block(average, ppy))
    attempt(out, "cells", lambda: {key_of(c): block(r.daily, ppy)
                                   for c, r in zip(cells, grid.results, strict=True)})
    names = ["core", "momentum", "reversal", "filter", "qqq_switch", "mom_level", "beta_level",
             "mom_level_own", "beta_level_own", "next_day", "switch_d0", "filter_d0",
             "momentum_d0"]
    names = [n for n in names if n in books]
    for name in names:
        attempt(out, name, lambda name=name: block(daily_of(books, name), ppy))
    attempt(out, "cells_of_filter", lambda: {
        key_of(c): block(r.daily, ppy) for c, r in zip(cells, books["filter"], strict=True)})
    for name in names:
        if not name.endswith("_d0"):
            attempt(out, f"switch_against_{name}",
                    lambda name=name: base.versus(average, daily_of(books, name), name, ppy))
    attempt(out, "filter_against_momentum", lambda: base.versus(
        daily_of(books, "filter"), daily_of(books, "momentum"), "momentum", ppy))
    paths = {"switch": average, "momentum": daily_of(books, "momentum"), "index": core}
    attempt(out, "states", lambda: {
        key_of(c): state_block(panel, spec, c["confirm_closes"], r.daily, paths)
        for c, r in zip(cells, grid.results, strict=True)})
    attempt(out, "without_years", lambda: without_years(books, ppy))
    attempt(out, "years", lambda: base.year_block(
        {n: daily_of(books, n) for n in ("cells", "momentum", "filter", "core")}, ppy))
    attempt(out, "falsifiers", lambda: falsifiers(out))
    attempt(out, "diagnostics", lambda: {
        k: int(sum(r.diagnostics.get(k, 0) for r in grid.results))
        for k in ("n_missing_prices", "n_skipped_orders", "n_unfilled", "n_delistings")})
    if pre is not None:
        returns = panel.prices[list(pre.factors)].pct_change(fill_method=None)
        factors = returns.reindex(average.index).sub(average["rf"], axis=0).fillna(0.0)
        named = with_registered_cost_names(grid, pre)
        head = validate.headline(pre, named)
        attempt(out, "alpha_factors", lambda: {
            k: v for k, v in stats.newey_west_alpha(average["excess"], factors, ppy=ppy).items()
            if k in ("alpha_ann", "t_alpha", "p_alpha", "betas", "r2")})
        attempt(out, "tier_inputs", lambda: asdict(tier.from_results(
            pre, head, named, benchmark=core["net"], prior_confirmed=None,
            tradable_declared=None, factors=factors, intraday_probe=probe_ok)))
        attempt(out, "confirmatory_p", lambda: confirm.confirmatory_p(
            pre, head, benchmark=core["net"]))
        attempt(out, "deflated_sharpe_on_the_line", lambda: line_dsr(average["excess"], ppy))
    return out


def line_dsr(excess: pd.Series, ppy: int) -> dict:
    own, sharpes = registry.own_trials(CANDIDATE) or 0, registry.own_trial_sharpes(CANDIDATE)
    got = stats.dsr(excess, trial_sharpes=sharpes, n_trials=LINE_TRIALS + own, ppy=ppy)
    return {"dsr": got["dsr"], "n_trials": got["n_trials"], "own_rows": own,
            "parent_trials": LINE_TRIALS}


def registry_rows() -> dict:
    frame = registry.read()
    own = frame[frame["candidate"] == CANDIDATE]
    return {"total": int(len(own)),
            **{str(k): int(v) for k, v in own.groupby("purpose").size().items()}}


def summary_lines(name: str, out: dict) -> str:
    lines = [f"--- {name}: {out['window'][0].date()} to {out['window'][1].date()}, {out['n']} "
             f"days, form {out['form']}; failed blocks: {out['errors']}"]
    for key in ("headline_grid_average", "momentum", "filter", "reversal", "core", "qqq_switch",
                "mom_level", "beta_level", "next_day"):
        p = out.get(key)
        if p and "error" not in p:
            lines.append(f"{key:22s} excess Sharpe {p['sharpe']:.3f} ({p['lo']:.3f} to "
                         f"{p['hi']:.3f}), compound {p['cagr']:.2%}, largest loss "
                         f"{p['largest_loss']:.1%}, exposure {p['mean_exposure_all_days']:.3f}")
    return "\n".join(lines)


# ------------------------------------------------------- made-up data (tests and --check runs)
def made_up_members(sessions: int = 520, history: int = 320, members: int = 12, seed: int = 0,
                    minute: bool = True, first: str = "2001-01-02"):
    """``(panel, spec)`` with the shape of the member sets: ``members`` stocks, two funds, daily
    bars of the funds and, with ``minute``, 1-minute bars on the last ``sessions`` days. Days are
    planned NYSE sessions."""
    from bench.panel import synthetic_panel
    from tests_mom_div import nyse_calendar

    rng = np.random.default_rng(seed)
    days = nyse_calendar.planned_sessions(pd.Timestamp(first),
                                          pd.Timestamp(first) + pd.Timedelta(days=2200))
    days = pd.DatetimeIndex(days[: history + sessions])
    names = [f"SYNM{i:02d}" for i in range(members)]
    funds = ["SYN_QQQ", "SYN_SPY"]
    total = len(days)
    market = rng.normal(0.0001, 0.012, total)
    stocks = market[:, None] + rng.normal(0.0002, 0.015, (total, members))
    close = pd.DataFrame(50.0 * np.exp(np.cumsum(stocks, axis=0)), index=days, columns=names)
    bar_days = days[history:]
    minutes = 390
    frames, daily = {}, {k: {} for k in ("high", "low", "close")}
    for j, name in enumerate(funds):
        steps = rng.normal(0.0, 0.0006, (total, minutes)) + (market + j * 1e-4)[:, None] / minutes
        level = 100.0 * np.exp(np.cumsum(steps.ravel())).reshape(total, minutes)
        opens = np.c_[level[:, :1], level[:, :-1]]
        high, low = np.maximum(opens, level) * 1.0002, np.minimum(opens, level) * 0.9998
        for key, values in (("high", high.max(axis=1)), ("low", low.min(axis=1)),
                            ("close", level[:, -1])):
            daily[key][name] = pd.Series(values, index=days)
        times = (bar_days.repeat(minutes) + pd.Timedelta("9h30min")
                 + pd.to_timedelta(np.tile(np.arange(minutes), len(bar_days)), unit="min"))
        frames[name] = pd.DataFrame(
            {"open": opens[history:].ravel(), "high": high[history:].ravel(),
             "low": low[history:].ravel(), "close": level[history:].ravel()}, index=times)
    wide = {k: pd.DataFrame(v) for k, v in daily.items()}
    prices = pd.concat([close, wide["close"]], axis=1)
    member = pd.DataFrame(True, index=days, columns=names)
    extra = {"member": member, "close_raw": prices.copy(), "high": wide["high"],
             "low": wide["low"], "close": wide["close"].copy()}
    if minute:
        extra["bars"] = pd.concat(frames, names=["symbol", "time"]).sort_index()
        extra["closes"] = pd.Series(bar_days + pd.Timedelta("16h"), index=bar_days, name="close")
    spec = rule.Spec("made_up", "SYN_QQQ", (("SYN_SPY", 0.5), ("SYN_QQQ", 0.5)),
                     bar_days[1], days[230])
    panel = synthetic_panel(prices, pd.Series(0.00008, index=days), extra=extra,
                            eval_start=bar_days[1])
    return panel, spec


def made_up_published(sessions: int = 1200, seed: int = 0):
    """``(panel, spec)`` with the shape of the published set."""
    from bench.panel import synthetic_panel

    rng = np.random.default_rng(seed)
    days = pd.bdate_range("1970-01-02", periods=sessions)
    steps = rng.normal(0.0002, 0.011, (sessions, 2))
    close = pd.DataFrame(100.0 * np.exp(np.cumsum(steps, axis=0)), index=days,
                         columns=["SYN_WIN", "SYN_GSPC"])
    span = np.abs(rng.normal(0.0, 0.008, sessions)) + 0.001
    at = rng.uniform(0.0, 1.0, sessions)
    own = close[["SYN_GSPC"]]
    extra = {"high": own.mul(1.0 + span * (1.0 - at), axis=0), "low": own.mul(1.0 - span * at,
                                                                              axis=0),
             "close": own.copy()}
    spec = rule.Spec("made_up", "SYN_GSPC", (("SYN_GSPC", 1.0),), days[300], days[230], "SYN_WIN")
    panel = synthetic_panel(close, pd.Series(0.0002, index=days), extra=extra,
                            eval_start=days[300])
    return panel, spec
