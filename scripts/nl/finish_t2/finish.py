"""Steps 6 and 7 of TEAM_RULES.md for rb_core and xa_trend, from SAVED paths only.

    <python> scripts/nl/finish_t2/finish.py rb_core|xa_trend

Runs no strategy, never calls bench.guard, writes no registry row. Loaded besides the saved paths:
SPY, IEF, GLD, DBC as reference series, the French US factors, and the committed lag-1 records of
the six paper books. Writes ``results/<id>/result.json``.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts" / "nl"), str(ROOT / "scripts" / "nl" / "data"), str(ROOT)]

import loaders_factors  # noqa: E402
import loaders_xasset as xa  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402
from bench import confirm, engine, prereg, registry, shares, stats, tier, validate  # noqa: E402
from finish_t4 import finish_ind_trend as books  # noqa: E402
from finish_t4 import lib  # noqa: E402

from finish_t2 import paths  # noqa: E402

PPY, SEED, N_BOOT = 252, 0, 2000
TEAM = "T2"
FACTORS = ["mkt_rf", "smb", "hml", "rmw", "cma", "mom"]
REFERENCE = ["SPY", "IEF", "GLD", "DBC"]
STATISTICS = ("sharpe", "lo", "hi", "p_le_zero")
OTHER = {"rb_core": ["60_40", "60_bills", "no_gold"],
         "xa_trend": ["static", "60_40", "base_tbill", "ls_average"]}
STATIC_LABEL = {"rb_core": "60/40", "xa_trend": "static mix"}


# ------------------------------------------------------------------ results from saved paths
def settings_of(pre, terms, kind: str) -> dict:
    """What the engines were given in that stage (they refuse anything else on real data)."""
    out = {"lag": 1, "cash": terms.cash, "kind": kind, "execution": None, "ppy": PPY,
           "missing": "error" if kind in ("dev", "locked") else "hold"}
    if kind in ("dev", "locked"):
        costs = engine.Costs(**pre.costs)
        out |= {"bps": dict(costs.bps), "borrow_bps": costs.borrow_bps,
                "financing_spread": max(costs.financing_spread, engine.FINANCING_FLOOR)}
    return out


def result_of(pre, terms, kind: str, saved: paths.Saved, name: str, params: dict,
              more: dict | None = None) -> engine.Result:
    info = engine.RunInfo(TEAM, pre.id, "H1", {"dev": "dev", "locked": "locked"}.get(
        kind, "replication"), params, "rebuilt from saved paths")
    settings = {**settings_of(pre, terms, kind), **(more or {})}
    return engine.Result(daily=saved.daily[name], held=saved.held[name],
                         contributions=pd.Series(dtype=float),
                         diagnostics={"settings": settings}, info=info, dataset=terms.dataset,
                         ppy=PPY)


def grid_of(pre, terms, kind: str, saved: paths.Saved) -> engine.GridResult:
    """The grid; its average, computed again from the cells, must equal the saved average."""
    cells = paths.cells_of(saved)
    results = [result_of(pre, terms, kind, saved, f"cell:{engine.combo_key(c)}", c)
               for c in cells]

    def table(column):
        return pd.DataFrame({engine.combo_key(c): r.daily[column]
                             for c, r in zip(cells, results, strict=True)})

    for column in ("net", "excess", "excess_2x"):
        gap = (table(column).mean(axis=1) - saved.daily["average"][column]).abs().max()
        if gap > 1e-14:
            raise AssertionError(f"{kind}: the saved average {column} is not the cells' mean")
    average = result_of(pre, terms, kind, saved, "average", {"grid": dict(terms.grid)},
                        {"cells": len(cells)})
    return engine.GridResult(cells, results, table("net"), table("excess"), table("excess_2x"),
                             average)


def whole_shares(pre) -> engine.Result:
    folder = paths.daily_dir(pre.id)
    numbers = json.loads((paths.results_dir(pre.id) / "shares.json").read_text())
    daily = pd.read_parquet(folder / "shares_dev_daily.parquet")
    held = pd.read_parquet(folder / "shares_dev_held.parquet")
    info = engine.RunInfo(TEAM, pre.id, "whole_shares", "robustness", {}, "")
    empty = pd.Series(dtype=float)
    return shares.SharesResult(
        daily=daily, held=held, contributions=empty, info=info, dataset=pre.dataset, ppy=PPY,
        diagnostics={"settings": numbers["settings"]}, nav=empty, shares=pd.DataFrame(),
        fractional=pd.DataFrame(), comparison=numbers["comparison"])


def reimplementation(pre) -> pd.Series:
    table = pd.read_parquet(paths.daily_dir(pre.id) / "reimpl_dev.parquet")
    return table[{"rb_core": "excess_grid_average", "xa_trend": "average_excess"}[pre.id]]


# ----------------------------------------------------------------------------------- numbers
def block(daily: pd.DataFrame) -> dict:
    """One path: everything section 4 asks for that needs no second series."""
    x = daily["excess"]
    boot = stats.bootstrap_sharpe(x, n_boot=N_BOOT, seed=SEED, ppy=PPY)
    fit = stats.mean_t(x, ppy=PPY)
    drop = stats.drop_best_days(x, 10)
    out = {
        **{k: boot[k] for k in STATISTICS},
        "sharpe_double_cost": engine.excess_sharpe(daily["excess_2x"].to_numpy(), PPY),
        "mean_t": fit["t"], "mean_excess_ann": float(x.mean() * PPY),
        "vol_ann": float(x.std(ddof=1) * np.sqrt(PPY)),
        "net_cagr": float(np.prod(1 + daily["net"]) ** (PPY / len(x)) - 1),
        "drawdown": stats.drawdown(daily["net"]),
        "turnover_year": stats.turnover_year(daily)["turnover_year"],
        "mean_exposure": float(daily["exposure"].mean()),
        "max_exposure": float(daily["exposure"].max()),
        "excess_total": drop["total"] if "total" in drop else float(np.prod(1 + x) - 1),
        "excess_total_without_best_10_days": drop["total_without"],
        "largest_year_share": stats.year_share(x)["year_share"],
        "years": stats.year_table(x, daily["rf"]),
        "subperiods": stats.subperiod_table(x, k=3),
        "equity_month_end": lib.month_end(daily["net"], index_digits=1)}
    if daily["cost"].sum() > 0:
        out["cost_break_even_multiple"] = stats.cost_break_even(daily)["multiple"]
    return out


def cell_row(cell: dict, daily: pd.DataFrame) -> dict:
    x = daily["excess"]
    boot = stats.bootstrap_sharpe(x, n_boot=N_BOOT, seed=SEED, ppy=PPY)
    return {"params": cell, **{k: boot[k] for k in STATISTICS},
            "sharpe_double_cost": engine.excess_sharpe(daily["excess_2x"].to_numpy(), PPY),
            "vol_ann": float(x.std(ddof=1) * np.sqrt(PPY)),
            "max_drawdown": stats.drawdown(daily["net"])["depth"],
            "turnover_year": stats.turnover_year(daily)["turnover_year"],
            "mean_exposure": float(daily["exposure"].mean())}


def difference(a: pd.Series, b: pd.Series) -> dict:
    got = stats.bootstrap_sharpe_diff(a, b, n_boot=N_BOOT, seed=SEED, ppy=PPY)
    return {k: got[k] for k in ("diff", "lo", "hi", "p_le_zero")}


def alpha(x: pd.Series, other) -> dict:
    fit = stats.newey_west_alpha(x, other, ppy=PPY)
    return {"alpha_ann": fit["alpha_ann"], "t": fit["t_alpha"], "p_two_sided": fit["p_alpha"],
            "betas": fit["betas"], "n_days": fit["n_obs"]}


def mix(pre, x: pd.Series, base: pd.Series) -> dict:
    mixed = stats.mix_with_base(base, x, rule=pre.mix["rule"])
    start = mixed["n_warmup"]
    return {**difference(mixed["mix"].iloc[start:], base.iloc[start:]),
            "days_without_weights": start}


def set_block(pre, saved: paths.Saved, licensed: bool) -> dict:
    """``licensed``: futures or French data: no monthly returns, no month-end index."""
    x = saved.daily["average"]["excess"]
    names = [n for n in OTHER[pre.id] if n in saved.daily]
    out = {
        "window": [str(x.index[0].date()), str(x.index[-1].date())], "n_days": len(x),
        "average": block(saved.daily["average"]),
        "cells": [cell_row(c, saved.daily[f"cell:{engine.combo_key(c)}"])
                  for c in paths.cells_of(saved)],
        "other_books": {n: block(saved.daily[n]) for n in names},
        "difference_to": {n: difference(x, saved.daily[n]["excess"]) for n in names},
        "alpha_against": {**{n: alpha(x, saved.daily[n]["excess"].rename(n)) for n in names},
                          "stock_market": alpha(x, saved.base_excess.reindex(x.index)
                                                .rename("stock_market"))},
        "mix_gain_on_stock_market": mix(pre, x, saved.base_excess.reindex(x.index)),
        "min_detectable_sharpe": stats.min_detectable_sharpe(x, seed=SEED, n_boot=N_BOOT)}
    if licensed:
        for one in (out["average"], *out["other_books"].values()):
            del one["equity_month_end"]
    else:
        out["average"]["monthly_net"] = lib.monthly_returns(saved.daily["average"]["net"])
    return out


# ------------------------------------------------------------------------------ comparisons
def reference_excess(index: pd.DatetimeIndex, rf: pd.Series) -> pd.DataFrame:
    prices = xa.load_etf_panel("adj_close", REFERENCE)
    returns = prices.pct_change(fill_method=None).reindex(index)
    return returns.sub(rf, axis=0)


def factor_alphas(saved: dict[str, paths.Saved]) -> dict:
    """Alpha against what the book holds, and against the French US factors (A11)."""
    french = loaders_factors.french_us_factors("daily", "all")[FACTORS]
    out = {"note": "reported, no criterion; French factors end 2026-10-30; GLD and DBC start 2004 "
                   "and 2006, the regression uses the days on which all series exist"}
    for name in ("dev", "locked"):
        daily = saved[name].daily["average"]
        held = reference_excess(daily.index, daily["rf"])
        one = {}
        for label, table in (("SPY_IEF", held[["SPY", "IEF"]]), ("SPY_IEF_GLD_DBC", held),
                             ("french_6", french), ("french_6_and_IEF",
                                                    french.join(held[["IEF"]], how="inner"))):
            both = pd.concat([daily["excess"].rename("y"), table], axis=1, join="inner").dropna()
            one[label] = alpha(both["y"], both.drop(columns="y"))
        out[name] = one
    return out


def correlations(saved: dict[str, paths.Saved]) -> dict:
    cand = pd.concat([saved[n].daily["average"] for n in ("dev", "locked")])
    held = reference_excess(cand.index, cand["rf"])
    others = {name: held[name].dropna() for name in REFERENCE}
    names = list(yaml.safe_load((ROOT / "config" / "paper.yaml").read_text())["books"])
    if set(names) != set(books.BOOK_CASH):
        raise AssertionError(f"paper books changed: {names}")
    bill, calendar = books.bill_of_team_1a()
    for book in names:
        folder = ROOT / "history" / "snapshots" / books.BOOKS_RUN / book
        if json.loads((folder / "summary.json").read_text())["lag"] != 1:
            raise AssertionError(f"{book}: the record is not lag 1")
        frame = pd.read_csv(folder / "returns.csv", parse_dates=["date"]).set_index("date")
        others[book] = lib.book_excess(lib.onto_calendar(frame, calendar), bill,
                                       books.BOOK_CASH[book])
    windows = {}
    for name in ("dev", "locked"):
        x = saved[name].daily["average"]["excess"]
        a, b = x.index[0], x.index[-1]
        windows[name] = {k: lib.correlation_row(x, v.loc[a:b], others["SPY"].loc[a:b])
                         for k, v in others.items()}
    return {"definition": "Pearson correlation of daily excess returns on common days; 'worst' = "
                          "the 20% worst SPY days among them",
            "books": f"history/snapshots/{books.BOOKS_RUN} (lag 1); their parameters were frozen "
                     "after looking at 2002/2007-2021", "windows": windows}


# ------------------------------------------------------------------------------- falsifiers
def rb_falsifiers(pre, saved) -> dict:
    sets = {}
    for one in pre.replication:
        daily = saved[one.name].daily
        a = engine.excess_sharpe(daily["average"]["excess"].to_numpy(), PPY)
        b = engine.excess_sharpe(daily["60_40"]["excess"].to_numpy(), PPY)
        sets[one.name] = {"rb_core": a, "60_40": b, "above": a > b}
    both = pd.concat([saved[n].daily["average"]["excess"] for n in ("dev", "locked")])
    joint = stats.bootstrap_sharpe(both, n_boot=N_BOOT, seed=SEED, ppy=PPY)
    above = [s["above"] for s in sets.values()]
    first = {"text": "excess Sharpe above 60/40 in both replication sets (C2.3, strict)",
             "sets": sets, "falsified": not all(above),
             "falsified_lenient_reading": not any(above)}
    second = {"text": "interval in development plus locked excludes zero",
              **{k: joint[k] for k in ("sharpe", "lo", "hi")}, "falsified": joint["lo"] <= 0}
    return {"1": first, "2": second, "falsified": first["falsified"] or second["falsified"]}


def xa_falsifiers(pre, saved) -> dict:
    def sharpe(frame):
        return engine.excess_sharpe(frame["excess"].to_numpy(), PPY)

    gaps = {r.name: sharpe(saved[r.name].daily["average"]) - sharpe(saved[r.name].daily["static"])
            for r in pre.replication}
    mean = float(np.mean(list(gaps.values())))
    gains = {n: mix(pre, saved[n].daily["average"]["excess"], saved[n].base_excess.reindex(
        saved[n].daily["average"].index)) for n in ("dev", "futures_before_etfs")}
    positive = sum(sharpe(saved["dev"].daily[f"cell:{engine.combo_key(c)}"]) > 0
                   for c in paths.cells_of(saved["dev"]))
    out = {
        "1": {"text": "excess Sharpe above the static mix in the futures sets, equal average of "
                      "the two differences", "differences": gaps, "average": mean,
              "falsified": mean <= 0},
        "2": {"text": "point gain of the SPY and T-bill mix positive in development and in the "
                      "first futures set (C2.6, strict)", "gains": gains,
              "falsified": not all(g["diff"] > 0 for g in gains.values())},
        "3": {"text": "at least 9 of 12 cells positive net", "positive": positive,
              "falsified": positive < 9}}
    return {**out, "falsified": any(v["falsified"] for v in out.values())}


# -------------------------------------------------------------------------------------- main
def trials_of_grid_only(head, grid) -> dict:
    """The deflated Sharpe on the grid cells alone, beside the bench's own count."""
    by_cell = [engine.excess_sharpe(grid.excess[c].to_numpy(), PPY) for c in grid.excess]
    got = stats.dsr(head.daily["excess"], trial_sharpes=by_cell, n_trials=len(by_cell), ppy=PPY)
    return {"dsr": got["dsr"], "n_trials": len(by_cell)}


