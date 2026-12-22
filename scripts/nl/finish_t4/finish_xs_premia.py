"""Finishing steps 6 and 7 (TEAM_RULES.md) for ``xs_premia``: tier check, confirmatory p, the two
futures regressions that the statistics code could not compute, correlations, where the excess
return comes from, and result.json.

Everything comes from the saved files of the development run, the one read and the whole-share
run: no rule is run and bench.guard is not called. Loaded besides them: reference series (SPY,
IEF, French factors) and the committed lag-1 records of the paper books.

    python scripts/nl/finish_t4/finish_xs_premia.py [--out FOLDER]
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
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402
from bench import confirm, engine, prereg, registry, shares, stats, tier, validate  # noqa: E402
from finish_t4 import lib  # noqa: E402
from finish_t4.finish_ind_trend import BOOK_CASH, BOOKS_RUN, bill_of_team_1a  # noqa: E402
from tests_xs_premia import data, rule  # noqa: E402

from quantdesk.validation import annual_sharpe  # noqa: E402

CANDIDATE = "xs_premia"
NUMBERS = ROOT / "docs" / "research" / "next-level" / "results" / CANDIDATE
SERIES = STORE / "nl_results" / CANDIDATE
REIMPL = STORE / "nl_reimpl" / CANDIDATE
DEV_RUN, READ_RUN = "dev_20261222T053341Z", "read_20261222T055150Z"
SHARES_RUN = "shares_20261222T055719Z"
SOURCES = {"dev": (DEV_RUN, "dev"), "locked": (READ_RUN, "locked"),
           "futures": (READ_RUN, "futures")}
SETS = tuple(SOURCES)
ETF_SETS = ("dev", "locked")
PPY = 252
UNIT_MARK = '"whole_shares"'       # in the params of the whole-share run's registry row
# what the reader of the locked data got with alpha_supp_reader.py (read folder), as it printed
READER = {"alpha_spy": {"alpha_ann": 0.010247, "t_alpha": 2.663, "n_obs": 7846},
          "alpha_factors": {"alpha_ann": 0.007282, "t_alpha": 1.946, "n_obs": 8626}}
READER_EMPTY_DATES = 20
READER_LABEL = ("computed after the read from the saved path, because of a bug in the statistics "
                "code; the strategy path is untouched")
TRADABLE_NOTE = ("Shorting needs a margin account and borrow; hard-to-borrow funds are a live "
                 "risk. Borrow was assumed at 50 bp a year.")
KEPT = ("window", "n_days", "dataset", "diagnostics", "path", "from_first_fill", "cells",
        "plateau_share", "alpha_spy", "alpha_factors", "deflated_sharpe", "pbo", "years",
        "subperiods", "year_share", "without_best_days", "top_names", "by_bucket",
        "cost_break_even", "min_detectable_sharpe", "falsified")


# ---------------------------------------------------------------------------------- inputs
def load_set(name: str) -> tuple[dict, engine.GridResult, dict]:
    """``(saved numbers, rebuilt GridResult, saved settings)`` of one set; the rebuilt Sharpe
    ratios of the average and of every cell must equal the saved ones."""
    run, label = SOURCES[name]
    folder = SERIES / run
    numbers = json.loads((NUMBERS / run / f"{label}.json").read_text())
    meta = json.loads((folder / f"{label}_settings.json").read_text())
    daily = lib.split_keys(pd.read_parquet(folder / f"{label}_daily.parquet"))
    held = lib.split_keys(pd.read_parquet(folder / f"{label}_held.parquet"))
    grid = lib.rebuild_grid(daily, held, meta["cells"], meta["settings"],
                            dataset=meta["dataset"], info=engine.RunInfo(**meta["info"]))
    lib.check_path(grid.average.daily, numbers["path"], name)
    lib.check_cells(grid, numbers["cells"], name)
    index = grid.average.daily.index
    if len(index) != numbers["n_days"] or str(index[0].date()) != numbers["window"][0][:10]:
        raise AssertionError(f"{name}: the saved path does not cover {numbers['window']}")
    return numbers, grid, meta


def load_shares() -> tuple[shares.SharesResult, dict]:
    """The whole-share run from its saved files (the parts the tier check reads)."""
    numbers = json.loads((NUMBERS / SHARES_RUN / "shares.json").read_text())
    folder = SERIES / SHARES_RUN
    meta = json.loads((folder / "shares_settings.json").read_text())
    daily = pd.read_parquet(folder / "shares_daily.parquet")["whole_shares"]
    held = pd.read_parquet(folder / "shares_held.parquet")["whole_shares"]
    lib.check_path(daily, numbers["path"], "whole shares")
    result = shares.SharesResult(
        daily=daily, held=held, contributions=pd.Series(dtype=float),
        diagnostics={"settings": meta["settings"]}, info=engine.RunInfo(**meta["info"]),
        dataset=meta["dataset"], ppy=meta["ppy"], nav=pd.Series(dtype=float),
        shares=pd.DataFrame(), fractional=pd.DataFrame(), comparison=numbers["comparison"])
    return result, numbers


def reimplementation_excess() -> pd.DataFrame:
    return pd.read_parquet(REIMPL / "daily_excess.parquet")


def agreement(sets: dict) -> dict:
    """Every saved path of the re-implementation (development) beside the bench's."""
    other, grid = reimplementation_excess(), sets["dev"][1]
    out = {"grid_average": lib.agreement(grid.average.daily["excess"], other["grid_average"])}
    for cell, result in zip(grid.cells, grid.results, strict=True):
        name = f"{cell['momentum']}__{cell['vol']}__{cell['signals']}"
        out[name] = lib.agreement(result.daily["excess"], other[name])
    return out


