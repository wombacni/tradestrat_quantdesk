"""The replication set ``five_foreign_indices`` of slope_rank, for the one read.

The rule unchanged per index, without R1 and R2, on each country's own sessions and in local
currency; holes, series that end and cash as in ndx_leaders' foreign panel (tech_momentum's). The
market and the index filter are the equal-weight basket of the index's members; 10 bp a side.
Rows 1 and 2 hold all ranked names at equal weight, reset monthly (row 2 at the country
headline's own average exposure over the set). The five books are pooled as the mean of their
daily returns; a closed market counts 0.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from bench import engine
from tests_ndx_leaders import foreign as ndx_foreign
from tests_ndx_leaders import rule as ndx

from . import report, rule

SET = rule.CONFIG["sets"]["five_foreign_indices"]


def country_of(panel, code: str) -> dict:
    """One country on its own sessions, holes cut, as a market for the rule."""
    extra = panel.extra
    names = [n for n, c in extra["country"].items() if c == code and n in panel.prices.columns]
    open_days = extra["calendar"][code].reindex(panel.prices.index).fillna(False).astype(bool)
    sessions = panel.prices.index[open_days.to_numpy()]
    raw = panel.prices.loc[sessions, names]
    member = extra["member"].reindex(sessions)
    hole = int(ndx_foreign.INTL["hole_sessions"])
    bars = {}
    for field in ("high", "low"):       # the same cut of holes as the closes
        close, flags, bars[field], ended = ndx_foreign.cut_pieces(
            raw, member, extra[field].reindex(sessions), hole)
    listed = extra["holes"]
    returns, _ = ndx_foreign.hole_returns(ended, listed[listed["country"] == code], hole)
    with np.errstate(invalid="ignore", divide="ignore"):
        logp = np.log(close.to_numpy(dtype=float))
    basket = pd.Series(np.exp(ndx.basket_log(logp, flags.to_numpy(dtype=bool))), index=sessions)
    market = rule.make_market(close, bars["high"], bars["low"], flags, basket, bench=None,
                              next_session=ndx.calendar_next(sessions))
    start = int(sessions.searchsorted(panel.eval_start))
    end = int(sessions.searchsorted(panel.eval_end, side="right")) - 1
    cash = extra["cash"][code].reindex(sessions).to_numpy(dtype=float)
    if np.isnan(cash[start : end + 1]).any():
        raise ValueError(f"{code}: no cash rate on an evaluation day")
    return {"market": market, "prices": close, "cash": np.nan_to_num(cash), "start": start,
            "end": end,
            "delisting": {"*": float(ndx_foreign.INTL["hole_returns"]["unknown"]), **returns}}


def _simulate(c: dict, frames: dict) -> dict:
    days, _, cols, _, _, _ = engine.simulate_cells(
        c["prices"], c["cash"], list(frames.values()), engine.Costs(bps=float(SET["cost_bps"])),
        cash="tbill", lag=1, missing="hold", delisting=c["delisting"], start=c["start"],
        end=c["end"], ppy=252)
    return {label: pd.DataFrame(engine.finish_columns({n: a[:, k] for n, a in cols.items()}),
                                index=days) for k, label in enumerate(frames)}


def country_books(c: dict) -> dict:
    """``{path: daily}`` of one country, two-phase books averaged."""
    m = c["market"]
    f = rule.features(m)
    first = SET["first_fill"]
    walks = {p: rule.walk(m, f, p, first) for p in report.PHASES}
    frames = {}
    for p, (weights, notes) in walks.items():
        frames[f"rule_{p}"] = weights
        frames[f"equal_{p}"] = rule.equal_weights_book(m, notes)
        frames[f"no_filter_{p}"] = rule.walk(m, f, p, first, use_filter=False)[0]
        frames[f"plain_{p}"] = rule.plain_book(m, f, notes)
    frames["market"] = rule.all_names_book(m, f, walks[0][1])
    paths = _simulate(c, frames)
    for kind in report.TWO_PHASE:
        paths[kind] = sum(paths.pop(f"{kind}_{p}") for p in report.PHASES) / len(report.PHASES)
    own = float(paths["rule"]["exposure"].mean())
    paths |= _simulate(c, {"exposure": rule.all_names_book(m, f, walks[0][1], own)})
    return paths


def run(panel, *, team: str = "reader") -> dict:
    """``{"pooled": {path: daily}, "countries": {code: {path: daily}}}``; a real panel writes one
    registry row per pooled path."""
    days = panel.prices.index[(panel.prices.index >= panel.eval_start)
                              & (panel.prices.index <= panel.eval_end)]
    per = {code: country_books(country_of(panel, code)) for code in SET["countries"]}
    names = list(next(iter(per.values())))
    pooled = {n: ndx_foreign.pool([per[c][n] for c in per], days) for n in names}
    if panel.kind != "synthetic":
        for name, daily in pooled.items():
            info = engine.RunInfo(team=team, candidate=report.CANDIDATE,
                                  hypothesis_id=f"R_intl_{report.IDS[name]}",
                                  purpose="replication",
                                  params={"book": name, "grid": report.GRID})
            if engine.check_run(panel, info, True):
                engine.register_run(info, panel.dataset, daily.index, daily["excess"].to_numpy(),
                                    panel.ppy, "mean of the five countries' books")
    return {"pooled": pooled, "countries": per}


def statistics(got: dict) -> dict:
    out: dict = {"errors": []}
    head = got["pooled"]["rule"]
    for name, daily in got["pooled"].items():
        report.attempt(out, name, lambda d=daily: report.base.path_block(d, 252))
        if name != "rule":
            report.attempt(out, f"headline_against_{name}",
                           lambda d=daily, n=name: report.base.versus(head, d, n, 252))
    report.attempt(out, "countries", lambda: {
        code: {n: report.base.path_block(d, 252) for n, d in paths.items()}
        for code, paths in got["countries"].items()})
    return out


def made_up(seed: int = 0):
    """ndx_leaders' made-up foreign panel with a high and a low around each close."""
    panel = ndx_foreign.made_up_intl(seed)
    rng = np.random.default_rng(seed + 1)
    spread = np.abs(rng.normal(0, 0.008, panel.prices.shape))
    extra = {**panel.extra, "high": panel.prices * (1 + spread),
             "low": panel.prices * (1 - spread)}
    return _rebuild(panel, extra)


def _rebuild(panel, extra: dict):
    from bench.panel import SYNTHETIC_DATASET, Panel

    return Panel(prices=panel.prices, rf=panel.rf, dataset=SYNTHETIC_DATASET, kind="synthetic",
                 candidate=None, eval_start=panel.eval_start, eval_end=panel.eval_end,
                 extra=extra, static=panel.static)
