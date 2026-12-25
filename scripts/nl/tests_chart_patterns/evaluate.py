"""Part R (73 tests), part L and part E (18 tests): estimates, p-values, verdicts.

Outcomes, placebo draws, block bootstrap and Benjamini-Hochberg are the sister map's functions.
Three families, each controlled at 10%: the 73 hand-written rules, 13 tests of the learned readers
and the engine on later prices, 5 on what a chart's geometry already tells (which way a range
breaks, which patterns are forming). Every p-value is the larger of two.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.stats import norm, rankdata
from tests_x_rs_short_map import evaluate as ev
from tests_x_rs_short_map.settings import CONFIG as SISTER

from . import targets as tg
from .models import OUTPUTS
from .settings import CONFIG
from .study import Study
from .walk import World, test_rows

R, STATS, READ = CONFIG["rules"], CONFIG["stats"], CONFIG["readings"]
HORIZONS, HEAD = CONFIG["horizons"], CONFIG["headline_horizon"]
SHAPES, CANDLES = R["shapes"], R["candles"]
LEVELS = [*R["levels"], *R["control"]]


# ================================================================================== part R
@dataclass
class Rule:
    """``other`` None: the mean reading of the events. Else: events with the mark minus events
    without it, inside each month."""

    name: str
    family: str
    horizon: int
    pick: np.ndarray
    other: np.ndarray | None = None
    sided: int = 1


def rules(s: Study) -> list[Rule]:
    out, e = [], s.events
    for k in (*SHAPES, *CANDLES):
        out += [Rule(f"R1_{k}_H{h}", "R1", h, e[k]) for h in HORIZONS]
    for k in SHAPES:
        out += [Rule(f"R2_{k}_volume_H{h}", "R2", h, e[k] & s.by_volume) for h in HORIZONS]
    for k in SHAPES:
        out += [Rule(f"R3_{k}_volume_candle_H{h}", "R3", h, e[k] & s.by_volume & s.by_candle)
                for h in HORIZONS]
    every = np.logical_or.reduce([e[k] for k in SHAPES])
    for name, mark in (("volume", s.by_volume), ("candle", s.by_candle)):
        out += [Rule(f"R4_{name}_adds_H{h}", "R4", h, every & mark, every & ~mark)
                for h in HORIZONS]
    for k in R["levels"]:
        out += [Rule(f"V_{k}_H{h}", "V", h, e[k], sided=-1 if k == "rejection" else 1)
                for h in R["level_horizons"]]
    for k in R["control"]:
        out += [Rule(f"V_{k}_H{h}", "V", h, e[k]) for h in R["control_horizons"]]
    h = R["group_horizon"]
    return out + [Rule(f"G_{g}_H{h}", "G", h, hit, sided=-1 if g == CONFIG["bearish_group"] else 1)
                  for g, hit in s.groups.items()]


def split_months(value: np.ndarray, mark: np.ndarray, month: np.ndarray):
    """(months with both kinds, difference of the means, position lists for the placebo)."""
    months, series, parts = [], [], []
    for m in np.unique(month):
        k = np.flatnonzero(month == m)
        n = int(mark[k].sum())
        if 0 < n < len(k):
            months.append(m)
            series.append(value[k][mark[k]].mean() - value[k][~mark[k]].mean())
            parts.append((k, n))
    return np.array(months, dtype=int), np.array(series), parts


def tested(s: Study, rule: Rule, reading: str, rows, runs: int, draws: int, rng) -> dict | None:
    """Estimate, monthly series and p-value of one rule in one reading."""
    r = s.readings[reading, rule.horizon]
    if rule.other is None:
        c = ev.Cell(rule.name, rule.family, 0, rule.horizon, reading, "events", rule.pick, None,
                    s.panel.eligible, rule.sided)
        total, count = ev.day_values(c, r, rows)
        if not (count > 0).any():
            return None
        months, series = ev.monthly(total, count, s.month[rows])
        events = int(count.sum())
        if events < STATS["least_events"] or len(series) < STATS["least_months"]:
            return {"events": events, "months": len(series), "few": True}
        play = ev.placebo(c, r, rows, s.month, s.panel.third, runs, rng)
    else:
        t, i = np.nonzero((rule.pick | rule.other) & np.isfinite(r))
        value, mark = r[t, i], rule.pick[t, i]
        months, series, parts = split_months(value, mark, s.month[t])
        events = int(mark.sum())
        if events < STATS["least_events"] or len(series) < STATS["least_months"]:
            return {"events": events, "months": len(series), "few": True}
        play = np.zeros(runs)
        for k, n in parts:
            v = value[k][rng.random((runs, len(k))).argsort(axis=1)]
            play += v[:, :n].mean(axis=1) - v[:, n:].mean(axis=1)
        play /= len(parts)
    est = float(series.mean())
    boot = ev.block_bootstrap(series, draws, STATS["block_months"], rng)
    return {"events": events, "months": len(series), "few": False, "mean": est, "series": series,
            "when": months, **ev.p_values(est, play, boot, rule.sided)}


def mean_of(s: Study, rule: Rule, r: np.ndarray, mask: np.ndarray | None = None) -> float:
    a = rule.pick if mask is None else rule.pick & mask
    t, i = np.nonzero(a & np.isfinite(r))
    if not len(t):
        return np.nan
    if rule.other is None:
        return float(pd.Series(r[t, i]).groupby(s.month[t]).mean().mean())
    b = rule.other if mask is None else rule.other & mask
    t2, i2 = np.nonzero(b & np.isfinite(r))
    x = pd.Series(r[t, i]).groupby(s.month[t]).mean() - pd.Series(r[t2, i2]).groupby(
        s.month[t2]).mean()
    return float(x.mean())


def costs_of(s: Study) -> np.ndarray:
    """Cost of one side per stock and day of the signal, as a fraction."""
    c = SISTER["costs"]
    return np.where(s.panel.third == 0, c["lowest_third_factor"], 1.0) * c["close"] / 1e4


def rule_table(s: Study, runs: int | None = None, draws: int | None = None,
               seed: int | None = None) -> pd.DataFrame:
    rng = np.random.default_rng(CONFIG["seed"] if seed is None else seed)
    runs, draws = runs or STATS["placebo_runs"], draws or STATS["bootstrap_draws"]
    rows, out, cost = np.arange(s.first, len(s.panel.days)), [], costs_of(s)
    for rule in rules(s):
        one = tested(s, rule, "e1", rows, runs, draws, rng)
        row = {"test": rule.name, "family": rule.family, "horizon": rule.horizon,
               "sided": rule.sided, "events": 0 if one is None else one["events"], "p": 1.0,
               "few": one is None or one["few"]}
        two = None if row["few"] else tested(s, rule, "e2", rows, runs, draws, rng)
        # the second reading can lack a few events the first one has
        row["few"] = row["few"] or two is None or two["few"]
        if not row["few"]:
            e1, f = s.readings["e1", rule.horizon], s.readings["f", rule.horizon]
            t, i = np.nonzero(rule.pick & np.isfinite(e1))
            x = e1[t, i] * rule.sided
            best = np.sort(x)[::-1][: max(1, int(len(x) * STATS["best_share"]))]
            row |= {"months": one["months"], "e1": one["mean"], "p_e1": one["p"],
                    "low": one["mean"] - 1.96 * one["error"],
                    "high": one["mean"] + 1.96 * one["error"],
                    "e2": two["mean"], "p_e2": two["p"], "p": max(one["p"], two["p"]),
                    "same_volatility": mean_of(s, rule, s.readings["e_vol", rule.horizon]),
                    "without_best_year": ev.without_best_year(one["when"], one["series"],
                                                              rule.sided),
                    **{f"third_{n}": mean_of(s, rule, e1, s.panel.third == g)
                       for g, n in enumerate(("low", "mid", "high"))},
                    **{f"year_{y}": float(one["series"][(one["when"] - 1) // 12 == y].mean())
                       for y in np.unique((one["when"] - 1) // 12)},
                    "after_round_trip": float(pd.Series((e1 - 2 * cost)[t, i]).groupby(
                        s.month[t]).mean().mean()),
                    "share_above_zero": float((x > 0).mean()),
                    "share_rising": float((f[t, i] > 0).mean()),
                    "from_best_tenth": float(best.sum() / x.sum()) if x.sum() > 0 else np.nan,
                    "rest_mean": float(np.sort(x)[: len(x) - len(best)].mean())}
        out.append(row)
    t = pd.DataFrame(out)
    t["in_set"] = ev.benjamini_hochberg(t["p"].to_numpy(dtype=float), STATS["false_discovery"])
    if "e1" not in t:
        return t.assign(passes=False)
    right = sum(((t[f"third_{n}"] * t["sided"]) > 0).astype(int) for n in ("low", "mid", "high"))
    t["passes"] = (t["in_set"] & (t["without_best_year"] * t["sided"] > 0) & (right >= 2)
                   & (t["same_volatility"] * t["sided"] > 0))
    return t


# ================================================================== series of weekly readings
def series_test(x: np.ndarray, month: np.ndarray, horizon: int, draws: int, rng) -> dict:
    """Mean of a weekly series above zero, one-sided: Newey-West t, a bootstrap over blocks of
    three months of the monthly means' weeks, p the larger of the two."""
    ok = np.isfinite(x)
    x, month = x[ok], month[ok]
    months = np.unique(month)
    if len(months) < 12:
        return {"mean": float(x.mean()) if len(x) else np.nan, "p": 1.0, "weeks": len(x),
                "t": np.nan, "low": np.nan, "high": np.nan}
    e, n = x - x.mean(), len(x)
    lags = READ["newey_west"][horizon]
    var = e @ e / n + 2 * sum((1 - k / (lags + 1)) * (e[k:] @ e[:-k]) / n
                              for k in range(1, lags + 1))
    t = float(x.mean() / np.sqrt(max(var, 1e-18) / n))
    at = np.searchsorted(months, month)
    total, count = np.bincount(at, weights=x), np.bincount(at)
    size = STATS["block_months"]
    starts = rng.integers(0, len(months) - size + 1, size=(draws, int(np.ceil(len(months) / size))))
    idx = (starts[:, :, None] + np.arange(size)).reshape(draws, -1)[:, : len(months)]
    boot = total[idx].sum(1) / count[idx].sum(1)
    # centred on the estimate: blocks at the ends are drawn less often
    p_boot = (1 + (boot - boot.mean() + x.mean() <= 0).sum()) / (1 + draws)
    wide = 1.96 * boot.std()
    return {"mean": float(x.mean()), "t": t, "p": float(max(norm.sf(t), p_boot)), "weeks": n,
            "low": float(x.mean() - wide), "high": float(x.mean() + wide)}


