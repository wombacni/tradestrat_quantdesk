"""Books, statistics, registry rows and files of band_stocks; the same for development, the locked
period and the IWM/DIA set.

Every row is a daily series of excess returns over T-bills (equity flat overnight):
gross - cost. The headline is the average of the grid cells.
"""

from __future__ import annotations

import subprocess

import numpy as np
import pandas as pd
from bench import engine, registry, stats
from tests_intraday_band import report as parent
from tests_intraday_band import rule as parent_rule

from . import book, data, features

ROOT = features.ROOT
TEAM = "band_stocks developer"
COSTS = features.CONFIG["costs"]
BOOT = features.CONFIG["bootstrap"]
GRID = features.CONFIG["grid"]
BASE = COSTS["base_bps"] / 1e4
CODE = ("scripts/nl/tests_band_stocks", "scripts/nl/tests_intraday_band",
        "config/research/band_stocks.yaml", "scripts/nl/bench", "quantdesk/minute_store.py")

write_json, rounded, period_stats = parent.write_json, parent.rounded, parent.period_stats
mean_interval, break_even, summary, save = (parent.mean_interval, parent.break_even,
                                            parent.summary, parent.save)


def results_dir():
    return registry.research_dir() / "results" / data.ID


def private_dir():
    return data.store_dir() / "nl_results" / data.ID


def code_state() -> dict:
    """Commit and the uncommitted files among the code of this test."""
    dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", *CODE],
                           capture_output=True, text=True, check=True).stdout.splitlines()
    return {"commit": parent.code_state()["commit"], "uncommitted": dirty}


def cube_of(panel) -> book.Cube:
    x = panel.extra
    cal = data.closes_of(x["calendar"])
    return book.make_cube(x["days"], x["checks"], x["member"], cal)


def window(panel, cube: book.Cube) -> np.ndarray:
    """Positions of the evaluated days: from the first day on which enough members have band
    and size, inside the panel's window."""
    members = cube.member.sum(axis=1)
    ready = (cube.member & cube.day["ready"]).sum(axis=1)
    full = ready >= features.CONFIG["full_band_share"] * np.maximum(members, 1)
    if not full.any():
        raise ValueError("no day with a full band")
    start = max(cube.dates[int(np.argmax(full))], panel.eval_start)
    return np.flatnonzero((cube.dates >= start) & (cube.dates <= panel.eval_end))


def run_cells(cube: book.Cube, days, slots_list, side: str = "long") -> dict:
    """slots -> priced trade log."""
    return {s: book.with_prices(book.run_book(cube, days, s, side), cube) for s in slots_list}


def series_of(logs: dict, cube, days, column: str, rate: float) -> pd.Series:
    """Excess at ``rate`` per unit of ``column``, averaged over the logs."""
    parts = []
    for log in logs.values():
        d = book.daily(log, cube, days)
        parts.append(d["gross"] - rate * d[column])
    return sum(parts) / len(parts)


def member_returns(cube: book.Cube, days, field: str) -> pd.Series:
    """Equal-weight mean of the members of each day."""
    values = np.where(cube.member[days], cube.day[field][days], np.nan)
    count = np.isfinite(values).sum(axis=1)
    mean = np.where(count > 0, np.nansum(values, axis=1) / np.maximum(count, 1), 0.0)
    return pd.Series(mean, index=cube.dates[days])


def parent_qqq(panel, cube, days, own_fill: bool) -> pd.DataFrame:
    """The parent's rule on the QQQ bars of the same days. ``own_fill`` False: this file's fill
    (close of the bar at the check) instead of the parent's (its open)."""
    bars = panel.extra["qqq"]
    if not own_fill:
        first = ~bars.index.normalize().duplicated()
        bars = bars.assign(open=np.where(first, bars["open"], bars["close"]))
    closes = data.closes_of(panel.extra["calendar"])["close"]
    out, _ = parent_rule.simulate(bars, closes, panel.prices["QQQ"], parent_rule.Spec())
    return out.reindex(cube.dates[days]).fillna({"gross": 0.0, "traded": 0.0, "exposure": 0.0})


