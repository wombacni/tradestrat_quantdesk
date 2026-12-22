"""Finishing steps 6 and 7 (TEAM_RULES.md) for ``crypto_trend``: the sleeve in tradable units
(criterion 8), tier check, confirmatory p, correlations on NYSE sessions, the sleeve on sessions
for ``multi_premium``, and result.json.

Every development, locked and replication number of the rule comes from the saved files of the
development run and of the one read: no rule is run on locked or replication data and bench.guard
is not called for them. The one new run is the whole-unit simulation of the development rule
(``guard.dev_panel``, purpose robustness, one registry row). It is done once: a later call reads
its saved files.

    python scripts/nl/finish_t4/finish_crypto_trend.py [--out FOLDER]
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
from bench import confirm, engine, guard, prereg, registry, shares, stats, tier, validate  # noqa: E402
from finish_t4 import lib  # noqa: E402
from finish_t4.finish_ind_trend import BOOK_CASH, BOOKS_RUN, bill_of_team_1a  # noqa: E402
from tests_crypto_trend import data, rule  # noqa: E402

from quantdesk.validation import annual_sharpe  # noqa: E402

CANDIDATE = "crypto_trend"
NUMBERS = ROOT / "docs" / "research" / "next-level" / "results" / CANDIDATE
SERIES = STORE / "nl_results" / CANDIDATE
REIMPL = STORE / "nl_reimpl" / CANDIDATE
FOLDERS = {"dev": SERIES, **{n: SERIES / n for n in
                             ("locked", "btc_before_the_paper", "old_coins")}}
SETS = tuple(FOLDERS)
REPLICATIONS = SETS[2:]
ONE_INSTRUMENT = ("btc_before_the_paper",)  # yearly numbers only
WINDOWS = ("dev", "locked")
PPY = 365
SLEEVE_USD = 5000.0                           # 5% of 100,000
UNIT = {"BTC": 0.0001, "ETH": 0.001}
MIN_ORDER_USD = 10.0
UNIT_PARAMS = {"sleeve_usd": SLEEVE_USD, "unit": UNIT}
UNIT_NOTE = "sleeve in tradable units, criterion 8"
LIQUIDITY_CAVEAT = (
    "Liquidity: in old_coins and btc_before_the_paper an order of 5,000 USD was often above 1% of "
    "that day's dollar volume on the source exchange (old coins up to about three quarters of the "
    "days; BTC 2012-2014 about 29%). These two sets show the signal, not a fill that could have "
    "been had.")


# ---------------------------------------------------------------------------------- inputs
def numbers_of(name: str) -> dict:
    if name == "dev":
        return json.loads((NUMBERS / "dev.json").read_text())
    return json.loads((NUMBERS / "locked.json").read_text())["sets"][name]


def check_sharpe(daily: pd.DataFrame, saved: dict, what: str) -> None:
    """The rebuilt path against a saved statistics block of this candidate's layout."""
    lib.check_path(daily, {"sharpe": saved["sharpe"]["sharpe"],
                           "sharpe_double_cost": saved["sharpe_2x"]["sharpe"]}, what, PPY)


def cell_rows(saved: dict) -> list[dict]:
    return [{"params": {"n": int(n)}, "sharpe": c["sharpe"], "sharpe_double_cost": c["sharpe_2x"]}
            for n, c in saved.items()]


def load_set(name: str) -> tuple[dict, dict]:
    """``(saved numbers, {trend: GridResult, holding: Result, holding_same_start: GridResult})``."""
    folder, entry = FOLDERS[name], numbers_of(name)
    record = json.loads((folder / "engine.json").read_text())
    runs = {}
    for label, run in record["runs"].items():
        daily = lib.split_keys(pd.read_parquet(folder / f"{label}_daily.parquet"))
        held = lib.split_keys(pd.read_parquet(folder / f"{label}_held.parquet"))
        info = engine.RunInfo("T4", CANDIDATE, "H1", run["settings"]["kind"], {},
                              "rebuilt from saved paths")
        if run["cells"]:
            runs[label] = lib.rebuild_grid(daily, held, run["cells"], run["settings"],
                                           dataset=record["dataset"], info=info, ppy=PPY)
        else:
            runs[label] = lib.rebuild_result(daily["average"], held["average"], run["settings"],
                                             dataset=record["dataset"], info=info, ppy=PPY)
    check_sharpe(runs["trend"].average.daily, entry["grid_average"], f"{name} trend")
    check_sharpe(runs["holding"].daily, entry["holding"], f"{name} holding")
    check_sharpe(runs["holding_same_start"].average.daily, entry["holding_same_start"],
                 f"{name} holding_same_start")
    lib.check_cells(runs["trend"], cell_rows(entry["cells"]), f"{name} trend", PPY)
    index = runs["trend"].average.daily.index
    if [str(index[0].date()), str(index[-1].date())] != entry["period"]:
        raise AssertionError(f"{name}: the saved path does not cover {entry['period']}")
    return entry, runs


