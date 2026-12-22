"""Steps 6 and 7 of TEAM_RULES.md for multi_premium, from SAVED files only: tier check under both
verdicts (A4), falsifiers (C17.7), confirmatory p (A9), factor alphas (A11), the six live paper
books, and ``results/multi_premium/result.json``. No strategy is run, bench.guard is not called.

    QUANTDESK_STORE=<store> <python> scripts/nl/finish_t6/finish.py [--dev-only]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts" / "nl"), str(ROOT)]

from tests_multi_premium import CANDIDATE, TEAM, report, saved  # noqa: E402  (sets the paths)

# isort: split

import pandas as pd  # noqa: E402
from bench import confirm, engine, prereg, registry, shares, stats, tier, validate  # noqa: E402
from finish_t4 import lib  # noqa: E402

from finish_t6 import paper_books  # noqa: E402

PPY, N_BOOT, SEED = 252, 2000, 0
REPLICATION = "core_and_trend_before_etfs"
FRENCH = ["mkt_rf", "smb", "hml", "rmw", "cma", "mom"]


def store() -> Path:
    return saved.store_results() / CANDIDATE


def results_dir() -> Path:
    return registry.research_dir() / "results" / CANDIDATE


def meta_of(period: str) -> dict:
    return json.loads((store() / period / "meta.json").read_text())


def stats_of(period: str) -> dict:
    return json.loads((store() / period / "stats.json").read_text())


# ------------------------------------------------------------------ results from saved paths
def grid_of(period: str, terms, kind: str, run: str = "grid") -> engine.GridResult:
    """The grid of a saved period; the average, computed again from the cells, must equal the
    saved one."""
    cells = validate.grid_cells(dict(terms.grid))
    daily = report.read_daily(store() / period, run)
    if kind == "replication":  # returns only: no costs of the book, no cash (C17.9)
        settings = {"lag": 1, "cash": "zero", "kind": kind, "execution": None, "ppy": PPY}
    else:
        settings = {k: v for k, v in meta_of(period)["settings"].items() if k != "cells"}
    held = pd.read_parquet(store() / period / "held_grid.parquet") \
        if (store() / period / "held_grid.parquet").exists() else None
    results = []
    for cell in cells:
        key = engine.combo_key(cell)
        weights = pd.DataFrame() if held is None else \
            held[held["cell"] == key].drop(columns="cell").set_index("date")
        results.append(engine.Result(
            daily=daily[key], held=weights, contributions=pd.Series(dtype=float),
            diagnostics={"settings": settings}, dataset=terms.dataset, ppy=PPY,
            info=engine.RunInfo(TEAM, CANDIDATE, "H1", kind, dict(cell), "rebuilt")))
    grid = engine.collect(cells, results, engine.RunInfo(
        TEAM, CANDIDATE, "H1", kind, {"grid": dict(terms.grid)}, "rebuilt"))
    for column in ("net", "excess", "excess_2x"):
        gap = (grid.average.daily[column] - daily[report.AVERAGE][column]).abs().max()
        if not gap <= 1e-14:
            raise AssertionError(f"{period}: the saved average {column} is not the cells' mean")
    return grid


def path(period: str, run: str) -> pd.DataFrame:
    return report.read_daily(store() / period, run)[report.AVERAGE]


def spy_excess(period: str, days: pd.DatetimeIndex) -> pd.Series:
    table = pd.read_parquet(store() / period / "bench.parquet").set_index("date")
    return (table["spy"] - table["rf"]).reindex(days).rename("SPY")


def whole_shares(pre, run: str) -> engine.Result:
    empty = pd.Series(dtype=float)
    settings = {**meta_of("dev")["settings"], "cells": len(meta_of("dev")["cells"])}
    return shares.SharesResult(
        daily=path("dev", run), held=pd.DataFrame(), contributions=empty,
        info=engine.RunInfo(TEAM, CANDIDATE, "extra", "robustness", {}, ""),
        dataset=pre.dataset, ppy=PPY, diagnostics={"settings": settings}, nav=empty,
        shares=pd.DataFrame(), fractional=pd.DataFrame(), comparison={})


def reimplementation(grid: engine.GridResult) -> tuple[pd.Series, dict]:
    """The blind path and its agreement with the headline and with every cell."""
    other = pd.read_parquet(store() / "reimpl" / "dev_daily.parquet")
    agree = {"average": lib.agreement(grid.average.daily["excess"], other["average_excess"])}
    for cell in grid.cells:
        name = f"{cell['vol']}_{cell['overlays']}"
        agree[name] = lib.agreement(grid.excess[engine.combo_key(cell)], other[f"{name}_excess"])
    return other["average_excess"], agree


# --------------------------------------------------------------------------------- numbers
def alpha(y: pd.Series, table: pd.DataFrame) -> dict:
    both = pd.concat([y.rename("y"), table], axis=1, join="inner").dropna()
    fit = stats.newey_west_alpha(both["y"], both.drop(columns="y"), ppy=PPY)
    return {"alpha_ann": fit["alpha_ann"], "t": fit["t_alpha"], "p_two_sided": fit["p_alpha"],
            "betas": fit["betas"], "n_days": fit["n_obs"],
            "last_day": str(both.index[-1].date())}


def factor_alphas(period: str, x: pd.Series) -> dict:
    factors = pd.read_parquet(store() / period / "factors.parquet").set_index("date")
    sixty = path(period, "sixty_forty")["excess"].rename("60/40")
    spy = spy_excess(period, x.index)
    # with 60/40 = 0.6 SPY + 0.4 IEF, reset monthly, IEF's own return follows to a good
    # approximation: the two regressors together span SPY and IEF
    return {"SPY": alpha(x, spy.to_frame()), "60/40": alpha(x, sixty.to_frame()),
            "SPY_and_60/40": alpha(x, pd.concat([spy, sixty], axis=1)),
            "french_6": alpha(x, factors[FRENCH]),
            "french_6_and_credit": alpha(x, factors[[*FRENCH, "hyg_ief"]]),
            "french_6_credit_and_60/40": alpha(x, factors[[*FRENCH, "hyg_ief"]].join(sixty))}


def falsifiers(periods: list[str], replication: dict | None) -> dict:
    rows = {}
    for period in periods:
        a, b = path(period, "grid")["excess"], path(period, "k1_alone")["excess"]
        gap = stats.bootstrap_sharpe_diff(a, b, n_boot=N_BOOT, seed=SEED, ppy=PPY)
        rows[period] = {"multi_premium": engine.excess_sharpe(a.to_numpy(), PPY),
                        "rb_core": engine.excess_sharpe(b.to_numpy(), PPY),
                        **{k: gap[k] for k in ("diff", "lo", "hi")}, "above": gap["diff"] > 0}
    first = {"text": "excess Sharpe above rb_core alone in development AND locked (C17.7)",
             "periods": rows, "met": not all(r["above"] for r in rows.values())}
    second = {"text": "excess Sharpe above 60/40 in the futures replication (point value)",
              **(replication or {}),
              "met": None if replication is None else not replication["above"]}
    return {"1": first, "2": second, "falsified": bool(first["met"] or second["met"])}


def replication_numbers() -> tuple[engine.Result, dict]:
    pre = prereg.load(CANDIDATE)
    one = next(r for r in pre.replication if r.name == REPLICATION)
    grid = grid_of("replication", one, "replication", run="book")
    x = grid.average.daily["excess"]
    y = path("replication", "sixty_forty")["excess"].reindex(x.index)
    gap = stats.bootstrap_sharpe_diff(x, y, n_boot=N_BOOT, seed=SEED, ppy=PPY)
    return grid.average, {"multi_premium": engine.excess_sharpe(x.to_numpy(), PPY),
                          "60/40": engine.excess_sharpe(y.to_numpy(), PPY),
                          **{k: gap[k] for k in ("diff", "lo", "hi")}, "above": gap["diff"] > 0}


def live_books(periods: list[str]) -> dict:
    """Against the six live paper books, per period and over all periods together."""
    books, _ = paper_books.load()
    out, parts = {}, []
    for period in periods:
        daily = path(period, "grid")
        parts.append(pd.DataFrame({"x": daily["excess"], "rf": daily["rf"],
                                   "spy": spy_excess(period, daily.index)}))
        out[period] = paper_books.compare(parts[-1].x, books, parts[-1].rf, parts[-1].spy)
    if len(parts) > 1:
        whole = pd.concat(parts)
        out["together"] = paper_books.compare(whole.x, books, whole.rf, whole.spy)
    out["note"] = ("six equal accounts evened out daily, lag-1 records of the project, idle cash "
                   "at the T-bill for all; the books' parameters were chosen after looking at "
                   "2002/2007 to 2021, and their stock tests miss delisted names")
    return out


# -------------------------------------------------------------------------------------- main
def finish(dev_only: bool) -> dict:
    pre, frozen = prereg.require_frozen(CANDIDATE)
    periods = ["dev"] if dev_only else ["dev", "locked"]
    grid = grid_of("dev", pre, "dev")
    head = validate.headline(pre, grid)
    x = head.daily["excess"]
    spy = spy_excess("dev", x.index)
    sixty = path("dev", "sixty_forty")
    other, agree = reimplementation(grid)
    more, replication = {}, None
    if not dev_only:
        average, replication = replication_numbers()
        more = {"locked": grid_of("locked", pre, "locked").average,
                "replications": {REPLICATION: average}}
    inputs = tier.from_results(
        pre, head, grid, prior_confirmed=True, tradable_declared=True,
        benchmark={"SPY": spy + head.daily["rf"], "60/40": sixty["net"]},
        base={"SPY and T-bills": spy, "60/40": sixty["excess"]},
        shares=whole_shares(pre, "shares_whole"),
        reimplementation=lib.outside_headline(
            other, dataset=pre.dataset, candidate=CANDIDATE, cash=pre.cash, lag=1,
            source="reimpl/dev_daily.parquet"), **more)
    check = tier.check(inputs)
    wrong = falsifiers(periods, replication)
    rows = registry.read().query("candidate == @CANDIDATE")
    result = {
        "candidate": CANDIDATE, "title": pre.title, "team": TEAM, "written": registry.utc_now(),
        "tier": "C" if wrong["falsified"] else check["tier"], "falsified": wrong["falsified"],
        "tier_by_criteria": check["tier"],
        "tier_by_criteria_with_pbo_gate": check["tier_with_pbo_gate"],
        "criteria": check["criteria"], "failed": check["failed"], "missing": check["missing"],
        "falsifiers": wrong, "confirmatory_p": confirm.confirmatory_p(
            pre, head, spy=spy + head.daily["rf"]),
        "prereg": {k: frozen[k] for k in ("sha256", "terms_sha256", "commit", "time")},
        "trials": {"own": registry.own_trials(CANDIDATE), "registry_rows": len(rows),
                   "by_purpose": rows["purpose"].value_counts().to_dict(),
                   "programme_now": registry.count_trials()},
        "factor_alphas": {p: factor_alphas(p, path(p, "grid")["excess"]) for p in periods},
        "live_books": live_books(periods), "reimplementation": agree,
        "locked_reads": prereg.locked_reads(CANDIDATE),
        "not_blind": "The locked period holds development years of mom_div (to 2021) and "
                     "crypto_trend (to 2022), and public results of several sleeves were known "
                     "before the rule was written: a check, not a test.",
        "limits": [
            "The tier rests on criterion 6. Its set is the pre-registered one, but not "
            "independent: the replications of rb_core and xa_trend had read the same futures "
            "before (prereg: 'Not independent'). It covers K1 and K2 only, no stocks, "
            "crypto, overlays or netting. "
            "Read as 'nobody in this project had used the data', criterion 6 is not met and the "
            "tier is C.",
            "All six sleeves are Tier C on their own terms. The frozen text lets a live book hold "
            "only sleeves of Tier A or B: that version is T-bills alone (C17.10, C21).",
            "Without gold the locked Sharpe is below 60/40."],
        "periods": {p: {"window": [meta_of(p)["eval_start"], meta_of(p)["eval_end"]],
                        "stats": stats_of(p), "monthly_net": lib.monthly_returns(
                            path(p, "grid")["net"]),
                        "equity_month_end": lib.month_end(path(p, "grid")["net"], index_digits=1)}
                    for p in periods},
        "record": {"tradable": True, "statistics_only": False,
                   "statistics_only_note": "the replication (French data and futures) is "
                                           "statistics only",
                   "daily_files": f"data/store/nl_results/{CANDIDATE}/"}}
    if replication is not None:
        result["replication"] = {**replication, "stats": stats_of("replication")}
    lib.write_json(results_dir() / ("result_dev.json" if dev_only else "result.json"), result)
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dev-only", action="store_true")
    result = finish(parser.parse_args().dev_only)
    print(f"tier {result['tier']} (criteria alone {result['tier_by_criteria']}, with PBO gate "
          f"{result['tier_by_criteria_with_pbo_gate']}), falsified {result['falsified']}")
    for number, one in result["criteria"].items():
        print(f"{number}. {one['name']}: {one['sentence']}")
    print("falsifiers", json.dumps(result["falsifiers"], indent=1, default=str))
    print("A9", {k: result["confirmatory_p"][k] for k in ("p", "t", "alpha_ann")})
    for period, table in result["factor_alphas"].items():
        print(period, {k: (round(v["alpha_ann"], 4), round(v["t"], 2)) for k, v in table.items()})
    for period, one in result["live_books"].items():
        if period != "note":
            print(period, one["first"], one["last"], {
                k: {a: round(b, 3) for a, b in one[k].items()}
                for k in ("candidate", "six_books", "SPY", "half_candidate_half_books",
                          "sharpe_difference_to_six_books",
                          "sharpe_gain_of_half_and_half_over_books")},
                one["correlation_with_six_books"]["correlation"])
    print("re-implementation", {k: (round(v["correlation"], 7), round(v["sharpe_gap"], 5),
                                    v["max_abs_daily_difference"])
                                for k, v in result["reimplementation"].items()})


if __name__ == "__main__":
    main()
