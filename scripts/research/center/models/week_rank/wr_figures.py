"""Figures of a book, what happened after the decisions, the checks of hurdle 9 and the verdict."""

from __future__ import annotations

import math
import operator

import numpy as np
import pandas as pd
import wr_engine as we
import wr_inputs as wi
from bench import stats
from crypto_base import readings as rd
from tests_crypto_models import evaluate as ev
from tests_crypto_models.features import Perp, past
from tests_crypto_models.search import correlation

YEARS = (2022, 2023, 2024)
WAYS = {">=": operator.ge, "<=": operator.le, ">": operator.gt}


# ------------------------------------------------------------------------------ a daily series
def sharpe(x) -> float:
    x = np.asarray(x, dtype=float)
    s = x.std(ddof=1) if len(x) > 1 else 0.0
    return float(x.mean() / s * math.sqrt(365)) if s > 1e-14 else math.nan


def largest_loss(x) -> float:
    e = np.cumprod(np.r_[1.0, 1 + np.asarray(x, dtype=float)])
    return float((1 - e / np.maximum.accumulate(e)).max())


def figures(f: pd.DataFrame, start, end) -> dict:
    """Section 6. ``f``: daily net, price, funding, cost, turn. A return a year is the daily mean
    times 365."""
    x = f.loc[start:end]
    n = x["net"]
    if n.isna().any():
        raise ValueError(f"{int(n.isna().sum())} days without a return")
    vary = n.std() > 1e-14
    out = {"days": len(n), "return": n.mean() * 365, "volatility": n.std() * math.sqrt(365),
           "sharpe": sharpe(n), "largest_loss": largest_loss(n),
           "before_costs": (x["price"] + x["funding"]).mean() * 365, "cost": x["cost"].mean() * 365,
           "funding": x["funding"].mean() * 365, "traded_a_day": x["turn"].mean(),
           "t": stats.mean_t(n, 10, 365)["t"] if vary else math.nan}
    for y in YEARS:
        own = n[n.index.year == y]
        out |= {f"return_{y}": own.mean() * 365, f"sharpe_{y}": sharpe(own)}
    return {k: float(v) for k, v in out.items()}


def interval(n: pd.Series, cfg: dict) -> dict:
    c = cfg["bootstrap"]
    got = stats.bootstrap_sharpe(n, c["draws"], 7 * c["block_weeks"], 0.95, c["seed"], 365)
    return {k: got[k] for k in ("sharpe", "lo", "hi", "se", "p_le_zero")}


def weeks(x: pd.Series | pd.DataFrame, how: str = "sum"):
    """Sums or means from Monday 00:00 to Monday 00:00; only weeks with all seven days."""
    key = x.index.normalize() - pd.to_timedelta(x.index.day_of_week, "D")
    g = x.groupby(key)
    full = g.size() == 7
    return getattr(g, how)()[full.to_numpy()]


