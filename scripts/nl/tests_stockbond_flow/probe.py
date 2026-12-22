"""Look-ahead probes of stockbond_flow. Weights only: nothing here computes a return of the rule.

    <python> scripts/nl/tests_stockbond_flow/probe.py      # real development panel, writes
                                                            # results/stockbond_flow/probe.json

1. bench ``probes.lookahead`` for all 6 cells (lag 1, and the lag-0 signal) and the average book.
2. own truncation probe: the data ends at a chosen day; no earlier row, leg or recursion value may
   differ, and a day in the middle of a month must not be treated as near its end.
3. the planned calendar against every SPY date since 1993 (date column only, no price).
"""

from __future__ import annotations

import hashlib
import itertools
import json
import subprocess
import sys
from dataclasses import asdict
from functools import partial
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
for _p in (str(ROOT / "scripts" / "nl"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bench import engine, guard, prereg, probes, registry  # noqa: E402

from tests_stockbond_flow import data, rule  # noqa: E402

CANDIDATE = "stockbond_flow"
TOLERANCE = 1e-12


def out_dir() -> Path:
    return registry.research_dir() / "results" / CANDIDATE


def cells_of(grid: dict) -> list[dict]:
    return [dict(zip(grid, v, strict=True)) for v in itertools.product(*grid.values())]


def code_hashes() -> dict:
    """SHA-256 of the files of this folder, so that a result names the code that made it."""
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(Path(__file__).resolve().parent.glob("*.py"))}


def head_commit() -> str:
    done = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True,
                          text=True)
    return done.stdout.strip()


def calendar_check(dates: pd.DatetimeIndex) -> dict:
    """Planned sessions against the dates that have a bar, between the first and last bar."""
    planned = data.planned_sessions(dates[0].year, dates[-1].year)
    planned = planned[(planned >= dates[0]) & (planned <= dates[-1])]
    closed, unexpected = planned.difference(dates), dates.difference(planned)
    listed = pd.DatetimeIndex(data.UNPLANNED_CLOSURES)
    listed = listed[(listed >= dates[0]) & (listed <= dates[-1])]
    return {"first": str(dates[0].date()), "last": str(dates[-1].date()), "n_bars": len(dates),
            "planned_without_bar": [str(d.date()) for d in closed],
            "bar_on_unplanned_day": [str(d.date()) for d in unexpected],
            "ok": bool([d.date() for d in closed] == [d.date() for d in listed]
                       and not len(unexpected))}


def lookahead_cells(panel, cells: list[dict]) -> dict:
    out = {}
    for lag in (1, 0):
        for cell in cells:
            res = probes.lookahead(partial(rule.signal, lag=lag), panel, cell)
            out[f"lag{lag} {engine.combo_key(cell)}"] = {**asdict(res), "ok": res.ok,
                                                         "message": res.message()}
    res = probes.lookahead(rule.average_book, panel, {"cells": cells})
    out["average_book"] = {**asdict(res), "ok": res.ok, "message": res.message()}
    return out


def default_cuts(dates: pd.DatetimeIndex, n_months: int = 40) -> list[pd.Timestamp]:
    """In ``n_months`` months spread over the data: one mid-month day, the last seven days and the
    first day; plus the days around the unplanned closures."""
    month = pd.Series(dates.to_period("M"), index=dates)
    months = month.unique()[1:-1]
    cuts = set()
    for k, m in enumerate(months[np.linspace(0, len(months) - 1, n_months).astype(int)]):
        days = month.index[month == m]
        cuts.add(days[7 + k % 5])
        cuts.update(days[-7:])
        cuts.add(days[0])
    for closure in data.UNPLANNED_CLOSURES:
        if dates[0] < closure < dates[-1]:
            at = dates.searchsorted(closure)
            cuts.update(dates[max(at - 2, 0): at + 2])
    return sorted(cuts)


def _view(panel, cut):
    """What the signal sees if the data ends at ``cut`` (it reads prices and extra only)."""
    return SimpleNamespace(prices=panel.prices.loc[:cut],
                           extra={k: v.loc[:cut] for k, v in panel.extra.items()})


