"""result.json of mom_div or loser_eom from saved files: both volume versions (C11), both PBO
verdicts (A4), falsifiers, A9 p-value, re-implementation, correlations. Runs no strategy, reads no
locked data again and writes no registry row.

    QUANTDESK_STORE=<store> PYTHONPATH=scripts/nl:.:scripts/nl/data <python> \\
        scripts/nl/finish_t3/finish_stock.py mom_div | loser_eom
"""

from __future__ import annotations

import json
import sys

import common_t3 as c3
import lib
import pandas as pd
from bench import confirm, prereg, registry, stats, tier, validate

SETUP = {
    "mom_div": {
        "folder": "tests_mom_div", "module": "evaluate",
        "versions": {"": "traded", "adjvol_": "adjusted"},
        "reimpl": {"": "daily_traded.parquet", "adjvol_": "daily.parquet"},
        "curves": ["grid_average", "benchmark_ew", "five_name", "spy"],
        "replication": {"big_winners_outside_us": "monthly.parquet",
                        "big_winners_us_before_2005": "monthly.parquet"},
        "windows": {"development": ("2005-01-03", "2021-12-31"),
                    "locked": ("2022-01-03", "2026-12-11")},
        "code": "624fb9f"},
    "loser_eom": {
        "folder": "tests_loser_eom", "module": "loser_eval",
        "versions": {"": "deciding", "adjvol_": "adjusted_volume"},
        "reimpl": {"": "daily.parquet", "adjvol_": "daily.parquet"},
        "curves": ["grid_average", "hedge"],
        "replication": {"emerging_and_canada": "daily.parquet",
                        "us_before_1980": "daily.parquet"},
        "windows": {"development": ("2005-01-03", "2018-12-31"),
                    "locked": ("2019-01-02", "2026-12-11")},
        "code": "624fb9f"},
}


def reimplementation(candidate: str, prefix: str) -> dict[str, pd.Series]:
    """{path name of the developer: excess returns of the re-implementer}."""
    frame = pd.read_parquet(c3.REIMPL / candidate / SETUP[candidate]["reimpl"][prefix])
    if candidate == "mom_div":
        out = {"grid_average": frame["excess_grid_average"],
               "benchmark_ew": frame["excess_ew"], "five_name": frame["excess_five_name"]}
        for signal in ("raw", "raw_plus_residual"):
            for n in (30, 50, 100):
                out[f"cell_{signal}_n{n}"] = frame[f"excess_{signal}_n{n}"]
        return out
    version = "deciding" if prefix == "" else "frozen_adj"
    out = {"grid_average": frame[f"{version}__grid_average__excess"]}
    for losers in ("decile", "quintile"):
        for weight, short in (("dollar_volume", "dv"), ("equal", "eq")):
            for window in ("w9_4", "w8_3"):
                out[f"cell_{losers}_{weight}_{window}"] = \
                    frame[f"{version}__{losers}_{short}_{window}__excess"]
    return out


# ------------------------------------------------------------------------------- falsifiers
def falsifiers_mom_div(dev: dict, locked: dict, reps: dict) -> dict:
    abroad = reps["big_winners_outside_us"]["evaluated"]

    def gap(block):
        return block["five_name"]["sharpe_grid_minus_five"]

    two = {"deciding": {"development": gap(dev), "locked": gap(locked)},
           "adjusted": {"development": gap(dev["adjusted"]), "locked": gap(locked["adjusted"])}}
    three = {v: {"development": a["residual_against_raw"], "locked": b["residual_against_raw"]}
             for v, a, b in (("deciding", dev, locked),
                             ("adjusted", dev["adjusted"], locked["adjusted"]))}
    return {
        "1_non_us_big_winners_not_positive": {
            "rule": "mean after 1% a year cost, pooled non-US set, from 2010",
            "mean_ann": abroad["mean_ann"], "t": abroad["newey_west"]["t"],
            "met": abroad["mean_ann"] <= 0},
        "2_not_better_than_five_names": {
            "rule": "C5.5: Sharpe difference positive in development and in the locked period",
            **two, "met": any(x["diff"] <= 0 for v in two.values() for x in v.values())},
        "3_residual_not_better_than_raw": {
            "rule": "C5.6: both periods; the text names no measure", **three, "met": False,
            "note": "By Sharpe the residual cells lead by at most 0.02, by mean return they trail "
                    "in both periods: a tie. In the file this only drops the residual signal."}}


