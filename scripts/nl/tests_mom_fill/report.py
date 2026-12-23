"""mom_fill: the look-ahead probe and every pre-registered reading from one panel."""

from __future__ import annotations

import numpy as np
import pandas as pd

from quantdesk import minute_store  # noqa: F401  (the store variable is checked by data.py)
from quantdesk import paper as paper_book
from quantdesk.strategies import momentum_rotation as MR

from . import data, rule

FORMS = ("a", "b", "c", "d", "a_t2", "a_t3", "a_t4", "a_t5")


def frames(panel) -> dict:
    """Levels and the three fill prices with their replacement flags."""
    cols = data.columns_of(panel)
    level = panel.prices[cols].ffill()
    x = panel.extra
    raw = x["close_raw"][cols]
    return {"level": level,
            "close": rule.ratio_fill(level, raw, x["close_cross"][cols],
                                     rule.CONFIG["close_gap_limit"]),
            "open": rule.open_fill(level, raw, x["open_cross"][cols], x["first_open"][cols],
                                   x["store_open"][cols]),
            "bar": rule.ratio_fill(level, raw, x["px_fill"][cols])}


def all_picks(panel) -> dict:
    cols = data.columns_of(panel)
    reb = rule.schedule_of(panel.prices.index)
    close = panel.prices[cols]
    member = panel.extra["member"][cols].astype(bool)
    return {k: rule.picks(close, member, reb, k)
            for k in (0, 1, *rule.CONFIG["shifts"])}


def probe(panel, seed: int = 0) -> dict:
    """Scramble every close from a point on and see which picks move. Picks of shift k on day t
    must not move when closes from t - k - 20 on change (the score ends at t - k - 21), and must
    react when older closes change."""
    cols = data.columns_of(panel)
    close = panel.prices[cols]
    member = panel.extra["member"][cols].astype(bool)
    reb = list(all_picks(panel)[0])
    rng = np.random.default_rng(seed)
    moved, reacts = [], False
    for day in [reb[i] for i in sorted(rng.choice(len(reb), min(8, len(reb)), replace=False))]:
        for shift in (0, 1, max(rule.CONFIG["shifts"])):
            base = rule.picks(close, member, [day], shift)[day]
            row = close.index.get_loc(day) - shift
            for start, must_hold in ((row - rule.SIGNAL["skip"] + 1, True),
                                     (row - rule.SIGNAL["skip"] - 5, False)):
                changed = close.copy()
                noise = rng.uniform(0.2, 5.0, changed.iloc[start:].shape)
                changed.iloc[start:] = changed.iloc[start:].to_numpy() * noise
                same = rule.picks(changed, member, [day], shift)[day].equals(base)
                if must_hold and not same:
                    moved.append({"date": str(day.date()), "shift": shift})
                reacts = reacts or (not must_hold and not same)
    return {"ok": not moved and reacts, "moved": moved, "reacts": reacts}


def paper_match(panel, picks0: dict) -> dict:
    """The paper job's table (closes to t-1, the 15:40 price as the row of t) against b."""
    cols = data.columns_of(panel)
    close = panel.prices[cols]
    raw = panel.extra["close_raw"][cols]
    px = panel.extra["px_signal"][cols]
    member = panel.extra["member"][cols].astype(bool)
    bcfg = {"lookback": rule.SIGNAL["lookback"], "skip": rule.SIGNAL["skip"],
            "high_window": 252, "top_n": rule.CONFIG["top_n"]}
    other, without = [], 0
    for day, weights in picks0.items():
        i = close.index.get_loc(day)
        table = close.iloc[max(i - 300, 0):i + 1].copy()
        table.loc[day] = close.loc[day] * (px.loc[day] / raw.loc[day])
        names = list(member.columns[member.loc[day]])
        chosen = rule.names_of(weights)
        without += int(px.loc[day, list(chosen)].isna().sum())
        got = paper_book.momentum_targets(
            paper_book.momentum_table(table, names, bcfg), bcfg)
        if frozenset(got) != chosen:
            other.append(str(day.date()))
    return {"rebalances": len(picks0), "differ": other,
            "picked_names_without_1540_price": without}


def books(panel, bps: float, forms=FORMS) -> dict:
    f = frames(panel)
    p = all_picks(panel)
    spec = {"a": (1, "close", 0), "b": (0, "close", 0), "c": (0, "open", 1),
            "d": (0, "bar", 0),
            **{f"a_t{k}": (k, "close", 0) for k in rule.CONFIG["shifts"]}}
    return {name: rule.run_form(f["level"], f[price][0], f[price][1], p[shift], panel.rf, bps,
                                delay)
            for name, (shift, price, delay) in spec.items() if name in forms}


def parent_reproduction(panel) -> dict:
    """With the store close as the fill, the simulator must give the parent's engine
    (``MR.rotation_weights`` + ``MR.simulate``) at lag 0 and lag 1, from the second rebalance.
    At zero cost: the parent subtracts the cost, here it multiplies, as the bench engine does."""
    cols = data.columns_of(panel)
    close = panel.prices[cols]
    member = panel.extra["member"][cols].astype(bool)
    level = close.ffill()
    none = level.isna() & False
    rets = close.pct_change(fill_method=None)
    picks = all_picks(panel)
    out = {}
    for lag in (0, 1):
        rot = MR.rotation_weights(close, member, rule.score_of(close),
                                  {"top_n": rule.CONFIG["top_n"], "lag": lag})
        sim = MR.net_returns(MR.simulate(rets, rot.targets, panel.rf), 0)
        mine = rule.run_form(level, level, none, picks[lag], panel.rf, 0)["net"]
        second = sorted(picks[lag])[1]
        last = max(picks[lag])
        gap = (mine - sim.reindex(mine.index)).loc[second:last].abs()
        out[f"lag{lag}_max_abs_daily"] = float(gap.max())
    return out