def etf_total(ticker: str, end: str) -> pd.Series:
    level = loaders_xasset.load_etf_daily([ticker], end=end).sort_index()["adj_close"]
    return level.pct_change(fill_method=None).iloc[1:].rename(ticker)


# ------------------------------------------------------------------- the reference calendars
def on_reference_dates(daily: pd.DataFrame,
                       dates: pd.DatetimeIndex) -> tuple[pd.Series, pd.DatetimeIndex]:
    """Excess returns on the dates of a reference series: net and T-bill of the path's days since
    the previous reference date, compounded. A reference date with no day of the path gets 0 (the
    case that broke ``report.on_dates``). Returns (excess, those dates)."""
    days = dates[(dates >= daily.index[0]) & (dates <= daily.index[-1])]
    part = daily.loc[days[0] : days[-1]]
    slot = days.searchsorted(part.index)
    groups = ((1.0 + part[["net", "rf"]]).groupby(slot).prod() - 1.0).reindex(range(len(days)))
    empty = days[groups["net"].isna().to_numpy()]
    groups = groups.fillna(0.0)
    return pd.Series((groups["net"] - groups["rf"]).to_numpy(), index=days, name="excess"), empty


def regression(daily: pd.DataFrame, reference: pd.DataFrame) -> dict:
    reference = reference.dropna()
    y, empty = on_reference_dates(daily, reference.index)
    return {**stats.newey_west_alpha(y, reference.loc[y.index]), "first_day": y.index[0],
            "last_day": y.index[-1], "reference_dates_without_a_row": list(empty)}


def references(end: str) -> dict[str, pd.DataFrame]:
    return {"alpha_spy": data.spy_excess(end).to_frame("SPY"), "alpha_factors":
            data.us_factors(end)}


def futures_regressions(sets: dict) -> dict:
    """The two regressions missing from the frozen futures output, from the saved average path;
    they must be the reader's numbers. The same code must give the locked regressions of the
    frozen output (no date is missing there)."""
    for name, key_ref in references(sets["locked"][0]["window"][1][:10]).items():
        ours = regression(sets["locked"][1].average.daily, key_ref)
        saved = sets["locked"][0][name]
        lib.assert_same(saved["alpha_ann"], ours["alpha_ann"], f"locked {name}")
        lib.assert_same(saved["t_alpha"], ours["t_alpha"], f"locked {name} t")
    out = {}
    for name, reference in references(sets["futures"][0]["window"][1][:10]).items():
        fit = regression(sets["futures"][1].average.daily, reference)
        lib.assert_same(READER[name]["alpha_ann"], fit["alpha_ann"], f"futures {name}", tol=5e-7)
        lib.assert_same(READER[name]["t_alpha"], fit["t_alpha"], f"futures {name} t", tol=5e-4)
        if (fit["n_obs"] != READER[name]["n_obs"]
                or len(fit["reference_dates_without_a_row"]) != READER_EMPTY_DATES):
            raise AssertionError(f"futures {name}: not the reader's sample")
        out[name] = {**fit, "label": READER_LABEL, "equals_the_readers_numbers": True}
    return out


