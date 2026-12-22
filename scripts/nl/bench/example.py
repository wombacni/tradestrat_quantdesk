"""A complete test of one idea on made-up data, from the signal to the verdict and the record.

    <python> scripts/nl/bench/example.py [output folder]

On real data only the first step changes: ``guard.dev_panel(...)`` instead of
``synthetic_panel(...)``, and every run writes its registry rows (see README.md).
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
for _p in (str(ROOT / "scripts" / "nl"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bench import engine, probes, record, shares, stats, tier, validate  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402
from bench.simulate import make_params, simulate_market  # noqa: E402

GRID = {"lookback": [63, 126, 189, 252], "top": [2, 3, 4]}
COSTS = engine.Costs(bps=5.0)
# what the front matter of prereg/<id>.md holds on real data (guard and prereg.load check it)
PREREG = SimpleNamespace(
    id="example", team="demo", role="alpha", published_evidence=["made up"], factors=[],
    headline="grid_average", grid=GRID, costs={"bps": 5.0}, cash="tbill", mix=None,
    replication=[SimpleNamespace(name="second market", dataset="synthetic")])


def momentum(panel, lookback: int, top: int) -> pd.DataFrame:
    """Hold the ``top`` strongest instruments, decided on the last trading day of each month.

    One row per decision date, from data through that close; no row on other days (no trade, the
    weights drift). The engine fills one trading day later (lag 1).
    """
    prices = panel.prices
    month = prices.index.to_period("M")  # from the calendar, not from the rows that have data
    month_end = np.append(month[1:] != month[:-1], False)
    last = prices.pct_change(lookback, fill_method=None)[month_end].dropna(how="any")
    return (last.rank(axis=1, ascending=False) <= top).astype(float) / top


def market(seed: int, years: int, start: str):
    """(prices, T-bill returns, market total returns) of 10 made-up ETFs, no edge planted."""
    sim = simulate_market(years * 252, 10, seed, params=make_params())
    days = pd.bdate_range(start, periods=years * 252)
    prices = 100 * (1 + sim["returns"]).cumprod()
    return (prices.set_axis(days), sim["rf"].set_axis(days), sim["market"].set_axis(days))


def run(panel):
    return engine.run_grid(panel, momentum, GRID, COSTS, cash=PREREG.cash, info=None)


def main(out: Path) -> dict:
    prices, rf, bench = market(3, 19, "2004-01-01")
    split = prices.index[15 * 252]
    dev = synthetic_panel(prices[prices.index < split], rf[rf.index < split],
                          eval_start=prices.index[260])

    # 1. look-ahead probe, before any performance is computed
    probe = probes.lookahead(momentum, dev, {"lookback": 126, "top": 3})
    print("probe:", probe.message(), probe.warnings)
    assert probe.ok

    # 2. the whole grid, and the path that the pre-registration fixed as headline
    grid = run(dev)
    head = validate.headline(PREREG, grid)
    print("cells:", {k: round(stats.sharpe(grid.excess[k])["sharpe"], 2) for k in grid.excess})
    power = stats.min_detectable_sharpe(head.daily["excess"])
    print(f"smallest Sharpe this sample finds with 80% power: {power['mds_bootstrap']:.2f}")

    # 3. the locked period (real data: guard.locked_panel, once, by someone else) and replication
    locked = run(synthetic_panel(prices, rf, eval_start=split))
    other = market(4, 15, "1985-01-01")
    second = run(synthetic_panel(other[0], other[1], eval_start=other[0].index[260]))

    # 4. whole shares on 100,000 dollars: the average book of all cells
    book = sum(momentum(dev, a, b) for a in GRID["lookback"] for b in GRID["top"]).dropna() / 12
    whole = shares.run_shares(dev.prices, book, COSTS, rf=dev.rf, cash="tbill", panel=dev)
    print("whole shares against fractions:", {k: round(v, 4) for k, v in whole.comparison.items()
                                               if v is not None})

    # 5. the nine criteria
    inputs = tier.from_results(
        PREREG, head, grid, benchmark=bench, prior_confirmed=True, tradable_declared=True,
        locked=locked.average, replications={"second market": second.average}, shares=whole,
        n_trials_own=len(grid.cells))
    verdict = tier.check(inputs)
    for number, criterion in verdict["criteria"].items():
        print(f"{number}. {criterion['name']}: {criterion['sentence']}")
    print("tier", verdict["tier"], "failed", verdict["failed"], "missing", verdict["missing"])

    # 6. tables for the report, and the record for the site
    print(pd.DataFrame(stats.year_table(head.daily["excess"], head.daily["rf"])).T.round(2).head(3))
    print("cost break-even, multiples of the base cost:",
          round(stats.cost_break_even(head.daily)["multiple"], 1))
    if record.layer_missing():
        print("record: not written, quantdesk/report.py lacks the shared record layer")
        return verdict
    folder = record.write(
        "example", head, out_root=out, run="local-example", name="Example rule",
        verdict="no_edge", verdict_text="Made-up data without an edge.", universe="made-up ETFs",
        benchmark=None, data_source="bench.simulate", command="scripts/nl/bench/example.py",
        known_biases=[], run_date="2026-12-22", deflated_sharpe=inputs.dsr, tradable=False,
        not_tradable_reason="made-up data",
        locked=locked.average, grid_result=grid, grid=GRID)
    print("record:", folder)
    return verdict


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.mkdtemp()))
