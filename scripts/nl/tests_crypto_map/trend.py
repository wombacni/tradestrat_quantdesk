"""Daily books that time a basket: each coin's own trend (T1), the six drawdown overlays (R), the
crowding warnings (D), and the owner's measure. Rows are days; what is decided at the midnight that
ends day t is filled at the close of day t+1 and earns from day t+2 on.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from crypto_base import readings as rd
from crypto_base import stats
from crypto_base import world as wd
from crypto_base.settings import CONFIG as BASE
from crypto_base.world import LARGE, Bars, Universe, World

from . import measure as ms
from .settings import CONFIG, C, Cell

OV, OWNER = CONFIG["overlays"], CONFIG["owner"]
LAG = 2                                       # rows from the decision to the first day that earns


def daily_returns(d: Bars, end: str = "last_close") -> np.ndarray:
    """What a holder earns on each day (0 while nothing trades), the end of a coin included."""
    f = rd.fills(d.close, d.close, d.traded, d.ended, 1, d.hs, None, end)
    level = np.where(np.isfinite(d.level), d.level, np.nan).astype(float)
    gone = (np.arange(len(level))[:, None] > d.last[None, :]) & d.ended[None, :]
    level = np.where(gone, f.price, level)
    out = np.zeros(level.shape)
    with np.errstate(invalid="ignore", divide="ignore"):
        out[1:] = level[1:] / level[:-1] - 1
    out = np.where(np.isfinite(out), out, 0.0)
    if d.funding is not None:
        out = out - np.where(gone, 0.0, np.nan_to_num(d.funding))
    return out


def earned(w: np.ndarray, ret: np.ndarray) -> np.ndarray:
    """Daily return of weights decided on row t (rows x coins, or one exposure per row)."""
    out = np.zeros(len(ret))
    x = w[:-LAG] * ret[LAG:]
    out[LAG:] = x.sum(axis=1) if x.ndim == 2 else x
    return out


# --------------------------------------------------------------------------------------- T1
def trend_weights(d: Bars, u: Universe, n: int, coins: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(rule, the same coins and sizing without it): eligible coins with n days of history on both
    sides. ``coins``: which columns take part."""
    past = d.past(n)                                 # a coin without n days could never be held
    use = u.eligible & coins[None, :] & np.isfinite(u.sigma) & (u.sigma > 0) & np.isfinite(past)
    size = np.where(use, np.minimum(1.0, C["T1"]["target"] / np.where(use, u.sigma, 1.0)), 0.0)
    size = size / np.maximum(use.sum(axis=1), 1)[:, None]
    return np.where(np.nan_to_num(past) > 0, size, 0.0), size


def own_trend(w: World, c: Cell, leave: tuple = ("bitcoin", "ether"), market="spot",
              end="last_close", keep=False) -> ms.Result:
    hourly = w.spot if market == "spot" else w.um
    d, u = w.days_of(hourly), wd.universe(w)[market]
    names = [BASE[k] if k in ("bitcoin", "ether") else k for k in leave]
    coins = ~np.isin(d.asset, [w.code(x) for x in names])
    ret = daily_returns(d, end)
    rule, whole = trend_weights(d, u, c.of["n"], coins)
    # row t earns on day t; the first decision is the level's first day
    start = pd.Timestamp(BASE["levels"]["long"]["start"])
    some = np.flatnonzero((whole.sum(axis=1) > 0) & (d.times >= start))
    out = ms.Result(c)
    if len(some) < 60:
        out.samples = [ms.Clock(d.times[:1], "long").sample()]
        return out
    days = np.arange(some[0] + LAG, len(d.times))
    clock = ms.Clock(d.times[days] - pd.Timedelta(days=1), "long")

    def gap(mask=None):
        a, b = (rule, whole) if mask is None else (rule * mask, whole * mask)
        held, full = a[some[0]:].sum(), b[some[0]:].sum()
        return earned(a, ret), earned(b, ret) * (held / full if full > 0 else 0.0)
    x, y = gap()
    s = clock.sample()
    s.add(clock.unit, (x - y)[days])
    for g in range(3):
        a, b = gap(u.cls == g)
        s.add_class(clock.unit, (a - b)[days], 0, g)
    out.samples = [s]
    btc = d.col(w.code(BASE["bitcoin"]))
    lead = np.zeros(len(ret))
    if btc >= 0:
        lead[LAG:] = (rule * u.beta_btc).sum(axis=1)[:-LAG] * ret[LAG:, btc]
    alone = earned(rule, ret)
    out.beside = {k: ms.by_arm(clock, clock.unit, y[days], None)
                  for k, y in (("raw", alone), ("net_of_bitcoin", alone - lead))}
    if keep:
        out.held = {"rule": x[days], "same_exposure": y[days], "whole": earned(whole, ret)[days],
                    "times": clock.times, "weights": rule, "full": whole}
    return out


