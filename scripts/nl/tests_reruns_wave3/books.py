# ruff: noqa: E501
"""The parents' own rules, called unchanged, on the old and on the bought prices. Nothing here loads the bought
prices or computes a statistic; ``orders`` gives target weights only (used alone by the counts and the probe)."""

from __future__ import annotations

from collections.abc import Callable
from types import SimpleNamespace

import numpy as np
import pandas as pd
from bench import engine, prereg
from tests_reruns_wave1 import rules as wave1
from tests_reruns_wave2 import sectors as wave2

from . import data

CONFIG = data.CONFIG
RERUNS = CONFIG["reruns"]
ID = CONFIG["id"]
END = data.END
HEADLINE, BESIDE = (CONFIG["new"]["delisting"][k] for k in ("headline", "beside"))


# ------------------------------------------------------------------------------------ the old data
def old_dict(rid: str) -> dict:
    """The parent's own loader, today's store, nothing after 31 December 2021."""
    one, end = RERUNS[rid], CONFIG["end"]
    kind, index = one["kind"], one["index"]
    if kind == "rotation":
        return wave1.rotation_dict(one["parent"], end)
    if kind == "mom_div":
        from tests_mom_div import stockpanel

        return stockpanel.fetch(None, end)
    if kind == "sector":
        return wave2.old_dict(end)
    if kind == "slope_rank":
        from tests_slope_rank import data as slope

        return slope.fetch_sp500(None, end)
    from tests_ndx_leaders import data as ndx

    return (ndx.fetch_ndx if index == "ndx100" else ndx.fetch_sp500)(None, end)


def tables(b: data.Bought) -> dict:
    """What the rules take besides stock prices: the parents' own series, over the bought prices' days."""
    import loaders_xasset as xa

    days = b.days
    trend = xa.load_index_daily(["^GSPC"], end=str(END.date()))["close"].rename("close").loc[:END]
    trend.index.name = "date"
    return {"funds": data.funds(["SPY", "QQQ"], days), "factors": data.funds(["SPY", "IWM", "IWD", "IWF"], days),
            "rf": data.bills(days), "trend": trend, "sector_names": wave2.store_sectors()[0]}


# ------------------------------------------------------------------------------------ comparisons, the same for all
def _month_rows(panel, parent: str) -> pd.DataFrame:
    return wave1.rotation_weights(panel, parent, _bench(panel))


def _bench(panel) -> str:
    return next(c for c in ("SPY", "QQQ", "SYN_IDX")
                if c in panel.prices.columns and c not in panel.extra["member"].columns)


def equal_weights(panel, parent: str) -> pd.DataFrame:
    """Every member with a price on the signal day, on the rotation books' own days."""
    rows = _month_rows(panel, parent).index
    member = panel.extra["member"].reindex(rows).astype(float).gt(0.5)
    on = (member & panel.prices[member.columns].loc[rows].notna()).astype(float)
    n = on.sum(axis=1)
    return on.div(n.where(n > 0), axis=0).fillna(0.0).reindex(columns=panel.prices.columns, fill_value=0.0)


def top_tenth(panel, parent: str, top_n: int) -> pd.DataFrame:
    """12 months less the last, equal weights, through the rotation books' own function (lag 1)."""
    cfg, spec, frozen = wave1.rotation_rule(parent)
    own = {**frozen, "signal": CONFIG["compare"]["top_tenth"]["signal"], "top_n": int(top_n), "weighting": "equal",
           "buffer": 1.0, "overlay": "none", "rebalance": "monthly"}
    d = wave1.panel_data(panel, spec, _bench(panel))
    targets = wave1.rotation().LagRunner(d, cfg, 1).rotation(own).targets.dropna(how="all")
    at = d.index.get_indexer(targets.index)
    targets = targets[at > 0].set_axis(d.index[at[at > 0] - 1])
    targets.index.name = d.index.name
    return targets.reindex(columns=panel.prices.columns, fill_value=0.0)


# ------------------------------------------------------------------------------------ the rules
def parents() -> dict:
    return {k: prereg.load(k) for k in ("mom_div", "ndx_leaders", "slope_rank")}


def choices(rid: str) -> list[tuple]:
    """The sector rules' settings: the record's yearly choices from 2013, the frozen ones before (as the frozen design
    was shown for those years) and nothing after the end."""
    own = wave2.record_choices(RERUNS[rid]["parent"])
    first = (pd.Timestamp("1990-01-01"), own[0][0] - pd.Timedelta(days=1), own[-1][2])
    return [first, *(c for c in own if c[0] <= END)]


