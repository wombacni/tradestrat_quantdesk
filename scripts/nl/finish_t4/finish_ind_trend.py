"""Finishing steps 6 and 7 (TEAM_RULES.md) for ``ind_trend``: tier check, correlations and
result.json, all from the SAVED paths of the development run and of the one read. Records for the
site are written centrally later; result.json says under ``record`` what that writer needs.

No strategy is run and bench.guard is not called: the locked and replication paths come from the
parquet files of that read. Loaded besides them: SPY, IEF and the French market factor as
reference series, and the committed lag-1 records of the six paper books.

    python scripts/nl/finish_t4/finish_ind_trend.py [--out FOLDER]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl", ROOT / "scripts" / "nl" / "data", ROOT):
    sys.path.insert(0, str(_p))
MAIN = Path(".")
STORE = Path(os.environ.setdefault("QUANTDESK_STORE", str(MAIN / "data" / "store")))

import loaders_xasset  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402
from bench import confirm, engine, prereg, registry, stats, tier, validate  # noqa: E402
from finish_t4 import lib  # noqa: E402
from tests_ind_trend import data as reference  # noqa: E402

CANDIDATE = "ind_trend"
NUMBERS = ROOT / "docs" / "research" / "next-level" / "results" / CANDIDATE
DEV_RUN, READ_RUN = "dev_20261222T020152Z", "read_20261222T021129Z"
DEV_WINDOW, LOCKED_WINDOW = ("2000-01-03", "2018-12-31"), ("2019-01-02", "2026-10-30")
SETS = ("dev", "locked", "us_1946_1999", "country_indices")
REPLICATIONS = SETS[2:]
HYPOTHESIS = {"candidate": "H1", "B1": "H1-B1", "B2": "H1-B2"}
BOOKS_RUN = "local-2026-12-21-lag1"
# how idle cash sits in each record's ``ret``: earns the T-bill, or nothing (team 1A's table;
# portfolio_core mixes both and is taken as "tbill")
BOOK_CASH = {"mom_rot_ndx100": "tbill", "mom_rot_sp500": "tbill", "mom_rot_sectors": "tbill",
             "dual_momentum_etf": "tbill", "meanrev_etf_opt": "none", "portfolio_core": "tbill"}
VERDICT_TEXT = ("Since 2000, trend industry by industry showed no visible benefit over one "
                "trend signal on the whole market.")
NOT_TRADABLE = ("Published Ken French portfolios cannot be bought, and no ETF version of the rule "
                "was tested.")


# ---------------------------------------------------------------------------------- inputs
def load_set(name: str) -> tuple[dict, dict]:
    """``(saved numbers, {run: GridResult})`` of one set; every rebuilt Sharpe must be equal."""
    run_folder = DEV_RUN if name == "dev" else READ_RUN
    folder = STORE / "nl_results" / CANDIDATE / run_folder
    numbers = json.loads((NUMBERS / run_folder / f"{name}.json").read_text())
    grids = {}
    for run, hypothesis in HYPOTHESIS.items():
        daily = lib.split_keys(pd.read_parquet(folder / f"{name}_{run}_daily.parquet"))
        held = lib.split_keys(pd.read_parquet(folder / f"{name}_{run}_held.parquet"))
        info = engine.RunInfo(
            team="T4" if name == "dev" else "T4-reader", candidate=CANDIDATE,
            hypothesis_id=hypothesis, purpose=numbers["settings"]["kind"], params={},
            note="rebuilt from saved paths")
        cells = [row["params"] for row in numbers[f"cells_{run}"]]
        grid = lib.rebuild_grid(daily, held, cells, numbers["settings"],
                                dataset=numbers["dataset"], info=info)
        index = grid.average.daily.index
        window = [str(index[0].date()), str(index[-1].date())]
        if window != numbers["window"] or len(index) != numbers["n_days"]:
            raise AssertionError(f"{name} {run}: saved path covers {window}")
        lib.check_path(grid.average.daily, numbers[f"path_{run}"], f"{name} {run}")
        lib.check_cells(grid, numbers[f"cells_{run}"], f"{name} {run}")
        grids[run] = grid
    return numbers, grids


def reimplementation_excess() -> pd.DataFrame:
    return pd.read_parquet(STORE / "nl_reimpl" / CANDIDATE / "excess.parquet")


# ------------------------------------------------------------------------------------ tier
def tier_check(pre, sets, spy_total: pd.Series, factors: pd.DataFrame):
    dev = sets["dev"][1]
    head = validate.headline(pre, dev["candidate"])
    index = head.daily.index
    base = (spy_total.reindex(index) - head.daily["rf"]).rename("spy")
    other = lib.outside_headline(
        reimplementation_excess()["average"], dataset=pre.dataset, candidate=CANDIDATE,
        cash="tbill", lag=1, source="nl_reimpl/ind_trend/excess.parquet, column average")
    inputs = tier.from_results(
        pre, head, dev["candidate"], benchmark=dev["B1"].average.daily["net"],
        prior_confirmed=True, tradable_declared=None, factors=factors, base=base,
        locked=sets["locked"][1]["candidate"].average,
        replications={n: sets[n][1]["candidate"].average for n in REPLICATIONS},
        shares=None, reimplementation=other)
    return head, inputs, tier.check(inputs)


def against_dev_numbers(inputs, dev: dict) -> dict:
    """The numbers of the tier check beside those the development run saved. All must be equal
    except the programme-wide deflated Sharpe: the registry has grown since that run."""
    path, mix = dev["path_candidate"], dev["mix_with_spy"]
    own, programme = dev["deflated_sharpe"]["own"], dev["deflated_sharpe"]["programme"]
    pairs = {
        "sharpe": (inputs.sharpe, path["sharpe"]),
        "sharpe_lo": (inputs.sharpe_lo, path["lo"]),
        "sharpe_hi": (inputs.sharpe_hi, path["hi"]),
        "sharpe_double_cost": (inputs.sharpe_2x, path["sharpe_double_cost"]),
        "alpha_t_B1": (inputs.alpha_t_benchmark, dev["alpha"]["B1"]["t_alpha"]),
        "alpha_t_mkt_rf": (inputs.alpha_t_factors, dev["alpha"]["mkt_rf"]["t_alpha"]),
        "mix_gain": (inputs.mix_gain, mix["diff"]),
        "mix_gain_lo": (inputs.mix_gain_lo, mix["lo"]),
        "mix_gain_hi": (inputs.mix_gain_hi, mix["hi"]),
        "dsr_own": (inputs.dsr, own["dsr"]),
        "n_trials_own": (inputs.n_trials, own["n_trials"]),
        "pbo": (inputs.pbo, dev["pbo"]["pbo"]),
        "year_share": (inputs.year_share, dev["year_share"]["year_share"]),
        "plateau_share": (inputs.plateau_share, dev["plateau_share"]),
        "dsr_programme": (inputs.dsr_programme, programme["dsr"]),
        "n_trials_programme": (inputs.n_trials_programme, programme["n_trials"]),
    }
    out = {k: {"tier_check": a, "dev_json": b, "equal": abs(a - b) <= 1e-9}
           for k, (a, b) in pairs.items()}
    wrong = [k for k, v in out.items() if not v["equal"] and not k.endswith("programme")]
    if wrong:
        raise AssertionError(f"tier check differs from dev.json in {wrong}: "
                             f"{ {k: out[k] for k in wrong} }")
    return out


def falsifiers(sets) -> dict:
    """C4.1: both strictly, in development and in the country set; us_1946_1999 does not count."""
    rows, met = {}, []
    for name in SETS:
        numbers = sets[name][0]
        sharpe = {run: numbers[f"path_{run}"]["sharpe"] for run in HYPOTHESIS}
        counts = name in ("dev", "country_indices")
        rows[name] = {**sharpe, "above_B1": sharpe["candidate"] > sharpe["B1"],
                      "above_B2": sharpe["candidate"] > sharpe["B2"], "counts": counts}
        saved = numbers["falsifiers"]
        if (saved["excess_sharpe_above_B1"], saved["excess_sharpe_above_B2"]) != \
                (rows[name]["above_B1"], rows[name]["above_B2"]):
            raise AssertionError(f"{name}: the saved falsifier flags differ")
        met += [f"falsifier {n} ({run}) met in {name}" for n, run in ((1, "B1"), (2, "B2"))
                if counts and not rows[name][f"above_{run}"]]
    return {"rule": "C4.1: the grid average must beat B1 and B2 strictly in development and in "
                    "the country set", "sets": rows, "met": met, "falsified": bool(met)}


# ---------------------------------------------------------------------------- correlations
def bill_of_team_1a() -> tuple[pd.Series, pd.DatetimeIndex]:
    """DTB3 known at the previous close, on the store's SPY calendar (as audit/streams.py)."""
    calendar = pd.read_parquet(STORE / "daily" / "SPY.parquet").index
    rate = pd.read_csv(STORE / "meta" / "rates.csv", parse_dates=["date"]).set_index("date")
    rate = rate["dtb3"].astype(float)
    on_days = rate.reindex(calendar.union(rate.index)).ffill().reindex(calendar)
    return (on_days.shift(1) / 100 / 252).fillna(0.0), calendar