# ------------------------------------------------------------------- the average book, units
def average_book(books: list) -> tuple[pd.DataFrame, pd.DataFrame]:
    """``(order rows, asked)`` of ONE account that holds the equal average of the cells' books.

    A row exists on every day on which any cell orders. A cell that orders that day counts with
    its row, the others with the weight they hold by their own drift rule at that close (C4.2,
    known that day). ``asked``: per row and coin, True if at least one cell's order was for it.
    """
    days = books[0].rows.index
    for book in books[1:]:
        days = days.union(book.rows.index)
    parts, asked = [], None
    for book in books:
        own = book.held.loc[days].copy()
        own.loc[book.rows.index] = book.rows
        parts.append(own)
        one = book.triggered.loc[days]
        asked = one if asked is None else asked | one
    return sum(parts) / len(parts), asked


def unit_orders(units: pd.DataFrame, held: pd.DataFrame, daily: pd.DataFrame, nav: pd.Series,
                close: pd.DataFrame, asked: pd.DataFrame, *, capital: float, lag: int,
                minimum: float = MIN_ORDER_USD) -> dict:
    """The orders of a ``run_shares`` account, in dollars. ``close``: price per unit, all days.

    The units before the first reported day are those of the account rescaled to ``capital``
    (``held`` of that day x capital / last price). The dollar sum of each day is checked against
    the account's own turnover.
    """
    days = units.index
    price = close.ffill()
    before = price.loc[price.index < days[0]].iloc[-1]
    previous = units.shift(1)
    previous.iloc[0] = (held.iloc[0] * capital / before).round()
    value = ((units - previous).abs() * price.loc[days]).fillna(0.0)
    nav_pre = nav / (1.0 - daily["cost"])
    gap = (value.sum(axis=1) / nav_pre - daily["turnover"]).abs().max()
    if not gap <= 1e-9:
        raise AssertionError(f"orders rebuilt from the units miss the turnover by {gap}")
    wanted = asked.copy()
    wanted.index = wanted.index + pd.Timedelta(days=lag)  # calendar days: the fill day
    wanted = wanted.reindex(index=days, columns=units.columns, fill_value=False).astype(bool)
    order = value > 0
    small = order & (value < minimum)
    n, n_small = int(order.to_numpy().sum()), int(small.to_numpy().sum())
    years = len(days) / PPY
    return {
        "minimum_order_usd": minimum, "orders": n, "orders_per_year": n / years,
        "below_minimum": n_small, "share_of_orders_below": n_small / n if n else None,
        "share_of_traded_dollars_below": float(value[small].sum().sum()
                                               / value.to_numpy().sum()) if n else None,
        "orders_on_coins_no_cell_asked_for": int((order & ~wanted).to_numpy().sum()),
        "below_minimum_on_coins_no_cell_asked_for": int((small & ~wanted).to_numpy().sum()),
        "median_order_usd": float(value[order].stack().median()) if n else None,
        "note": "counted, not refused; an order on a coin no cell asked for trades the one-day "
                "drift of the average book"}


