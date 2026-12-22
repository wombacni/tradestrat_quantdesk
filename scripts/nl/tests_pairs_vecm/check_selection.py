"""Facts about the selection on the **development** panel. Counts only: no return, no trade
result.

    QUANTDESK_STORE=<store> <python> scripts/nl/tests_pairs_vecm/check_selection.py

Writes ``docs/research/next-level/results/pairs_vecm/checks/selection_dev.json``: the funnel by
year, the pairs per month, the selected pairs of one company, the selected pairs whose formation
or trading window touches a session of ``bad_price_ranges("exclude")`` that nothing repairs,
and, from the schedule of the trades alone (signals and whether a close exists; no money), how
many trades differ under the other readings of ``half`` (ruling P1) and of ``stop: four``, the
cases of missing prices, and the series that end inside the period. Also the run time.
"""

from __future__ import annotations

import json
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tests_pairs_vecm import ROOT, data, evaluate, select_pairs, simulate  # noqa: E402
from tests_pairs_vecm.rule import RULE  # noqa: E402

OUT = ROOT / "docs/research/next-level/results/pairs_vecm/checks/selection_dev.json"


def facts(s: select_pairs.Stocks, cohorts: list[tuple], selections: dict) -> dict:
    n, formation = len(s.days), RULE["formation_days"]
    # the cohort of the next planned session (row n) is selected but trades nothing: left out
    selections = {f: v for f, v in selections.items() if f < n}
    bad = data.open_bad_days(s.days)
    names = data.company_names()
    _, funnel = select_pairs.tables(s, selections)
    by_year = funnel.groupby(funnel["cohort"].dt.year)[list(select_pairs.FUNNEL)].mean()
    selected = funnel["selected"]
    twins: Counter = Counter()
    touching: dict[str, Counter] = {"formation": Counter(), "trading": Counter()}
    touched_pairs = 0
    for f, last in cohorts:
        if f not in selections:
            continue
        stop = n - 1 if last is None else min(last, n - 1)
        for pair in selections[f][0]:
            if data.same_company(pair["x"], pair["y"], names):
                twins[f"{pair['x']}/{pair['y']}"] += 1
            hit = False
            for ticker in (pair["x"], pair["y"]):
                if ticker not in bad:
                    continue
                for label, window in (("formation", s.days[max(f - formation, 0) : f]),
                                      ("trading", s.days[f : stop + 1])):
                    if len(window.intersection(bad[ticker])):
                        touching[label][ticker] += 1
                        hit = True
            touched_pairs += hit
    return {
        "cohorts": len(funnel), "first_cohort": str(funnel["cohort"].iloc[0].date()),
        "last_cohort": str(funnel["cohort"].iloc[-1].date()),
        "funnel_mean_per_refresh_by_year": {
            str(year): {k: round(float(v), 1) for k, v in row.items()}
            for year, row in by_year.iterrows()},
        "cohorts_by_year": {str(k): int(v)
                            for k, v in funnel["cohort"].dt.year.value_counts().items()},
        "pairs_selected": {"total": int(selected.sum()), "min": int(selected.min()),
                           "mean": round(float(selected.mean()), 2), "max": int(selected.max()),
                           "cohorts_with_20": int((selected == RULE["max_pairs"]).sum())},
        "same_company": {"cohort_pairs": int(sum(twins.values())), "which": dict(twins)},
        "open_bad_days": {
            "selected_cohort_pairs_touching": int(touched_pairs),
            "formation_window": dict(touching["formation"]),
            "trading_window": dict(touching["trading"]),
            "tickers_with_such_days": sorted(set(bad) & set(s.names))},
    }


def schedule_counts(panel, cohorts: list) -> dict:
    """Counts from the schedules of the twelve cells. No account is run."""
    from bench import engine, prereg, validate

    cells = validate.grid_cells(prereg.load(select_pairs.CANDIDATE).grid)
    price = panel.prices.to_numpy(float)
    out = evaluate.reading_counts(cohorts, cells, price, RULE)
    missing: Counter = Counter()
    for params in cells:
        sched = simulate.schedule(cohorts, simulate.cell_of(params), price)
        legs = [leg for t in sched.trades for leg in t.legs]
        missing["legs_closed_after_5_sessions"] += sum(not np.isnan(x.price) for x in legs)
        missing["entries_without_a_price"] += sum(t < len(price) for t, _, _ in sched.missed)
        missing["days_an_exit_waited"] += sum(t < len(price) for t, _ in sched.waited)
    ended, _ = engine.delisting_table(price, list(panel.prices.columns), None)
    out["missing_prices_over_12_cells"] = dict(missing)
    out["series_that_end_before_the_last_day"] = int(
        (ended >= panel.prices.index.searchsorted(panel.eval_start)).sum())
    return out


def main() -> None:
    from bench import guard

    started = time.perf_counter()
    panel = guard.dev_panel(select_pairs.CANDIDATE, data.fetch_stocks)
    loaded = time.perf_counter()
    s, rows, selections, cohorts = simulate.prepare(panel,
                                                    cache=select_pairs.results_root() / "cache")
    done = time.perf_counter()
    counts = schedule_counts(panel, cohorts)
    result = {"data_to": str(pd.Timestamp(s.days[-1]).date()), **facts(s, rows, selections),
              "schedule_counts": counts,
              "seconds": {"load": round(loaded - started, 1),
                          "selection": round(done - loaded, 1),
                          "schedules": round(time.perf_counter() - done, 1)}}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