def correlations(sets) -> dict:
    cand = pd.concat([sets[n][1]["candidate"].average.daily for n in ("dev", "locked")])
    excess, rf = cand["excess"], cand["rf"]
    spy = reference.spy_total(LOCKED_WINDOW[1])
    ief = loaders_xasset.load_etf_daily(["IEF"], end=LOCKED_WINDOW[1]).sort_index()["adj_close"]
    ief = ief.pct_change(fill_method=None).iloc[1:]
    others = {"SPY": (spy.reindex(cand.index) - rf).dropna(),
              "IEF": (ief.reindex(cand.index) - rf).dropna()}
    used = {
        "SPY": {"record": "ext/etf_daily adj_close, minus the T-bill of the candidate's path"},
        "IEF": {"record": "ext/etf_daily adj_close, minus the T-bill of the candidate's path"},
    }
    books = list(yaml.safe_load((ROOT / "config" / "paper.yaml").read_text())["books"])
    if set(books) != set(BOOK_CASH):
        raise AssertionError(f"paper books changed: {books}")
    bill, calendar = bill_of_team_1a()
    for book in books:
        path = ROOT / "history" / "snapshots" / BOOKS_RUN / book
        frame = pd.read_csv(path / "returns.csv", parse_dates=["date"]).set_index("date")
        lag = json.loads((path / "summary.json").read_text())["lag"]
        if lag != 1:
            raise AssertionError(f"{book}: the record has lag {lag}")
        outside = frame.index[~frame.index.isin(calendar)]
        series = lib.book_excess(lib.onto_calendar(frame, calendar), bill, BOOK_CASH[book])
        others[book] = series
        used[book] = {
            "record": f"history/snapshots/{BOOKS_RUN}/{book}/returns.csv", "lag": lag,
            "cash": BOOK_CASH[book], "rows_from": frame.index[0], "rows_to": frame.index[-1],
            "used_from": series.index[0], "used_to": series.index[-1],
            "rows_on_non_sessions_compounded_forward": [d.strftime("%Y-%m-%d") for d in outside]}
    windows = {}
    for label, (a, b) in (("development", DEV_WINDOW), ("locked", LOCKED_WINDOW)):
        windows[label] = {
            name: lib.correlation_row(excess.loc[a:b], series.loc[a:b], others["SPY"].loc[a:b])
            for name, series in others.items()}
    return {
        "definition": "Pearson correlation of daily excess returns on common days; 'worst' = the "
                      "days on which the SPY excess return is in its lowest 20% among the common "
                      "days of that pair",
        "candidate": "grid average, net, minus the T-bill", "series_used": used,
        "caveat": "Book records: parameters frozen after looking at 2002/2007-2021, no delisted "
                  "stocks; a book's own development years are in sample.",
        "windows": windows}