def correlation(a: np.ndarray, b: np.ndarray) -> float:
    ok = np.isfinite(a) & np.isfinite(b)
    if ok.sum() < 20:
        return np.nan
    a, b = rankdata(a[ok]), rankdata(b[ok])
    if a.std() == 0 or b.std() == 0:
        return 0.0                                          # a constant forecast knows nothing
    return float(np.corrcoef(a, b)[0, 1])


def weekly_correlation(z: np.ndarray, f: np.ndarray, rows: np.ndarray, mask=None) -> np.ndarray:
    return np.array([correlation(np.where(mask[t], z[t], np.nan) if mask is not None else z[t],
                                 f[t]) for t in rows])


def top_mask(z: np.ndarray, rows: np.ndarray, use: np.ndarray, share: float, sign: int = 1,
             noise: np.ndarray | None = None) -> np.ndarray:
    """The top ``share`` of the used stocks with a forecast on each row; ties by a fixed draw."""
    out = np.zeros(z.shape, dtype=bool)
    rng = np.random.default_rng(CONFIG["seed"])
    for t in rows:
        cols = np.flatnonzero(use[t] & np.isfinite(z[t]))
        if len(cols) < 10:
            continue
        order = cols[np.lexsort((rng.random(len(cols)), sign * z[t, cols]))]
        out[t, order[-max(1, int(len(cols) * share)):]] = True
    return out


