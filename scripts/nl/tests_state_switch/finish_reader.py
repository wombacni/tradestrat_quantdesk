"""Reader's finishing step for state_switch: result_locked.json, result_tier.json and the site
record, from the SAVED paths of run_dev.py, run_locked.py, run_replication.py and of ndx_leaders.
No market data is read.

Two faults of the run, both in the registry parameters of comparison rows (the bench refuses a
locked or replication run whose params name no grid cell, and ``--check`` does not see it):

* The one locked run stopped at the first comparison row, after the switch cells were saved. The
  locked period was not loaded again. The two books the falsifiers need are rebuilt exactly:
  the trend filter from the switch's own days above the average (T-bills otherwise), the momentum
  book from ndx_leaders' saved frozen parent. On development both rebuilds equal the registered
  paths to 1e-15; this script checks that before it writes anything. The other comparison rows
  (reversal alone, QQQ above and reversal below, equal exposure, next-day form, 0% for an ended
  series) were not run on the locked period.
* The replication sets had not been read. They were run once each with ``run_replication.py``
  unchanged, under a wrapper that put the grid into such params (:func:`hold_grid`, the bench's
  own alternative in ``engine.check_cell``). No number depends on it.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_state_switch/finish_reader.py [--record]

Written by the reader after the reads (23 Dec 2026); not part of the frozen code.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402
from bench import engine, prereg, record, registry, stats, tier, validate  # noqa: E402
from finish_t4 import lib  # noqa: E402

from quantdesk.validation import json_safe  # noqa: E402
from tests_state_switch import data, report  # noqa: E402
from tests_state_switch.run_locked import judge  # noqa: E402

RUN, RUN_DATE = "local-2026-12-23", "2026-12-23"
CANDIDATE = report.CANDIDATE
READER = "reader-sonnet-state_switch"
KEYS = [engine.combo_key({"confirm_closes": k}) for k in (1, 2)]


def hold_grid(info: engine.RunInfo, grid: dict) -> engine.RunInfo:
    """The wrapper's one change (it wrapped ``engine.run_weights``)."""
    if any(k not in info.params for k in grid):
        return replace(info, params={**info.params, "grid": dict(grid)})
    return info


def saved(name: str, kind: str = "daily", of: str = CANDIDATE) -> pd.DataFrame:
    folder = report.private_dir().parent / of
    return pd.read_parquet(folder / f"{name}_{kind}.parquet")


def above_days(held: pd.DataFrame) -> np.ndarray:
    """Days on which the switch holds stocks: the state was ON."""
    stocks = [c for c in held.columns if c not in data.FUNDS]
    return (held[stocks].abs().sum(axis=1) > 0).to_numpy()


def filter_from_switch(daily: pd.DataFrame, held: pd.DataFrame) -> pd.DataFrame:
    """Momentum above the average, T-bills below, from one switch cell's own path. Above, both
    hold the same book; at a change of state the filter trades the five names only (5 bp)."""
    on = above_days(held)
    after = np.r_[on[1:], on[-1]]
    rf = daily["rf"].to_numpy()
    gross = np.where(on, daily["gross"].to_numpy(), rf)
    stay, change = on & after, on != after
    cost = np.where(stay, daily["cost"].to_numpy(), np.where(change, 5e-4, 0.0))
    turnover = np.where(stay, daily["turnover"].to_numpy(), np.where(change, 1.0, 0.0))
    net, net_2x = gross - cost * (1 + gross), gross - 2 * cost * (1 + gross)
    return pd.DataFrame(
        {"net": net, "net_2x": net_2x, "excess": net - rf, "excess_2x": net_2x - rf, "rf": rf,
         "exposure": on.astype(float), "turnover": turnover, "cost": cost, "financing": 0.0},
        index=daily.index)


def filter_cells(stage: str) -> dict[str, pd.DataFrame]:
    daily = lib.split_keys(saved(f"{stage}_cells"))
    held = lib.split_keys(saved(f"{stage}_cells", "held"))
    return {k: filter_from_switch(daily[k], held[k]) for k in KEYS}


def parent_book(stage: str) -> pd.DataFrame:
    return saved(f"{stage}_parent", of="ndx_leaders")["parent"]