# --------------------------------------------------------------------------------- the bases
def base_weights(d: Bars, u: Universe, large_only: bool, ret: np.ndarray) -> np.ndarray:
    """Weights after each decision: equal parts set on Mondays, drifting between them."""
    pick = u.eligible & (u.cls == LARGE) if large_only else u.eligible
    monday = np.asarray(d.times.day_of_week == 0)
    out = np.zeros(pick.shape)
    now = np.zeros(d.n)
    for t in range(len(out)):
        if t >= 1:
            grown = now * (1 + ret[t])
            total = grown.sum() + 1 - now.sum()
            now = grown / total if total > 0 else grown * 0
        if monday[t] or not now.any():
            n = pick[t].sum()
            now = pick[t] / n if n >= OV["least_coins"] else np.zeros(d.n)
        out[t] = now
    return out


@dataclass
class Base:
    """One of the two bases on days: return, average half-spread of what it holds, first day."""

    name: str
    ret: np.ndarray
    turnover: np.ndarray
    spread: np.ndarray
    first: int


def make_base(w: World, name: str, end="last_close") -> Base:
    d, u = w.days_of(w.spot), wd.universe(w)["spot"]
    ret = daily_returns(d, end)
    weights = base_weights(d, u, name == "P1", ret)
    r = earned(weights, ret)
    drift = np.vstack([np.zeros((1, d.n)), weights[:-1]]) * (1 + ret)
    turn = np.abs(weights - drift).sum(axis=1)
    hs = (weights * np.nan_to_num(d.hs)).sum(axis=1)
    some = np.flatnonzero((weights.sum(axis=1) > 0) & (
        d.times >= pd.Timestamp(BASE["levels"]["long"]["start"])))
    first = int(some[0]) + LAG if len(some) else len(r)
    return Base(name, r, np.r_[np.zeros(LAG - 1), turn[: 1 - LAG]], hs, first)


# ------------------------------------------------------------------------------- the overlays
def above_past(x: np.ndarray, share: float) -> np.ndarray:
    """1 where x lies above that quantile of its last year, 0 where not, NaN before it is known."""
    k = OV["crowded"]
    q = pd.Series(x).rolling(k["days"], min_periods=k["least"]).quantile(share).to_numpy()
    return np.where(np.isfinite(q) & np.isfinite(x), (x > q).astype(float), np.nan)


def crowding(w: World) -> dict[str, np.ndarray]:
    """Per spot day: state of O4 (dear funding) and of O5 (open interest grown in a rising market),
    NaN while not known."""
    n = len(w.days_of(w.spot).times)
    out = {k: np.full(n, np.nan) for k in ("O4", "O5")}
    if w.um is None:
        return out
    d, u, k = w.days_of(w.um), wd.universe(w)["um"], OV["crowded"]
    off = n - len(d.times)
    with np.errstate(invalid="ignore", divide="ignore"):
        volume = np.where(u.eligible, wd.rolling_sum(d.quote, k["funding_days"]), 0.0)
        rate = np.nan_to_num(wd.rolling_sum(d.funding, k["funding_days"]))
        funding = (rate * volume).sum(axis=1) / volume.sum(axis=1)
        growth = np.log(wd.ratio(d.more["oi"], k["oi_days"]) + 1)
        size = wd.lagged(d.more["oi"] * d.level, k["oi_days"])
        ok = u.eligible & np.isfinite(growth) & np.isfinite(size)
        grown = np.where(ok, growth * size, 0).sum(axis=1) / np.where(ok, size, 0).sum(axis=1)
        past = d.past(k["oi_days"])
        rose = rd.market_mean(past, u.eligible) > 0
    out["O4"][off:] = above_past(funding, k["percentile"])
    high = above_past(grown, k["percentile"])
    out["O5"][off:] = np.where(np.isfinite(high), high * rose, np.nan)
    return out


def exposures(w: World, base: Base, crowd: dict) -> dict[str, np.ndarray]:
    """Exposure decided at the end of each day; an overlay without data yet stands at 1."""
    d, u = w.days_of(w.spot), wd.universe(w)["spot"]
    n = len(d.times)
    vol = pd.Series(np.where(np.arange(n) >= base.first, base.ret, np.nan)).rolling(
        OV["vol_days"], min_periods=OV["vol_days"]).std().to_numpy() * np.sqrt(365)
    btc = pd.Series(d.level[:, d.col(w.code(BASE["bitcoin"]))])
    trend = []
    for k in OV["trend_days"]:
        mean = btc.rolling(k).mean()
        trend.append(np.where(mean.notna(), (btc > mean).astype(float), 1.0))
    mean50 = pd.DataFrame(d.level).rolling(OV["breadth_days"]).mean().to_numpy()
    ok = u.eligible & np.isfinite(mean50)
    count = ok.sum(axis=1)
    share = (ok & (d.level > mean50)).sum(axis=1) / np.maximum(count, 1)
    half = OV["crowded"]["exposure"]
    out = {"O1": np.where(np.isfinite(vol) & (vol > 0),
                          np.minimum(1.0, OV["target"] / np.where(vol > 0, vol, 1.0)), 1.0),
           "O2": np.mean(trend, axis=0),
           "O3": np.where(count > 0, (share >= OV["breadth"]).astype(float), 1.0),
           "O4": np.where(crowd["O4"] == 1, half, 1.0),
           "O5": np.where(crowd["O5"] == 1, half, 1.0)}
    return out | {"O6": np.mean(list(out.values()), axis=0)}