# ------------------------------------------------------------- where the excess return comes from
def components(daily: pd.DataFrame, ppy: int = PPY) -> dict:
    """The mean excess return a year, split by the engine's identities
    pre = gross - borrow - financing, gross = price return + T-bill earned, excess = net - rf.
    The trading cost is net - pre, that is -cost (1 + pre) of a run; taken this way it is also
    exact for the average of cells."""
    def mean(x) -> float:
        return float(x.mean() * ppy)

    parts = {"price_return_before_costs": mean(daily["gross"] - daily["cash_income"]),
             "trading_cost": mean(daily["net"] - daily["pre"]),
             "borrow": -mean(daily["borrow"]),
             "financing": -mean(daily["financing"]),
             "tbill_earned_minus_hurdle": mean(daily["cash_income"] - daily["rf"])}
    total = mean(daily["excess"])
    if not abs(sum(parts.values()) - total) <= 1e-10:
        raise AssertionError(f"the parts add up to {sum(parts.values())}, not {total}")
    return {**parts, "excess_mean": total, "tbill_earned": mean(daily["cash_income"]),
            "tbill_hurdle": mean(daily["rf"])}


def bucket_split(grid: engine.GridResult, contributions: dict, buckets, borrow_bps: float,
                 ppy: int = PPY) -> dict:
    """Per bucket, % a year: the run's contribution (price return minus its trading cost and its
    borrow) and the borrow inside it, from the cells' held weights (netting across cells would
    understate it). With cash minus hurdle they add up to the excess mean."""
    daily = grid.average.daily
    years = len(daily) / ppy
    out, borrow_total = {}, 0.0
    for bucket in buckets:
        members = list(bucket.members)
        paid = float(np.mean([np.clip(-r.held[members].to_numpy(), 0.0, None).sum()
                              for r in grid.results])) * borrow_bps / 1e4 / ppy
        borrow_total += paid
        out[bucket.name] = {
            "contribution": float(sum(contributions.get(m, 0.0) for m in members)) / years,
            "borrow_inside_it": -paid / years}
    cash = float((daily["cash_income"] - daily["financing"] - daily["rf"]).mean() * ppy)
    total = float(daily["excess"].mean() * ppy)
    if not abs(sum(v["contribution"] for v in out.values()) + cash - total) <= 1e-9:
        raise AssertionError("buckets and cash do not add up to the excess mean")
    if not abs(borrow_total / years - daily["borrow"].mean() * ppy) <= 1e-9:
        raise AssertionError("borrow from the held weights is not the run's borrow")
    return {"buckets": out, "cash_minus_hurdle": cash, "excess_mean": total}


def decomposition(sets: dict) -> dict:
    out = {"unit": "fraction of NAV a year (0.01 = 1% a year), mean of daily values x 252",
           "note": "from the saved paths; trading cost per bucket is not saved, it sits inside "
                   "the bucket's contribution"}
    for name in SETS:
        _, grid, meta = sets[name]
        buckets = rule.FUTURES_BUCKETS if name == "futures" else rule.ETF_BUCKETS
        out[name] = {"parts": components(grid.average.daily),
                     **bucket_split(grid, meta["contributions"]["average"], buckets,
                                    meta["settings"].get("borrow_bps", 0.0))}
    return out


# ------------------------------------------------------------------------------------ tier
def tier_check(pre, sets: dict, units, spy_total: pd.Series, factors: pd.DataFrame):
    head = validate.headline(pre, sets["dev"][1])
    other = lib.outside_headline(
        reimplementation_excess()["grid_average"], dataset=pre.dataset, candidate=CANDIDATE,
        cash="tbill", lag=1, source="nl_reimpl/xs_premia/daily_excess.parquet, grid_average")
    inputs = tier.from_results(
        pre, head, sets["dev"][1], benchmark=spy_total, prior_confirmed=True,
        tradable_declared=True, factors=factors, locked=sets["locked"][1].average,
        replications={"futures": sets["futures"][1].average}, shares=units,
        reimplementation=other)
    return head, inputs, tier.check(inputs)