def run_units(pre) -> tuple[shares.SharesResult, pd.DataFrame, dict]:
    """The one new run: the development rule's average book in tradable units. Writes the
    registry row of ``run_shares``. Returns (result, order rows, order statistics)."""
    panel = guard.dev_panel(CANDIDATE, data.make_fetch("main"))
    rows, asked = average_book([rule.book(panel, n) for n in pre.grid["n"]])
    close = panel.prices * pd.Series(UNIT)[list(panel.prices.columns)]
    info = engine.RunInfo("T4", CANDIDATE, "H1", "robustness",
                          {"grid": dict(pre.grid), **UNIT_PARAMS}, UNIT_NOTE)
    result = shares.run_shares(
        close, rows, engine.Costs(**pre.costs), rf=panel.rf, cash=pre.cash, capital=SLEEVE_USD,
        lag=pre.lag, missing="hold", delisting=rule.DELISTING, panel=panel, info=info)
    orders = unit_orders(result.shares, result.held, result.daily, result.nav, close, asked,
                         capital=SLEEVE_USD, lag=pre.lag)
    return result, rows, orders


def save_units(folder: Path, result, rows: pd.DataFrame, orders: dict) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for name, frame in (("daily", result.daily), ("held", result.held), ("units", result.shares),
                        ("nav", result.nav.to_frame()), ("fractional", result.fractional),
                        ("orders", rows)):
        frame.to_parquet(folder / f"shares_dev_{name}.parquet")
    lib.write_json(folder / "shares_dev.json", {      # written last: it marks a finished run
        "written": registry.utc_now(), "settings": result.diagnostics["settings"],
        "n_skipped_orders": result.diagnostics.get("n_skipped_orders"),
        "comparison": result.comparison, "dataset": result.dataset, "ppy": result.ppy,
        "params": result.info.params, "note": result.info.note, "order_statistics": orders})


def load_units(folder: Path) -> tuple[shares.SharesResult, dict]:
    meta = json.loads((folder / "shares_dev.json").read_text())
    frames = {n: pd.read_parquet(folder / f"shares_dev_{n}.parquet")
              for n in ("daily", "held", "units", "nav", "fractional")}
    info = engine.RunInfo("T4", CANDIDATE, "H1", "robustness", meta["params"], meta["note"])
    result = shares.SharesResult(
        daily=frames["daily"], held=frames["held"], contributions=pd.Series(dtype=float),
        diagnostics={"settings": meta["settings"]}, info=info, dataset=meta["dataset"],
        ppy=meta["ppy"], nav=frames["nav"]["nav"], shares=frames["units"],
        fractional=frames["fractional"], comparison=meta["comparison"])
    return result, meta


def units_block(result, meta: dict, average: pd.DataFrame) -> dict:
    """Criterion 8 in numbers. ``average``: the saved grid average of the development run."""
    paths = {"tradable_units": result.daily, "fractional_one_account": result.fractional,
             "grid_average_saved": average}
    if not result.daily.index.equals(average.index):
        raise AssertionError("the unit run does not cover the days of the development run")
    return {
        "sleeve_usd": SLEEVE_USD, "unit": UNIT, "settings": meta["settings"],
        "book": "one account holding the average of the nine cells' weights; an order row on "
                "every day on which any cell orders",
        "excess_sharpe": {k: annual_sharpe(v["excess"], PPY) for k, v in paths.items()},
        "excess_sharpe_double_cost": {k: annual_sharpe(v["excess_2x"], PPY)
                                      for k, v in paths.items()},
        "turnover_year": {k: float(v["turnover"].mean() * PPY) for k, v in paths.items()},
        "units_against_fractional": result.comparison,
        "largest_daily_gap": {
            "units_to_fractional": float(
                (result.daily["net"] - result.fractional["net"]).abs().max()),
            "fractional_to_saved_average": float(
                (result.fractional["net"] - average["net"]).abs().max())},
        "correlation_fractional_to_saved_average": float(
            result.fractional["net"].corr(average["net"])),
        "skipped_orders": meta["n_skipped_orders"], "orders": meta["order_statistics"]}


# ------------------------------------------------------------------------------------ tier
def reimplementation_excess() -> dict[str, pd.DataFrame]:
    """The blind re-implementation (development): its primary reading, and the reading that is the
    developer's (``drift_rows``), with the T-bill of its own files."""
    net, excess = (pd.read_parquet(REIMPL / f"{n}.parquet") for n in ("net", "excess"))
    drift = pd.read_parquet(REIMPL / "net_reading_drift_rows.parquet")
    return {"primary": excess, "drift_rows": drift - (net - excess)}