# -------------------------------------------------------------------------------- after a decision
def week_later(s: wi.Steps, use: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    """(the perpetual's return from fill to fill seven days later less funding, the same less beta
    times the mean of these coins). Decisions x coins; NaN where it lies beyond the tables."""
    use = s.step4 if use is None else use
    f = wi.at_pick(rd.Outcomes(s.grid.w.um, "middle").f(168)[s.grid.rows], s.pick)
    return f, rd.eb(f, use, s.grid.beta)


def by_year(s: wi.Steps, x: np.ndarray, at=slice(None)) -> dict:
    y = np.asarray(s.times.year)[at]
    return {k: float(np.nanmean(x[y == k])) for k in YEARS if np.isfinite(x[y == k]).any()}


def published(s: wi.Steps, schedule: str) -> dict:
    """The spread of ``crypto_models`` on perpetuals once more, as ``describe.py`` made it:
    decisions of 00:00, its own random order. Basis points a week."""
    g, k = s.grid, np.flatnonzero(s.grid.midnight)
    use = g.use[k]
    flat = ev.neutral(s.mix(schedule)[k], use, ev.usual_takes(g, k, use))
    p = Perp(g.w, g.rows[k])
    after = rd.Outcomes(g.w.um, "middle")
    week, hours = after.f(168), after.f(4)
    f = p.at(lambda r: week[r]).astype(np.float32)
    own = use & np.isfinite(f)
    alive = use & np.isfinite(p.at(lambda r: hours[r]))      # fifths: ``perp_use`` of describe.py
    n = np.where(alive, flat, np.nan)
    net = ev.spread(g, k, n, rd.eb(f, own, g.beta[k]), alive).x * 1e4
    raw = ev.spread(g, k, n, np.where(own, f, np.nan), alive).x * 1e4
    return {"spread": float(np.nanmean(net)), "before_beta": float(np.nanmean(raw)),
            "beta_part": float(np.nanmean(raw - net)),
            "by_year": {y: float(np.nanmean(net[s.times[k].year == y])) for y in YEARS}}


def parts_against_published(b: we.Book, m: we.Market, orders: list, s: wi.Steps, top, low) -> dict:
    """Hurdle 9, condition 2: each part's gain before trading costs for a dollar long against the
    published outcome of the same coins. ``orders``: those of 00:00, in order. Basis points
    a day."""
    f, _ = week_later(s)
    d = np.flatnonzero(s.times.hour == 0)
    want = ev.mean_of(f, top)[d] - ev.mean_of(f, low)[d]
    gain = we.gains_of_deals(m, b.deals).sum(axis=1).groupby(b.deals["part"]).sum()
    money = pd.Series(b.money)
    got = (gain / money).reindex(range(len(orders)))
    unfinished = set(b.deals.loc[b.deals["why"] == "open", "part"])
    keep = np.isfinite(want) & got.notna().to_numpy() & ~got.index.isin(unfinished)
    gap = (got.to_numpy() - want)[keep] * 1e4 / 7
    return {"parts": int(keep.sum()), "gap_bp_a_day": float(gap.mean()),
            "mean_size_of_gap": float(np.abs(gap).mean()), "largest_gap": float(np.abs(gap).max()),
            "leftovers": {k: b.counts[k] for k in ("no trade at the fill", "closed late", "ended")}}


def rank_difference(s: wi.Steps, ours: np.ndarray, hers: np.ndarray, common: np.ndarray, cfg: dict
                    ) -> dict:
    """Hurdle 9, condition 3: our rank correlation with the next seven days on the common coins less
    that of her trees; whole weeks drawn in blocks of four."""
    d = np.flatnonzero(s.times.hour == 0)
    _, after = week_later(s, common)
    a, b = (correlation(x[d], after[d], common[d]) for x in (ours, hers))
    t = pd.DataFrame({"ours": a, "hers": b}, s.times[d]).loc[cfg["evaluate"]["start"]:].dropna()
    w = weeks(t["ours"] - t["hers"], "mean").to_numpy()
    c = cfg["bootstrap"]
    rng, n = np.random.default_rng(c["seed"]), len(w)
    start = rng.integers(0, n, (c["draws"], -(-n // c["block_weeks"])))
    at = (start[:, :, None] + np.arange(c["block_weeks"])).reshape(c["draws"], -1)[:, :n] % n
    draws = w[at].mean(axis=1)
    return {"ours": float(t["ours"].mean()), "hers": float(t["hers"].mean()), "weeks": n,
            "difference": float(w.mean()), "p": float((draws <= 0).mean())}


# ---------------------------------------------------------------------------- beside the main form
def mean_coin(s: wi.Steps, m: we.Market, days: pd.DatetimeIndex) -> pd.Series:
    """Equal mean over the coins of step 4 at 00:00 of the perpetual's return less funding, 00:00 to
    00:00."""
    paid = np.cumsum(np.nan_to_num(m.mark).astype(float) * m.funding, axis=0)
    out = np.full(len(days), np.nan)
    for i, day in enumerate(days):
        d, a = s.times.get_indexer([day])[0], m.times.get_indexer([day])[0]
        if d < 0 or a < 0 or a + 24 >= len(m.times):
            continue
        c = np.unique(s.pick[d, s.step4[d]])
        p0, p1 = m.mark[a, c].astype(float), m.mark[a + 24, c].astype(float)
        out[i] = np.mean((p1 - p0 - (paid[a + 24, c] - paid[a, c])) / p0)
    return pd.Series(out, days)


def daily_table(s: wi.Steps, x: np.ndarray, days: pd.DatetimeIndex, n: int, none) -> np.ndarray:
    """A table of the decisions of 00:00 by day and perpetual; days or coins without one: the last
    known, before that ``none``."""
    out = np.full((len(days), n), np.nan)
    d = s.times.get_indexer(days)
    for i in np.flatnonzero(d >= 0):
        j = np.flatnonzero(s.step4[d[i]])
        out[i, s.pick[d[i], j]] = x[d[i], j]
    got = pd.DataFrame(out).ffill().to_numpy()
    return np.where(np.isfinite(got), got, none)


def inside(b: we.Book, s: wi.Steps, mean: pd.Series, assets: np.ndarray, cfg: dict) -> dict:
    """What the main form's own positions say: sides, classes, coins, days, months, stress."""
    a, z = cfg["evaluate"]["start"], cfg["evaluate"]["end"]
    f = b.frame()
    on = (b.days >= a) & (b.days <= z)
    e, n = b.equity[:-1][on, None], f["net"][on]
    total = float(n.sum())
    each = b.by_coin()[on]
    year = 365 / on.sum()
    side = ((b.price + b.funding)[on].sum(axis=2) / e).sum(axis=0) * year
    cls = daily_table(s, s.cls.astype(float), b.days[on], len(b.names), -1)
    big = daily_table(s, s.largest(cfg["largest_perpetuals"]).astype(float), b.days[on],
                      len(b.names), 0)
    coin = pd.Series(each.sum(axis=0)).groupby(assets).sum().sort_values(ascending=False)
    best = n.sort_values(ascending=False)
    months = n.groupby(n.index.to_period("M")).sum()
    out = n.copy()
    for first, last in cfg["left_out_beside"]:
        out = out.drop(out.loc[first:last].index)
    gross = f["price"][on] + f["funding"][on]
    both = pd.concat([gross, mean.reindex(gross.index)], axis=1).dropna()
    slope = np.polyfit(both.iloc[:, 1], both.iloc[:, 0], 1)[0] if len(both) > 2 else math.nan
    short = f["short"][on]
    return {
        "before_costs_long_parts": float(side[0]), "before_costs_short_parts": float(side[1]),
        "by_class": {c: float(each[cls == i].sum() * year)
                     for i, c in enumerate(("large", "middle", "small"))},
        "on_60_largest_inside": float(each[big > 0].sum() * year),
        "months": {str(k): float(v) for k, v in months.items()},
        "months_above_zero": float((months > 0).mean()),
        "return_without_three_best_months": float((total - months.nlargest(3).sum()) * year),
        "return_without_ten_best_days": float(best.iloc[10:].mean() * 365),
        "ten_best_days_share": float(best.iloc[:10].sum() / total) if total else math.nan,
        "return_without_three_best_coins": float((total - coin.iloc[:3].sum()) * year),
        "three_best_coins": {str(k): float(v * year) for k, v in coin.iloc[:3].items()},
        "three_worst_coins": {str(k): float(v * year) for k, v in coin.iloc[-3:].items()},
        "own_beta": float(slope), "mean_coin_a_year": float(both.iloc[:, 1].mean() * 365),
        "exposure": float(f["exposure"][on].mean()),
        "without_the_holes": {"days": len(out), "return": float(out.mean() * 365),
                              "sharpe": sharpe(out), "largest_loss": largest_loss(out)},
        "stress_largest_short_triples": {"worst_day": float(2 * short.max()),
                                         "mean": float(2 * short.mean())},
        "counts": b.counts}


def fallen(s: wi.Steps, low: np.ndarray) -> dict:
    """Share of the coins of the worst fifth, and of all of step 4, that fell 30% or more on spot in
    the 7 and the 28 days before the decision."""
    level, out = s.grid.b.level, {}
    for days in (7, 28):
        x = past(level, s.grid.rows, 24 * days)
        for name, own in (("worst fifth", low), ("all", s.step4)):
            k = own & np.isfinite(x)
            out[f"{name}, {days} days"] = float((x[k] <= -0.30).mean())
    return out


def beyond(net: pd.Series, books: pd.DataFrame, mean: pd.Series, cfg: dict) -> dict:
    """Section 4: weekly sums of the main form on the two sister books and the mean coin."""
    t = pd.concat([net.rename("main"), books[["neutral", "trend"]], mean.rename("mean_coin")],
                  axis=1, join="inner").loc[cfg["evaluate"]["start"]:cfg["evaluate"]["end"]]
    w = weeks(t.dropna())
    got = stats.newey_west_alpha(w["main"], w[["neutral", "trend", "mean_coin"]],
                                 cfg["newey_west_weeks"], 365 / 7)
    return {"weeks": len(w), "alpha_a_year": got["alpha_ann"], "t": got["t_alpha"],
            "slopes": got["betas"], "slopes_t": got["t_betas"], "r2": got["r2"],
            "correlation": w.corr()["main"].drop("main").to_dict()}


# ----------------------------------------------------------------------------- hurdles and verdict
def share(x: float, of: float) -> float:
    """``x`` as a share of a return above zero; NaN, and so a miss, where that is zero or less."""
    return x / of if of > 0 else math.nan


def ladder(f: dict) -> dict:
    """``f``: the figures by form name on the ladder's days. Steps in Sharpe ratio."""
    mean = {k: (f[f"{k} daily"]["sharpe"] + f[f"{k} half way"]["sharpe"]) / 2 for k in "CD"}
    level = {"A": f["A"]["sharpe"], "B": f["B"]["sharpe"], **mean}
    steps = {"universe (A to B)": level["A"] - level["B"],
             "construction (B to C)": level["B"] - level["C"],
             "forecasts (C to D)": level["C"] - level["D"]}
    return {"levels": level | {"E": f["E"]["sharpe"]}, "steps": steps,
            "largest_step": max(steps, key=lambda k: abs(np.nan_to_num(steps[k])))}


def hurdles(r: dict, cfg: dict) -> list[dict]:
    """The nine of section 7. ``r``: result of the run. A missing figure is a miss."""
    h, f, main = cfg["hurdles"], r["forms"], r["forms"]["main"]
    ret, out = main["return"], []

    def add(number, name, conditions):
        """``conditions``: (what, value, way, needed); a comparison with NaN is a miss."""
        out.append({"hurdle": number, "name": name,
                    "met": all(bool(WAYS[way](v, n)) for _, v, way, n in conditions),
                    "conditions": [{"what": w, "value": float(v), "needed": f"{way} {n}"}
                                   for w, v, way, n in conditions]})
    add(1, "Sharpe ratio after costs", [
        ("main form, 5 bp", main["sharpe"], ">=", h["h1_sharpe_5bp"]),
        ("main form, 10 bp", f["main, 10 bp"]["sharpe"], ">=", h["h1_sharpe_10bp"])])
    add(2, "safe form in money", [
        ("return a year", f["safe form"]["return"], ">=", h["h2_safe_return"]),
        ("largest loss", f["safe form"]["largest_loss"], "<=", h["h2_safe_largest_loss"])])
    add(3, "2024 alone", [("Sharpe ratio", main["sharpe_2024"], ">=", h["h3_sharpe_2024"])])
    add(4, "60 largest perpetuals", [
        ("Sharpe ratio", f["60 largest"]["sharpe"], ">=", h["h4_sharpe_60_largest"])])
    add(5, "beyond the failed book and the trend", [
        ("t of the constant", r["beyond"]["t"], ">=", h["h5_alpha_t"]),
        ("constant, share of the return", share(r["beyond"]["alpha_a_year"], ret), ">=",
         h["h5_alpha_share"]),
        ("rest book, share of the return", share(f["rest book"]["return"], ret), ">=",
         h["h5_rest_share"]),
        ("rest book, Sharpe ratio", f["rest book"]["sharpe"], ">=", h["h5_rest_sharpe"])])
    add(6, "not ten days, not three coins", [
        ("return without the ten best days", r["inside"]["return_without_ten_best_days"], ">",
         h["h6_without_ten_days"]),
        ("share left without the three best coins", share(
            r["inside"]["return_without_three_best_coins"], ret), ">=",
         h["h6_without_three_coins_share"])])
    add(7, "each of the six hours alone", [
        (f"{x:02d}:00, Sharpe ratio", f[f"{x:02d}:00 alone"]["sharpe"], ">=",
         h["h7_each_hour_sharpe"]) for x in cfg["hours"]])
    ic = r["ranking_by_year"]
    add(8, "the ranking lasts", [
        *((f"rank correlation {y}", ic.get(y, math.nan), ">", 0) for y in YEARS),
        ("2024, share of the mean of 2022 and 2023", share(ic.get(2024, math.nan), (
            ic.get(2022, math.nan) + ic.get(2023, math.nan)) / 2), ">=",
         h["h8_2024_share_of_earlier"])])
    pub, sis, gap = cfg["published_bp_a_week"], cfg["sister"], cfg["forecast_step"]
    x = r["checks"]
    better = r["ladder"]["steps"]["forecasts (C to D)"] > gap["least_gap"]
    add(9, "no error found", [
        *((f"1 published spread, {k}: away by (bp)", abs(x["published"][k]["spread"] - pub[k]),
           "<=", pub["tolerance"]) for k in ("yearly", "monthly")),
        ("1 her trees, daily: away by", abs(f["D0 daily"]["sharpe"] - sis["trees_daily"]), "<=",
         sis["tolerance"]),
        ("1 her trees, half way: away by", abs(f["D0 half way"]["sharpe"] - sis["trees_half_way"]),
         "<=", sis["tolerance"]),
        ("2 parts against published (bp a day)", abs(x["parts"]["gap_bp_a_day"]), "<=",
         cfg["reconcile_bp_a_day"]),
        *([("3 p that our ranking is no better than hers", x["ranking"]["p"], "<=", gap["p"])]
          if better else []),
        ("4 filled a day later, share kept before costs", share(
            f["filled 24 hours later"]["before_costs"], main["before_costs"]), ">=",
         cfg["kept_when_late"])])
    return out


def verdict(h: list[dict], gate: dict) -> dict:
    """Section 8, in its order. ``gate``: hurdles that must be met, the others, and how many of the
    others may be missed."""
    missed = [x["hurdle"] for x in h if not x["met"]]
    if len(h) != 9:
        raise ValueError(f"{len(h)} hurdles, the plan has nine")
    if sorted(gate["must"] + gate["others"]) != list(range(1, 10)):
        raise ValueError("the gate does not name each hurdle once")
    must = [x for x in missed if x in gate["must"]]
    others = [x for x in missed if x in gate["others"]]
    if 9 in missed:
        word, said = "SUSPECT", "hurdle 9 missed: the cause is looked for, nothing else is said"
    elif must or len(others) > gate["others_missed_at_most"]:
        word, said = "STOP", "no read; no second version on these years"
    elif others:
        word = "GO"
        said = f"with a warning: hurdle {others[0]} missed; the head decides on the read"
    else:
        word, said = "GO", "all nine met: the head decides on the read"
    return {"verdict": word, "said": said, "missed": missed}