def deflated_with_and_without(head, inputs, n_cells: int) -> dict:
    """The deflated Sharpe on own trials with and without the row of the whole-share run."""
    frame = registry.read()
    mine = frame[(frame["candidate"] == CANDIDATE) & frame["purpose"].isin(("dev", "robustness"))]
    unit_row = mine["params"].str.contains(UNIT_MARK, regex=False)
    rest = mine[~unit_row]
    used = rest[~rest["invalid"] & rest["result_sharpe"].notna()].drop_duplicates(
        ["hypothesis_id", "params"], keep="last")
    n = max(n_cells, len(rest.drop_duplicates(["hypothesis_id", "params"])))
    without = stats.dsr(head.daily["excess"], trial_sharpes=list(used["result_sharpe"]),
                        n_trials=n, ppy=PPY)["dsr"]
    return {"rows_of_the_whole_share_run": int(unit_row.sum()),
            "with": {"own_trials": inputs.n_trials, "dsr": inputs.dsr},
            "without": {"own_trials": n, "dsr": without}}


def against_dev_numbers(inputs, dev: dict, without: dict) -> dict:
    """The tier check against dev.json, written by the developer's run."""
    pairs = {"sharpe": (inputs.sharpe, dev["path"]["sharpe"]),
             "sharpe_lo": (inputs.sharpe_lo, dev["path"]["lo"]),
             "sharpe_hi": (inputs.sharpe_hi, dev["path"]["hi"]),
             "sharpe_2x": (inputs.sharpe_2x, dev["path"]["sharpe_double_cost"]),
             "plateau_share": (inputs.plateau_share, dev["plateau_share"]),
             "total_without_best": (inputs.total_without_best,
                                    dev["without_best_days"]["total_without"]),
             "pbo": (inputs.pbo, dev["pbo"]["pbo"]),
             "alpha_t_spy": (inputs.alpha_t_benchmark, dev["alpha_spy"]["t_alpha"]),
             "alpha_t_factors": (inputs.alpha_t_factors, dev["alpha_factors"]["t_alpha"]),
             "dsr_own_without_the_whole_share_row": (without["dsr"],
                                                     dev["deflated_sharpe"]["own"]["dsr"])}
    return {k: {"tier_check": a, "dev_json": b, "gap": float(a - b)}
            for k, (a, b) in pairs.items()}


def falsifiers(sets: dict) -> dict:
    """The two sentences of ``falsified_if``, from the saved paths."""
    dev, futures = (sets[n][1].average.daily for n in ("dev", "futures"))
    excess, net = (float(dev[c].mean() * PPY) for c in ("excess", "net"))
    sharpe = annual_sharpe(futures["excess"], PPY)
    t = stats.mean_t(futures["excess"])["t"]
    rows = {
        "development grid average with a negative net mean": {
            "mean_excess_ann": excess, "mean_net_ann": net, "met": bool(excess < 0)},
        "futures replication with a net Sharpe at or below zero or t below 1.5": {
            "sharpe": sharpe, "t": t, "met": bool(not (sharpe > 0 and t >= 1.5))}}
    met = [k for k, v in rows.items() if v["met"]]
    for name, key in (("dev", list(rows)[0]), ("futures", list(rows)[1])):
        if sets[name][0]["falsified"]["falsified"] != rows[key]["met"]:
            raise AssertionError(f"{name}: the saved falsifier flag differs")
    return {"rules": rows, "met": met, "falsified": bool(met)}