def check_rebuilds() -> dict:
    """Both rebuilds against the registered development paths."""
    registered = lib.split_keys(saved("dev_filter"))
    gap_filter = max(float((filter_cells("dev")[k][c] - registered[str(i)][c]).abs().max())
                     for i, k in enumerate(KEYS) for c in ("net", "net_2x"))
    mom = saved("dev_momentum")["momentum"]
    parent = parent_book("dev").reindex(mom.index)
    gap_momentum = max(float((mom[c] - parent[c]).abs().max()) for c in ("net", "net_2x"))
    if not (gap_filter < 1e-12 and gap_momentum < 1e-12):
        raise AssertionError(f"rebuild differs: filter {gap_filter}, momentum {gap_momentum}")
    return {"filter_largest_daily_gap": gap_filter, "momentum_largest_daily_gap": gap_momentum}


def mean_of(frames: list[pd.DataFrame]) -> pd.DataFrame:
    out = sum(frames) / len(frames)
    out["rf"] = frames[0]["rf"]
    return out


def locked_block(pre, checks: dict) -> dict:
    cells = lib.split_keys(saved("locked_cells"))
    switch = cells["average"]
    filters = filter_cells("locked")
    filt, mom = mean_of(list(filters.values())), parent_book("locked")
    qqq = saved("locked_index", of="ndx_leaders")["index"]
    books = {"switch": switch, "momentum": mom, "filter": filt, "core": qqq}
    if not all(d.index.equals(switch.index) for d in books.values()):
        raise AssertionError("the saved paths cover different days")
    out = {"window": [switch.index[0], switch.index[-1]], "n": len(switch),
           "rebuild_check_on_development": checks,
           "headline_grid_average": report.block(switch, 252),
           "cells": {str(i + 1): report.block(cells[k], 252) for i, k in enumerate(KEYS)},
           "cells_of_filter": {str(i + 1): report.block(filters[k], 252)
                               for i, k in enumerate(KEYS)},
           **{n: report.block(books[n], 252) for n in ("momentum", "filter", "core")},
           **{f"switch_against_{n}": report.base.versus(switch, books[n], n, 252)
              for n in ("momentum", "filter", "core")}}
    states = {}
    held = lib.split_keys(saved("locked_cells", "held"))
    for i, k in enumerate(KEYS):
        on = pd.Series(above_days(held[k]), index=switch.index)
        invested = cells[k]["exposure"] > 0
        by_year = {}
        for year in sorted(set(switch.index.year)):
            off = (switch.index.year == year) & ~on.to_numpy()
            by_year[str(year)] = {
                "sessions_off": int(off.sum()), "invested_off": int(invested[off].sum()),
                **{f"return_on_off_days_{n}": float((1 + d["net"][off]).prod() - 1)
                   for n, d in (("switch", cells[k]), ("momentum", mom), ("index", qqq))}}
        states[str(i + 1)] = {
            "share_of_sessions_off": float((~on).mean()),
            "share_of_sessions_off_and_invested": float((~on & invested).mean()),
            "switches": int((on.astype(int).diff().abs() == 1).sum()), "by_year": by_year}
    out["states"] = states
    keep = ~switch.index.year.isin(list(report.WITHOUT))
    part = {n: d[keep] for n, d in books.items()}
    out["without_2020_and_2022"] = {
        "books": {n: report.block(d, 252) for n, d in part.items()},
        **{f"switch_minus_{n}": report.base.difference_block(part["switch"], part[n], 252)
           for n in ("momentum", "filter")}}
    out["years"] = report.base.year_block(books, 252)
    fit = stats.newey_west_alpha(switch["excess"], qqq["excess"].rename("QQQ"), ppy=252)
    out["alpha_against_QQQ"] = {k: fit[k] for k in ("alpha_ann", "t_alpha", "p_alpha", "betas")}
    out["falsifiers"] = report.falsifiers(out)
    dev = json.loads((report.results_dir() / "result.json").read_text())
    out["verdict"] = judge(dev, out)
    register_rebuilt(pre, filters, mom)
    return out