# ------------------------------------------------------------------------------ result.json
def record_entry() -> dict:
    """What the central record writer needs (TEAM_RULES.md, last paragraph)."""
    on_disk = f"data/store/nl_results/{CANDIDATE}"
    return {
        "tradable": False, "not_tradable_reason": NOT_TRADABLE, "statistics_only": True,
        "series_path": {"development": f"{on_disk}/{DEV_RUN}", "read": f"{on_disk}/{READ_RUN}"},
        "reimplementation_path": f"data/store/nl_reimpl/{CANDIDATE}"}


def run_block(numbers: dict, grid, run: str) -> dict:
    """One run of one set. Benchmarks (averages over licensed or index series): yearly numbers
    and a month-end index rounded to 0.1 only; the candidate also monthly net returns."""
    net = grid.average.daily["net"]
    block = {"headline": numbers[f"path_{run}"], "cells": numbers[f"cells_{run}"],
             "years": numbers[f"years_{run}"], "subperiods": numbers[f"subperiods_{run}"],
             "equity_month_end": lib.month_end(net, index_digits=2 if run == "candidate" else 1)}
    if run == "candidate":
        block["monthly_net"] = lib.monthly_returns(net)
    return block


def set_block(numbers: dict, grids: dict) -> dict:
    keep = ("sharpe_diff_B1", "sharpe_diff_B2", "mix_with_spy", "deflated_sharpe", "pbo",
            "plateau_share", "year_share", "turnover", "cost_break_even",
            "min_detectable_sharpe", "diagnostics")
    best = {k: v for k, v in numbers["without_best_days"].items() if k != "dropped"}
    return {
        "window": numbers["window"], "n_days": numbers["n_days"], "dataset": numbers["dataset"],
        "settings": numbers["settings"],
        "runs": {run: run_block(numbers, grids[run], run) for run in HYPOTHESIS},
        "alpha": {"reported_factors": ["mkt_rf"], "against": numbers["alpha"]},
        "without_best_days": best, **{k: numbers[k] for k in keep}}