# ---------------------------------------------------------------------------- correlations
def correlations(sets: dict) -> dict:
    cand = pd.concat([sets[n][1].average.daily for n in ETF_SETS])
    excess, rf = cand["excess"], cand["rf"]
    end = str(cand.index[-1].date())
    others = {k: (etf_total(k, end).reindex(cand.index) - rf).dropna() for k in ("SPY", "IEF")}
    used = {k: {"record": "ext/etf_daily adj_close, minus the T-bill of the candidate's path"}
            for k in others}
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
        series = lib.book_excess(lib.onto_calendar(frame, calendar), bill, BOOK_CASH[book])
        others[book] = series
        used[book] = {"record": f"history/snapshots/{BOOKS_RUN}/{book}/returns.csv", "lag": lag,
                      "cash": BOOK_CASH[book], "used_from": series.index[0],
                      "used_to": series.index[-1]}
    windows = {}
    for label, name in (("development", "dev"), ("locked", "locked")):
        days = sets[name][1].average.daily.index
        windows[label] = {
            other: lib.correlation_row(excess.loc[days], values.loc[days[0] : days[-1]],
                                       others["SPY"].loc[days[0] : days[-1]])
            for other, values in others.items()}
    spy = data.spy_excess(sets["futures"][0]["window"][1][:10])
    futures, _ = on_reference_dates(sets["futures"][1].average.daily, spy.index)
    windows["futures"] = {"SPY": lib.correlation_row(futures, spy, spy)}
    return {
        "definition": "Pearson correlation of daily excess returns on common days; 'worst' = the "
                      "days on which the SPY excess return is in its lowest 20% among the common "
                      "days of that pair. Futures: the path compounded onto SPY's dates.",
        "candidate": "grid average, net, minus the T-bill", "series_used": used,
        "caveat": "Book records: parameters frozen after looking at 2002/2007-2021, no delisted "
                  "stocks; a book's own development years are in sample.",
        "windows": windows}


# ------------------------------------------------------------------------------ result.json
def set_block(name: str, numbers: dict, grid: engine.GridResult) -> dict:
    """The frozen statistics of a set, the month-end index of its grid average and, for the
    futures set, an index rounded to 0.1. Lists of single days and contract terms are left out."""
    out = {k: numbers[k] for k in KEPT}
    out["without_best_days"] = {k: v for k, v in numbers["without_best_days"].items()
                                if k != "dropped"}
    out["settings"] = {k: v for k, v in numbers["settings"].items() if k != "specs"}
    digits = 1 if name == "futures" else 2
    out["equity_month_end"] = lib.month_end(grid.average.daily["net"], index_digits=digits)
    return out


def shares_block(numbers: dict, dev: dict) -> dict:
    return {
        "capital": 100_000.0, "book": "the average book of the 8 cells, shorts included",
        "sharpe_whole_shares": numbers["path"]["sharpe"],
        "sharpe_grid_average_fractional": dev["path"]["sharpe"],
        "against_fractional": numbers["comparison"], "path": numbers["path"],
        "prices_check": numbers["prices_check"], "diagnostics": numbers["diagnostics"],
        "not_modelled": "borrow availability, hard-to-borrow fees above 50 bp, short dividends "
                        "at another rate"}


def confirmatory(pre, head, spy_total: pd.Series, factors: pd.DataFrame) -> dict:
    out = confirm.confirmatory_p(pre, head, benchmark={"SPY": spy_total})
    fit = stats.newey_west_alpha(head.daily["excess"], factors.reindex(head.daily.index))
    return {
        "definition": "A9: one-sided Newey-West p of the alpha against SPY on the development "
                      "headline (grid average, net, excess of the T-bill); role alpha. Not a "
                      "tenth criterion; Benjamini-Hochberg runs over all 13 candidates elsewhere.",
        **out,
        "alpha_vs_reported_factors": {"factors": list(pre.factors), "alpha_ann": fit["alpha_ann"],
                                      "t": fit["t_alpha"]}}


def gate_block() -> dict:
    out = json.loads((NUMBERS / "gate.json").read_text())
    out.pop("registry_row")
    return out


def record_entry() -> dict:
    base = f"data/store/nl_results/{CANDIDATE}"
    return {
        "tradable": True, "tradable_note": TRADABLE_NOTE, "statistics_only": False,
        "statistics_only_by_set": {"dev": False, "locked": False, "futures": True, "gate": True},
        "series_path": {"development": f"{base}/{DEV_RUN}", "read": f"{base}/{READ_RUN}",
                        "whole_shares": f"{base}/{SHARES_RUN}"},
        "reimplementation_path": f"data/store/nl_reimpl/{CANDIDATE}"}


