"""result.json of eq_composite from saved files: both verdicts, falsifiers, A9 p-value,
re-implementation, correlations. No data of the locked period is read again.

    QUANTDESK_STORE=<store> PYTHONPATH=scripts/nl:.:scripts/nl/data <python> \\
        scripts/nl/finish_t3/finish_eq_composite.py
"""

from __future__ import annotations

import json
import pickle

import common_t3 as c3
import lib
import numpy as np
import pandas as pd
from bench import confirm, prereg, registry, tier, validate
from tests_eq_composite import data

from quantdesk.validation import annual_sharpe

ID = "eq_composite"
FOLDER = c3.DAILY / ID
DATASET_REPL = "developed_outside_us"


def table(name: str) -> pd.DataFrame:
    return pd.read_csv(FOLDER / name, index_col=0, parse_dates=True)


def path_of(prefix: str, settings: dict, dataset: str) -> validate.Headline:
    """The saved average path as a headline (its Sharpe is checked below)."""
    daily = table(f"{prefix}_average.csv")[list(validate.DAILY_COLUMNS)]
    return validate.Headline("grid_average", daily, None, settings, dataset, 12, 0, ID)


def curve(active: pd.Series) -> dict:
    return {**lib.month_end(active), "monthly_net_active": lib.monthly_returns(active)["net"]}


def main() -> None:
    pre, frozen = prereg.require_frozen(ID)
    dev = json.loads((FOLDER / "dev_stats.json").read_text())
    locked = json.loads((FOLDER / "locked_stats.json").read_text())
    repl = json.loads((FOLDER / "replication_stats.json").read_text())
    with open(FOLDER / "dev_grid.pkl", "rb") as handle:  # written by our own run_dev.py
        grid = pickle.load(handle)
    head = validate.headline(pre, grid)
    lib.assert_same(dev["average"]["sharpe"], annual_sharpe(head.daily["excess"], 12), "dev")
    base = {k: v for k, v in head.settings.items() if k not in ("kind", "eval_start", "eval_end")}
    n_cells = {"locked": 12, "replication": 6}
    lock = path_of("locked", {**base, "kind": "locked", "cells": n_cells["locked"]}, pre.dataset)
    lib.assert_same(locked["average"]["sharpe"], annual_sharpe(lock.daily["excess"], 12), "locked",
                    1e-8)
    one = {r.name: r for r in pre.replication}[DATASET_REPL]
    rep = path_of("replication", {**base, "kind": "replication",
                                  "cells": n_cells["replication"]}, one.dataset)
    lib.assert_same(repl["average"]["sharpe"], annual_sharpe(rep.daily["excess"], 12),
                    "replication", 1e-8)

    markets = data.fetch_main(None, pd.Timestamp(pre.dev_end))["extra"]["markets"]
    benchmark = {"JKP capped US market": markets["jkp_mkt_excess"] + markets["rf"],
                 "French US market": markets["ff_mkt_rf"] + markets["rf"]}
    other = pd.read_parquet(c3.REIMPL / ID / "monthly.parquet")
    outside = lib.outside_headline(other["average"], dataset=head.dataset, candidate=ID,
                                   cash="zero", lag=0, ppy=12, source="reimpl_eq_composite")
    inputs = tier.from_results(
        pre, head, grid, benchmark=benchmark, prior_confirmed=True, tradable_declared=False,
        locked=lock, replications={DATASET_REPL: rep}, reimplementation=outside)
    check = tier.check(inputs)

    average_dev = head.daily["excess"]
    joined = pd.concat([average_dev, lock.daily["excess"]])
    six = locked["six_factor_reported_only"], dev["six_factor_reported_only"]
    agree = {"average": lib.agreement(average_dev, other["average"], 12)}
    for cell in grid.cells:
        key = validate.qv.combo_key(cell)
        name = f"{cell['groups']}|{cell['source']}|{cell['reset']}"
        agree[name] = lib.agreement(grid.excess[key], other[name], 12)
    rows = registry.read().query("candidate == @ID")
    countries = pd.read_csv(FOLDER / "replication_by_country.csv", index_col=[0, 1])
    by_country = countries.groupby(level="date").mean()
    result = {
        "candidate": ID, "title": pre.title, "team": "T3", "written": registry.utc_now(),
        "tier": check["tier"], "tier_with_pbo_gate": check["tier_with_pbo_gate"],
        "falsified": True, "criteria": check["criteria"], "failed": check["failed"],
        "missing": check["missing"],
        "falsifiers": {
            "1_development": {**dev["falsifiers"], "met": True},
            "2_locked_below_half": {**locked["falsifier_locked"],
                                    "met": locked["falsifier_locked"]["falsified_c11"]},
            "3_replication_t_below_1_5": {**repl["falsifier_replication"],
                                          "met": repl["falsifier_replication"]["below_1_5"]}},
        "stage_2_justified": False,
        "prereg": {k: frozen[k] for k in ("sha256", "terms_sha256", "commit", "time")},
        "code": {"frozen_commit": "85b0d53", "finished_at": c3.git("rev-parse", "HEAD")},
        "label": "upper bound: published monthly portfolios, lag 0, small stocks included",
        "unit": "active return = composite minus the market of the same source, net of an "
                "assumed cost; monthly, annualised with 12",
        "trials": {"own": registry.own_trials(ID), "registry_rows": len(rows),
                   "by_purpose": rows["purpose"].value_counts().to_dict(),
                   "programme_now": registry.count_trials()},
        "locked_reads": prereg.locked_reads(ID),
        "confirmatory_p": confirm.confirmatory_p(pre, head, benchmark=benchmark),
        "sets": {"dev": {**dev, "equity_month_end": curve(average_dev)},
                 "locked": {**locked, "equity_month_end": curve(lock.daily["excess"])},
                 DATASET_REPL: {**repl, "by_country_mean_ann": {
                     k: float(v) for k, v in (by_country.mean() * 12).items()},
                     "equity_month_end": curve(rep.daily["excess"])}},
        "alpha_against_factors": {"note": "six French factors, reported only (A6, A11)",
                                  "dev": six[1], "locked": six[0]},
        "correlations": c3.correlations(joined, {"development": ("2006-01-01", "2018-12-31"),
                                                 "locked": ("2019-01-01", "2025-12-31")},
                                        months=True),
        "reimplementation": agree,
        "record": {"tradable": False,
                   "not_tradable_reason": "published portfolios with hundreds of small stocks, "
                                          "same-close sorts; no price to trade",
                   "statistics_only": True, "daily_files": f"data/store/nl_results/{ID}/"},
    }
    lib.write_json(c3.RESULTS / ID / "result.json", result)
    print(check["tier"], check["tier_with_pbo_gate"], "failed", check["failed"], "missing",
          check["missing"])
    for n, one_ in check["criteria"].items():
        print(n, one_["sentence"])
    print({k: v for k, v in result["confirmatory_p"].items() if k != "tests"})
    for label, block in result["correlations"]["windows"].items():
        print(label, {k: None if v["correlation"] is None else round(v["correlation"], 2)
                      for k, v in block.items()})
    print("reimpl", agree["average"], np.max([v["sharpe_gap"] for v in agree.values()]))


if __name__ == "__main__":
    main()