def _shift(x: np.ndarray, fill: float = 1.0) -> np.ndarray:
    return np.r_[np.full(LAG, fill), x[:-LAG]]


def worst(x: np.ndarray, share: float = OV["worst"]) -> np.ndarray:
    """Mean of the worst share of the last axis."""
    k = max(1, int(round(x.shape[-1] * share)))
    return np.partition(x, k - 1, axis=-1)[..., :k].mean(axis=-1)


def overlay_test(ret_w: np.ndarray, base_w: np.ndarray, expo_w: np.ndarray, vol_w, vol_expo,
                 draws: int, seed: int, first: bool) -> dict:
    """Weekly returns of the overlay against the base (and against O1) at the same average
    exposure: difference of the mean of the worst weeks, one-sided."""
    n, block = len(ret_w), OV["block_weeks"]
    if n < 2 * block:
        return {"estimate": np.nan, "p": 1.0, "against_o1": np.nan}
    starts = np.random.default_rng([BASE["seed"], seed]).integers(
        0, n, size=(draws, int(np.ceil(n / block))))
    idx = ((starts[:, :, None] + np.arange(block)) % n).reshape(draws, -1)[:, :n]

    def gaps(other, other_expo):
        def stat(i):
            c = expo_w[i].mean(axis=-1) / other_expo[i].mean(axis=-1)
            return worst(ret_w[i]) - worst(other[i] * np.expand_dims(c, -1))
        got = np.concatenate([stat(idx[k:k + 500]) for k in range(0, draws, 500)])
        return float(stat(np.arange(n))), (1 + (got <= 0).sum()) / (1 + draws)
    est, p = gaps(base_w, np.ones(n))
    out = {"estimate": est, "p": p, "against_o1": np.nan}
    if not first:
        out["against_o1"], p2 = gaps(vol_w, vol_expo)
        out["p"] = max(p, p2)
    return out


def drawdown(x: np.ndarray) -> np.ndarray:
    """Largest loss from a high, as a positive share, along the last axis (daily returns)."""
    level = np.cumprod(1 + x, axis=-1)
    level = np.concatenate([np.ones((*level.shape[:-1], 1)), level], axis=-1)
    return (1 - level / np.maximum.accumulate(level, axis=-1)).max(axis=-1)


def owner_measure(rule: np.ndarray, hold: np.ndarray, draws: int = OWNER["draws"],
                  block: int = 91, seed: int = 1) -> dict:
    """Share of resampled histories with at least the return of holding and at most two thirds of
    its largest loss. Daily returns after costs, drawn in the same blocks."""
    n = len(rule)
    if n < 2 * block:
        return {"share": np.nan}
    rng, hit = np.random.default_rng([BASE["seed"], seed]), 0
    ret_ok = loss_ok = 0
    for k in range(0, draws, 250):
        m = min(250, draws - k)
        s = rng.integers(0, n, size=(m, int(np.ceil(n / block))))
        i = ((s[:, :, None] + np.arange(block)) % n).reshape(m, -1)[:, :n]
        a, b = rule[i], hold[i]
        more = np.log1p(a).sum(axis=1) >= np.log1p(b).sum(axis=1)
        less = drawdown(a) <= OWNER["loss_share"] * drawdown(b)
        hit, ret_ok, loss_ok = hit + (more & less).sum(), ret_ok + more.sum(), loss_ok + less.sum()
    return {"share": hit / draws, "return_at_least": ret_ok / draws, "loss_cut": loss_ok / draws,
            "return_rule": float(np.prod(1 + rule) ** (365 / n) - 1),
            "return_hold": float(np.prod(1 + hold) ** (365 / n) - 1),
            "largest_loss_rule": float(drawdown(rule)), "largest_loss_hold": float(drawdown(hold))}