def confirmatory(pre, head, spy_total: pd.Series, factors: pd.DataFrame) -> dict:
    """A9, with the alpha against the reported factors beside it (A11)."""
    out = confirm.confirmatory_p(pre, head, spy=spy_total)
    fit = stats.newey_west_alpha(head.daily["excess"], factors.reindex(head.daily.index))
    return {
        "definition": "A9: one-sided Newey-West p of the alpha against SPY on the development "
                      "headline (grid average, net, excess of the T-bill); role diversifier. Not a "
                      "tenth criterion; Benjamini-Hochberg runs over all 13 candidates elsewhere.",
        **out,
        "alpha_vs_reported_factors": {"factors": ["mkt_rf"], "alpha_ann": fit["alpha_ann"],
                                      "t": fit["t_alpha"]}}


def agreement(sets) -> dict:
    """Every saved path of the re-implementation (development) beside the bench's."""
    other = reimplementation_excess()
    dev = sets["dev"][1]
    out = {"average": lib.agreement(dev["candidate"].average.daily["excess"], other["average"])}
    for cell, result in zip(dev["candidate"].cells, dev["candidate"].results, strict=True):
        name = f"{cell['rule']}__{cell['sizing']}"
        out[name] = lib.agreement(result.daily["excess"], other[name])
    for run in ("B1", "B2"):
        out[f"{run}_average"] = lib.agreement(dev[run].average.daily["excess"],
                                              other[f"{run}_average"])
    return out


def git(*args) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True,
                          check=True).stdout.strip()


def codes(sets) -> dict:
    here = Path(__file__).resolve().parent
    return {"development_run": sets["dev"][0]["code"], "read": sets["locked"][0]["code"],
            "finishing": {"head": git("rev-parse", "HEAD"), "files_sha256": {
                p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in (here / "lib.py", here / "finish_ind_trend.py")}}}


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=NUMBERS, help="folder for result.json")
    args = parser.parse_args(argv)
    pre, frozen = prereg.require_frozen(CANDIDATE)
    rows_before = registry.count_trials(CANDIDATE), len(registry.read().query(
        "candidate == @CANDIDATE"))
    sets = {name: load_set(name) for name in SETS}
    spy_total = reference.spy_total(DEV_WINDOW[1])
    index = sets["dev"][1]["candidate"].average.daily.index
    factors = reference.us_mkt_rf(DEV_WINDOW[1]).reindex(index).to_frame("mkt_rf")
    head, inputs, check = tier_check(pre, sets, spy_total, factors)
    falsified = falsifiers(sets)
    verdict = f"Tier {check['tier']}" + (", falsified" if falsified["falsified"] else "")
    frame = registry.read().query("candidate == @CANDIDATE")
    result = {
        "candidate": CANDIDATE, "written": registry.utc_now(), "verdict": verdict,
        "verdict_text": VERDICT_TEXT,
        "prereg": {k: frozen[k] for k in ("sha256", "terms_sha256", "commit", "time")},
        "code": codes(sets),
        "role": pre.role, "costs": pre.costs, "lag": 1,
        "trials": {
            "own": registry.own_trials(CANDIDATE), "registry_rows": len(frame),
            "rows_by_purpose": frame["purpose"].value_counts().to_dict(),
            "programme_now": registry.count_trials()},
        "locked_reads": prereg.locked_reads(CANDIDATE),
        "sets": {name: set_block(*sets[name]) for name in SETS},
        "tier": {**check, "against_dev_json": against_dev_numbers(inputs, sets["dev"][0])},
        "falsifiers": falsified,
        "confirmatory_p": confirmatory(pre, head, spy_total, factors),
        "correlations": correlations(sets),
        "reimplementation": agreement(sets),
        "notes": [
            "Candidate returns are net total returns; Sharpe ratios are on returns in excess of "
            "the T-bill.",
            "Monthly is the finest grain here (amendment A10): no daily series of a licensed "
            "source. B1 and B2: yearly numbers and a month-end index rounded to 0.1.",
            "Criterion 8 is 'not shown' (C4.8): published portfolios; no whole-share run.",
            "us_1946_1999: the SPY figures (alpha, mix) use 1993-1999 only, SPY starting then.",
        ],
    }
    result["record"] = record_entry()
    lib.write_json(args.out / "result.json", result)
    rows_after = registry.count_trials(CANDIDATE), len(registry.read().query(
        "candidate == @CANDIDATE"))
    print(f"verdict: {verdict}; tier with PBO gate: {check['tier_with_pbo_gate']}")
    for n, c in check["criteria"].items():
        print(f"{n}. {c['name']}: {c['sentence']}")
    print("falsifiers:", falsified["met"] or "none")
    print("registry rows of the candidate before/after:", rows_before, rows_after)
    print("written:", args.out / "result.json")


if __name__ == "__main__":
    main()