def register_rebuilt(pre, filters: dict, mom: pd.DataFrame) -> None:
    """One registry row per rebuilt book, once (no register row, no result)."""
    rows = registry.read()
    if ((rows["candidate"] == CANDIDATE) & (rows["purpose"] == "locked")
            & rows["hypothesis_id"].isin(["C2_momentum", "C4_filter"])).any():
        return
    books = [("C2_momentum", {"book": "momentum", "grid": dict(pre.grid)}, mom)]
    books += [("C4_filter", {"book": "filter", "confirm_closes": i + 1}, filters[k])
              for i, k in enumerate(KEYS)]
    for hypothesis, params, daily in books:
        info = engine.RunInfo(team=READER, candidate=CANDIDATE, hypothesis_id=hypothesis,
                              purpose="locked", params=params)
        engine.register_run(info, pre.dataset, daily.index, daily["excess"].to_numpy(), 252,
                            "rebuilt from saved paths, not an engine run")


def grid_of(stage: str, pre, settings: dict) -> engine.GridResult:
    info = engine.RunInfo(team=READER, candidate=CANDIDATE, hypothesis_id="H1_1540",
                          purpose=stage, params={"form": "1540"}, note="rebuilt from saved paths")
    return lib.rebuild_grid(lib.split_keys(saved(f"{stage}_cells")),
                            lib.split_keys(saved(f"{stage}_cells", "held")),
                            validate.grid_cells(pre.grid), {**settings, "kind": stage},
                            dataset=pre.dataset, info=info)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--record", action="store_true", help="write the site record too")
    args = parser.parse_args()
    pre, frozen = prereg.require_frozen(CANDIDATE)
    folder = report.results_dir()
    dev = json.loads((folder / "result.json").read_text())
    lk = {"id": CANDIDATE, "stage": "locked, from the saved paths", "reader": READER,
          "prereg_sha256": pre.sha256, "frozen_commit": frozen["commit"],
          "partial": "the run stopped at the first comparison row (registry params without a "
                     "grid cell). Switch cells are the run's own; momentum and filter are "
                     "rebuilt; reversal alone, index switch, equal exposure, next-day form and "
                     "0% delisting were not run on the locked period",
          **locked_block(pre, check_rebuilds())}
    report.write_json(folder / "result_locked.json", json_safe(lk), overwrite=True)

    raw = dict(dev["tier_inputs"])
    raw["conditions"] = tuple(tuple(c) for c in raw.get("conditions", ()))
    sets = []
    for one in pre.replication:
        excess = saved(f"replication_{one.name}_cells")["average"]["excess"]
        sets.append(tier.Replicated(one.name, stats.sharpe(excess, 252)["sharpe"],
                                    stats.mean_t(excess, ppy=252)["t"], False))
    line = dev["deflated_sharpe_on_the_line"]
    raw.update(prior_confirmed=True, tradable_declared=True, dsr=line["dsr"],
               n_trials=line["n_trials"], replications=tuple(sets),
               locked_sharpe=lk["headline_grid_average"]["sharpe"], locked_reads=1)
    inputs = tier.TierInputs(**raw)
    check = tier.check(inputs)
    # the bench words an uncounted set as "lag 0"; here the reason is the pre-registration
    check["criteria"][6]["sentence"] = (
        "Not shown (evidence missing): neither set counts (pre-registration); excess Sharpe "
        + ", ".join(f"{r.sharpe:.2f} (t {r.t:.2f}) on {r.name}" for r in sets) + ".")
    fired = {k: bool(v["met"]) for k, v in lk["falsifiers"].items()}
    p_value = dev["confirmatory_p"]
    report.write_json(folder / "result_tier.json", json_safe({
        "inputs": asdict(inputs), "check": check, "confirmatory_p": p_value,
        "falsifiers_fired": fired,
        "notes": ["Criteria 1 and 8 declared by the reader; no whole-share run.",
                  "Criterion 6: neither set counts (pre-registration).",
                  "Criterion 9: no blind re-implementation; the reader recomputed the "
                  "development headline, filter, momentum, reversal and next-day rows with own "
                  "code (written after reading the code): equal to 0.01 point a year."]}),
        overwrite=True)
    print(check["tier"], check["failed"], check["missing"], fired, p_value["p"])
    for c in check["criteria"].values():
        print(c["sentence"])
    print(json.dumps(report.rounded(json_safe(
        {k: lk[k] for k in ("headline_grid_average", "momentum", "filter", "core", "cells",
                            "cells_of_filter", "switch_against_filter",
                            "switch_against_momentum", "states", "without_2020_and_2022",
                            "years", "alpha_against_QQQ", "falsifiers", "verdict")}), 3),
        default=str))
    if args.record:
        write_record(pre, dev, inputs, check, p_value, lk, fired)