def orders(rid: str, panel, side: str, only: str | None = None) -> dict[str, pd.DataFrame]:
    """``{cell: weights}``, rows dated the signal day. ``side``: old or new (first fill)."""
    one = RERUNS[rid]
    kind, bench = one["kind"], _bench(panel)
    if kind == "rotation":
        return {"book": wave1.rotation_weights(panel, one["parent"], bench)}
    if kind == "mom_div":
        from bench import validate
        from tests_mom_div import mom_signal

        first = one["first_fill_new"] if side == "new" else None
        return {engine.combo_key(c): mom_signal.mom_weights(panel, **c, first_fill=first)
                for c in validate.grid_cells(parents()["mom_div"].grid)
                if only is None or engine.combo_key(c) == only}
    if kind == "ndx_leaders":
        from tests_ndx_leaders import rule

        m = rule.market_of(panel, bench)
        return {str(s): rule.book(m, s, one[f"first_fill_{side}"])[0] for s in rule.FORMS["four_tranche"]}
    if kind == "slope_rank":
        from tests_slope_rank import rule

        m = rule.market_of(panel, bench)
        f = rule.features(m)
        return {str(p): rule.walk(m, f, p, one[f"first_fill_{side}"])[0] for p in (0, 1)}
    spec = wave2.parent().CFG["candidates"][one["candidate"]]
    used = {wave2.key_of(p): p for a, b, p in choices(rid) if b >= panel.eval_start and a <= panel.eval_end}
    ctx = wave2.panel_ctx(panel, bench)
    return {k: wave2.weights(panel, one["candidate"], {**spec["fixed"], **p}, bench, ctx) for k, p in used.items()}


def costs(rid: str, bench: str) -> engine.Costs:
    one, pre = RERUNS[rid], parents()
    kind = one["kind"]
    if kind == "rotation":
        return engine.Costs(bps=float(wave1.rotation_rule(one["parent"])[0]["cost_bps"]))
    if kind == "sector":
        cfg = wave2.parent().CFG
        return engine.Costs(bps=float(cfg["cost_bps"]), borrow_bps=float(cfg["borrow_bps_year"]))
    if kind == "slope_rank":
        from tests_slope_rank import report

        return report.costs_of(pre["slope_rank"].costs, report.Spec("", bench, ""))
    if kind == "ndx_leaders":
        from tests_ndx_leaders import report

        return report.costs_of(pre["ndx_leaders"].costs, report.Spec("", bench, ""))
    return engine.Costs(**pre["mom_div"].costs)


class Runner:
    """Runs one rerun's book. Orders do not depend on the table of endings, so they are made once a panel."""

    def __init__(self, rid: str, team: str):
        self.rid, self.one, self.team = rid, RERUNS[rid], team
        self._orders: list[tuple[object, dict]] = []             # the panel itself is kept, so no other can take its place

    def info(self, path: str, table: str, **more) -> engine.RunInfo:
        hypothesis = f"{self.one['parent']}_d2"
        return engine.RunInfo(team=self.team, candidate=ID, hypothesis_id=hypothesis, purpose="robustness",
                              params={"rerun": self.rid, "path": path, "delisting": table, **more})

    def orders(self, panel, side: str) -> dict:
        for known, made in self._orders:
            if known is panel:
                return made
        self._orders.append((panel, orders(self.rid, panel, side)))
        return self._orders[-1][1]

    def run(self, panel, side: str, path: str, table: str, delisting: dict):
        """The parent's headline: the mean of its cells, or the yearly choices joined."""
        real = panel.kind != "synthetic"
        frames, c = self.orders(panel, side), costs(self.rid, _bench(panel))

        def one(weights, **more):
            return engine.run_weights(panel, weights, c, cash="tbill", lag=1, missing="hold", delisting=delisting,
                                      info=self.info(path, table, **more) if real else None)

        done = {k: one(w, cell=k) for k, w in frames.items()}
        kind = self.one["kind"]
        if kind == "rotation":
            return done["book"]
        if kind == "sector":
            switch = float(wave2.parent().CFG["validation"]["switch_cost_bps"])
            out = wave2.stitch(done, choices(self.rid), switch)
        elif kind == "ndx_leaders":
            four = average([done[k] for k in done])
            out = average([done["1"], four])
        else:
            out = average(list(done.values()))
        if real:
            engine.register_run(self.info(path, table, cell="headline"), panel.dataset, out.daily.index,
                                out.daily["excess"].to_numpy(), panel.ppy)
        return out


