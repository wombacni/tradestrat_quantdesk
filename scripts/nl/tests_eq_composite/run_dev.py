"""eq_composite, development period (2006-01 to 2018-12): the 12 cells, their average, statistics.

    PYTHONPATH=scripts/nl:.:scripts/nl/data <python> scripts/nl/tests_eq_composite/run_dev.py --go

Without ``--go`` nothing is read and nothing is computed: performance from 2006 on waits for the
lead. Every number is from published monthly portfolios at lag 0: an **upper bound**.

Output (never committed): ``<store>/nl_results/eq_composite/``.
"""

from __future__ import annotations

import argparse
import json
import math
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

_ROOT = Path(__file__).resolve().parents[3]
for _p in (_ROOT / "scripts" / "nl" / "data", _ROOT / "scripts" / "nl", _ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, guard, prereg, series, stats, tier, validate  # noqa: E402

from quantdesk.validation import combo_key, json_safe  # noqa: E402
from tests_eq_composite import composite, data  # noqa: E402

CANDIDATE, TEAM, HYPOTHESIS, PPY = "eq_composite", "T3", "H1", 12
NOTE = ("published monthly portfolios, lag 0 (upper bound): composite long legs minus the market "
        "of the same source, assumed cost subtracted monthly")
MARKET_COLUMN = {"jkp": "jkp_mkt_excess", "osap": "ff_mkt_rf"}
FALSIFY_ACTIVE, FALSIFY_T = 0.01, 2.0  # falsified_if, first line


# ------------------------------------------------------------------------------- the series
def build(panel, cells: list[dict], window: tuple | None = None) -> dict:
    """Composite, market, active (gross) and cost of every cell on the evaluation months of
    ``panel`` (or on ``window``, an earlier part of the panel's history)."""
    x, days = panel.extra, panel.prices.index
    markets = x["markets"].reindex(days)
    rf = markets["rf"]
    legs = {"jkp": composite.jkp_long_legs(x["jkp_ports"].reindex(days)).add(rf, axis=0),
            "osap": composite.osap_long_legs(x["osap_ports"].reindex(days))}
    totals = {s: markets[c] + rf for s, c in MARKET_COLUMN.items()}
    frames, weights, missing = composite.us_cells(cells, legs, totals)
    start, end = window or (panel.eval_start, panel.eval_end)
    inside = days[(days >= pd.Timestamp(start)) & (days <= pd.Timestamp(end))]
    out = {name: frame.loc[inside] for name, frame in frames.items()}
    holes = out["active"].isna().any(axis=1)
    if holes.any():
        raise ValueError(f"no composite or market in {int(holes.sum())} month(s), first "
                         f"{inside[holes.to_numpy()][0].date()}")
    out["weights"] = {k: w.loc[inside] for k, w in weights.items()}
    first, last = inside[0].strftime("%Y-%m-%d"), inside[-1].strftime("%Y-%m-%d")
    out["missing"] = {k: [m for m in v if first <= m["date"] <= last] for k, v in missing.items()}
    return out


def lookahead_probe(panel, cells: list[dict], seed: int = 0) -> dict:
    """Change every return after month m: the composite up to m and the weights up to m+1 must
    not move (and the composite after m must). Compares values, reports no performance."""
    rng = np.random.default_rng(seed)
    base = build(panel, cells)
    days = base["composite"].index
    n = len(days)
    positions = sorted({p for p in (1, 2, 3, n // 2, n // 2 + 1, n // 2 + 2, n - 4, n - 2)
                        if 0 <= p < n - 1})
    failures, reacts = [], True
    for p in positions:
        cut = days[p]
        extra = dict(panel.extra)
        for name in ("jkp_ports", "osap_ports", "markets"):
            frame = panel.extra[name].copy()
            later = frame.index > cut
            noise = rng.uniform(-0.2, 0.2, (int(later.sum()), frame.shape[1]))
            if name == "markets":
                noise = noise / 100  # rf stays a small number
            frame.loc[later] = frame.loc[later] + noise
            extra[name] = frame
        other = build(panel.with_prices(panel.prices, extra=extra), cells)
        for key in base["composite"].columns:
            same_path = np.allclose(base["composite"][key].iloc[: p + 1],
                                    other["composite"][key].iloc[: p + 1], rtol=0, atol=1e-12)
            same_weights = np.allclose(base["weights"][key].iloc[: p + 2],
                                       other["weights"][key].iloc[: p + 2], rtol=0, atol=1e-12)
            if not (same_path and same_weights):
                failures.append({"cut": str(cut.date()), "cell": key,
                                 "composite": bool(same_path), "weights": bool(same_weights)})
            reacts &= not np.allclose(base["composite"][key].iloc[p + 1 :],
                                      other["composite"][key].iloc[p + 1 :], rtol=0, atol=1e-12)
    return {"passed": not failures, "reacts": bool(reacts),
            "cuts": [str(days[p].date()) for p in positions], "failures": failures}


def run_grid(panel, built: dict, team: str = TEAM, purpose: str = "dev"):
    """All cells through ``bench.series``: one registry row each."""
    info = engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id=HYPOTHESIS,
                          purpose=purpose, params={})
    return series.run_series_grid(panel, built["active"], info=info, cost=built["cost"], lag=0,
                                  cash="zero", basis="excess", note=NOTE)


# ------------------------------------------------------------------------------- statistics
def _alpha(y: pd.Series, x: pd.Series | pd.DataFrame) -> dict:
    if isinstance(x, pd.Series):
        x = x.rename("market")
    fit = stats.newey_west_alpha(y, x, ppy=PPY)
    return {"alpha_ann": fit["alpha_ann"], "t": fit["t_alpha"], "p": fit["p_alpha"],
            "betas": fit["betas"], "lags": fit["lags"]}


def _cagr(r: pd.Series) -> float:
    return float(np.prod(1.0 + r.to_numpy()) ** (PPY / len(r)) - 1.0)


def _line(net: pd.Series, net_2x: pd.Series, gross: pd.Series, cost: pd.Series) -> dict:
    """One path of monthly active returns."""
    boot = stats.bootstrap_sharpe(net, ppy=PPY)
    return {"months": len(net), "gross_active_ann": float(gross.mean() * PPY),
            "assumed_cost_ann": float(cost.mean() * PPY),
            "net_active_ann": float(net.mean() * PPY),
            "net_active_2x_ann": float(net_2x.mean() * PPY),
            "tracking_error_ann": float(net.std(ddof=1) * math.sqrt(PPY)),
            "sharpe": boot["sharpe"], "sharpe_lo": boot["lo"], "sharpe_hi": boot["hi"],
            "sharpe_2x": stats.sharpe(net_2x, ppy=PPY)["sharpe"]}


def statistics(pre, panel, grid, built: dict) -> dict:
    """Protocol section 4 as far as monthly published returns allow (ppy 12)."""
    days = built["active"].index
    markets = panel.extra["markets"].reindex(days)
    rf = markets["rf"]
    excess_market = {s: markets[c] for s, c in MARKET_COLUMN.items()}
    keys = [combo_key(c) for c in grid.cells]

    cells = []
    for cell, key in zip(grid.cells, keys, strict=True):
        line = _line(grid.excess[key], grid.excess_2x[key], built["active"][key],
                     built["cost"][key])
        own = _alpha(grid.excess[key], excess_market[cell["source"]])
        cells.append({**cell, **line, "alpha_ann_own_market": own["alpha_ann"],
                      "alpha_t_own_market": own["t"], "beta_own_market": own["betas"]["market"]})

    def part(columns: list[str]) -> tuple[pd.Series, pd.Series, pd.Series, pd.Series]:
        return (grid.excess[columns].mean(axis=1), grid.excess_2x[columns].mean(axis=1),
                built["active"][columns].mean(axis=1), built["cost"][columns].mean(axis=1))

    net, net_2x, gross, cost = part(keys)
    average = _line(net, net_2x, gross, cost)
    against = {s: _alpha(net, excess_market[s]) for s in composite.SOURCES}
    lower = min(against, key=lambda s: against[s]["t"])
    average.update(alpha_jkp_market=against["jkp"], alpha_french_market=against["osap"],
                   alpha_t_lower=against[lower]["t"], alpha_p_of_lower_t=against[lower]["p"],
                   lower_is=lower)

    halves, info_totals, half_net = {}, {}, {}
    for source in composite.SOURCES:
        columns = [k for c, k in zip(grid.cells, keys, strict=True) if c["source"] == source]
        x, x2, g, c = part(columns)
        half_net[source] = x
        halves[source] = {**_line(x, x2, g, c),
                          "alpha_own_market": _alpha(x, excess_market[source])}
        book = (built["composite"][columns] - built["cost"][columns]).mean(axis=1)
        market = built["market"][columns[0]]
        info_totals[source] = {
            "composite_net_cagr": _cagr(book), "market_cagr": _cagr(market),
            "cagr_difference": _cagr(book) - _cagr(market),
            "by_year": {str(y): {"composite_net": float(np.prod(1 + book[book.index.year == y])
                                                        - 1),
                                 "market": float(np.prod(1 + market[market.index.year == y]) - 1)}
                        for y in sorted(set(book.index.year))},
        }

    six = panel.extra["factors"].reindex(days)
    spy = panel.extra["spy"]["spy"].reindex(days)
    under = stats.drawdown(net, ppy=PPY)
    under["longest_underwater_months"] = under.pop("longest_underwater_days")
    daily = pd.DataFrame({"net": grid.average.daily["net"], "cost": grid.average.daily["cost"],
                          "rf": grid.average.daily["rf"]})
    years = stats.year_table(net, ppy=PPY)
    for row in years.values():
        row.pop("return")
        row["months"] = row.pop("days")

    out = {
        "label": "upper bound: published monthly portfolios, lag 0, includes small stocks",
        "period": [str(days[0].date()), str(days[-1].date())], "ppy": PPY,
        "cells": cells,
        "average": average,
        "halves_by_source": halves,
        "correlation_of_the_halves": float(np.corrcoef(half_net["jkp"], half_net["osap"])[0, 1]),
        "six_factor_reported_only": _alpha(net, six),
        "spy_reported_only": _alpha(net, spy - rf),
        "plateau_share": validate.plateau_share([c["sharpe"] for c in cells]),
        "year_table_active": years,
        "year_share": stats.year_share(net, ppy=PPY),
        "subperiods": stats.subperiod_table(net, k=3, ppy=PPY),
        # amendment A7: with monthly data the 10 best days become the 3 best months
        "without_best_3_months": stats.drop_best_days(net, tier.BEST_MONTHS, ppy=PPY),
        "drawdown_of_active": under,
        "power": stats.min_detectable_sharpe(net, ppy=PPY),
        "cost_break_even": stats.cost_break_even(daily, cost_bps=composite.COST_PER_SIDE * 1e4,
                                                 ppy=PPY),
        "assumed_turnover_year": {n: composite.turnover(g)
                                  for n, g in composite.GROUP_SETS.items()},
        "top_5_names": "not applicable: published portfolios have no names",
        "composite_and_market_for_information": info_totals,
        "missing_signal_months": {k: len(v) for k, v in built["missing"].items()},
    }
    if len(keys) >= tier.PBO_MIN_CELLS:
        out["pbo_reported_only"] = stats.cscv_pbo(grid.excess, ppy=PPY)
    return out


def falsifiers(result: dict) -> dict:
    """First line of ``falsified_if``; the other two belong to the reader."""
    avg = result["average"]
    low_return = bool(avg["net_active_ann"] < FALSIFY_ACTIVE)
    low_t = bool(avg["alpha_t_lower"] < FALSIFY_T)
    return {"net_active_ann": avg["net_active_ann"], "below_1_percent": low_return,
            "alpha_t_lower": avg["alpha_t_lower"], "alpha_t_below_2": low_t,
            "falsified_in_development": low_return or low_t,
            "locked_below_half": "not yet: the reader's",
            "replication_t_below_1_5": "not yet: the reader's"}


def verdict(pre, panel, grid, **more) -> dict:
    """The bench's nine criteria. Tier C by construction here (C5 point 17)."""
    days = panel.prices.index
    markets = panel.extra["markets"].reindex(days)
    benchmarks = {f"{s} market": (markets[c] + markets["rf"]).rename(f"{s} market")
                  for s, c in MARKET_COLUMN.items()}
    head = validate.headline(pre, grid)
    inputs = tier.from_results(
        pre, head, grid, benchmark=benchmarks, prior_confirmed=None, tradable_declared=None,
        factors=panel.extra["factors"], **more)
    return {**tier.check(inputs), "dsr_own": inputs.dsr, "n_trials_own": inputs.n_trials,
            "dsr_programme": inputs.dsr_programme,
            "n_trials_programme": inputs.n_trials_programme}


# ------------------------------------------------------------------------------- output
def write_json(path: Path, obj) -> None:
    path.write_text(json.dumps(json_safe(obj), indent=1, default=str) + "\n")


def save_series(out: Path, prefix: str, built: dict, grid=None) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for name in ("composite", "market", "active", "cost"):
        built[name].to_csv(out / f"{prefix}_{name}.csv", float_format="%.12g")
    pd.concat(built["weights"], names=["cell", "date"]).to_csv(out / f"{prefix}_weights.csv",
                                                               float_format="%.12g")
    write_json(out / f"{prefix}_missing.json", built["missing"])
    if grid is None:
        return
    grid.excess.to_csv(out / f"{prefix}_cells_net.csv", float_format="%.12g")
    grid.excess_2x.to_csv(out / f"{prefix}_cells_net_2x.csv", float_format="%.12g")
    grid.average.daily.to_csv(out / f"{prefix}_average.csv", float_format="%.12g")


def show(result: dict) -> None:
    print(result["label"])
    table = pd.DataFrame(result["cells"]).set_index(["groups", "source", "reset"])
    print(table[["gross_active_ann", "net_active_ann", "net_active_2x_ann", "sharpe",
                 "sharpe_lo", "sharpe_hi", "alpha_t_own_market"]].round(4).to_string())
    avg = result["average"]
    print({k: round(v, 4) for k, v in avg.items() if isinstance(v, float)})
    for source, half in result["halves_by_source"].items():
        print(source, "half: net active", round(half["net_active_ann"], 4), "alpha t",
              round(half["alpha_own_market"]["t"], 2))
    print("falsifiers:", result.get("falsifiers"))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--go", action="store_true",
                    help="the lead's go: compute performance from 2006 on")
    if not ap.parse_args(argv).go:
        print("Nothing done: performance from 2006 on waits for the lead. Run with --go.")
        return 2
    pre = prereg.load(CANDIDATE)
    cells = validate.grid_cells(pre.grid)
    out = data.results_dir()
    panel = guard.dev_panel(CANDIDATE, data.fetch_main)
    probe = lookahead_probe(panel, cells)
    print("look-ahead probe:", probe["passed"], "reacts:", probe["reacts"])
    if not (probe["passed"] and probe["reacts"]):
        raise RuntimeError(f"look-ahead probe failed: {probe['failures']}")
    built = build(panel, cells)
    grid = run_grid(panel, built)
    save_series(out, "dev", built, grid)
    with open(out / "dev_grid.pkl", "wb") as handle:
        pickle.dump(grid, handle)
    result = statistics(pre, panel, grid, built)
    result["lookahead_probe"] = probe
    result["falsifiers"] = falsifiers(result)
    write_json(out / "dev_stats.json", result)
    bar = verdict(pre, panel, grid)
    write_json(out / "dev_tier.json", bar)
    show(result)
    print("DSR own", bar["dsr_own"], "of", bar["n_trials_own"], "trials; programme",
          bar["dsr_programme"], "of", bar["n_trials_programme"])
    print("bench tier (C by construction):", bar["tier"], "failed", bar["failed"], "missing",
          bar["missing"])
    print("written to", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