def write_record(pre, dev, inputs, check, p_value, lk, fired) -> None:
    grid = grid_of("dev", pre, dev["settings"])
    locked_grid = grid_of("locked", pre, {**dev["settings"], "eval_start": "2019-01-02",
                                          "eval_end": "2026-12-11"})
    head, locked = validate.headline(pre, grid), validate.headline(pre, locked_grid)
    extra = {
        "tier": check["tier"], "tier_cap": pre.max_tier, "criteria_failed": check["failed"],
        "criteria_missing": check["missing"],
        "criteria": {str(n): c["sentence"] for n, c in check["criteria"].items()},
        "confirmatory_p": p_value["p"], "falsifiers_met": [k for k, v in fired.items() if v],
        "result_doc": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md",
    }
    audit = (yaml.safe_load((ROOT / "config" / "audit_verdicts.yaml").read_text())
             ["strategies"].get(CANDIDATE))
    if audit:
        extra["audit"] = {"date": RUN_DATE, **audit}
    s, m, f = (lk[k] for k in ("headline_grid_average", "momentum", "filter"))
    out = record.write(
        CANDIDATE, head, out_root=ROOT / "history" / "snapshots", run=RUN,
        name="Nasdaq-100 momentum leaders, dip buying below the 200-day average",
        verdict="inconclusive",
        verdict_text=(
            "Since 2019, buying dips below the 200-day average beat sitting in T-bills there, "
            "mostly in 2020 and 2022, but the combined book had neither a higher Sharpe ratio "
            "nor a smaller largest loss than simply holding the five momentum names throughout."),
        universe="Nasdaq-100 members as of each date; SPY, QQQ",
        benchmark="QQQ",
        data_source="Local research store: joined Nasdaq-100 member panel, adjusted daily "
                    "closes and 1-minute bars of SPY and QQQ, T-bill rate FRED DTB3",
        command="python scripts/nl/tests_state_switch/finish_reader.py --record (from the saved "
                "paths of run_dev.py, run_locked.py and run_replication.py)",
        known_biases=[
            "Not blind: every part's years had been read before; only the switch is new.",
            "Development 2016 to 2018: members and prices near complete only from 2019.",
            "The delisted-stock set is of doubtful origin.",
        ],
        run_date=RUN_DATE, deflated_sharpe=inputs.dsr, tradable=True,
        locked=locked, grid_result=grid, grid=dict(pre.grid),
        caveats=[
            f"Tier {check['tier']} (cap B). 2019 to 2026: {s['cagr']:.1%} a year, Sharpe "
            f"{s['sharpe']:.2f}, largest loss {s['largest_loss']:.0%}; trend filter with "
            f"T-bills {f['cagr']:.1%}, {f['sharpe']:.2f}, {f['largest_loss']:.0%}; momentum "
            f"names always {m['cagr']:.1%}, {m['sharpe']:.2f}, {m['largest_loss']:.0%}.",
            "The locked run stopped on a code fault at the first comparison row. The two "
            "comparisons that decide the claims were rebuilt exactly from saved paths.",
            "Older sets (2008 to 2015, survivors only; 1972 to 2007, published winner decile) "
            "do not count towards the bar.",
        ],
        stage="research", family="momentum", extra_summary=extra,
        extra_meta={"prereg": f"docs/research/next-level/prereg/{CANDIDATE}.md",
                    "prereg_sha256": pre.sha256, "reader": READER,
                    "result": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md"})
    print(f"record: {out}: {sorted(p.name for p in out.iterdir())}")


if __name__ == "__main__":
    main()
