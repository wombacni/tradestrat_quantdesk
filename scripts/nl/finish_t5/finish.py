"""Steps 6 and 7 of TEAM_RULES.md for team T5, from SAVED paths and numbers only: tier check with
both verdicts of amendment A4, correlations, the A9 p-value and result.json.

No strategy is run and bench.guard is not called. Every Sharpe taken from a saved file is
recomputed from the saved daily path and must agree.

    QUANTDESK_STORE=... python scripts/nl/finish_t5/finish.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    sys.path.insert(0, str(_p))

import loaders_factors  # noqa: E402
import loaders_xasset  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from bench import confirm, prereg, registry, stats, tier  # noqa: E402
from finish_t4 import lib  # noqa: E402
from finish_t4.finish_ind_trend import (  # noqa: E402
    BOOK_CASH,
    BOOKS_RUN,
    STORE,
    bill_of_team_1a,
)

from quantdesk.validation import annual_sharpe  # noqa: E402

RESULTS = ROOT / "docs" / "research" / "next-level" / "results"
DAILY = STORE / "nl_results"
FF = ["mkt_rf", "smb", "hml", "rmw", "cma", "mom"]


def load(name: str) -> dict:
    return json.loads((RESULTS / f"{name}.json").read_text())


def daily(path: str) -> pd.DataFrame:
    return pd.read_csv(DAILY / f"{path}.csv", index_col=0, parse_dates=True)


def checked(x: pd.Series, saved: float, what: str) -> float:
    lib.assert_same(saved, annual_sharpe(x, 252), what, tol=1e-6)
    return float(saved)


def alpha_t(x: pd.Series, bench: pd.Series) -> dict:
    fit = stats.newey_west_alpha(x, bench.reindex(x.index))
    return {"alpha_ann": fit["alpha_ann"], "t": fit["t_alpha"],
            "p": confirm.one_sided_p(fit["t_alpha"], fit["p_alpha"]), "n_obs": fit["n_obs"]}


def etf_returns(tickers: list[str]) -> pd.DataFrame:
    return loaders_xasset.load_etf_panel("adj_close", tickers).pct_change(fill_method=None)


def equity_factors(x: pd.Series) -> dict:
    """Reported only (section 4): market, size, value, profitability, investment, momentum."""
    f = loaders_factors.french_us_factors(model="all")[FF].dropna()
    both = x.index.intersection(f.index)
    fit = stats.newey_west_alpha(x.loc[both], f.loc[both])
    return {"factors": FF, "alpha_ann": fit["alpha_ann"], "t": fit["t_alpha"],
            "betas": fit["betas"], "t_betas": fit["t_betas"], "last": str(both[-1].date()),
            "n_obs": fit["n_obs"]}


def correlations(windows: dict[str, pd.DataFrame]) -> dict:
    """``windows``: label -> frame with ``excess`` and ``rf``."""
    etf = etf_returns(["SPY", "IEF"])
    bill, calendar = bill_of_team_1a()
    books = {}
    for book, cash in BOOK_CASH.items():
        path = ROOT / "history" / "snapshots" / BOOKS_RUN / book / "returns.csv"
        frame = pd.read_csv(path, parse_dates=["date"]).set_index("date")
        books[book] = lib.book_excess(lib.onto_calendar(frame, calendar), bill, cash)
    out = {}
    for label, d in windows.items():
        ref = {k: (etf[k].reindex(d.index) - d["rf"]).dropna() for k in etf}
        out[label] = {k: lib.correlation_row(d["excess"], s, ref["SPY"])
                      for k, s in {**ref, **books}.items()}
    return {"definition": "daily excess returns on common days; 'worst': days on which SPY is in "
                          "its lowest 20%", "books": f"history/snapshots/{BOOKS_RUN} (lag 1)",
            "windows": out}


def path_block(net: pd.Series) -> dict:
    return {"equity_month_end": lib.month_end(net), "monthly_net": lib.monthly_returns(net)}


def trials(candidate: str) -> dict:
    frame = registry.read().query("candidate == @candidate")
    return {"own": registry.own_trials(candidate), "registry_rows": len(frame),
            "by_purpose": frame["purpose"].value_counts().to_dict(),
            "programme_now": registry.count_trials()}


def deflated(x: pd.Series, candidate: str) -> dict:
    """As tier.from_results counts them when more than the grid was tried."""
    n, spread = registry.own_trials(candidate), registry.own_trial_sharpes(candidate)
    every, n_every = registry.trial_sharpes(), registry.count_trials()
    return {"own": stats.dsr(x, trial_sharpes=spread, n_trials=n),
            "programme": stats.dsr(x, trial_sharpes=every, n_trials=n_every)}


def frozen_row(candidate: str):
    pre, frozen = prereg.require_frozen(candidate)
    return pre, {k: frozen[k] for k in ("sha256", "terms_sha256", "commit", "time")}


def finish(pre, frozen: dict, inputs: tier.TierInputs, falsified: list[str], body: dict) -> None:
    check = tier.check(inputs)
    out = {
        "candidate": pre.id, "title": pre.title, "written": registry.utc_now(), "team": "T5",
        "tier": "C" if falsified else check["tier"], "falsified": bool(falsified),
        "falsified_by": falsified, "tier_by_criteria": check["tier"],
        "tier_by_criteria_with_pbo_gate": check["tier_with_pbo_gate"],
        "criteria": check["criteria"], "failed": check["failed"], "missing": check["missing"],
        "max_tier": check["max_tier"], "prereg": frozen, "role": pre.role, "costs": pre.costs,
        "trials": trials(pre.id), "locked_reads": prereg.locked_reads(pre.id), **body}
    lib.write_json(RESULTS / pre.id / "result.json", out)
    print(f"\n{pre.id}: tier {out['tier']}, by criteria {check['tier']} / with PBO gate "
          f"{check['tier_with_pbo_gate']}; falsified by {falsified}; failed {check['failed']}, "
          f"missing {check['missing']}")
    for n, c in check["criteria"].items():
        print(f"  {n}. {c['name']}: {c['sentence']}")
    print("  A9:", body["confirmatory_p"])


# ------------------------------------------------------------------------ index_reversal_live
def index_reversal() -> None:
    cid = "index_reversal_live"
    pre, frozen = frozen_row(cid)
    dev, locked = load(f"{cid}/dev"), load(f"{cid}/locked")
    funds, dax = load(f"{cid}/rep_mid_small"), load(f"{cid}/rep_dax")
    d, lo = daily(f"{cid}/dev_daily"), daily(f"{cid}/locked_daily")
    fd, xd = daily(f"{cid}/rep_mid_small_daily"), daily(f"{cid}/rep_dax_daily")
    a = dev["form_1540"]["average"]
    x = d["1540_excess"]
    checked(x, a["sharpe"]["sharpe"], "dev")
    checked(lo["1540_excess"], locked["form_1540"]["average"]["sharpe"]["sharpe"], "locked")
    checked(xd["1710_excess"], dax["form_1710"]["average"]["sharpe"]["sharpe"], "dax")
    checked(fd["lag1_excess"], funds["at_2bp"]["sharpe"]["sharpe"], "funds")
    against = {k: alpha_t(x, d[f"ret_{k}"] - d["rf"]) for k in ("SPY", "blend")}
    worst = max(against, key=lambda k: against[k]["p"])
    plain = dax["statistics_1710"]["average"]["plain_net_excess"]
    matched = dax["statistics_1710"]["average"]["minus_exposure_times_index"]
    strict = min((plain, matched), key=lambda s: s["t"])
    other = daily(f"{cid}/reimpl_dev_daily")
    same = {form: lib.agreement(d[f"{key}_excess"], other[f"{form}__mean__excess"])
            for form, key in (("f1540", "1540"), ("lag1", "lag1"))}
    dax_other = daily(f"{cid}/reimpl_dax_daily")
    dsr = deflated(x, cid)
    inputs = tier.TierInputs(
        candidate=cid, role=pre.role, has_published_evidence=True, needs_factors=False,
        n_cells=8, prior_confirmed=True, lag=0, execution="intraday_1540",
        intraday_probe=load(f"{cid}/probe")["ok"], sharpe=a["sharpe"]["sharpe"],
        sharpe_lo=a["sharpe"]["lo"], sharpe_hi=a["sharpe"]["hi"],
        sharpe_2x=annual_sharpe(d["1540_excess_2x"], 252),
        alpha_t_benchmark=against[worst]["t"], alpha_t_factors=against["SPY"]["t"],
        dsr=dsr["own"]["dsr"], n_trials=dsr["own"]["n_trials"],
        dsr_programme=dsr["programme"]["dsr"], n_trials_programme=dsr["programme"]["n_trials"],
        pbo=dev["form_1540"]["pbo_reported_only"]["pbo"], pbo_gate=False,
        locked_sharpe=annual_sharpe(lo["1540_excess"], 252), locked_reads=1,
        replications=(
            tier.Replicated("mid_and_small_caps_lag1 (at 5 bp, C6.7)",
                            funds["at_5bp"]["sharpe"]["sharpe"], funds["at_5bp"]["t"]),
            tier.Replicated("dax_minute_bars (stricter statistic, C6.11)",
                            strict["sharpe"]["sharpe"], strict["t"])),
        plateau_share=dev["form_1540"]["plateau_share"],
        total_excess=float(np.prod(1 + x) - 1), year_share=stats.year_share(x)["year_share"],
        total_without_best=stats.drop_best_days(x, 10)["total_without"], tradable_declared=True,
        whole_share_sharpe=dev["whole_shares"]["sharpe"]["sharpe"],
        reimpl_correlation=same["f1540"]["correlation"],
        reimpl_sharpe_gap=same["f1540"]["sharpe_gap"], max_tier=pre.max_tier)

    def form(block: dict, frame: pd.DataFrame, key: str) -> dict:
        return {"average": block["average"], "cells": block["cells"],
                "plateau_share": block["plateau_share"], "pbo": block["pbo_reported_only"],
                **path_block(frame[f"{key}_net"])}

    pooled = pd.concat([x, lo["1540_excess"]])
    spy = pd.concat([d["ret_SPY"] - d["rf"], lo["ret_SPY"] - lo["rf"]])
    finish(pre, frozen, inputs, [k for k, v in locked["falsified"].items() if v], {
        "execution": "signal from bars complete by 15:40 ET, fill at the close of the same day",
        "sets": {
            "dev": {"form_1540": form(dev["form_1540"], d, "1540"),
                    "form_lag1": form(dev["form_lag1"], d, "lag1"),
                    "paired_1540_minus_lag1": dev["paired_1540_minus_lag1"],
                    "benchmark_50_50": lib.month_end(d["ret_blend"], index_digits=1)},
            "locked": {"form_1540": form(locked["form_1540"], lo, "1540"),
                       "form_lag1": form(locked["form_lag1"], lo, "lag1"),
                       "paired_1540_minus_lag1": locked["paired_1540_minus_lag1"],
                       "benchmark_50_50": lib.month_end(lo["ret_blend"], index_digits=1)},
            "mid_and_small_caps_lag1": {"form_lag1": form(funds["form_lag1"], fd, "lag1"),
                                        "at_2bp": funds["at_2bp"], "at_5bp": funds["at_5bp"],
                                        "cells_at_5bp": funds["cells_at_5bp"]},
            "dax_minute_bars": {"form_1710": form(dax["form_1710"], xd, "1710"),
                                "form_lag1": form(dax["form_lag1"], xd, "lag1"),
                                "statistics_1710": dax["statistics_1710"],
                                "statistics_lag1": dax["statistics_lag1_beside"],
                                "paired_1710_minus_lag1": dax["paired_1710_minus_lag1"]}},
        "falsifiers": locked["falsified"],
        "alpha_against_factors_reported": {"dev": equity_factors(x),
                                           "locked": equity_factors(lo["1540_excess"])},
        "dev_and_locked_together_description_only": {
            "sharpe": stats.bootstrap_sharpe(pooled), "alpha_SPY": alpha_t(pooled, spy),
            "best_10_days": stats.drop_best_days(pooled, 10)},
        "deflated_sharpe": dsr,
        "confirmatory_p": {"id": cid, "role": pre.role, "against": worst, **against[worst],
                           "tests": against},
        "correlations": correlations({"development": d.assign(excess=x),
                                      "locked": lo.assign(excess=lo["1540_excess"])}),
        "whole_shares": dev["whole_shares"], "reimplementation": same,
        "dax_check_C18_C20": {
            "purpose": "arithmetic check after the read; no trial, no influence on the tier",
            "first_run": "2026-12-22T05:48:23Z, unchanged code, stopped in the file loader "
                         "before any number",
            "second_run": "2026-12-22T05:52:44Z, two loader lines changed (commit 92afaeb)",
            "agreement": {form: lib.agreement(xd[f"{form}_excess"], dax_other[f"{key}"])
                          for form, key in (("1710", "f1710__mean__excess"),
                                            ("lag1", "lag1__mean__excess"))}},
        "robustness_fred_vix": {"dev": dev["robustness_fred_vix"].get("sharpe_minus_primary"),
                                "locked": locked["robustness_fred_vix"]["sharpe_minus_primary"]},
        "record": {"tradable": True, "statistics_only": True,
                   "statistics_only_note": "one or two instruments dominate (SPY, QQQ, DAX)",
                   "daily_files": f"data/store/nl_results/{cid}/",
                   "weights": "not saved; exposure and turnover a day are in the daily files"}})


# ----------------------------------------------------------------------------- stockbond_flow
def uk_after_the_fact(uk: pd.Series) -> dict:
    """NOT pre-registered, decides nothing: is the UK result more than plain reversal?"""
    r = pd.DataFrame({k: loaders_xasset.load_futures_returns(k).squeeze()
                      for k in ("FTSE100", "GILT")})
    r = r[r.index.isin(uk.index)].reindex(uk.index).fillna(0.0)
    spread = r["FTSE100"] - r["GILT"]
    r["rev5"] = -np.sign(spread.shift(2).rolling(5).sum()).fillna(0.0) * spread
    fit = stats.newey_west_alpha(uk, r)
    parts = {k: {"sharpe": annual_sharpe(v, 252), "t": stats.mean_t(v)["t"], "n": len(v)}
             for k, v in (("to_1997-08", uk[:"1997-08-31"]), ("from_1997-09", uk["1997-09-01":]),
                          ("from_2010", uk["2010-01-01":]))}
    return {"label": "after the fact, on the saved path of the one read; decides nothing",
            "alpha_ann_against_FTSE_GILT_rev5": fit["alpha_ann"], "t": fit["t_alpha"],
            "betas": fit["betas"], "t_betas": fit["t_betas"], "periods": parts}


def stockbond() -> None:
    cid = "stockbond_flow"
    pre, frozen = frozen_row(cid)
    dev, locked, rep = (load(f"{cid}/{n}") for n in ("dev", "locked", "replication"))
    d, lo = daily(f"{cid}/dev_daily_headline"), daily(f"{cid}/locked_daily_headline")
    uk = daily(f"{cid}/replication_daily_uk")["set_average"]
    gj = daily(f"{cid}/replication_daily_germany_and_japan")["set_average"]
    pool = daily(f"{cid}/replication_daily_pooled")["net"]
    a, x = dev["grid_average"], d["excess"]
    checked(x, a["sharpe"]["sharpe"], "dev")
    checked(lo["excess"], locked["grid_average"]["sharpe"]["sharpe"], "locked")
    etf = etf_returns(["SPY", "IEF"])
    against = {"SPY": alpha_t(x, etf["SPY"].reindex(x.index) - d["rf"])}
    lib.assert_same(against["SPY"]["t"], a["alpha"]["SPY"]["t_alpha"], "alpha t", tol=1e-6)
    sets = []
    for name, path in (("uk", uk), ("germany_and_japan", gj)):
        s = rep[name]["set_average"]
        checked(path, s["sharpe"]["sharpe"], name)
        sets.append(tier.Replicated(name, s["sharpe"]["sharpe"], s["newey_west_mean"]["t"]))
    checked(pool, rep["pooled"]["result"]["sharpe"]["sharpe"], "pooled")
    same = lib.agreement(x, daily(f"{cid}/reimpl_daily")["excess_mean"])
    dsr = deflated(x, cid)
    inputs = tier.TierInputs(
        candidate=cid, role=pre.role, has_published_evidence=True, needs_factors=True, n_cells=6,
        prior_confirmed=True, lag=1, sharpe=a["sharpe"]["sharpe"], sharpe_lo=a["sharpe"]["lo"],
        sharpe_hi=a["sharpe"]["hi"], sharpe_2x=a["sharpe"]["sharpe_2x"],
        alpha_t_benchmark=against["SPY"]["t"],
        alpha_t_factors=a["alpha"]["SPY_IEF_rev5"]["t_alpha"],
        dsr=dsr["own"]["dsr"], n_trials=dsr["own"]["n_trials"],
        dsr_programme=dsr["programme"]["dsr"], n_trials_programme=dsr["programme"]["n_trials"],
        pbo_gate=False, locked_sharpe=locked["grid_average"]["sharpe"]["sharpe"], locked_reads=1,
        replications=tuple(sets), plateau_share=dev["plateau_share"],
        total_excess=float(np.prod(1 + x) - 1), year_share=stats.year_share(x)["year_share"],
        total_without_best=stats.drop_best_days(x, 10)["total_without"], tradable_declared=True,
        whole_share_sharpe=dev["whole_shares"]["sharpe"]["sharpe"],
        reimpl_correlation=same["correlation"], reimpl_sharpe_gap=same["sharpe_gap"],
        max_tier=pre.max_tier)
    one = rep["pooled"]["falsified_if_sharpe_at_or_below_zero_or_t_below_1.5"]
    in_dev = list(dev["falsified_if_development"].values())
    flags = {"1 pooled replication": one, "2 development interval includes zero": in_dev[0],
             "3 alpha t below 2 against SPY, IEF, rev5": in_dev[1],
             "ruling: locked period at or below zero": {
                 "sharpe": inputs.locked_sharpe,
                 "triggered": locked["failed_locked_at_or_below_zero"]}}
    split = pd.DataFrame({k: {m: v for m, v in c["return_split"].items() if m != "unit"}
                          for k, c in dev["cells"].items()}).mean(axis=1).to_dict()
    finish(pre, frozen, inputs, [k for k, v in flags.items() if v["triggered"]], {
        "execution": "lag 1: signal through the close of F-1, fill at the close of F",
        "sets": {
            "dev": {"average": a, "cells": dev["cells"], **path_block(d["net"]),
                    "lag0_upper_bound": dev["lag0_upper_bound"],
                    "return_split_mean_of_cells": split},
            "locked": {"average": locked["grid_average"], "cells": locked["cells"],
                       **path_block(lo["net"])},
            "uk": {k: rep["uk"][k] for k in ("set_average", "cells", "countries")}
            | path_block(uk),
            "germany_and_japan": {k: rep["germany_and_japan"][k] for k in (
                "set_average", "cells", "countries", "per_country",
                "set_average_from_first_fill_day")} | path_block(gj),
            "pooled": rep["pooled"] | path_block(pool)},
        "uk_after_the_fact": uk_after_the_fact(uk),
        "falsifiers": flags, "deflated_sharpe": dsr,
        "confirmatory_p": {"id": cid, "role": pre.role, "against": "SPY", **against["SPY"],
                           "tests": against},
        "correlations": correlations({"development": d, "locked": lo}),
        "whole_shares": dev["whole_shares"], "reimplementation": {"average": same},
        "record": {"tradable": True, "statistics_only": True,
                   "statistics_only_note": "three instruments; replication on futures",
                   "daily_files": f"data/store/nl_results/{cid}/",
                   "weights": "not saved; exposure and turnover a day are in the daily files"}})


if __name__ == "__main__":
    index_reversal()
    stockbond()