def rows_main(panel, cube, days) -> tuple[list[dict], dict]:
    """Every registered row, and what the diagnostics need."""
    index = cube.dates[days]
    rf = panel.rf.reindex(index)
    slots = GRID["slots"]
    logs = run_cells(cube, days, slots)
    plain = {0: book.with_prices(book.run_book(cube, days, None), cube)}
    both = run_cells(cube, days, slots, "both")
    rows: list[dict] = []

    def add(label, hypothesis, params, one, two=None):
        rows.append({"label": label, "hypothesis": hypothesis, "params": {**params, "grid": GRID},
                     "excess": one, "excess_2x": one if two is None else two})

    def ruled(label, hypothesis, chosen, column, rate, params):
        add(label, hypothesis, params, series_of(chosen, cube, days, column, rate),
            series_of(chosen, cube, days, column, 2 * rate))

    ruled("headline", "H1_book", logs, "traded", BASE, {"cost": "base"})
    for s in slots:
        ruled(f"cell_{s}", "H1_cell", {s: logs[s]}, "traded", BASE, {"slots": s})
    ruled("gross", "C1_cost_zero", logs, "traded", 0.0, {"cost": "none"})
    ruled("cost_1bp", "C1_cost_1bp", logs, "traded", COSTS["low_bps"] / 1e4, {"cost": "1bp"})
    ruled("cost_per_share", "C1_cost_per_share", logs, "units", COSTS["per_share"],
          {"cost": "per_share"})
    whole = [[book.whole_shares(logs[s], cube, days, rf, mult * COSTS["base_bps"],
                                mult * COSTS["ticket_usd"], COSTS["capital"]) for s in slots]
             for mult in (1, 2)]
    add("whole_shares", "C1_whole_shares", {"cost": "whole_shares"},
        sum(whole[0]) / len(slots), sum(whole[1]) / len(slots))

    qqq = panel.prices["QQQ"].pct_change(fill_method=None).reindex(index)
    if qqq.isna().any():
        raise ValueError(f"QQQ: no daily return on {int(qqq.isna().sum())} session(s)")
    add("qqq_buy_and_hold", "C2_qqq", {"fund": "QQQ"}, qqq - rf)
    fund_bps = COSTS["fund_bps"] / 1e4
    for label, hypothesis, own in (("parent_qqq", "C3_parent_qqq", True),
                                   ("parent_qqq_child_fill", "C3_parent_qqq_fill", False)):
        d = parent_qqq(panel, cube, days, own)
        add(label, hypothesis, {"fund": "QQQ"}, d["gross"] - fund_bps * d["traded"],
            d["gross"] - 2 * fund_bps * d["traded"])

    level = float(np.mean([book.daily(log, cube, days)["exposure"].mean()
                           for log in logs.values()]))
    add("twin", "C4_twin", {"exposure": round(level, 6)},
        level * (member_returns(cube, days, "ret_cc") - rf))
    add("twin_open_close", "C5_twin_oc", {"exposure": round(level, 6)},
        level * member_returns(cube, days, "ret_oc"))
    ruled("plain", "C6_plain", plain, "traded", BASE, {"cost": "base"})
    plain_level = float(book.daily(plain[0], cube, days)["exposure"].mean())
    scale = level / plain_level if plain_level > 0 else 0.0
    one, two = rows[-1]["excess"], rows[-1]["excess_2x"]
    add("plain_scaled", "C6_plain_scaled", {"scale": round(scale, 6)}, scale * one, scale * two)
    ruled("long_short", "C7_long_short", both, "traded", BASE, {"side": "both"})
    return rows, {"logs": logs, "plain": plain, "both": both, "level": level}


def rows_funds(panel, cube, days) -> tuple[list[dict], dict]:
    """IWM and DIA, half each, no selection (two names, two slots)."""
    index = cube.dates[days]
    rf = panel.rf.reindex(index)
    logs = run_cells(cube, days, [len(data.FUNDS)])
    bps = COSTS["fund_bps"] / 1e4
    rows: list[dict] = []

    def add(label, hypothesis, one, two=None):
        rows.append({"label": label, "hypothesis": hypothesis,
                     "params": {"funds": list(data.FUNDS)},
                     "excess": one, "excess_2x": one if two is None else two})

    add("headline", "H1_book", series_of(logs, cube, days, "traded", bps),
        series_of(logs, cube, days, "traded", 2 * bps))
    add("gross", "C1_cost_zero", series_of(logs, cube, days, "traded", 0.0))
    held = panel.prices[list(data.FUNDS)].pct_change(fill_method=None).reindex(index).fillna(0.0)
    held = held.sub(rf, axis=0)
    level = float(book.daily(logs[len(data.FUNDS)], cube, days)["exposure"].mean())
    add("twin", "C4_twin", level * held.mean(axis=1))
    add("buy_and_hold", "C2_buy_and_hold", held.mean(axis=1))
    return rows, {"logs": logs, "level": level}


