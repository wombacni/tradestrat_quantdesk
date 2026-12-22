"""Mechanical checks of the data and of the runners' path: dates, coverage, rolls, costs in bp.
No return statistic of any data set is computed or printed.

    QUANTDESK_STORE=<main checkout>/data/store <python> scripts/nl/tests_rb_core/check_data.py

ETFs: the development panel (nothing after dev_end).

Replication sets: the fetch functions are called directly (no guard read, nothing is logged), the
signal is run for every cell, and then the whole pipeline of the runner is run once on a DRY copy:
the real calendar, priced days, roll days and costs, but RANDOM returns under made-up names. A
crash after the one-time read would burn it; this finds it before. Its numbers mean nothing and
are thrown away.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from bench import engine, guard, prereg, series, validate  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402

from tests_rb_core import analyse, load, rule, stages  # noqa: E402
from tests_rb_core.run_dev import COMMODITY_ENTRY, check_before_runs, write_json  # noqa: E402
from tests_rb_core.run_replication import SETS  # noqa: E402

DRY = "SYN_"


def day(value) -> str:
    return str(value.date())


def etf_report(panel, pre) -> dict:
    checks = check_before_runs(panel, rule.ETF, pre.dev_start, COMMODITY_ENTRY)
    fills = rule.month_end_fills(panel.prices.index, pre.dev_start, rule.ETF.calendar)
    returns = panel.prices.pct_change(fill_method=None)
    return {**checks, "first_fill": day(fills.iloc[0]), "last_date": day(panel.prices.index[-1]),
            "first_price": {c: day(panel.prices[c].first_valid_index()) for c in panel.prices},
            "returns_through_first_decision":
                {c: int(returns[c].loc[:fills.index[0]].count()) for c in returns}}


def leg_report(data: dict, leg: str, fills: pd.Series, end) -> dict:
    """``fills``: decision date to fill day, from the first fill on."""
    decision = fills.index[0]
    prices = data["prices"][leg]
    every_day = data["extra"]["priced"][leg]
    fill_days = pd.DatetimeIndex(fills[fills <= every_day.loc[:end].index[-1]])
    unpriced_fills = fill_days[~every_day.loc[fill_days].to_numpy()]
    priced = data["extra"]["priced"][leg].loc[decision:end]
    side = data["extra"]["side"][leg].loc[decision:end].dropna() * 1e4
    roll = data["extra"]["roll"][leg].loc[decision:end]
    unlinked = data["extra"]["unlinked"][leg].loc[decision:end]
    return {
        "first_price": day(prices.first_valid_index()),
        "returns_through_first_decision":
            int(prices.pct_change(fill_method=None).loc[:decision].count()),
        # without the zero returns of calendar days that have no price
        "priced_returns_through_first_decision":
            int(every_day.loc[prices.first_valid_index():decision].sum()) - 1,
        "days_without_price": int((~priced).sum()), "rolls": int(roll.sum()),
        "fill_days_without_price": len(unpriced_fills),
        "fill_months_of_those": {str(m): int(n) for m, n in
                                 unpriced_fills.month.value_counts().sort_index().items()},
        "unlinked_rolls": [day(d) for d in unlinked.index[unlinked]],
        "side_cost_bp": {"min": float(side.min()), "median": float(side.median()),
                         "max": float(side.max())},
    }


def dry_data(data: dict, seed: int = 0) -> dict:
    """The structure of ``data`` with random returns (0 without a price, NaN where ``data`` has
    none yet) and made-up names."""
    names = {c: DRY + c for c in data["prices"].columns}
    known = data["prices"].pct_change(fill_method=None).notna()
    rng = np.random.default_rng(seed)
    noise = pd.DataFrame(rng.normal(0, 0.01, known.shape), known.index, known.columns)
    returns = noise.where(data["extra"]["priced"], 0.0).where(known)
    return {"prices": series.levels(returns).rename(columns=names), "rf": data["rf"],
            "extra": {k: v.rename(columns=names) for k, v in data["extra"].items()}}


def dry_universe(universe: rule.Universe) -> rule.Universe:
    return rule.Universe(DRY + universe.stock, DRY + universe.bond, DRY + universe.gold, None,
                         universe.calendar)


def dry_run(data: dict, universe: rule.Universe, one, mix_rule: str) -> dict:
    """The runner's simulation and statistics on a dry copy of ``data``."""
    fake = dry_data(data)
    panel = synthetic_panel(fake["prices"].loc[: str(one.end)], rf=fake["rf"].loc[: str(one.end)],
                            extra={k: v.loc[: str(one.end)] for k, v in fake["extra"].items()},
                            eval_start=fake["prices"].loc[str(one.start):].index[0])
    books, events = stages.mixed_books(panel, dry_universe(universe), one.start, one.grid,
                                       cash=one.cash, purpose="replication", note="dry run")
    analyse.analyse(books, trials=analyse.Trials(None, [], [], 0), mix_rule=mix_rule,
                    ppy=panel.ppy)
    average = books["rule"]["average"]
    return {"ran": True, "reported_days": len(average.daily),
            "rows_in_events": {name: len(rows) for name, rows in
                               events["books"]["bench_60_40"]["single"].items()}}


def replication_report(one, universe: rule.Universe, fetch, mix_rule: str) -> dict:
    data = fetch(None, pd.Timestamp(one.end))
    end = pd.Timestamp(one.end)
    for key, value in data["extra"].items():  # what the guard does with the extras
        guard._check_dates(value, key, ())
        guard._cut(value, end, key)
    prices = data["prices"].loc[:end]
    fills = rule.month_end_fills(prices.index, one.start, universe.calendar)
    # the weights on the real prices (renamed for a panel that registers nothing)
    panel = synthetic_panel(prices.rename(columns=lambda c: DRY + c))
    dry_signal = rule.risk_signal(dry_universe(universe), one.start, rule.ASSET_SETS)
    rows = {engine.combo_key(cell): len(dry_signal(panel, **cell))  # only counted
            for cell in validate.grid_cells(dict(one.grid))}
    return {
        "period": [day(prices.loc[str(one.start):].index[0]), day(prices.index[-1])],
        "days_in_period": len(prices.loc[str(one.start):]),
        "first_decision": day(fills.index[0]), "first_fill": day(fills.iloc[0]),
        "decisions": rows,
        "month_end_disagreements": load.month_end_disagreements(prices.index, one.start)
        if universe.calendar == "nyse" else "the month ends are those of the panel",
        "legs": {leg: leg_report(data, leg, fills, end) for leg in prices.columns},
        "dry_run_on_random_returns": dry_run(data, universe, one, mix_rule),
    }


def main() -> None:
    pre, _ = prereg.require_frozen(stages.CANDIDATE)
    panel = guard.dev_panel(stages.CANDIDATE, load.fetch_etf)
    out = {"etf_development": etf_report(panel, pre)}
    for one in pre.replication:
        universe, fetch = SETS[one.name]
        out[one.name] = replication_report(one, universe, fetch, pre.mix["rule"])
    out["splice"] = {"last_day_of_US20": day(load.SPLICE_LAST_US20),
                     "market_side_bp": load.MARKET_BPS}
    write_json(stages.results_dir() / "data_checks.json", out)
    for name, report in out.items():
        print(name, report)


if __name__ == "__main__":
    main()