def average(results: list) -> SimpleNamespace:
    """Equal sub-accounts, reset daily to equal money: the bench's own average (engine._average)."""
    daily = sum(r.daily for r in results) / len(results)
    daily["rf"] = results[0].daily["rf"]
    ended = [d for r in results for d in r.diagnostics["delistings"]]
    return SimpleNamespace(daily=daily, held=sum(r.held for r in results) / len(results),
                           diagnostics={"delistings": ended})


def run_comparison(panel, index: str, name: str, path: str, table: str, delisting: dict, team: str):
    parent = {"sp500": "mom_rot_sp500", "ndx100": "mom_rot_ndx100"}[index]
    make: Callable = {"equal": lambda: equal_weights(panel, parent),
                      "top_tenth": lambda: top_tenth(panel, parent, CONFIG["compare"]["top_tenth"]["top_n"][index])}[name]
    info = engine.RunInfo(team=team, candidate=ID, hypothesis_id=f"compare_{index}", purpose="robustness",
                          params={"book": name, "path": path, "delisting": table})
    return engine.run_weights(panel, make(), engine.Costs(bps=5.0), cash="tbill", lag=1, missing="hold",
                              delisting=delisting, info=None if panel.kind == "synthetic" else info)


# ------------------------------------------------------------------------------------ path A
def record_daily(rid: str) -> tuple[pd.DataFrame, str]:
    """The record as saved, cut at the end; the years a record does not hold are absent."""
    one = RERUNS[rid]
    parent, base = one["parent"], data.store.root() / "nl_results"
    if one["kind"] == "sector":
        out, what = wave2.record_daily(parent), "committed daily file (yearly choices from 2013)"
    elif one["kind"] == "rotation":
        out, _ = wave1.rotation_record(parent, CONFIG["end"], CONFIG["old_corrections_commit"])
        what = "frozen settings through the old simulator, corrections of the record's commit"
    elif one["kind"] == "mom_div":
        out, what = pd.read_parquet(base / "mom_div/dev/daily/grid_average.parquet"), "saved development path"
    elif one["kind"] == "slope_rank":
        out, what = _average_of(base / "slope_rank/dev_rule_daily.parquet"), "saved development path"
    elif one["index"] == "ndx100":
        parts = [_average_of(base / f"ndx_leaders/{p}_board_daily.parquet")
                 for p in ("replication_ndx_survivors_2007_2012", "dev", "locked")]
        out, what = pd.concat(parts), "saved paths of 2007-12 (survivors), development and later years, each begun anew"
    else:
        out, what = _average_of(base / "ndx_leaders/replication_sp500_members_2002_2026_board_daily.parquet"), \
            "saved path of the replication set"
    return out.loc[:END], what


def _average_of(path) -> pd.DataFrame:
    x = pd.read_parquet(path)
    if not isinstance(x.columns, pd.MultiIndex):
        return x
    top = x.columns.get_level_values(0).unique()
    return x["average" if "average" in top else top[0]]        # one book alone stands under its own name


def held_share(held: pd.DataFrame, columns) -> float:
    """Mean share of the invested book in ``columns``."""
    own = [c for c in columns if c in held.columns]
    total = held.clip(lower=0).sum(axis=1)
    return float((held[own].clip(lower=0).sum(axis=1)[total > 0] / total[total > 0]).mean()) if own else 0.0


def distance(a: pd.DataFrame, b: pd.DataFrame, same: dict) -> pd.Series:
    """Share of the book that differs, row by row: half the sum of absolute weight gaps over the mean gross. ``same``
    names the old column of a new one (per year). Weights only, no return."""
    out = {}
    for d in a.index.intersection(b.index):
        x = a.loc[d]
        x = x[x > 0]
        x.index = [same.get((d.year, c), c) for c in x.index]
        y = b.loc[d]
        y = y[y > 0]
        both = x.groupby(level=0).sum().subtract(y, fill_value=0.0)
        gross = (x.sum() + y.sum()) / 2
        out[d] = float(both.abs().sum() / 2 / gross) if gross > 0 else np.nan
    return pd.Series(out, dtype=float)