def intraday_shape(log: pd.DataFrame, cube) -> dict:
    """Largest gross value held at once (at entry prices, share of equity) and the share of
    session minutes with at least one position."""
    peak, busy, total = 0.0, 0.0, 0.0
    for d, g in log.groupby("day"):
        events = sorted([(a, w * p / o) for a, w, p, o in
                         zip(g["entry_min"], g["w"], g["entry"], g["open"], strict=True)]
                        + [(b, -w * p / o) for b, w, p, o in
                           zip(g["exit_min"], g["w"], g["entry"], g["open"], strict=True)],
                        key=lambda x: (x[0], x[1]))
        level = 0.0
        for _, change in events:
            level += change
            peak = max(peak, level)
        end = 0.0
        for a, b in sorted(zip(g["entry_min"], g["exit_min"], strict=True)):
            busy += max(0.0, b - max(a, end)) / cube.minutes[d]
            end = max(end, b)
    total = len(cube.dates)
    return {"max_gross": float(peak), "busy_day_minutes": float(busy), "days": total}


def diagnostics(panel, cube, days, rows: dict, extra: dict) -> dict:
    index = cube.dates[days]
    years = len(index) / 252
    logs = extra["logs"]
    rf = panel.rf.reindex(index)
    x, gross = rows["headline"]["excess"], rows["gross"]["excess"]
    daily = [book.daily(log, cube, days) for log in logs.values()]
    traded = sum(d["traded"] for d in daily) / len(daily)
    books = {}
    for s, log in logs.items():
        d = book.daily(log, cube, days)
        shape = intraday_shape(log, cube)
        books[str(s)] = {"trades_a_day": float(d["entries"].mean()),
                         "mean_positions": float(d["positions"].mean()),
                         "mean_exposure": float(d["exposure"].mean()),
                         "time_in_market": shape["busy_day_minutes"] / len(index),
                         "max_gross": shape["max_gross"]}
    out = {"books": books, "exposure_headline": extra["level"],
           "traded_value_over_equity_a_year": float(traded.sum() / years),
           "gross_ann": float(gross.mean() * 252),
           "cost_drag_ann": float((gross - x).mean() * 252),
           "break_even": {"zero": break_even(gross, traded),
                          "twin": break_even(gross, traded, rows["twin"]["excess"])}}
    others = [k for k in ("twin", "twin_open_close", "plain", "plain_scaled", "parent_qqq",
                          "qqq_buy_and_hold", "buy_and_hold") if k in rows]
    for other in others:
        y = rows[other]["excess"]
        diff = mean_interval(x - y)
        entry = {"mean_diff_ann": diff["mean_excess_ann"], "lo": diff["lo"], "hi": diff["hi"]}
        if x.std() > 0 and y.std() > 0:
            s = stats.bootstrap_sharpe_diff(x, y, n_boot=BOOT["draws"], seed=BOOT["seed"])
            entry |= {"sharpe_diff": s["diff"], "sharpe_lo": s["lo"], "sharpe_hi": s["hi"]}
        out[f"against_{other}"] = entry
    market = rows.get("qqq_buy_and_hold", rows.get("buy_and_hold"))["excess"]
    fit = stats.newey_west_alpha(x, market)
    out["against_market"] = {"alpha_ann": fit["alpha_ann"], "t_alpha": fit["t_alpha"],
                             "beta": next(iter(fit["betas"].values()))}
    log = pd.concat([t.assign(cost=BASE * t["traded"]) for t in logs.values()])
    log["net"] = log["gross"] - log["cost"]
    by_k = log.groupby("k")[["gross", "net"]].sum() / len(logs) / years
    out["gain_by_entry_check_a_year"] = {
        f"{features.CHECKS[int(k)] // 60}:{features.CHECKS[int(k)] % 60:02d}":
        {"gross": float(r["gross"]), "net": float(r["net"])} for k, r in by_k.iterrows()}
    names = log.groupby("name")["net"].sum() / len(logs)
    names.index = [cube.names[int(n)] for n in names.index]
    out["top_names"] = stats.top_names_share(names, 5)
    out["best_10_days"] = stats.drop_best_days(x, 10)
    out["best_10_days"].pop("dropped")
    out["largest_year"] = stats.year_share(x)
    keys = [k for k in ("headline", "gross", "twin", "plain_scaled", "parent_qqq",
                        "qqq_buy_and_hold", "buy_and_hold") if k in rows]
    table = pd.DataFrame({k: rows[k]["excess"] for k in keys})
    by_year = {}
    for year, part in table.groupby(table.index.year):
        net = part.add(rf.reindex(part.index), axis=0)
        by_year[str(year)] = {k: float(np.prod(1 + net[k]) - 1) for k in net}
        by_year[str(year)]["days"] = len(part)
    out["net_return_by_year"] = by_year
    out["min_detectable_sharpe"] = stats.min_detectable_sharpe(x, n_boot=BOOT["draws"])
    return out


