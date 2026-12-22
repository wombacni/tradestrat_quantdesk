"""Steps 6 and 7 for ``tsy_eom`` and ``muni_cef_january``: tier check, A9 p-value, correlations and
``result.json``, from the SAVED numbers and paths of the development run and of the one-time reads.

No strategy is run and bench.guard is not called. Loaded besides the saved files: SPY and IEF as
reference series, the committed lag-1 records of the six paper books, and the saved daily paths of
``stockbond_flow`` (development only).

    python scripts/nl/finish_t1/finish.py
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts" / "nl"), str(ROOT / "scripts" / "nl" / "data"), str(ROOT)]
STORE = Path(os.environ["QUANTDESK_STORE"])

import loaders_xasset  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402
from bench import confirm, prereg, registry, stats, tier, validate  # noqa: E402
from bench.engine import RunInfo  # noqa: E402
from finish_t4 import lib  # noqa: E402

RESULTS = ROOT / "docs" / "research" / "next-level" / "results"
SAVED = STORE / "nl_results"
BOOKS = ROOT / "history" / "snapshots" / "local-2026-12-21-lag1"
BOOK_CASH = {"mom_rot_ndx100": "tbill", "mom_rot_sp500": "tbill", "mom_rot_sectors": "tbill",
             "dual_momentum_etf": "tbill", "meanrev_etf_opt": "none", "portfolio_core": "tbill"}


def read(name: str, file: str) -> dict:
    return json.loads((RESULTS / name / f"{file}.json").read_text())


def daily_of(name: str, stem: str) -> pd.DataFrame:
    """The grid-average path of a saved run."""
    table = pd.read_csv(SAVED / name / f"{stem}_daily.csv", parse_dates=["date"])
    if "path" in table:
        table = table[table["path"] == "grid_average"].drop(columns="path")
    return table.set_index("date")


def reference(ticker: str) -> pd.Series:
    """Daily total return of an ETF."""
    level = loaders_xasset.load_etf_panel("adj_close", [ticker])[ticker].dropna()
    return level.pct_change(fill_method=None).dropna()


def headline(name: str, daily: pd.DataFrame, settings: dict, dataset: str) -> validate.Headline:
    return validate.Headline("grid_average", daily[list(validate.DAILY_COLUMNS)], None,
                             {**settings, "cells": 8}, dataset, 252, 1, name)


def _bill() -> tuple[pd.Series, pd.DatetimeIndex]:
    calendar = pd.read_parquet(STORE / "daily" / "SPY.parquet").index
    rate = pd.read_csv(STORE / "meta" / "rates.csv", parse_dates=["date"]).set_index("date")["dtb3"]
    on = rate.astype(float).reindex(calendar.union(rate.index)).ffill().reindex(calendar)
    return (on.shift(1) / 100 / 252).fillna(0.0), calendar


def correlations(paths: dict[str, pd.DataFrame]) -> dict:
    """Daily excess returns of the grid average against SPY, IEF and the six paper books."""
    if set(yaml.safe_load((ROOT / "config" / "paper.yaml").read_text())["books"]) != set(BOOK_CASH):
        raise AssertionError("the paper books changed")
    bill, calendar = _bill()
    spy, out = reference("SPY"), {}
    others = {"IEF": reference("IEF")}
    books = {}
    for book, cash in BOOK_CASH.items():
        frame = pd.read_csv(BOOKS / book / "returns.csv", parse_dates=["date"]).set_index("date")
        books[book] = lib.book_excess(lib.onto_calendar(frame, calendar), bill, cash)
    for period, daily in paths.items():
        rf = daily["rf"]
        spy_x = (spy.reindex(daily.index) - rf).dropna()
        rows = {"SPY": spy_x, "IEF": (others["IEF"].reindex(daily.index) - rf).dropna(), **books}
        out[period] = {k: lib.correlation_row(daily["excess"], v, spy_x) for k, v in rows.items()}
    out["definition"] = ("Pearson, daily excess returns on common days; 'worst': the days on which "
                         "SPY is in its lowest 20%")
    return out


def programme_dsr(excess: pd.Series, name: str) -> dict:
    """Deflated Sharpe with the registry as it is now."""
    own, every = registry.own_trial_sharpes(name), registry.trial_sharpes()
    n_own, n_all = registry.own_trials(name), registry.count_trials()
    return {"own": stats.dsr(excess, trial_sharpes=own, n_trials=n_own)["dsr"], "n_own": n_own,
            "programme": stats.dsr(excess, trial_sharpes=every, n_trials=n_all)["dsr"],
            "n_programme": n_all}


def years(daily: pd.DataFrame) -> dict:
    return stats.year_table(daily["excess"], daily["rf"])


def year_end_index(net: pd.Series) -> dict:
    wealth = 100 * (1 + net).cumprod()
    last = wealth.groupby(wealth.index.year).last()
    return {str(y): round(float(v), 1) for y, v in last.items()}


def common(name: str, dev: pd.DataFrame, locked: pd.DataFrame, settings: dict,
           dataset: str) -> tuple[dict, dict]:
    pre, frozen = prereg.require_frozen(name)
    head = headline(name, dev, settings, dataset)
    spy = reference("SPY")
    spy_dev = spy.reindex(dev.index) - dev["rf"]
    both = pd.DataFrame({"SPY": spy_dev, "IEF": reference("IEF").reindex(dev.index) - dev["rf"]})
    keep = both.dropna().index  # IEF starts on 2002-07-30
    fit = stats.newey_west_alpha(dev["excess"].loc[keep], both.loc[keep])
    dsr = programme_dsr(dev["excess"], name)
    head_sha = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True,
                              text=True, check=True).stdout.strip()
    out = {
        "candidate": name, "written": registry.utc_now(), "team": "T1", "role": pre.role,
        "prereg": {k: frozen[k] for k in ("sha256", "terms_sha256", "commit", "time")},
        "code_at_finish": head_sha, "costs": pre.costs, "lag": 1,
        "confirmatory_p": confirm.confirmatory_p(pre, head, spy=spy.reindex(dev.index)),
        "alpha_vs_SPY_and_IEF_together": {k: fit[k] for k in (
            "alpha_ann", "t_alpha", "betas", "t_betas", "r2")},
        "deflated_sharpe": dsr,
        "correlations": correlations({"development": dev, "locked": locked}),
        "locked_reads": prereg.locked_reads(name),
        "registry_rows": int((registry.read()["candidate"] == name).sum()),
    }
    base = {"candidate": name, "role": pre.role, "has_published_evidence": True,
            "needs_factors": False, "n_cells": 8, "prior_confirmed": True, "lag": 1,
            "dsr": dsr["own"], "n_trials": dsr["n_own"], "dsr_programme": dsr["programme"],
            "n_trials_programme": dsr["n_programme"], "pbo_gate": False, "locked_reads": 1}
    return out, base


def tier_block(inputs: dict, falsified: bool, why: str) -> dict:
    check = tier.check(tier.TierInputs(**inputs))
    return {"tier": "C" if falsified else check["tier"], "why": why, "falsified": falsified,
            "bench_mechanical": {"tier": check["tier"],
                                 "tier_with_pbo_gate": check["tier_with_pbo_gate"],
                                 "note": "the bench does not know the falsifiers"},
            "criteria": check["criteria"], "failed": check["failed"],
            "missing": check["missing"], "conditions": check["conditions"]}


def stockbond(dev: pd.DataFrame) -> dict:
    """Test 5 of the pre-registration: the relation to ``stockbond_flow``, development only."""
    other = pd.read_csv(SAVED / "stockbond_flow" / "dev_daily_headline.csv", parse_dates=["date"])
    other = other.set_index("date").reindex(dev.index)
    if other["excess"].isna().any():
        raise AssertionError("stockbond_flow does not cover the development days")
    calendar = other[["excess_calendar_IEF", "excess_calendar_TLT"]].mean(axis=1)
    x = dev["excess"]
    half = 0.5 * x + 0.5 * other["excess"]
    out = {"period": [str(dev.index[0].date()), str(dev.index[-1].date())],
           "correlation_with_its_grid_average": float(x.corr(other["excess"])),
           "correlation_with_its_calendar_leg": float(x.corr(calendar)),
           "sharpe_alone": stats.sharpe(x)["sharpe"],
           "sharpe_stockbond_flow": stats.sharpe(other["excess"])["sharpe"],
           "sharpe_half_and_half": stats.sharpe(half)["sharpe"]}
    registry.record_run(
        RunInfo("T1", "tsy_eom", "H1", "robustness",
                {"with": "stockbond_flow", "weights": "50/50"}),
        "ext/etf_daily", (dev.index[0].date(), dev.index[-1].date()), out["sharpe_half_and_half"],
        "test 5 of the pre-registration: both together, information only")
    return out


def agreement(name: str, dev: pd.DataFrame, file: str, column: str) -> dict:
    other = pd.read_csv(ROOT / "scripts" / "nl" / file, parse_dates=["date"]).set_index("date")
    return lib.agreement(dev["excess"], other[column])


def tsy() -> dict:
    name = "tsy_eom"
    d, lk = read(name, "dev"), read(name, "locked")
    reps = {n: read(name, f"replication_{n}") for n in (
        "non_us_bond_futures", "us_note_futures_before_the_paper")}
    dev, locked = daily_of(name, "dev"), daily_of(name, "locked")
    together = stockbond(dev)
    out, base = common(name, dev, locked, d["settings"], d["dataset"])
    agree = agreement(name, dev, "reimpl_tsy_eom/out/daily.csv", "avg_excess")
    h, mix = d["headline"], d["mix_spy"]
    inputs = {**base, "sharpe": h["sharpe"], "sharpe_lo": h["lo"], "sharpe_hi": h["hi"],
              "sharpe_2x": h["sharpe_double_cost"],
              "alpha_t_benchmark": d["alpha_ief_constant_exposure"]["t_alpha"],
              "mix_gain": mix["gain"], "mix_gain_lo": mix["lo"], "mix_gain_hi": mix["hi"],
              "mix_base": "SPY and T-bills", "pbo": d["pbo"]["pbo"],
              "locked_sharpe": lk["headline"]["sharpe"],
              "replications": tuple(tier.Replicated(n, r["net"]["sharpe"],
                                                    r["net"]["t_newey_west"]["t"])
                                    for n, r in reps.items()),
              "plateau_share": d["plateau_share"],
              "total_excess": d["without_best_10_days"]["total"],
              "year_share": d["year_share"]["year_share"],
              "total_without_best": d["without_best_10_days"]["total_without"],
              "tradable_declared": True, "whole_share_sharpe": d["whole_shares"]["sharpe"],
              "reimpl_correlation": agree["correlation"], "reimpl_sharpe_gap": agree["sharpe_gap"]}
    one = reps["non_us_bond_futures"]["falsifier_1"]
    etf_test = {k: {x: v[x] for x in ("mean_inside_avg_k", "mean_outside_avg_k", "falsified")}
                for k, v in d["etf_window_test"].items()}
    drop = ("windows",)
    out.update({
        "tier": tier_block(inputs, one["falsified"], "falsifier 1 met: pooled non-US bond "
                           "futures, net, t 1.15, needed 1.5 (ruling C14)"),
        "body_of_the_text": "If only the US shows it, the claim falls back to Tier B at most.",
        "falsifiers": {"1_replication_t": one,
                       "2_locked_window_mean": lk["falsifier_2"], "3_window_vs_rest": etf_test},
        "development": {**{k: d[k] for k in d if k not in (*drop, "probe", "data_files",
                                                           "tier_check_development_only")},
                        "windows": {k: v for k, v in d["windows"].items() if k != "returns"}},
        "locked": {**{k: lk[k] for k in lk if k not in drop},
                   "windows": {k: v for k, v in lk["windows"].items() if k != "returns"}},
        "replications": reps, "with_stockbond_flow": together,
        "reimplementation": agree,
        "year_end_index_net": {"development": year_end_index(dev["net"]),
                               "locked": year_end_index(locked["net"])},
        "record": {"tradable": True, "statistics_only": True,
                   "daily": "data/store/nl_results/tsy_eom/{dev,locked}_daily.csv",
                   "weights": "data/store/nl_results/tsy_eom/dev_held.parquet; locked: "
                              "scripts/nl/tests_tsy_eom/held.py (C15)"}})
    return out


def muni() -> dict:
    name = "muni_cef_january"
    d, lk = read(name, "dev"), read(name, "locked")
    reps = {n: read(name, f"replication_{n}") for n in (
        "single_state_funds", "national_funds_before_mub")}
    dev, locked = daily_of(name, "dev"), daily_of(name, "locked")
    out, base = common(name, dev, locked, d["settings"], "data/store/daily")
    agree = agreement(name, dev, "reimpl_muni_cef_january/out/daily.csv", "average__excess")
    g, mix, con = d["paths"]["grid_average"], d["mix_with_spy"], d["concentration"]
    conditions = {**d["conditions"], **lk["conditions"]}
    inputs = {**base, "sharpe": g["sharpe"]["sharpe"], "sharpe_lo": g["sharpe"]["lo"],
              "sharpe_hi": g["sharpe"]["hi"], "sharpe_2x": g["sharpe_2x"],
              "alpha_t_benchmark": d["alpha"]["vs_MUB"]["t_alpha"],
              "mix_gain": mix["gain"], "mix_gain_lo": mix["lo"], "mix_gain_hi": mix["hi"],
              "mix_base": "SPY and T-bills, 30% sleeve", "pbo": d["pbo_reported_only"]["pbo"],
              "locked_sharpe": lk["criterion_5"]["locked_sharpe"],
              "replications": tuple(tier.Replicated(n, r["criterion_6_bench"]["sharpe"],
                                                    r["criterion_6_bench"]["t"])
                                    for n, r in reps.items()),
              "plateau_share": d["plateau_share"],
              "total_excess": con["best_10_days"]["total"], "unit": "window",
              "year_share": con["largest_january_share"],
              "total_without_best": con["best_10_days"]["total_without"],
              "tradable_declared": None,  # MUB short and closing fills in the funds not verified
              "whole_share_sharpe": d["whole_shares"]["100000"]["sharpe"]["sharpe"],
              "reimpl_correlation": agree["correlation"], "reimpl_sharpe_gap": agree["sharpe_gap"],
              "conditions": tuple(conditions.items())}
    f1, f2 = d["falsifier_1"], lk["falsifier_2"]
    f3 = reps["single_state_funds"]["falsifier_3"]
    out.update({
        "tier": tier_block(inputs, f1["falsified"] or f2["falsified"] or f3["falsified"],
                           "falsifiers 1 and 2 met, criterion 5 failed (ruling C14)"),
        "falsifiers": {"1_development_t": f1, "2_locked_mean": f2, "3_state_funds": f3},
        "development": {k: v for k, v in d.items() if k not in ("data_coverage", "sources")},
        "locked": {k: v for k, v in lk.items() if k not in ("data_coverage", "sources")},
        "replications": {n: {k: v for k, v in r.items() if k not in ("data_coverage", "sources")}
                         for n, r in reps.items()},
        "reimplementation": agree,
        "equity_month_end": {"development": lib.month_end(dev["net"]),
                             "locked": lib.month_end(locked["net"])},
        "record": {"tradable": False, "statistics_only": False,
                   "not_tradable_reason": "rejected; short selling of MUB and closing fills in "
                                          "these funds at Alpaca were never verified",
                   "daily": "data/store/nl_results/muni_cef_january/*_daily.csv",
                   "weights": "data/store/nl_results/muni_cef_january/dev_held.parquet; locked: "
                              "scripts/nl/tests_muni_cef_january/held.py (C15)"}})
    return out


def main() -> None:
    for make in (tsy, muni):
        result = make()
        name = result["candidate"]
        lib.write_json(RESULTS / name / "result.json", result)
        t = result["tier"]
        print(name, t["tier"], t["bench_mechanical"], "failed", t["failed"], "missing",
              t["missing"])
        for n, c in t["criteria"].items():
            print(" ", n, c["sentence"])
        print("  A9", {k: result["confirmatory_p"][k] for k in ("p", "t", "alpha_ann")})
        print("  with SPY and IEF", result["alpha_vs_SPY_and_IEF_together"])
        for period in ("development", "locked"):
            print("  corr", period, {k: None if v["correlation"] is None else round(
                v["correlation"], 2) for k, v in result["correlations"][period].items()})
        print("  reimpl", result["reimplementation"], result.get("with_stockbond_flow"))


if __name__ == "__main__":
    main()