def falsifiers_loser_eom(dev: dict, locked: dict, reps: dict) -> dict:
    jkp = reps["emerging_and_canada"]["daily"]
    three = json.loads((c3.DAILY / "loser_eom" / "dev" / "falsifier3.json").read_text())
    return {
        "1_jkp_not_higher_in_the_window": {"rule": "Newey-West t of at least 1.5", **jkp,
                                           "met": not (jkp["mean_ann"] > 0 and jkp["t"] >= 1.5)},
        "2_not_positive_at_double_cost": {"rule": "development, both volume versions",
                                          **dev["falsifier2"], "met": dev["falsifier2"][
                                              "falsified"]},
        "3_window_not_lower": {"rule": "C5.11, development", **three,
                               "met": any(v["falsified"] for v in three.values()
                                          if isinstance(v, dict) and "falsified" in v)}}


# ------------------------------------------------------------------------------- comparison
def scaled_five_names(run: dict) -> dict:
    """Arithmetic on saved paths (C22), no trial: the five-name book held at the constant share of
    the account that gives it the volatility of the grid average, the rest in T-bills. The share
    is known only afterwards and the small cost of keeping it constant is left out."""
    grid, five = (run["paths"][n]["daily"] for n in ("grid_average", "five_name"))
    share = float(grid["excess"].std() / five["excess"].std())
    net = five["rf"] + share * five["excess"]

    def line(net_: pd.Series, excess: pd.Series) -> dict:
        return {"sharpe": stats.sharpe(excess)["sharpe"],
                "vol_ann": float(excess.std() * 252**0.5),
                "cagr_net": float((1 + net_).prod() ** (252 / len(net_)) - 1),
                "max_drawdown": stats.drawdown(net_)["depth"]}

    return {"share_in_five_names": share, "grid_average": line(grid["net"], grid["excess"]),
            "five_name": line(five["net"], five["excess"]),
            "five_name_scaled": line(net, share * five["excess"]),
            "note": "share fixed with hindsight, per period; arithmetic, not a tested rule"}


# ------------------------------------------------------------------------------- the bar
def one_version(candidate: str, mod, pre, prefix: str, dev: dict, locked: dict, reps: dict
                ) -> tuple[dict, dict, dict]:
    paths = dev["paths"]
    saved = dev["shares_summary"][prefix + "all_cells"]
    if candidate == "mom_div":
        own = mod.view(paths, prefix)
        grid = mod._results_from_paths(own, pre)
        benchmark = {"equal weight": own["benchmark_ew"]["daily"]["net"],
                     "SPY": own["spy"]["daily"]["net"]}
        book = mod.SharesPath(saved, pre)
    else:
        grid = mod._grid_result(paths, pre, prefix)
        benchmark = {"SPY": paths["hedge"]["daily"]["net"]}
        book = mod.SimpleNamespace(
            comparison=saved["comparison"], daily=saved["daily"], held=None,
            diagnostics={"settings": saved["settings"]}, ppy=252, dataset=pre.dataset,
            info=mod.run_info("loser_eom_whole_shares", "dev"))
    head = validate.headline(pre, grid)
    average = locked["paths"][prefix + "grid_average"]
    lock = validate.Headline(
        "grid_average", average["daily"][list(validate.DAILY_COLUMNS)], None,
        average["settings"], pre.dataset, 252, 1, candidate)
    other = reimplementation(candidate, prefix)
    outside = lib.outside_headline(other["grid_average"], dataset=pre.dataset,
                                   candidate=candidate, cash=pre.cash, lag=1,
                                   source=f"reimpl_{candidate}")
    inputs = tier.from_results(
        pre, head, grid, benchmark=benchmark, prior_confirmed=True, tradable_declared=True,
        locked=lock, replications=reps, shares=book, reimplementation=outside)
    agree = {name: lib.agreement(
        paths[prefix + name if prefix + name in paths else name]["daily"]["excess"], series)
        for name, series in other.items()}
    return tier.check(inputs), confirm.confirmatory_p(pre, head, benchmark=benchmark), agree