def held(mask: np.ndarray, rows: np.ndarray, r: np.ndarray, cost: np.ndarray, horizon: int):
    """Per row: (mean reading of the marked stocks, cost of the turnover against the marked stocks
    of the slice before, that is ``horizon`` sessions earlier)."""
    step = max(1, int(round(horizon / CONFIG["walk"]["step"])))
    mean, paid = np.full(len(rows), np.nan), np.full(len(rows), np.nan)
    empty = np.zeros(mask.shape[1])
    weight = []
    for j, t in enumerate(rows):
        m = mask[t]
        w = m / m.sum() if m.any() else empty
        weight.append(w)
        old = weight[j - step] if j >= step else empty
        ok = m & np.isfinite(r[t])
        if ok.any():
            mean[j] = r[t, ok].mean()
            paid[j] = np.abs(w - old) @ cost[t]
    return mean, paid


# ================================================================================== part L
def across(z: np.ndarray, use: np.ndarray) -> np.ndarray:
    return tg.ranked(z, use)


def after_known(z: np.ndarray, s: Study, rows: np.ndarray) -> np.ndarray:
    """The neutral forecast: its rank with the part explained by the ranks of own volatility and
    past-month return, and their squares and product, taken out within each day. Without this a
    forecast "calm stocks" has a rank correlation above zero on random prices: with equal means the
    more volatile stock has the lower median."""
    use = s.panel.eligible
    v, r, own = tg.ranked(s.vol, use), tg.ranked(s.ret21, use), across(z, use)
    out = np.full(z.shape, np.nan)
    for t in rows:
        ok = np.isfinite(own[t]) & np.isfinite(v[t]) & np.isfinite(r[t])
        if ok.sum() < 20:
            continue
        a, b = v[t, ok], r[t, ok]
        x = np.column_stack([np.ones(ok.sum()), a, b, a * a, b * b, a * b])
        out[t, ok] = own[t, ok] - x @ np.linalg.lstsq(x, own[t, ok], rcond=None)[0]
    return out