def verdict_text(falsified: dict, sets: dict) -> str:
    """One sentence, refused if the numbers behind its words have changed."""
    rows = list(falsified["rules"].values())
    locked = float(sets["locked"][1].average.daily["excess"].mean() * PPY)
    if not (rows[0]["met"] and locked < 0 and not rows[1]["met"]):
        raise AssertionError("the sentence of the verdict no longer holds")
    return (f"The forty-ETF form earned {abs(rows[0]['mean_excess_ann']):.1%} a year less than "
            f"T-bills in development and {abs(locked):.1%} less in the locked period; the same "
            f"rule on futures, partly inside the published samples, was positive (Sharpe "
            f"{rows[1]['sharpe']:.2f}, t {rows[1]['t']:.1f}).")


def code(sets: dict) -> dict:
    here = Path(__file__).resolve().parent
    head = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True,
                          text=True, check=True).stdout.strip()
    return {"development_run": sets["dev"][0]["code"], "read": sets["locked"][0]["code"],
            "finishing": {"head": head, "files_sha256": {
                p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in (here / "lib.py", here / "finish_xs_premia.py",
                          here / "finish_ind_trend.py")}}}


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=NUMBERS, help="folder for result.json")
    args = parser.parse_args(argv)
    pre, frozen = prereg.require_frozen(CANDIDATE)
    rows_before = len(registry.read().query("candidate == @CANDIDATE"))
    sets = {name: load_set(name) for name in SETS}
    units, unit_numbers = load_shares()
    end = str(pd.Timestamp(pre.dev_end).date())
    spy_total, factors = etf_total("SPY", end), data.us_factors(end)
    head, inputs, check = tier_check(pre, sets, units, spy_total, factors)
    both = deflated_with_and_without(head, inputs, len(sets["dev"][1].cells))
    falsified = falsifiers(sets)
    verdict = f"Tier {check['tier']}" + (", falsified" if falsified["falsified"] else "")
    blocks = {name: set_block(name, sets[name][0], sets[name][1]) for name in SETS}
    blocks["futures"] |= futures_regressions(sets)
    frame = registry.read().query("candidate == @CANDIDATE")
    result = {
        "candidate": CANDIDATE, "written": registry.utc_now(), "verdict": verdict,
        "verdict_text": verdict_text(falsified, sets),
        "prereg": {k: frozen[k] for k in ("sha256", "terms_sha256", "commit", "time")},
        "code": code(sets), "role": pre.role, "costs": pre.costs, "lag": 1,
        "trials": {
            "own": registry.own_trials(CANDIDATE), "registry_rows": len(frame),
            "rows_by_purpose": frame["purpose"].value_counts().to_dict(),
            "programme_now": registry.count_trials()},
        "locked_reads": prereg.locked_reads(CANDIDATE),
        "gate": gate_block(), "sets": blocks,
        "whole_shares": shares_block(unit_numbers, sets["dev"][0]),
        "where_the_excess_return_comes_from": decomposition(sets),
        "tier": {**check, "deflated_sharpe_and_the_whole_share_row": both,
                 "against_dev_json": against_dev_numbers(inputs, sets["dev"][0],
                                                         both["without"]),
                 "tradable_note": TRADABLE_NOTE},
        "falsifiers": falsified,
        "confirmatory_p": confirmatory(pre, head, spy_total, factors),
        "correlations": correlations(sets),
        "reimplementation": agreement(sets),
        "notes": [
            "Sharpe ratios are on returns in excess of the T-bill; the ETF book earns the T-bill "
            "on its unspent half and nothing on short proceeds; the futures path is excess "
            "returns already (rf 0).",
            "The locked ETF period is not blind: others had read this dataset before "
            "(locked_reads, earlier_reads_by_others).",
            "Futures 1990-2012 lie inside published samples.",
            "No daily series, weights or AQR series here.",
        ],
        "record": record_entry(),
    }
    lib.write_json(args.out / "result.json", result)
    print(f"verdict: {verdict}; tier with PBO gate: {check['tier_with_pbo_gate']}")
    for n, c in check["criteria"].items():
        print(f"{n}. {c['name']}: {c['sentence']}")
    print("falsifiers met:", falsified["met"] or "none")
    print("own trials:", result["trials"]["own"], "deflated Sharpe:", both)
    print("confirmatory p:", result["confirmatory_p"]["p"])
    print("registry rows of the candidate before/after:", rows_before,
          len(registry.read().query("candidate == @CANDIDATE")))
    print("written:", args.out / "result.json")


if __name__ == "__main__":
    main()
