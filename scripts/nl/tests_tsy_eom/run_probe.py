"""Step B: the look-ahead probe on the development panel and checks of the session calendar, all
from dates. Computes NO performance number.

    <python> scripts/nl/tests_tsy_eom/run_probe.py

For all 8 cells ``probes.lookahead`` scrambles everything after several dates and compares the
rows up to them. The rule reads dates only, so it cannot react to the data (``reacts`` False and
``ok`` False by construction); ``passed`` is what can be shown.

Over every development date t the rows built from the data ending at t are compared with the rows
of the full data: it catches a calendar that would depend on where the data ends. Rows dated
before t are the orders filled by t; the row dated t is an order still waiting for the next close.

The dates-only check over 2002-08 to 2026-12 (C8) lists the months in which the fill days of the
planned calendar differ from those counted over the sessions that took place, and the month ends
that were planned but had no session.
"""

from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    _NL = Path(__file__).resolve().parents[1]
    sys.path[:0] = [str(_NL), str(_NL.parents[1])]

from bench import engine, guard, prereg, probes, validate

from tests_tsy_eom import CANDIDATE, data, outputs, rule

ETF_DATA_START = "2002-07-30"  # first day of the IEF and TLT files


def probe_cells(panel, pre) -> dict:
    """``probes.lookahead`` of every cell, as plain numbers."""
    out = {}
    for cell in validate.grid_cells(pre.grid):
        result = probes.lookahead(rule.signal, panel, cell)
        out[engine.combo_key(cell)] = {
            "passed": result.passed, "reacts": result.reacts, "ok": result.ok,
            "message": result.message(), "cuts": result.cuts, "differences": result.differences,
            "errors": result.errors, "reacts_to": result.reacts_to,
            "not_probed": result.not_probed, "warnings": result.warnings}
    return out


def truncation_check(days, ks) -> dict:
    """For every date t: the rows of cell k built from ``days`` up to t against the rows of all
    ``days``. Per k the dates t at which the rows dated BEFORE t differ ("filled_by_t": every
    order filled by the close of t) and at which the row dated t differs ("order_dated_t": it
    waits for the next close, whether that session takes place is not yet known)."""
    out = {}
    for k in ks:
        full = rule.order_rows(days, k)
        filled, waiting = [], []
        for t in range(len(days)):
            seen = rule.order_rows(days[: t + 1], k)
            if [r for r in seen if r[0] < t] != [r for r in full if r[0] < t]:
                filled.append(str(days[t].date()))
            if [r for r in seen if r[0] == t] != [r for r in full if r[0] == t]:
                waiting.append(str(days[t].date()))
        out[str(k)] = {"filled_by_t": filled, "order_dated_t": waiting}
    return out


def realised_fills(days, k: int) -> dict:
    """For comparison only (the reading before C8): month -> (buy day, sale day) with tau and
    tau-k counted over the sessions that took place."""
    opened = rule.open_sessions(days)
    return {opened[tau].strftime("%Y-%m"): (opened[tau - k], opened[tau])
            for tau in map(int, rule.month_ends(opened))
            if tau - k >= 0 and opened[tau - k] > days[0]}


def planned_fills(days, k: int) -> dict:
    """month -> (buy day, sale day) of the rule as it is run (C8)."""
    opened = rule.open_sessions(days)
    return {month: (opened[buy], opened[sale]) for month, buy, sale in rule.fills(days, k)}


def calendar_differences(days, ks, first: str, last: str) -> list[dict]:
    """Dates only: the months ``first`` .. ``last`` (YYYY-MM) in which cell k fills on other days
    under the planned calendar than with sessions counted as they took place."""
    def text(pair):
        return "no trade" if pair is None else [str(day.date()) for day in pair]

    out = []
    for k in ks:
        planned, realised = planned_fills(days, k), realised_fills(days, k)
        for month in sorted(set(planned) | set(realised)):
            if first <= month <= last and planned.get(month) != realised.get(month):
                out.append({"month": month, "k": k, "planned_calendar": text(planned.get(month)),
                            "realised_sessions": text(realised.get(month))})
    return out


def closed_month_ends(days) -> list[str]:
    """Planned month ends inside ``days`` on which there was no session (the sale of such a month
    fills at the next open one). Expected: none."""
    planned = rule.planned_calendar(days)
    taus = planned[rule.month_ends(planned)]
    inside = taus[(taus >= days[0]) & (taus <= days[-1])]
    return [str(day.date()) for day in inside.difference(days)]


def real_spy_dates():
    """The dates with a SPY price over both periods, from the first day of the IEF and TLT files.
    DATES ONLY: no price leaves this function."""
    data.check_one_store()
    return data.loaders_xasset.load_etf_panel("adj_close", [data.BENCHMARK], ETF_DATA_START,
                                              "2026-12-31").dropna().index


def run_probe(fetch, out_dir: Path | None = None, all_dates=None) -> dict:
    """``all_dates``: session dates of both periods for the calendar check; None to skip it."""
    pre, _ = prereg.require_frozen(CANDIDATE)
    out = outputs.prepare(out_dir)
    panel = guard.dev_panel(CANDIDATE, fetch)
    result = {
        "candidate": CANDIDATE, "code": outputs.code_state(),
        "data": [str(panel.prices.index[0].date()), str(panel.prices.index[-1].date())],
        "cells": probe_cells(panel, pre),
        "dates_where_data_ending_there_change_rows": truncation_check(
            panel.prices.index, pre.grid["k"]),
        "closed_month_ends_development": closed_month_ends(panel.prices.index),
    }
    if all_dates is not None:
        result["calendar_check_dates_only"] = {
            "first": str(all_dates[0].date()), "last": str(all_dates[-1].date()),
            "closed_month_ends": closed_month_ends(all_dates),
            "months_with_other_fill_days": calendar_differences(
                all_dates, pre.grid["k"], "2002-08", "2026-12")}
    outputs.write_json(out / "probe.json", result)
    return result


def main() -> None:
    result = run_probe(data.etf_fetch(), all_dates=real_spy_dates())
    for key, cell in result["cells"].items():
        print(key, "passed", cell["passed"], "reacts", cell["reacts"], "ok", cell["ok"],
              "errors", len(cell["errors"]), "differences", len(cell["differences"]))
    warnings = sorted({w for cell in result["cells"].values() for w in cell["warnings"]})
    for warning in warnings:
        print("warning:", warning)
    for k, differ in result["dates_where_data_ending_there_change_rows"].items():
        print(f"k={k}: filled orders differ for data ending on {differ['filled_by_t']}; the "
              f"waiting order differs on {differ['order_dated_t']}")
    check = result["calendar_check_dates_only"]
    print("dates checked", check["first"], "to", check["last"],
          "| closed month ends:", check["closed_month_ends"])
    for row in check["months_with_other_fill_days"]:
        print(row["month"], f"k={row['k']}", "planned", row["planned_calendar"], "realised",
              row["realised_sessions"])


if __name__ == "__main__":
    main()