def read_forecast(s: Study, z: np.ndarray, base: np.ndarray, horizon: int, draws: int, rng,
                  full: bool = True, covered: bool = False) -> dict:
    """All readings of one forecast (day x stock). ``base``: the forecast of L0. ``covered``: the
    model reads half-hours, so both sides of every comparison are stock-days that have them."""
    rows, use, cost = test_rows(s.panel.days), s.panel.eligible & np.isfinite(z), costs_of(s)
    e1_name, vol_name = ("e1c", "e_volc") if covered else ("e1", "e_vol")
    f, e1, month = s.readings["f", horizon], s.readings[e1_name, horizon], s.month[rows]

    def told(x):
        return series_test(x, month, horizon, draws, rng)

    base = np.where(use, base, np.nan)
    raw, raw0 = weekly_correlation(z, f, rows), weekly_correlation(base, f, rows)
    ic, ic0 = (weekly_correlation(after_known(x, s, rows), f, rows) for x in (z, base))
    top = top_mask(z, rows, use, READ["top"])
    gross, paid = held(top, rows, e1, cost, horizon)
    against_all, _ = held(top, rows, s.readings["f", horizon], cost, horizon)
    whole = np.array([np.nanmean(np.where(use[t], f[t], np.nan))
                      if (use[t] & np.isfinite(f[t])).any() else np.nan for t in rows])
    out = {"correlation": told(ic), "minus_L0": told(ic - ic0), "raw_correlation": told(raw),
           "raw_minus_L0": told(raw - raw0), "top_before_costs": told(gross),
           "top_after_costs": told(gross - paid),
           "top_minus_all_after_costs": told(against_all - whole - paid),
           "cost_a_period": float(np.nanmean(paid)), "stocks_a_day": float(use[rows].sum(1).mean())}
    if not full:
        return out
    vol = tg.ranked(s.vol, s.panel.eligible)
    groups = ev.ms.groups_of(s.vol, s.panel.eligible, READ["volatility_groups"])
    low = top_mask(f, rows, use & np.isfinite(f), READ["top"], sign=-1)
    in_top = top[rows] & np.isfinite(f[rows])
    years = s.panel.days.year.to_numpy()[rows]
    volatile, _ = held(top, rows, s.readings[vol_name, horizon], cost, horizon)
    out |= {"with_volatility": float(np.nanmean(weekly_correlation(z, vol, rows))),
            "with_past_month": float(np.nanmean(weekly_correlation(z, s.ret21, rows))),
            "inside_volatility_fifths": told(np.nanmean(
                [weekly_correlation(z, f, rows, groups == g)
                 for g in range(READ["volatility_groups"])], axis=0)),
            "top_against_same_volatility": told(volatile),
            "later_worst_tenth_in_top": float((in_top & low[rows]).sum() / max(in_top.sum(), 1)),
            "by_third": {n: told(weekly_correlation(z, f, rows, s.panel.third == g))
                         for g, n in enumerate(("low", "mid", "high"))},
            "by_year": {int(y): {"correlation": float(np.nanmean(ic[years == y])),
                                 "top_after_costs": float(np.nanmean((gross - paid)[years == y]))}
                        for y in np.unique(years)}}
    return out


