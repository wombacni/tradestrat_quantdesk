"""Books, statistics, registry rows and files of orb_in_play; the same for development, the
locked period and the two funds.

A cell's daily excess return over T-bills = sum over its trades of slot x (gross return on the
entry value - cost rate x traded value), slot = 1/max_names of equity; equity is flat overnight
and earns the T-bill. The headline is the mean of the four cells. Net = rf + excess.
"""

from __future__ import annotations

import itertools
import subprocess
from dataclasses import dataclass
from types import SimpleNamespace

import numpy as np
import pandas as pd
from bench import engine, registry, stats
from tests_intraday_band.report import (  # noqa: F401
    break_even,
    mean_interval,
    period_stats,
    rounded,
    write_json,
)

from . import data, probe, rule

TEAM = "orb_in_play developer"
COSTS, ACCOUNT, BOOT = (rule.CONFIG[k] for k in ("costs", "account", "bootstrap"))
CODE = ("scripts/nl/tests_orb_in_play", "config/research/orb_in_play.yaml", "scripts/nl/bench",
        "scripts/nl/tests_intraday_band", "quantdesk/minute_store.py")
SHORT = ("headline", "gross", "least_in_play", "long_short", "resting", "wide_stop", "twin",
         "members", "funds_held", "spy")


def results_dir():
    return registry.research_dir() / "results" / data.ID


def private_dir():
    return data.store_dir() / "nl_results" / data.ID


def code_state() -> dict:
    def git(*args):
        return subprocess.run(["git", "-C", str(rule.ROOT), *args], capture_output=True,
                              text=True, check=True).stdout.strip()
    return {"commit": git("rev-parse", "HEAD"),
            "uncommitted": git("status", "--porcelain", "--", *CODE).splitlines()}


# ------------------------------------------------------------------------------------ books
@dataclass(frozen=True)
class Market:
    """What differs between the stocks and the two funds."""

    name: str
    grid: dict
    bps: float
    held: str           # label of the equal-weight comparison

    @property
    def cells(self) -> list[dict]:
        keys = list(self.grid)
        return [dict(zip(keys, v, strict=True)) for v in itertools.product(*self.grid.values())]

    def slots(self, cell: dict) -> int:
        return cell.get("max_names", rule.CONFIG["funds"]["slots"])

    @property
    def whole(self) -> dict:
        """Registry params of a row that averages the grid (what ``engine.check_cell`` takes)."""
        if len(self.cells) == 1:
            return dict(self.cells[0])
        return {"grid": {k: list(v) for k, v in self.grid.items()}}


STOCKS = Market("stocks", rule.GRID, COSTS["base_bps"], "members")
FUNDS = Market("funds", {"min_rel_volume": [rule.CONFIG["funds"]["min_rel_volume"]]},
               COSTS["funds_bps"], "funds_held")


def cell_trades(table, market: Market, mode="next", sides=(1,), least=False) -> list:
    """Per cell (slots, trades)."""
    out = []
    for cell in market.cells:
        n = market.slots(cell)
        chosen = rule.select(table, n, cell["min_rel_volume"], least)
        out.append((n, rule.trades_of(chosen, mode, sides)))
    return out


def daily(per_cell: list, column, index) -> pd.DataFrame:
    """date x cell: slot-weighted daily sum of a trade column (name or function)."""
    out = {}
    for i, (n, t) in enumerate(per_cell):
        value = column(t) if callable(column) else t[column]
        out[i] = value.groupby(t["date"]).sum().reindex(index).fillna(0.0) / n
    return pd.DataFrame(out)


def excess(per_cell: list, bps: float, index) -> pd.DataFrame:
    rate = bps / 1e4
    return daily(per_cell, lambda t: t["gross"] - rate * t["traded"], index)


def per_share(per_cell: list, index, dollars: float) -> pd.DataFrame:
    return daily(per_cell, lambda t: t["gross"] - 2.0 * dollars / t["entry_raw"], index)


def whole_shares(per_cell: list, bps: float, index, rf: pd.Series) -> tuple[pd.DataFrame, dict]:
    """Each cell its own account: shares = whole part of slot x equity at the previous close /
    range high (known when the order is placed); a fill costs the bp rate or the minimum."""
    out, skipped, total, small = {}, 0, 0, 0
    for i, (n, t) in enumerate(per_cell):
        by_day = dict(tuple(t.groupby("date")))
        equity, path = float(ACCOUNT["equity"]), []
        for day in index:
            gain = 0.0
            if day in by_day:
                x = by_day[day]
                shares = np.floor(equity / n / x["level_raw"].to_numpy())
                entry, exit_ = x["entry_raw"].to_numpy(), x["exit_raw"].to_numpy()
                fees = [np.maximum(ACCOUNT["min_ticket"], bps / 1e4 * shares * p)
                        for p in (entry, exit_)]
                gain = float((shares * x["side"].to_numpy() * (exit_ - entry)
                              - (shares > 0) * (fees[0] + fees[1])).sum())
                skipped += int((shares == 0).sum())
                total += len(x)
                small += int(((shares > 0) & (bps / 1e4 * shares * entry
                                              < ACCOUNT["min_ticket"])).sum())
            path.append(gain / equity)
            equity *= 1.0 + gain / equity + float(rf[day])
        out[i] = pd.Series(path, index=index)
    return pd.DataFrame(out), {"trades": total, "skipped_no_whole_share": skipped,
                               "entries_at_the_minimum_ticket": small}