def level_stats(net: pd.Series, rf: pd.Series) -> dict:
    excess = net - rf.reindex(net.index)
    equity = (1.0 + net).cumprod()
    return {"cagr": rule.cagr(net),
            "excess_sharpe": float(excess.mean() / excess.std() * np.sqrt(rule.TD)),
            "vol": float(net.std() * np.sqrt(rule.TD)),
            "max_drawdown": float((equity / np.maximum(equity.cummax(), 1.0) - 1.0).min())}


def by_year(x: pd.Series, y: pd.Series) -> dict:
    return {str(year): float((1.0 + x[x.index.year == year]).prod()
                             - (1.0 + y[y.index.year == year]).prod())
            for year in sorted(set(x.index.year))}


def against(x: pd.Series, y: pd.Series) -> dict:
    cut = pd.Timestamp(rule.CONFIG["split_date"])
    full = rule.cagr_diff(x, y)
    return {**full, "outcome": rule.outcome(full),
            "before_2023": rule.cagr_diff(x[x.index < cut], y[y.index < cut])
            if (x.index < cut).any() else None,
            "from_2023": rule.cagr_diff(x[x.index >= cut], y[y.index >= cut])
            if (x.index >= cut).any() else None,
            "by_year": by_year(x, y)}


def gaps(panel, book_a: dict) -> dict:
    """Median and 95th percentile of |store price / cross - 1| in bp."""
    cols = data.columns_of(panel)
    first = pd.Timestamp(rule.CONFIG["first_rebalance"])
    x = panel.extra
    raw = x["close_raw"][cols]
    store_open = x["store_open"][cols] * raw / panel.prices[cols]
    member = x["member"][cols].astype(bool)
    traded = pd.DataFrame(False, index=panel.prices.index, columns=cols)
    for form in ("a", "b"):
        for day, names in book_a[form]["traded"].items():
            traded.loc[day, names] = True
    out = {}
    for side, ref in (("close", raw), ("open", store_open)):
        gap = ((ref / x[f"{side}_cross"][cols] - 1.0).abs() * 1e4).loc[first:]
        for label, mask in (("member_days", member.loc[first:]),
                            ("traded_on_rebalance_days", traded.loc[first:])):
            values = gap.where(mask).to_numpy()
            values = values[np.isfinite(values)]
            out[f"{side}_{label}"] = {"n": int(len(values)), "median_bp": float(np.median(values)),
                                      "p95_bp": float(np.percentile(values, 95))} \
                if len(values) else {"n": 0}
    return out


def evaluate(panel, forms=FORMS, costs=None) -> tuple[dict, pd.DataFrame]:
    """All readings for ``forms`` (a to d must be in) at ``costs`` (default: both). Returns
    (statistics, daily net returns per form and cost)."""
    costs = costs or rule.CONFIG["cost_bps"]
    shifts = [k for k in rule.CONFIG["shifts"] if f"a_t{k}" in forms]
    runs = {bps: books(panel, bps, forms) for bps in costs}
    daily = pd.DataFrame({f"{n}_{bps}bp": runs[bps][n]["net"] for bps in costs for n in forms})
    start = daily.index[0]
    qqq = panel.prices["QQQ"].pct_change(fill_method=None).loc[start:].fillna(0.0)
    daily["QQQ"] = qqq
    rf = panel.rf
    out: dict = {"period": [str(start.date()), str(daily.index[-1].date())]}
    for bps in costs:
        net = {n: runs[bps][n]["net"] for n in forms}
        block = {"b_minus_a": against(net["b"], net["a"]),
                 "c_minus_a": against(net["c"], net["a"]),
                 "c_minus_b": against(net["c"], net["b"]),
                 "d_minus_b": against(net["d"], net["b"]),
                 "shifts_minus_a": {f"a_t{k}": rule.cagr_diff(net[f"a_t{k}"], net["a"])
                                    for k in shifts},
                 "levels": {n: level_stats(net[n], rf) for n in forms}}
        out[f"cost_{bps}bp"] = block
    base = out[f"cost_{costs[0]}bp"]
    out["levels_qqq"] = level_stats(qqq, rf)
    books0 = runs[costs[0]]
    years = len(daily) / rule.TD
    out["fills"] = {n: {"fills": b["fills"], "replaced": b["replaced_fills"],
                        "replaced_share": b["replaced_fills"] / b["fills"],
                        "weak": b["replaced_fills"] / b["fills"]
                        > rule.CONFIG["weak_replaced_share"],
                        "turnover_a_year": float(b["turnover"].sum() / years)}
                    for n, b in books0.items()}
    picks = all_picks(panel)
    pairs = {f"b_against_{'a' if k == 1 else f'a_t{k}'}": k for k in (1, *rule.CONFIG["shifts"])}
    out["names"] = {}
    for label, k in pairs.items():
        new = [len(rule.names_of(picks[0][d]) - rule.names_of(picks[k][d])) for d in picks[0]]
        out["names"][label] = {"rebalances": len(new),
                               "share_that_differ": float(np.mean([n > 0 for n in new])),
                               "mean_names_changed": float(np.mean(new))}
    out["gaps"] = gaps(panel, books0)
    both = (base["b_minus_a"]["outcome"], base["c_minus_a"]["outcome"])
    out["falsified_timing_does_not_matter"] = "difference" in both
    out["opening_orders_condition_met"] = bool(
        base["c_minus_a"]["outcome"] == "difference" and base["c_minus_a"]["diff"] > 0
        and base["c_minus_b"]["diff"] >= 0)
    return out, daily