def agreement(sets: dict) -> dict:
    dev = sets["dev"][1]
    ours = {"average": dev["trend"].average.daily["excess"],
            "benchmark": dev["holding"].daily["excess"],
            "extra": dev["holding_same_start"].average.daily["excess"]}
    for cell, result in zip(dev["trend"].cells, dev["trend"].results, strict=True):
        ours[f"cell_{cell['n']}"] = result.daily["excess"]
    out = {reading: {name: lib.agreement(path, frame[name], PPY) for name, path in ours.items()}
           for reading, frame in reimplementation_excess().items()}
    return {"criterion_9_uses": "primary, column average",
            "primary": "the re-implementer's own reading: on an order day both coins that traded "
                       "go to target",
            "drift_rows": "the developer's reading: the coin that did not trigger keeps its "
                          "drifted weight", **out}


def tier_check(pre, sets: dict, units, spy_total: pd.Series):
    dev = sets["dev"][1]
    head = validate.headline(pre, dev["trend"])
    rf = validate.onto_sessions(head, spy_total.index).daily["rf"]
    base = (spy_total.reindex(rf.index) - rf).rename("spy")
    other = lib.outside_headline(
        reimplementation_excess()["primary"]["average"], dataset=pre.dataset,
        candidate=CANDIDATE, cash="tbill", lag=1, ppy=PPY,
        source="nl_reimpl/crypto_trend/excess.parquet, column average")
    inputs = tier.from_results(
        pre, head, dev["trend"], benchmark=dev["holding"].daily["net"], prior_confirmed=True,
        tradable_declared=True, factors=None, base=base,
        locked=sets["locked"][1]["trend"].average,
        replications={n: sets[n][1]["trend"].average for n in REPLICATIONS},
        shares=units, reimplementation=other)
    return head, inputs, tier.check(inputs)


def deflated_with_and_without(head, inputs, n_cells: int) -> dict:
    """The deflated Sharpe on own trials with and without the registry row of the unit run."""
    frame = registry.read()
    mine = frame[(frame["candidate"] == CANDIDATE) & frame["purpose"].isin(("dev", "robustness"))]
    unit_row = mine["params"].str.contains('"sleeve_usd"', regex=False)
    rest = mine[~unit_row]
    used = rest[~rest["invalid"] & rest["result_sharpe"].notna()].drop_duplicates(
        ["hypothesis_id", "params"], keep="last")
    n = max(n_cells, len(rest.drop_duplicates(["hypothesis_id", "params"])))
    without = stats.dsr(head.daily["excess"], trial_sharpes=list(used["result_sharpe"]),
                        n_trials=n, ppy=PPY)["dsr"]
    return {"rows_of_the_unit_run": int(unit_row.sum()),
            "with": {"own_trials": inputs.n_trials, "dsr": inputs.dsr},
            "without": {"own_trials": n, "dsr": without}}


def against_dev_numbers(inputs, dev: dict, without: dict) -> dict:
    """The tier check against dev.json, written by the developer's run."""
    pairs = {"sharpe": (inputs.sharpe, dev["grid_average"]["sharpe"]["sharpe"]),
             "sharpe_lo": (inputs.sharpe_lo, dev["grid_average"]["sharpe"]["lo"]),
             "sharpe_hi": (inputs.sharpe_hi, dev["grid_average"]["sharpe"]["hi"]),
             "sharpe_2x": (inputs.sharpe_2x, dev["grid_average"]["sharpe_2x"]["sharpe"]),
             "plateau_share": (inputs.plateau_share, dev["plateau_share"]),
             "year_share": (inputs.year_share, dev["grid_average"]["year_share"]["year_share"]),
             "pbo": (inputs.pbo, dev["pbo"]["pbo"]),
             "mix_gain": (inputs.mix_gain, dev["vs_spy"]["trend"]["mix_gain"]["diff"]),
             "dsr_own_without_the_unit_row": (without["dsr"], dev["deflated_sharpe"]["own"]["dsr"])}
    return {k: {"tier_check": a, "dev_json": b, "equal_to_1e-9": bool(abs(a - b) <= 1e-9)}
            for k, (a, b) in pairs.items()}