def data_check(cube, days) -> dict:
    member = cube.member[days]
    have = np.isfinite(cube.day["open"][days]) & member
    ready = cube.day["ready"][days] & member
    return {"window": [str(cube.dates[days[0]].date()), str(cube.dates[days[-1]].date())],
            "days": len(days), "names": len(cube.names), "member_days": int(member.sum()),
            "with_bars": int(have.sum()), "with_band_and_size": int(ready.sum()),
            "exit_without_cross": int((have & ~cube.day["exit_is_cross"][days]).sum()),
            "non_positive_prices": int((have & ~(cube.day["exit"][days] > 0)).sum()),
            "early_closes": int((cube.minutes[days] < 390).sum())}


def falsifiers(rows: dict, diag: dict) -> dict:
    x = rows["headline"]["excess"]
    return {"gross_not_above_zero": bool(rows["gross"]["excess"].mean() <= 0),
            "break_even_below_2bp": bool(diag["break_even"]["zero"]["bp_per_side"]
                                         < COSTS["base_bps"]),
            "below_twin_at_base_decides": bool(x.mean() < rows["twin"]["excess"].mean())}


def infos(listed: list, purpose: str, team: str) -> list:
    """The registry identity of every row (checked against the engine's rules by the runners
    and by the tests)."""
    return [engine.RunInfo(team=team, candidate=data.ID, hypothesis_id=r["hypothesis"],
                           purpose=purpose, params=r["params"]) for r in listed]


def register_rows(panel, listed, index, purpose: str, team: str) -> None:
    made = []
    for r, info in zip(listed, infos(listed, purpose, team), strict=True):
        engine.check_run(panel, info, True)
        x = r["excess"]
        sharpe = float(x.mean() / x.std() * 252 ** 0.5) if x.std() > 0 else None
        made.append((info, panel.dataset, (index[0], index[-1]), sharpe))
    registry.record_many(made)


def evaluate(panel, purpose: str, *, team: str = TEAM, funds: bool = False,
             register: bool = True, cube=None) -> tuple[dict, dict]:
    """(the numbers for result.json, the daily series and trades for the store)."""
    cube = cube_of(panel) if cube is None else cube
    days = window(panel, cube)
    index = cube.dates[days]
    listed, extra = (rows_funds if funds else rows_main)(panel, cube, days)
    rows = {r["label"]: r for r in listed}
    if register:                                # refused rows stop the run before any output
        for info in infos(listed, purpose, team):
            engine.check_run(panel, info, True)
    rf = panel.rf.reindex(index)
    out = {"window": [str(index[0].date()), str(index[-1].date())], "sessions": len(index),
           "rows": {}}
    for r in listed:
        entry = {"hypothesis": r["hypothesis"], "base": period_stats(r["excess"], rf)}
        if not r["excess_2x"].equals(r["excess"]):
            entry["double_cost"] = period_stats(r["excess_2x"], rf)
        out["rows"][r["label"]] = entry
    out["diagnostics"] = diagnostics(panel, cube, days, rows, extra)
    if not funds:
        out["falsifiers"] = falsifiers(rows, out["diagnostics"])
    if register:
        register_rows(panel, listed, index, purpose, team)
    trades = pd.concat(extra["logs"], names=["slots", "row"]).reset_index("slots")
    trades["date"] = cube.dates[trades["day"].to_numpy(dtype=int)]
    trades["ticker"] = [cube.names[int(n)] for n in trades["name"]]
    saved = {"daily": pd.DataFrame({**{r["label"]: r["excess"] for r in listed},
                                    **{f"{r['label']}__2x": r["excess_2x"] for r in listed},
                                    "rf": rf}),
             "trades": trades.drop(columns=["day", "name"]).reset_index(drop=True)}
    return out, saved


def deflated(x: pd.Series) -> dict:
    """Deflated Sharpe of the headline on the trials of the whole line (amendment A13)."""
    trials = (registry.own_trial_sharpes("intraday_band")
              + registry.own_trial_sharpes(data.ID))
    if len(trials) < 2:
        return {}
    out = stats.dsr(x, trial_sharpes=trials)
    return {"trials": len(trials), **out}


def probe_days(cube, days, n: int = 6, seed: int = 0) -> list:
    """Sessions for the look-ahead probe: the early closes first, then random days."""
    rng = np.random.default_rng(seed)
    early = [d for d in days if cube.minutes[d] < 390]
    chosen = set(rng.choice(early, min(2, len(early)), replace=False).tolist()) if early else set()
    rest = [d for d in days if d not in chosen]
    chosen |= set(rng.choice(rest, min(n - len(chosen), len(rest)), replace=False).tolist())
    return [cube.dates[int(d)] for d in sorted(chosen)]