# --------------------------------------------------------------------------------- the rows
def build(panel, market: Market) -> dict:
    """Every registered row and what the diagnostics need."""
    table = panel.extra["names"]
    index = panel.prices.loc[data.first_day(panel):panel.eval_end].index
    rf = panel.rf.reindex(index)
    held = {label: panel.prices[label].pct_change(fill_method=None).reindex(index) - rf
            for label in panel.prices}
    head = cell_trades(table, market)
    forms = {"long_short": ("C4", cell_trades(table, market, sides=(1, -1))),
             "resting": ("C5", cell_trades(table, market, mode="rest")),
             "wide_stop": ("C6", cell_trades(table, market, mode="wide"))}
    if market is STOCKS:
        forms["least_in_play"] = ("C3", cell_trades(table, market, least=True))
    rows = []

    def add(label, hypothesis, params, one, two=None):
        rows.append({"label": label, "hypothesis": hypothesis, "params": params, "excess": one,
                     "excess_2x": one if two is None else two})

    base, double = (excess(head, k * market.bps, index) for k in (1, 2))
    add("headline", "H1_book", {**market.whole, "form": "book"}, base.mean(axis=1),
        double.mean(axis=1))
    if len(market.cells) > 1:
        for i, cell in enumerate(market.cells):
            add("cell_" + "_".join(f"{v:g}" for v in cell.values()), "H1_cell", dict(cell),
                base[i], double[i])
    gross = excess(head, 0.0, index).mean(axis=1)
    add("gross", "C0_cost_zero", {**market.whole, "form": "gross"}, gross)
    for label, (code, per_cell) in forms.items():
        add(label, f"{code}_{label}", {**market.whole, "form": label},
            *(excess(per_cell, k * market.bps, index).mean(axis=1) for k in (1, 2)))
    account = None
    if market is STOCKS:
        one, account = whole_shares(head, market.bps, index, rf)
        two, _ = whole_shares(head, 2 * market.bps, index, rf)
        add("whole_shares", "C7_whole_shares", {**market.whole, "form": "whole_shares"},
            one.mean(axis=1), two.mean(axis=1))
        add("per_share", "C8_per_share", {**market.whole, "form": "per_share"},
            *(per_share(head, index, k * COSTS["per_share"]).mean(axis=1) for k in (1, 2)))
    add("spy", "C1_spy", {**market.whole, "form": "spy"}, held["SPY"])
    basket = held["MEMBERS"] if market is STOCKS else pd.concat(
        [held[f] for f in data.FUNDS], axis=1).mean(axis=1)
    add(market.held, f"C1_{market.held}", {**market.whole, "form": market.held}, basket)
    exposure = daily(head, "share_of_session", index).mean(axis=1)
    level = float(exposure.mean())
    add("twin", "C2_twin", {**market.whole, "form": "twin"}, level * basket)
    return {"rows": rows, "index": index, "rf": rf, "head": head, "forms": forms,
            "traded": daily(head, "traded", index).mean(axis=1), "exposure": exposure,
            "account": account, "table": table}


# ------------------------------------------------------------------------------- statistics
def pooled(per_cell: list, index, column: str = "risks") -> tuple[np.ndarray, np.ndarray]:
    """(sums, counts) of a trade column, date x cell."""
    sums, counts = [], []
    for _, t in per_cell:
        by = t.groupby("date")[column]
        sums.append(by.sum().reindex(index).fillna(0.0).to_numpy())
        counts.append(by.size().reindex(index).fillna(0).to_numpy())
    return np.array(sums).T, np.array(counts).T