def falsifiers(sets: dict) -> dict:
    """C4.11: (1) holding must be beaten strictly in both replication sets, (2) the development
    difference of the grid averages must be positive; base cost. Double cost beside it."""
    rows = {}
    for name in SETS:
        entry = sets[name][0]
        row = {}
        for tag, key in (("", "sharpe"), ("_double_cost", "sharpe_2x")):
            trend = entry["grid_average"][key]["sharpe"]
            holding = entry["holding"][key]["sharpe"]
            row |= {f"trend{tag}": trend, f"holding{tag}": holding,
                    f"trend_above_holding{tag}": bool(trend > holding)}
        rows[name] = row
    met = []
    if not all(rows[n]["trend_above_holding"] for n in REPLICATIONS):
        met.append("falsifier 1 (not above holding in both replication sets)")
    if not rows["dev"]["trend_above_holding"]:
        met.append("falsifier 2 (no positive paired difference in development)")
    return {"rule": "C4.11, base cost: (1) above holding in both replication sets; (2) positive "
                    "difference of the grid averages in development. Double cost is shown, it "
                    "does not decide.",
            "sets": rows, "below_holding_at_double_cost": [
                n for n in SETS if not rows[n]["trend_above_holding_double_cost"]],
            "met": met, "falsified": bool(met)}


# ---------------------------------------------------------------------------- correlations
def sessions_excess(result, sessions: pd.DatetimeIndex) -> pd.DataFrame:
    return validate.onto_sessions(validate.from_result(result), sessions).daily