def finish(candidate: str) -> dict:
    pre, frozen = prereg.require_frozen(candidate)
    saved = {name: paths.load(candidate, name) for name in paths.STAGES[candidate]}
    grid = grid_of(pre, pre, "dev", saved["dev"])
    head = validate.headline(pre, grid)
    spy = saved["dev"].base_excess.reindex(head.daily.index)
    locked = grid_of(pre, pre, "locked", saved["locked"])
    replications = {r.name: grid_of(pre, r, "replication", saved[r.name]).average
                    for r in pre.replication}
    other = lib.outside_headline(reimplementation(pre), dataset=pre.dataset, candidate=candidate,
                                 cash=pre.cash, lag=1, source="reimpl_dev.parquet")
    inputs = tier.from_results(
        pre, head, grid, benchmark=saved["dev"].daily[paths.BENCHMARK[candidate]]["net"],
        prior_confirmed=True, tradable_declared=True, base=spy, locked=locked.average,
        replications=replications, shares=whole_shares(pre), reimplementation=other)
    check = tier.check(inputs)
    falsified = {"rb_core": rb_falsifiers, "xa_trend": xa_falsifiers}[candidate](pre, saved)
    p = confirm.confirmatory_p(pre, head, spy=spy + head.daily["rf"])
    rows = registry.read().query("candidate == @candidate")
    letter = "C" if falsified["falsified"] else check["tier"]
    result = {
        "candidate": candidate, "title": pre.title, "written": registry.utc_now(), "team": TEAM,
        "tier": letter, "falsified": falsified["falsified"],
        "tier_by_criteria": check["tier"], "tier_by_criteria_with_pbo_gate":
            check["tier_with_pbo_gate"],
        "criteria": check["criteria"], "failed": check["failed"], "missing": check["missing"],
        "falsifiers": falsified, "benchmark": STATIC_LABEL[candidate],
        "prereg": {k: frozen[k] for k in ("sha256", "terms_sha256", "commit", "time")},
        "role": pre.role, "costs": settings_of(pre, pre, "dev"),
        "trials": {"own": registry.own_trials(candidate), "registry_rows": len(rows),
                   "by_purpose": rows["purpose"].value_counts().to_dict(),
                   "programme_now": registry.count_trials()},
        "deflated_sharpe_grid_only": trials_of_grid_only(head, grid),
        "confirmatory_p": p, "locked_reads": prereg.locked_reads(candidate),
        "sets": {name: set_block(pre, saved[name], licensed=name not in ("dev", "locked"))
                 for name in saved},
        "alpha_against_factors": factor_alphas(saved), "correlations": correlations(saved),
        "whole_shares": json.loads((paths.results_dir(candidate) / "shares.json").read_text()),
        "reimplementation": json.loads(
            (paths.results_dir(candidate) / "reimplementation.json").read_text()),
        "record": {
            "tradable": True, "statistics_only": False,
            "statistics_only_note": "development and locked period come from ETF prices; the "
                                    "replication sets (futures, French) are statistics only",
            "daily_files": f"data/store/nl_results/{candidate}/"}}
    lib.write_json(paths.results_dir(candidate) / "result.json", result)
    return result