def main(candidate: str) -> None:
    setup = SETUP[candidate]
    sys.path.insert(0, str(c3.ROOT / "scripts" / "nl" / setup["folder"]))
    mod = __import__(setup["module"])
    pre, frozen = prereg.require_frozen(candidate)
    folder = c3.DAILY / candidate
    dev, locked = mod.load(folder / "dev"), mod.load(folder / "locked")
    numbers = {k: json.loads((folder / k / "stats.json").read_text()) for k in ("dev", "locked")}
    for period, run in (("dev", dev), ("locked", locked)):
        for prefix in setup["versions"]:
            name = prefix + "grid_average"
            lib.assert_same(numbers[period]["paths"][name]["sharpe"],
                            stats.sharpe(run["paths"][name]["daily"]["excess"])["sharpe"],
                            f"{period} {name}")
    reps, rep_numbers = {}, {}
    for name, file in setup["replication"].items():
        one = {r.name: r for r in pre.replication}[name]
        daily = pd.read_parquet(folder / "replication" / name / file)
        rep_numbers[name] = json.loads(
            (folder / "replication" / name / "stats.json").read_text())
        reps[name] = validate.Headline(
            "single", daily[list(validate.DAILY_COLUMNS)], None,
            {"kind": "replication", "lag": 0, "cash": "zero", "execution": None, "cells": 1},
            one.dataset, one.ppy or 252, 0, candidate)
    checks, p_values, agree = {}, {}, {}
    for prefix, label in setup["versions"].items():
        checks[label], p_values[label], agree[label] = one_version(
            candidate, mod, pre, prefix, dev, locked, reps)
    deciding, beside = setup["versions"].values()
    both = {}
    for n in checks[deciding]["criteria"]:
        a = [checks[v]["criteria"][n]["passed"] for v in (deciding, beside)]
        both[n] = False if False in a else (None if None in a else True)
    order = "CBA"
    mechanical = {gate: min((checks[v][gate] for v in (deciding, beside)), key=order.index)
                  for gate in ("tier", "tier_with_pbo_gate")}
    joined = pd.concat([dev["paths"]["grid_average"]["daily"]["excess"],
                        locked["paths"]["grid_average"]["daily"]["excess"]])
    rows = registry.read().query("candidate == @candidate")
    falsified = globals()[f"falsifiers_{candidate}"](numbers["dev"], numbers["locked"],
                                                     rep_numbers)
    result = {
        "candidate": candidate, "title": pre.title, "team": "T3", "written": registry.utc_now(),
        "tier": "C", "falsified": any(f["met"] for f in falsified.values()),
        "tier_by_criteria": mechanical["tier"],
        "tier_by_criteria_with_pbo_gate": mechanical["tier_with_pbo_gate"],
        "tier_reason": "C16: a candidate that meets one of its own frozen falsifiers is Tier C",
        "criteria": checks[deciding]["criteria"],
        "criteria_adjusted_volume": checks[beside]["criteria"], "passed_in_both": both,
        "falsifiers": falsified,
        "prereg": {k: frozen[k] for k in ("sha256", "terms_sha256", "commit", "time")},
        "code": {"frozen_commit": setup["code"], "finished_at": c3.git("rev-parse", "HEAD")},
        "versions": {deciding: "dollar volume as traded, decides (C11)",
                     beside: "adjusted close x volume, as first frozen, shown beside it"},
        "costs": pre.costs, "lag": 1,
        "trials": {"own": registry.own_trials(candidate), "registry_rows": len(rows),
                   "by_purpose": rows["purpose"].value_counts().to_dict(),
                   "invalid": int(rows["invalid"].sum()),
                   "programme_now": registry.count_trials()},
        "locked_reads": prereg.locked_reads(candidate),
        "confirmatory_p": max(p_values.values(), key=lambda x: x["p"]),
        "confirmatory_p_by_version": p_values,
        "sets": {"dev": {k: v for k, v in numbers["dev"].items() if k != "tier"},
                 "locked": numbers["locked"], **rep_numbers},
        "curves_month_end": {
            period: {name: lib.month_end(run["paths"][name]["daily"]["net"])
                     for name in setup["curves"]}
            for period, run in (("dev", dev), ("locked", locked))},
        "monthly_net": {
            period: lib.monthly_returns(run["paths"]["grid_average"]["daily"]["net"])
            for period, run in (("dev", dev), ("locked", locked))},
        "correlations": c3.correlations(joined, setup["windows"]),
        "reimplementation": agree,
        "record": {"tradable": True, "statistics_only": False,
                   "daily_files": f"data/store/nl_results/{candidate}/"},
    }
    if candidate == "mom_div":
        result["five_names_at_equal_volatility"] = {
            "development": scaled_five_names(dev), "locked": scaled_five_names(locked)}
        print(json.dumps(result["five_names_at_equal_volatility"], indent=1))
    lib.write_json(c3.RESULTS / candidate / "result.json", result)
    for label, check in checks.items():
        print(label, check["tier"], check["tier_with_pbo_gate"], "failed", check["failed"],
              "missing", check["missing"])
        for n, one in check["criteria"].items():
            print(" ", n, one["sentence"])
        print("  p", {k: v for k, v in p_values[label].items() if k != "tests"},
              "reimpl", agree[label]["grid_average"])
    for label, block in result["correlations"]["windows"].items():
        print(label, {k: None if v["correlation"] is None else round(v["correlation"], 2)
                      for k, v in block.items()})
    print({k: v["met"] for k, v in falsified.items()}, result["trials"])


if __name__ == "__main__":
    main(sys.argv[1])