def per_trade(a: list, b: list | None, index, column: str = "risks") -> dict:
    """Mean per trade in each cell, averaged over cells; with ``b`` the difference a - b. The
    interval resamples whole days (all trades of a day stay together)."""
    sa, na = pooled(a, index, column)
    sb, nb = pooled(b, index, column) if b is not None else (None, None)

    def value(weight):
        with np.errstate(invalid="ignore"):         # a draw without any trade in a cell: NaN
            out = (weight @ sa / (weight @ na)).mean(axis=-1)
            return out if sb is None else out - (weight @ sb / (weight @ nb)).mean(axis=-1)
    rng = np.random.default_rng(BOOT["seed"])
    n = len(index)
    draws = np.concatenate([value(rng.multinomial(n, np.full(n, 1 / n), size=500)
                                  .astype(float)) for _ in range(BOOT["draws"] // 500)])
    lo, hi = np.nanpercentile(draws, [2.5, 97.5])
    return {"mean": float(value(np.ones((1, n)))[0]), "lo": float(lo), "hi": float(hi),
            "share_le_zero": float((draws <= 0).mean())}


def trade_facts(per_cell: list, index) -> dict:
    out = []
    for n, t in per_cell:
        out.append({"trades": len(t), "trades_a_day": len(t) / len(index),
                    "days_with_a_trade": t["date"].nunique() / len(index),
                    "win_rate": float((t["gross"] > 0).mean()),
                    "stopped_share": float(t["stopped"].mean()),
                    "mean_gross_bp": float(t["gross"].mean() * 1e4),
                    "mean_risks": float(t["risks"].mean()),
                    "mean_risks_of_stopped": float(t.loc[t["stopped"], "risks"].mean()),
                    "stopped_beyond_1_5_risks": float((t.loc[t["stopped"], "risks"]
                                                       < -1.5).mean()),
                    "minutes_held_median": float(t["minutes"].median()),
                    "gross_exposure_peak": float(t.groupby("date").size().max() / n),
                    "exits_without_a_cross": int(t["cross_missing"].sum())})
    return pd.DataFrame(out).mean().to_dict()


def top_names(per_cell: list, bps: float) -> dict:
    parts = [((t["gross"] - bps / 1e4 * t["traded"]) / n).groupby(t["ticker"]).sum()
             for n, t in per_cell]
    total = pd.concat(parts, axis=1).fillna(0.0).mean(axis=1).sort_values(ascending=False)
    return {"sum_of_all": float(total.sum()), "top_five": {k: float(v) for k, v in
                                                           total.head(5).items()},
            "sum_without_top_five": float(total.iloc[5:].sum())}


def diagnostics(book: dict, market: Market) -> dict:
    index, rf = book["index"], book["rf"]
    rows = {r["label"]: r for r in book["rows"]}
    x, gross = rows["headline"]["excess"], rows["gross"]["excess"]
    basket, twin = rows[market.held]["excess"], rows["twin"]["excess"]
    out = {"trades": {"headline": trade_facts(book["head"], index)},
           "result_in_risks_before_cost": {"headline": per_trade(book["head"], None, index)},
           "turnover_a_year": float(book["traded"].mean() * 252),
           "cost_drag_ann": float((gross - x).mean() * 252),
           "exposure_in_session": float(book["exposure"].mean()),
           "exposure_over_24_hours": float(book["exposure"].mean() * 6.5 / 24),
           "break_even": {"zero": break_even(gross, book["traded"]),
                          "twin": break_even(gross, book["traded"], twin)},
           "cells_positive": float(np.mean([r["excess"].mean() > 0 for r in book["rows"]
                                            if r["hypothesis"] == "H1_cell"] or [np.nan])),
           "without_best_10_days": stats.drop_best_days(x, 10),
           "year_share": stats.year_share(x), "power": stats.min_detectable_sharpe(x),
           "names": top_names(book["head"], market.bps)}
    for label, (_, per_cell) in book["forms"].items():
        out["trades"][label] = trade_facts(per_cell, index)
        out["result_in_risks_before_cost"][label] = per_trade(per_cell, None, index)
    legs = book["forms"]["long_short"][1]
    short = [(n, t[t["side"] < 0]) for n, t in legs]
    out["short_leg"] = {"gross_ann": float(excess(short, 0, index).mean(axis=1).mean() * 252),
                        "net_ann": float(excess(short, market.bps, index).mean(axis=1).mean()
                                         * 252)}
    if "least_in_play" in book["forms"]:
        least = book["forms"]["least_in_play"][1]
        out["in_play_minus_least"] = {k: per_trade(book["head"], least, index, k)
                                      for k in ("risks", "gross")}
    for label, other in (("twin", twin), (market.held, basket)):
        d = mean_interval(x - other)
        out[f"against_{label}"] = {"mean_diff_ann": d["mean_excess_ann"], "lo": d["lo"],
                                   "hi": d["hi"]}
    for label, other in (("spy", rows["spy"]["excess"]), (market.held, basket)):
        fit = stats.newey_west_alpha(x, other)
        out[f"alpha_{label}"] = {"alpha_ann": fit["alpha_ann"], "t_alpha": fit["t_alpha"],
                                 "beta": next(iter(fit["betas"].values()))}
    if book["account"]:
        out["account"] = book["account"]
    table = pd.DataFrame({k: rows[k]["excess"] for k in SHORT if k in rows})
    out["net_return_by_year"] = {
        str(y): {k: float(np.prod(1 + p[k] + rf.reindex(p.index)) - 1) for k in p}
        for y, p in table.groupby(table.index.year)}
    return out


def falsifiers(book: dict, diag: dict) -> dict:
    rows = {r["label"]: r["excess"].mean() for r in book["rows"]}
    return {"not_above_zero_at_base": bool(rows["headline"] <= 0),
            "not_above_twin_at_base": bool(rows["headline"] <= rows["twin"]),
            "in_play_not_above_least": bool(diag["in_play_minus_least"]["risks"]["mean"] <= 0)}


# --------------------------------------------------------------------- registry and output
def infos(listed: list[dict], purpose: str, team: str) -> list:
    return [engine.RunInfo(team=team, candidate=data.ID, hypothesis_id=r["hypothesis"],
                           purpose=purpose, params=r["params"]) for r in listed]


def refuse_bad_rows(made: list, kind: str, grid: dict | None) -> None:
    """The engine's own rules for registry rows (purpose, candidate, frozen grid), on a stand-in
    panel: no data needed, so it can run before a one-time read."""
    stand_in = SimpleNamespace(kind=kind, candidate=data.ID, grid=grid,
                               assert_unchanged=lambda: None)
    engine.check_run(stand_in, made[0], True, made)
    for info in made:
        engine.check_run(stand_in, info, True)


def expected_rows(market: Market) -> list[dict]:
    """Hypotheses and params of every row, without data (used by ``--check`` and the tests)."""
    forms = ["book", "gross", "long_short", "resting", "wide_stop", "spy", market.held, "twin"]
    if market is STOCKS:
        forms += ["least_in_play", "whole_shares", "per_share"]
    out = [{"hypothesis": f, "params": {**market.whole, "form": f}} for f in forms]
    cells = market.cells if len(market.cells) > 1 else []
    return out + [{"hypothesis": "H1_cell", "params": dict(c)} for c in cells]


def evaluate(panel, market: Market, purpose: str, *, team: str = TEAM, register: bool = True
             ) -> tuple[dict, dict]:
    """(the numbers for result.json, the daily series and trades for the store)."""
    book = build(panel, market)
    listed, index, rf = book["rows"], book["index"], book["rf"]
    if register:
        made = infos(listed, purpose, team)
        refuse_bad_rows(made, panel.kind, panel.grid)
        registry.record_many([(info, panel.dataset, (index[0], index[-1]),
                               engine.excess_sharpe(r["excess"].to_numpy(), 252))
                              for info, r in zip(made, listed, strict=True)])
    out = {"window": [str(index[0].date()), str(index[-1].date())], "sessions": len(index),
           "rows": {}}
    for r in listed:
        entry = {"hypothesis": r["hypothesis"], "base": period_stats(r["excess"], rf)}
        if not r["excess_2x"].equals(r["excess"]):
            entry["double_cost"] = period_stats(r["excess_2x"], rf)
        out["rows"][r["label"]] = entry
    out["diagnostics"] = diagnostics(book, market)
    if market is STOCKS:
        out["falsifiers"] = falsifiers(book, out["diagnostics"])
    frames = {"daily": pd.DataFrame({**{r["label"]: r["excess"] for r in listed},
                                     **{f"{r['label']}__2x": r["excess_2x"] for r in listed},
                                     "exposure": book["exposure"], "rf": rf}),
              "trades": pd.concat({f"cell{i}": t for i, (_, t) in enumerate(book["head"])},
                                  names=["cell", "row"]),
              "names": book["table"]}
    return out, frames


def save(folder, name: str, frames: dict) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for key, frame in frames.items():
        frame.to_parquet(folder / f"{name}_{key}.parquet")


PROBE_NAMES = ("AAPL", "TSLA", "AMD", "COST", "SBUX", "MU")


def run_probe(names, sessions_from, begin, end) -> dict:
    """The look-ahead probe on a few names' real bars up to ``end`` (no performance)."""
    sessions = data._calendar(sessions_from, end)
    return probe.probe(data.probe_raw(names, sessions_from, end), sessions, begin)


def summary(label: str, out: dict) -> str:
    lines = [f"{label}: {out['window'][0]} to {out['window'][1]}, {out['sessions']} sessions"]
    for name, entry in out["rows"].items():
        b = entry["base"]
        lines.append(f"  {name:16s} excess {b['mean_excess_ann']:+.4f} [{b['lo']:+.4f} "
                     f"{b['hi']:+.4f}] sharpe {b.get('sharpe', float('nan')):+.2f} "
                     f"loss {b['largest_loss']:.3f}"
                     + (f" | 2x {entry['double_cost']['mean_excess_ann']:+.4f}"
                        if "double_cost" in entry else ""))
    return "\n".join(lines)