def combined(forecasts: list[np.ndarray], use: np.ndarray) -> np.ndarray:
    """Mean of the ranks (L1: the 20- and the 60-session picture)."""
    return np.mean([across(z, use) for z in forecasts], axis=0)


def difference(s: Study, a: np.ndarray, b: np.ndarray, horizon: int, draws: int, rng) -> dict:
    """Weekly correlation of the neutral a minus that of the neutral b, on the stocks that have
    both."""
    rows, f = test_rows(s.panel.days), s.readings["f", horizon]
    both = np.isfinite(a) & np.isfinite(b)
    one, two = (weekly_correlation(after_known(np.where(both, z, np.nan), s, rows), f, rows)
                for z in (a, b))
    x = one - two
    return series_test(x, s.month[rows], horizon, draws, rng)


# ================================================================================== part E
AT = {k: j for j, k in enumerate(OUTPUTS)}


def brier_rows(p: np.ndarray, y: np.ndarray, rows: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """Weekly mean squared error of a probability, over the marked stocks with an answer."""
    out = np.full(len(rows), np.nan)
    for j, t in enumerate(rows):
        ok = mask[t] & np.isfinite(p[t]) & np.isfinite(y[t])
        if ok.sum() >= 10:
            out[j] = np.mean((p[t, ok] - y[t, ok]) ** 2)
    return out


def average_precision(p: np.ndarray, y: np.ndarray) -> float:
    order = np.argsort(-p, kind="stable")
    y = y[order]
    if y.sum() == 0:
        return np.nan
    return float((np.cumsum(y) / np.arange(1, len(y) + 1))[y > 0].mean())


def calibration(p: np.ndarray, y: np.ndarray, bins: int) -> list[dict]:
    """Forecast and observed share by tenths of the forecast."""
    order = np.argsort(p, kind="stable")
    return [{"forecast": float(p[k].mean()), "observed": float(y[k].mean()), "n": len(k)}
            for k in np.array_split(order, bins) if len(k)]


def read_exit(s: Study, w: World, z: np.ndarray, z0: np.ndarray, draws: int, rng,
              curved: np.ndarray | None = None) -> dict:
    """Head 1 and the tradable form, on stock-days with half-hours. ``z``, ``z0``: outputs of the
    engine and of E0; ``curved``: of the curved E0, for comparisons that are only described."""
    rows, cost, month = test_rows(w.days), costs_of(s), s.month[test_rows(w.days)]
    kind = w.y[:, :, tg.COLUMNS.index("exit")]
    y = np.where(np.isfinite(kind), kind == tg.UP, np.nan)
    inside = w.use & w.half & (s.range.length > 0)
    p, p0 = z[:, :, AT["exit_up"]], z0[:, :, AT["exit_up"]]
    hold = CONFIG["engine"]["hold"]

    def told(x, h=hold):
        return series_test(x, month, h, draws, rng)

    err, err0 = (brier_rows(q, y, rows, inside) for q in (p, p0))
    # base rate known at the time: all answers complete before the test year begins
    rate = np.full(y.shape, np.nan)
    begin = int(w.days.searchsorted(pd.Timestamp(CONFIG["first_signal"])))
    for t in rows:
        year = int(w.days.searchsorted(pd.Timestamp(w.days[t].year, 1, 1)))
        old = slice(begin, max(begin, year - CONFIG["exit"]["cap"]))
        rate[t] = np.nanmean(y[old][inside[old]])
    lags = 21                                               # answers overlap over 21 sessions
    out = {"range_stocks_a_day": float(inside[rows].sum(1).mean()),
           "brier": float(np.nanmean(err)), "brier_E0": float(np.nanmean(err0)),
           "brier_base_rate": float(np.nanmean(brier_rows(rate, y, rows, inside))),
           "better_than_E0": told(err0 - err, lags),
           "better_than_base_rate": told(brier_rows(rate, y, rows, inside) - err, lags)}
    if curved is not None:
        p1 = curved[:, :, AT["exit_up"]]
        err1, top1 = brier_rows(p1, y, rows, inside), top_mask(p1, rows, inside, READ["top"])
        out |= {"brier_curved_E0": float(np.nanmean(err1)),
                "better_than_curved_E0": told(err1 - err, lags)}
    sel = np.zeros(y.shape, dtype=bool)
    sel[rows] = inside[rows]
    sel &= np.isfinite(y) & np.isfinite(p)
    out["calibration"] = calibration(p[sel], y[sel], CONFIG["engine"]["low_bins"])
    top = top_mask(p, rows, inside, READ["top"])
    low = top_mask(p, rows, inside, READ["top"], sign=-1)
    for n, m in (("top", top), ("bottom", low)):
        k = kind[m & np.isfinite(kind)]
        out[f"exits_{n}_tenth"] = {"up": float((k == tg.UP).mean()),
                                   "down": float((k == tg.DOWN).mean()),
                                   "none": float((k == tg.NONE).mean())} if len(k) else {}
    # described: a close just under the top exits upward whatever comes, so P(up) is mostly place.
    # What the engine knows beyond that is its probability minus that of E0
    edge = top_mask(p - p0, rows, inside, READ["top"])
    every = np.zeros(y.shape, dtype=bool)
    every[rows] = inside[rows] & np.isfinite(p[rows])
    waited = after_the_exit(s, inside)
    for h in (hold, CONFIG["engine"]["hold_beside"]):
        e1 = s.readings["e1c", h]
        gross, paid = held(top, rows, e1, cost, h)
        all_, paid_all = held(every, rows, e1, cost, h)
        gross2, paid2 = held(edge, rows, e1, cost, h)
        out[f"H{h}"] = {
            "top_beyond_E0_before_costs": told(gross2, h),
            "top_beyond_E0_after_costs": told(gross2 - paid2, h),
            "top_before_costs": told(gross, h), "top_after_costs": told(gross - paid, h),
            "all_range_stocks_after_costs": told(all_ - paid_all, h),
            "top_minus_all_range_stocks": told((gross - paid) - (all_ - paid_all), h),
            "forecasting_minus_waiting": early_against(s, top, waited, h, draws, rng)}
        if curved is not None:
            gross1, paid1 = held(top1, rows, e1, cost, h)
            out[f"H{h}"] |= {
                "curved_E0_top_after_costs": told(gross1 - paid1, h),
                "curved_E0_top_minus_all_range_stocks": told((gross1 - paid1) - (all_ - paid_all),
                                                             h),
                "top_minus_curved_E0_top": told((gross - paid) - (gross1 - paid1), h)}
    for h in tg.MOVES:
        x = np.where(inside, w.y[:, :, tg.COLUMNS.index(h)], np.nan)
        out[h] = {"engine": told(weekly_correlation(z[:, :, AT[h]], x, rows), lags),
                  "E0": told(weekly_correlation(z0[:, :, AT[h]], x, rows), lags)}
    return out


def after_the_exit(s: Study, inside: np.ndarray) -> np.ndarray:
    """The classic entry: stocks that were in a range at the close of t-1 and closed above its top
    at t (cool-down as in part R)."""
    from .patterns import cooled

    now = np.zeros(inside.shape, dtype=bool)
    with np.errstate(invalid="ignore"):
        now[1:] = inside[:-1] & (s.bars.close[1:] > s.range.top[:-1])
    return cooled(now & s.panel.eligible)


def early_against(s: Study, early: np.ndarray, signal: np.ndarray, horizon: int, draws: int,
                  rng) -> dict:
    """Monthly mean e1 of the early picks minus that of the entries on the signal, each held
    ``horizon`` sessions from its own entry and charged a full round trip; months with both, all on
    stock-days with half-hours."""
    r = s.readings["e1c", horizon] - 2 * costs_of(s)
    first = test_rows(s.panel.days)[0]
    out = {}
    for name, m in (("early", early), ("signal", signal)):
        m = m.copy()
        m[:first] = False
        t, i = np.nonzero(m & np.isfinite(r))
        out[name] = pd.Series(r[t, i]).groupby(s.month[t]).mean()
        out[f"n_{name}"] = len(t)
    x = (out["early"] - out["signal"]).dropna()
    got = series_test(x.to_numpy(), x.index.to_numpy(), horizon, draws, rng)
    return got | {"early": float(out["early"].mean()), "on_signal": float(out["signal"].mean()),
                  "early_events": out["n_early"], "signal_events": out["n_signal"],
                  "months": len(x)}


def some_member(z: np.ndarray, names: list) -> np.ndarray:
    """P(at least one of the patterns signals), as if they were independent: only its order over the
    day's stocks is used."""
    return 1 - np.prod([1 - z[:, :, AT[k]] for k in names], axis=0)


def avoiding(s: Study, p: np.ndarray, rows: np.ndarray, use: np.ndarray, horizon: int, draws: int,
             rng) -> dict:
    """Described: the equal-weight return of the stocks without the top tenth by ``p`` minus that of
    all of them, before costs."""
    use = use & np.isfinite(p) & np.isfinite(s.readings["f", horizon])
    worst, f = top_mask(p, rows, use, READ["top"]), s.readings["f", horizon]
    x = np.array([f[t, use[t] & ~worst[t]].mean() - f[t, use[t]].mean() if worst[t].any()
                  else np.nan for t in rows])
    return series_test(x, s.month[rows], horizon, draws, rng)


def read_formation(s: Study, w: World, z: np.ndarray, z0: np.ndarray, rare: list, draws: int,
                   rng, curved: np.ndarray | None = None) -> dict:
    """Head 4, per pattern and per group, on stock-days with half-hours. ``rare``: columns that were
    not learnable. ``curved``: outputs of the curved E0, only described."""
    use = w.use & w.half
    rows, month = test_rows(w.days), s.month[test_rows(w.days)]
    head, out = CONFIG["formation"]["headline"], {"patterns": {}, "groups": {}}
    gains, beside = {}, {}
    for name in tg.FORMED:
        y = w.y[:, :, tg.COLUMNS.index(name)]
        if name in rare:
            out["patterns"][name] = {"verdict": "not learnable"}
            continue
        p, p0 = z[:, :, AT[name]], z0[:, :, AT[name]]
        sel = np.zeros(y.shape, dtype=bool)
        sel[rows] = True
        sel &= np.isfinite(y) & np.isfinite(p) & np.isfinite(p0)
        if not sel.any() or np.nanmean(y[sel]) == 0:
            out["patterns"][name] = {"verdict": "no case in the test years"}
            continue
        rate = float(y[sel].mean())
        err, err0 = (brier_rows(q, y, rows, use) for q in (p, p0))
        gains[name] = (err0 - err) / (rate * (1 - rate))
        if curved is not None and np.isfinite(curved[:, :, AT[name]]).any():
            beside[name] = (brier_rows(curved[:, :, AT[name]], y, rows, use) - err) / (
                rate * (1 - rate))
        out["patterns"][name] = {
            "base_rate": rate, "average_precision": average_precision(p[sel], y[sel]),
            "average_precision_E0": average_precision(p0[sel], y[sel]),
            "brier": float(np.nanmean(err)), "brier_E0": float(np.nanmean(err0)),
            "brier_base_rate": rate * (1 - rate),
            "better_than_E0": series_test(gains[name], month, 10, draws, rng),
            "calibration": calibration(p[sel], y[sel], CONFIG["engine"]["low_bins"])}
    up, hold = z[:, :, AT["exit_up"]], CONFIG["formation"]["hold"]
    for g, members in CONFIG["groups"].items():
        own = [f"{k}_{head}" for k in members if f"{k}_{head}" in gains]
        one = {"learnable": own}
        if own:
            one["better_than_E0"] = series_test(np.nanmean([gains[k] for k in own], axis=0), month,
                                                10, draws, rng)
        if any(k in beside for k in own):
            one["better_than_curved_E0"] = series_test(
                np.nanmean([beside[k] for k in own if k in beside], axis=0), month, 10, draws, rng)
        buy = [f"{k}_{head}" for k in members if k != "in_range" and f"{k}_{head}" in gains]
        if buy and g == CONFIG["bearish_group"]:
            one["avoiding_the_top_tenth"] = avoiding(s, some_member(z, buy), rows, use, hold, draws,
                                                     rng)
        elif buy:
            top = top_mask(some_member(z, buy) * up, rows, use, READ["top"])
            on = s.groups[g] & w.half
            one["early_minus_on_signal"] = early_against(s, top, on, hold, draws, rng)
            if curved is not None:
                other = top_mask(some_member(curved, buy) * curved[:, :, AT["exit_up"]], rows, use,
                                 READ["top"])
                one["curved_E0_early_minus_on_signal"] = early_against(s, other, on, hold, draws,
                                                                       rng)
            gross, paid = held(top, rows, s.readings["e1c", hold], costs_of(s), hold)
            one["early_before_costs"] = series_test(gross, month, hold, draws, rng)
            one["early_after_costs"] = series_test(gross - paid, month, hold, draws, rng)
        out["groups"][g] = one
    return out


# ==================================================================== families of 13 and 5
def family(readers: dict, levels_add: dict, exit_: dict | None, formation: dict | None,
           excluded: bool = False) -> pd.DataFrame:
    """The confirmatory tests of parts L and E, always 18: a test that could not be run has p 1.
    "Which way does the range break" and the four "is the forming predictable" tests are a family of
    their own (``mechanical``): a chart's geometry makes them true even where prices are random, and
    near-certain findings would loosen the threshold of the 13 tests that are about later prices.
    The neutral correlation of a reader is no test: it keeps a bias above zero on random prices.
    ``excluded``: ended series lack half-hour bars, so L3 and the engine cannot pass anything."""
    rows, hold = [], f"H{CONFIG['engine']['hold']}"

    def add(name, part, x):
        out = excluded and not part.startswith(("L1", "L2"))
        x = {} if out or not x else x
        note.append("survivorship not excluded" if out else "")
        rows.append({"test": name, "part": part, "mean": x.get("mean", np.nan),
                     "low": x.get("low", np.nan), "high": x.get("high", np.nan),
                     "t": x.get("t", np.nan), "p": x.get("p", 1.0)})

    note: list = []
    for name in ("L1", "L2", "L3"):
        r = readers.get(name, {})
        for k in ("top_after_costs", "minus_L0"):
            add(f"{name}_{k}", name, r.get(k))
    for name in ("L2", "L3"):
        add(f"{name}_levels_add", f"{name} levels", levels_add.get(name))
    e = exit_ or {}
    add("E_brier_better_than_E0", "E geometry", e.get("better_than_E0"))
    add("E_top_after_costs", "E", e.get(hold, {}).get("top_after_costs"))
    add("E_top_minus_all_range_stocks", "E", e.get(hold, {}).get("top_minus_all_range_stocks"))
    for g in CONFIG["groups"]:
        x = (formation or {}).get("groups", {}).get(g, {})
        add(f"F_{g}_predictable", f"F {g}", x.get("better_than_E0"))
        if g != CONFIG["bearish_group"]:
            add(f"F_{g}_early_beats_waiting", f"F {g}", x.get("early_minus_on_signal"))
    t = pd.DataFrame(rows).assign(note=note)
    t["mechanical"] = t["test"].str.endswith(("_predictable", "_better_than_E0"))
    t["in_set"] = False
    for _, own in t.groupby("mechanical"):
        t.loc[own.index, "in_set"] = ev.benjamini_hochberg(own["p"].to_numpy(dtype=float),
                                                           READ["false_discovery"])
    t["part_passes"] = t.groupby("part")["in_set"].transform("all")
    return t