def overlays(w: World, cells: list[Cell], draws: int, seed: int, end="last_close",
             full: bool = False) -> dict[str, dict]:
    """The 12 tests of family R, with what their verdict needs."""
    d, crowd, out = w.days_of(w.spot), crowding(w), {}
    fee = rd.HEADLINE
    for name in OV["bases"]:
        mine = [c for c in cells if c.family == "R" and c.of["base"] == name]
        if not mine:
            continue
        base = make_base(w, name, end)
        days = np.arange(base.first, len(d.times))
        week = stats.units(d.times[days] - pd.Timedelta(days=1), "week")[0] if len(days) else days
        years = (d.times[days] - pd.Timedelta(days=1)).year.to_numpy()

        def weekly(x, week=week):
            return np.bincount(week, weights=x)

        def mean_week(x, week=week):
            return np.bincount(week, weights=x) / np.maximum(np.bincount(week), 1)
        expo = {k: _shift(v)[days] for k, v in exposures(w, base, crowd).items()}
        r = base.ret[days]
        hold_cost = (base.turnover * (fee + base.spread))[days]
        vol = weekly(expo["O1"] * r), mean_week(expo["O1"])
        for c in mine:
            e = expo[c.of["overlay"]]
            got = overlay_test(weekly(e * r), weekly(r), mean_week(e), *vol, draws,
                               seed, c.of["overlay"] == "O1") if len(days) else {"p": 1.0}
            share = e.mean() if len(e) else 1.0
            change = np.abs(np.diff(e, prepend=e[:1] * 0 + 1.0)) if len(e) else e
            cost = change * (fee + base.spread[days]) + e * hold_cost
            net, same = e * r - cost, share * (r - hold_cost)
            half = len(days) // 2
            by_year = {int(y): worst(weekly((e * r)[years != y], week[years != y]))
                       - worst(weekly((share * r)[years != y], week[years != y]))
                       for y in np.unique(years)} if len(days) else {}
            got |= {"exposure": float(share),
                    "halves": [float(net[:half].mean() - same[:half].mean()),
                               float(net[half:].mean() - same[half:].mean())] if half else [],
                    "without_worst_year": min(by_year.values(), default=np.nan),
                    "changes_a_year": float((change > 0.01).mean() * 365) if len(e) else 0.0}
            if full:
                got["owner"] = owner_measure(net, r - hold_cost)
            out[c.name] = got
    return out


# ---------------------------------------------------------------------------------------- D
def warnings_(w: World, cells: list[Cell], keep=False) -> dict[str, ms.Result]:
    """Seven days of P1 after crowded days minus other days."""
    d, u = w.days_of(w.spot), wd.universe(w)["spot"]
    crowd, out = crowding(w), {}
    btc = d.col(w.code(BASE["bitcoin"]))
    rows = rd.signal_rows(d, "long")
    v = rd.View(d, u, "long", rows)
    clock = ms.Clock(d.times[rows], "long")
    for c in cells:
        large = v.use & (v.cls == LARGE)
        enough = large.sum(axis=1) >= OV["least_coins"]
        x = np.where(enough, rd.market_mean(v.f(c.h), large), np.nan)
        a, b = crowd["O4"][rows], crowd["O5"][rows]
        state = {"O4": a, "O5": b, "both": a * b}[c.of["state"]]
        arm = np.where(np.isfinite(state), np.where(state == 1, 0, 1), -1)
        finer = by_the_hour(w.spot, large, enough, rows, c.h)
        out[c.name] = ms.Result(c, [ms.shifted(clock, x, arm, 28, 500, 7, finer=finer)])
        net = np.where(enough, rd.market_mean(v.net_of_bitcoin(c.h, btc), large), np.nan)
        out[c.name].beside = {k: ms.by_arm(clock, clock.unit, y, arm)
                              for k, y in (("raw", x), ("net_of_bitcoin", net))}
    return out


def by_the_hour(b: Bars, large: np.ndarray, enough: np.ndarray, rows: np.ndarray, days: int
                ) -> np.ndarray:
    """Hour x day: what the basket of a day earns if everything happens 0, 1, ... 23 hours later.
    A daily series has too few places to move the states to: about 2,500 for a p of 1 in 1,540."""
    f = rd.fills(b.close, b.close, b.traded, b.ended, 24, b.hs)
    out = np.full((24, len(rows)), np.nan)
    for k in range(24):
        first = 24 * rows + 23 + 24 + k                          # filled a day after the decision
        ok = first + 24 * days < len(b.times)
        a = first[ok]
        with np.errstate(invalid="ignore", divide="ignore"):
            r = np.where(f.ok[a], f.price[a + 24 * days] / f.price[a] - 1, np.nan)
        out[k, ok] = np.where(enough[ok], rd.market_mean(r, large[ok]), np.nan)
    return out


def run(w: World, cells: list[Cell], **more) -> dict[str, ms.Result]:
    out = {c.name: own_trend(w, c, **more) for c in cells if c.family == "T1"}
    d = [c for c in cells if c.family == "D"]
    return out | (warnings_(w, d) if d else {})