def correlations(sets: dict, spy_levels: pd.Series) -> dict:
    own, rf = {}, {}
    for label, run in (("trend", "trend"), ("holding", "holding")):
        parts = []
        for name in WINDOWS:
            result = sets[name][1][run]
            result = result.average if isinstance(result, engine.GridResult) else result
            parts.append(sessions_excess(result, spy_levels.index))
        own[label] = pd.concat([p["excess"] for p in parts])
        rf = pd.concat([p["rf"] for p in parts])
    last = str(own["trend"].index[-1].date())
    spy = spy_levels.pct_change(fill_method=None)
    ief = loaders_xasset.load_etf_daily(["IEF"], end=last).sort_index()["adj_close"]
    ief = ief.pct_change(fill_method=None).iloc[1:]
    others = {"SPY": (spy.reindex(rf.index) - rf).dropna(),
              "IEF": (ief.reindex(rf.index) - rf).dropna()}
    used = {k: {"record": "ext/etf_daily adj_close, minus the T-bill compounded onto the session"}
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
        first, end = sets[name][0]["period"]
        windows[label] = {
            run: {other: lib.correlation_row(series.loc[first:end], values.loc[first:end],
                                             others["SPY"].loc[first:end])
                  for other, values in others.items()}
            for run, series in own.items()}
    return {
        "definition": "Pearson correlation of excess returns on common NYSE sessions; the sleeve's "
                      "calendar days are compounded into the next session (validate.onto_sessions, "
                      "development and locked apart); 'worst' = the sessions on which the SPY "
                      "excess return is in its lowest 20% among the common sessions of that pair",
        "series_used": used,
        "caveat": "Book records: parameters frozen after looking at 2002/2007-2021, no delisted "
                  "stocks; a book's own development years are in sample.",
        "windows": windows}


# -------------------------------------------------------------------- the sleeve on sessions
def sleeve_on_sessions(result, sessions: pd.DatetimeIndex) -> pd.DataFrame:
    """Net, double-cost net, excess and rf compounded onto NYSE sessions, and the held weights of
    the row of the calendar day before each session."""
    out = sessions_excess(result, sessions)[["net", "net_2x", "excess", "rf"]].copy()
    before = result.held.reindex(out.index - pd.Timedelta(days=1))
    for coin in before.columns:
        out[f"held_{coin}"] = before[coin].to_numpy()
    if out.isna().to_numpy().any():
        raise AssertionError("a session without a return or without weights the day before")
    return out.rename_axis("date")


TIMING = (
    "Session S carries the sleeve's UTC days after the previous session up to and including S "
    "(it therefore ends at 24:00 UTC of S, three to four hours after the NYSE close), and "
    "held_BTC, held_ETH are the row of calendar day S-1 of trend_held.parquet, the weights carried "
    "during day S-1, set by fills up to the close (24:00 UTC) of S-2 and marked at that close.")


def write_sleeves(sets: dict, sessions: pd.DatetimeIndex) -> dict:
    out = {}
    for name in WINDOWS:
        frame = sleeve_on_sessions(sets[name][1]["trend"].average, sessions)
        path = FOLDERS[name] / "sleeve_on_sessions.parquet"
        frame.to_parquet(path)
        out[name] = {"file": str(path.relative_to(STORE.parent.parent)),
                     "columns": list(frame.columns), "sessions": len(frame),
                     "first": frame.index[0], "last": frame.index[-1]}
    return out


def series_files() -> dict:
    """The calendar-day files of the grid average (the sleeve), for ``multi_premium``."""
    out = {}
    for name in WINDOWS:
        folder = f"data/store/nl_results/{CANDIDATE}" + ("" if name == "dev" else f"/{name}")
        out[name] = {
            "daily_net_returns": {"file": f"{folder}/trend_daily.parquet",
                                  "column": ["average", "net"],
                                  "also": [["average", "net_2x"], ["average", "excess"],
                                           ["average", "rf"]]},
            "held_weights": {"file": f"{folder}/trend_held.parquet",
                             "columns": [["average", "BTC"], ["average", "ETH"]]},
            "index": "UTC calendar day; a held row is the weights carried during that day"}
    return out


# ------------------------------------------------------------------------------ result.json
def path_block(saved: dict, net: pd.Series, *, month_end: bool) -> dict:
    """The saved statistics of one path without the list of dropped days; the month-end index
    only where two or more instruments are behind it, else yearly numbers only."""
    out = dict(saved)
    out["without_best_10_days"] = {k: v for k, v in saved["without_best_10_days"].items()
                                   if k != "dropped"}
    out.pop("label", None)
    out.pop("cells", None)
    if month_end:
        out["equity_month_end"] = lib.month_end(net)
    else:
        out.pop("subperiods")
    return out


def set_block(name: str, entry: dict, runs: dict) -> dict:
    index = runs["trend"].average.daily.index
    month_end = name not in ONE_INSTRUMENT
    orders = dict(entry["orders"])
    orders["delisting_list"] = [{k: v for k, v in one.items() if k != "weight"}
                                for one in orders["delisting_list"]]
    same = entry["holding_same_start"]
    out = {
        "period": entry["period"], "n_days": len(index), "ppy": PPY,
        "dataset": runs["trend"].average.dataset,
        "settings": runs["trend"].average.diagnostics["settings"],
        "trend": path_block(entry["grid_average"], runs["trend"].average.daily["net"],
                            month_end=month_end),
        "holding": path_block(entry["holding"], runs["holding"].daily["net"], month_end=month_end),
        "holding_same_start": {"note": "extra, no evidence (C10.3)", "sharpe": same["sharpe"],
                               "sharpe_2x": same["sharpe_2x"]},
        "cells": entry["cells"], "orders": orders}
    out |= {k: entry[k] for k in ("plateau_share", "vs_holding", "vs_holding_same_start",
                                  "financing", "liquidity", "first_price", "days_without_trade")}
    out |= {k: entry[k] for k in ("t_mean_excess", "vs_spy") if k in entry}
    return out


def confirmatory(pre, head, spy_total: pd.Series) -> dict:
    out = confirm.confirmatory_p(pre, head, spy=spy_total)
    return {
        "definition": "A9: one-sided Newey-West p of the alpha against SPY on the development "
                      "headline (grid average, net, excess of the T-bill, compounded onto NYSE "
                      "sessions); role diversifier. Not a tenth criterion; Benjamini-Hochberg "
                      "runs over all 13 candidates elsewhere.",
        **out,
        "alpha_vs_reported_factors": {"factors": list(pre.factors),
                                      "note": "none pre-registered, so none exists (A11)"}}


def record_entry() -> dict:
    base = f"data/store/nl_results/{CANDIDATE}"
    return {
        "tradable": True,
        "tradable_how": "Alpaca spot crypto, 24/7, fractional, minimum order 10 USD",
        "statistics_only": True,
        "statistics_only_reason": "one or two instruments (BTC, ETH) dominate",
        "series_path": {"development": base, **{n: f"{base}/{n}" for n in SETS[1:]}},
        "reimplementation_path": f"data/store/nl_reimpl/{CANDIDATE}"}


def verdict_text(falsified: dict, check: dict) -> str:
    """One sentence, refused if the numbers behind its words have changed."""
    rows = falsified["sets"]
    facts = (all(r["trend_above_holding"] for r in rows.values()), 5 in check["failed"],
             falsified["below_holding_at_double_cost"] == ["locked", "old_coins"])
    if facts != (True, True, True):
        raise AssertionError(f"the sentence of the verdict no longer holds: {facts}")
    return ("Trend did better than holding in development, in the locked period and in both "
            f"replication sets, but its locked Sharpe {rows['locked']['trend']:.2f} is below half "
            f"of development's {rows['dev']['trend']:.2f}, and at double cost it is below holding "
            "in the locked period and on the old coins.")


def code() -> dict:
    here = Path(__file__).resolve().parent
    head = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True,
                          text=True, check=True).stdout.strip()
    return {"head": head, "files_sha256": {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in (here / "lib.py", here / "finish_crypto_trend.py",
                  here / "finish_ind_trend.py")}}


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=NUMBERS, help="folder for result.json")
    args = parser.parse_args(argv)
    pre, frozen = prereg.require_frozen(CANDIDATE)
    sets = {name: load_set(name) for name in SETS}
    if not (SERIES / "shares_dev.json").exists():
        result, rows, orders = run_units(pre)
        save_units(SERIES, result, rows, orders)
    units, meta = load_units(SERIES)
    average = sets["dev"][1]["trend"].average.daily
    spy_levels = data.load_spy(sets["locked"][0]["period"][1])
    spy_total = spy_levels.pct_change(fill_method=None).dropna().loc[:pd.Timestamp(pre.dev_end)]
    head, inputs, check = tier_check(pre, sets, units, spy_total)
    both = deflated_with_and_without(head, inputs, len(sets["dev"][1]["trend"].cells))
    falsified = falsifiers(sets)
    verdict = f"Tier {check['tier']}" + (", falsified" if falsified["falsified"] else "")
    frame = registry.read().query("candidate == @CANDIDATE")
    result = {
        "candidate": CANDIDATE, "written": registry.utc_now(), "verdict": verdict,
        "verdict_text": verdict_text(falsified, check),
        "prereg": {k: frozen[k] for k in ("sha256", "terms_sha256", "commit", "time")},
        "code": code(), "role": pre.role, "costs": pre.costs, "lag": 1, "ppy": PPY,
        "trials": {
            "own": registry.own_trials(CANDIDATE), "registry_rows": len(frame),
            "rows_by_purpose": frame["purpose"].value_counts().to_dict(),
            "programme_now": registry.count_trials()},
        "locked_reads": prereg.locked_reads(CANDIDATE),
        "sets": {name: set_block(name, *sets[name]) for name in SETS},
        "tradable_units": units_block(units, meta, average),
        "tier": {**check, "deflated_sharpe_and_the_unit_row": both,
                 "against_dev_json": against_dev_numbers(inputs, sets["dev"][0],
                                                         both["without"])},
        "falsifiers": falsified,
        "confirmatory_p": confirmatory(pre, head, spy_total),
        "correlations": correlations(sets, spy_levels),
        "reimplementation": agreement(sets),
        "sleeve": {"calendar_days": series_files(),
                   "on_sessions": write_sleeves(sets, spy_levels.index), "timing": TIMING},
        "notes": [
            "Returns are net total returns of the sleeve; Sharpe ratios are on returns in excess "
            "of the T-bill, annualised with 365 days (252 on NYSE sessions).",
            LIQUIDITY_CAVEAT,
            "No daily series, weights or prices here; btc_before_the_paper (one instrument) has "
            "yearly numbers only.",
        ],
    }
    result["record"] = record_entry()
    lib.write_json(args.out / "result.json", result)
    print(f"verdict: {verdict}; tier with PBO gate: {check['tier_with_pbo_gate']}")
    for n, c in check["criteria"].items():
        print(f"{n}. {c['name']}: {c['sentence']}")
    print("falsifiers:", falsified["met"] or "none")
    print("own trials:", result["trials"]["own"], "deflated Sharpe:", both)
    print("confirmatory p:", result["confirmatory_p"]["p"])
    print("written:", args.out / "result.json")


if __name__ == "__main__":
    main()