def main(candidate: str) -> None:
    result = finish(candidate)
    print(f"{candidate}: tier {result['tier']} (criteria alone {result['tier_by_criteria']}, with "
          f"PBO gate {result['tier_by_criteria_with_pbo_gate']}), falsified "
          f"{result['falsified']}")
    for number, one in result["criteria"].items():
        print(f"{number}. {one['name']}: {one['sentence']}")
    print("A9:", {k: result["confirmatory_p"][k] for k in ("p", "t", "alpha_ann")})
    print("DSR on the grid only:", result["deflated_sharpe_grid_only"])
    for name, one in result["sets"].items():
        a = one["average"]
        print(f"{name}: {a['sharpe']:.2f} [{a['lo']:.2f}, {a['hi']:.2f}] t {a['mean_t']:.2f}; "
              + "; ".join(f"vs {k} {v['diff']:+.2f} [{v['lo']:+.2f}, {v['hi']:+.2f}]"
                          for k, v in one["difference_to"].items())
              + f"; mix {one['mix_gain_on_stock_market']['diff']:+.2f} "
                f"[{one['mix_gain_on_stock_market']['lo']:+.2f}, "
                f"{one['mix_gain_on_stock_market']['hi']:+.2f}]")
    for name, one in result["alpha_against_factors"].items():
        if name != "note":
            print(name, {k: (round(v["alpha_ann"], 4), round(v["t"], 2)) for k, v in one.items()})
    for name, one in result["correlations"]["windows"].items():
        print(name, {k: (None if v["correlation"] is None else round(v["correlation"], 2))
                     for k, v in one.items()})


if __name__ == "__main__":
    main(sys.argv[1])