def truncation(panel, cells: list[dict], cuts: list[pd.Timestamp] | None = None,
               lags: tuple[int, ...] = (1, 0)) -> dict:
    """Own probe: compare the signal and the shared parts on data that ends at each cut."""
    differences, mid_month, mid_month_b = [], 0, []
    bonds = sorted({c["bond"] for c in cells})
    full = {(bond, lag): rule.etf_parts(panel, bond, lag) for bond in bonds for lag in lags}
    dates = full[(bonds[0], lags[0])].dates
    cuts = default_cuts(dates) if cuts is None else cuts
    rows = {(engine.combo_key(c), lag): rule.signal(panel, lag=lag, **c)
            for c in cells for lag in lags}
    planned = data.planned_sessions(dates[0].year, dates[-1].year + 1)
    for cut in cuts:
        view = _view(panel, cut)
        shorts = {key: rule.etf_parts(view, *key) for key in full}
        for (bond, lag), short in shorts.items():
            parts, n = full[(bond, lag)], len(short.dates)
            for name in ("thr", "cal", "a", "b"):
                if not np.allclose(getattr(short, name), getattr(parts, name)[:n],
                                   atol=TOLERANCE, rtol=0, equal_nan=True):
                    differences.append({"cut": str(cut.date()), "bond": bond, "lag": lag,
                                        "what": name})
            # a cut in the middle of its month, judged on the planned calendar
            fill = planned[planned.searchsorted(cut, side="right" if lag == 1 else "left")]
            month = planned[(planned.year == fill.year) & (planned.month == fill.month)]
            # at lag 0 the fill day is actual, and the first actual day counts as the first
            # session (2007-01-03, after an unplanned closure on the planned first)
            opening = lag == 0 and short.dates[-2].month != cut.month
            if month[0] < fill < month[-5] and not opening:
                mid_month += 1
                if short.b[-1] != 0:
                    mid_month_b.append({"cut": str(cut.date()), "bond": bond, "lag": lag})
        for cell in cells:
            for lag in lags:
                short = shorts[(cell["bond"], lag)]
                orders = rule.etf_orders(short, cell["leg"], cell["bond"], lag)
                dates_now, rows_now = short.dates[orders.ordered], orders.target[orders.ordered]
                key = engine.combo_key(cell)
                before = rows[(key, lag)].loc[:cut]  # the full data's rows up to the cut
                if not (before.index.equals(dates_now)
                        and np.allclose(before.to_numpy(), rows_now, atol=TOLERANCE, rtol=0)):
                    differences.append({"cut": str(cut.date()), "cell": key, "lag": lag,
                                        "what": "rows"})
    return {"n_cuts": len(cuts), "first_cut": str(cuts[0].date()),
            "last_cut": str(cuts[-1].date()), "mid_month_checks": mid_month,
            "calendar_leg_not_zero_at_a_mid_month_cut": mid_month_b, "differences": differences,
            "ok": bool(not differences and not mid_month_b and mid_month > 0)}


def run(panel, grid: dict, write: bool = True) -> dict:
    """All probes on ``panel``; ``ok`` only if every one passed and no bench warning is left."""
    cells = cells_of(grid)
    prices = panel.prices.loc[rule.START:, list(data.ETFS)]
    out = {
        "candidate": CANDIDATE, "generated": registry.utc_now(), "head_commit": head_commit(),
        "code_sha256": code_hashes(), "panel": {
            "kind": panel.kind, "dataset": panel.dataset,
            "first": str(panel.prices.index[0].date()), "last": str(panel.prices.index[-1].date()),
            "eval_start": str(panel.eval_start.date()), "eval_end": str(panel.eval_end.date()),
            "days_from_2002-07-30": len(prices),
            "missing_prices_from_2002-07-30": {c: int(v) for c, v in prices.isna().sum().items()}},
        "lookahead": lookahead_cells(panel, cells),
        "truncation": truncation(panel, cells),
    }
    warnings = sorted({w for r in out["lookahead"].values() for w in r["warnings"]})
    out["warnings"] = warnings
    out["ok"] = bool(all(r["ok"] for r in out["lookahead"].values()) and out["truncation"]["ok"]
                     and not warnings)
    if write:
        out_dir().mkdir(parents=True, exist_ok=True)
        (out_dir() / "probe.json").write_text(json.dumps(out, indent=1) + "\n")
    return out


def main(panel=None) -> dict:
    """All checks on the real development panel; writes probe.json."""
    panel = guard.dev_panel(CANDIDATE, data.fetch_etf) if panel is None else panel
    out = run(panel, prereg.load(CANDIDATE).grid, write=False)
    out["calendar_dev"] = calendar_check(panel.prices.index)
    out["calendar_all_dates"] = calendar_check(data.spy_session_dates())
    out_dir().mkdir(parents=True, exist_ok=True)
    (out_dir() / "probe.json").write_text(json.dumps(out, indent=1) + "\n")
    return out


if __name__ == "__main__":
    result = main()
    for key, r in result["lookahead"].items():
        print(f"{key}: ok={r['ok']} cuts={len(r['cuts'])} differences={len(r['differences'])} "
              f"errors={len(r['errors'])} warnings={len(r['warnings'])}: {r['message']}")
    t = result["truncation"]
    print(f"truncation: ok={t['ok']} cuts={t['n_cuts']} mid-month checks={t['mid_month_checks']} "
          f"differences={len(t['differences'])}")
    for name in ("calendar_dev", "calendar_all_dates"):
        c = result[name]
        print(f"{name}: ok={c['ok']} {c['first']}..{c['last']} bars={c['n_bars']} "
              f"closed={c['planned_without_bar']} unexpected={c['bar_on_unplanned_day']}")
    print("warnings:", result["warnings"])
    print("ALL OK" if result["ok"] and result["calendar_all_dates"]["ok"] else "NOT OK")
