# ruff: noqa: E501
"""The feature library of the `discovery` area, fixed on 27 Dec 2026 before any outcome was computed.

Every generator yields (name, table day x stock, level). Row t holds what was known on the evening of day t; the purchase is
at the close of t+1. ``level`` marks features that are themselves a level of risk: ranked inside the list only, all others
inside list x volatility third. No generator reads a return after t.
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from dlib import HERE, OUT, SEARCH, STARTS, Panel, lag, roll

warnings.filterwarnings("ignore")
np.seterr(all="ignore")
MINUTES_FROM = pd.Timestamp("2017-02-01")          # members of the S&P 1500 on the day only
HOLD_NAMES = SEARCH / "smid_weekly" / "panel.npz"


def ratio(a, b):
    x = a / b
    return np.where(np.isfinite(x), x, np.nan)


def since(event, n):
    """Sessions since the last True within the last n sessions (NaN if none)."""
    i = np.where(event, np.arange(len(event))[:, None], -1)
    d = np.arange(len(event))[:, None] - np.maximum.accumulate(i, axis=0)
    return np.where((np.maximum.accumulate(i, axis=0) >= 0) & (d <= n), d, np.nan).astype(float)


def days_since_extreme(x, n, high=True):
    """Sessions since the highest (lowest) value of the last n."""
    out = np.full(x.shape, np.nan)
    y = np.where(np.isfinite(x), x, -np.inf if high else np.inf)
    for t in range(n - 1, len(x)):
        w = y[t - n + 1: t + 1][::-1]
        out[t] = w.argmax(0) if high else w.argmin(0)
    return np.where(np.isfinite(x) & np.isfinite(lag(x, n - 1)), out, np.nan)


def corr(a, b, n):
    f = np.isfinite(a) & np.isfinite(b)
    a, b = np.where(f, a, np.nan), np.where(f, b, np.nan)
    ma, mb = roll(a, n), roll(b, n)
    c = roll(a * b, n) - ma * mb
    return ratio(c, np.sqrt((roll(a * a, n) - ma ** 2) * (roll(b * b, n) - mb ** 2)))


def group_table(p: Panel, x, use, ind, k, least=5):
    out = np.full((len(x), k), np.nan)
    good = use & np.isfinite(x) & (ind >= 0)
    for t in range(len(x)):
        c = np.flatnonzero(good[t])
        if len(c):
            n = np.bincount(ind[t, c], minlength=k)
            out[t] = np.where(n >= least, np.bincount(ind[t, c], x[t, c], minlength=k) / np.maximum(n, 1), np.nan)
    return out


def spread_out(table, ind):
    return np.where(ind >= 0, np.take_along_axis(table, np.maximum(ind, 0).astype(int), axis=1), np.nan)


class Base:
    """Tables several families need."""

    def __init__(self, p: Panel):
        self.p = p
        r, ok = p.r, p.ok
        before = np.vstack([np.zeros((1, r.shape[1]), bool), ok[:-1]])
        self.before = before
        self.mk = np.nansum(np.where(before, r, 0), 1) / np.maximum((before & np.isfinite(r)).sum(1), 1)
        self.ind_r = spread_out(group_table(p, r, before, p.ind, len(p.inds)), p.ind)
        self.c = np.where(np.isfinite(p.close), p.level, np.nan)
        self.lc = np.log(p.level)
        self.vol = {n: roll(r, n, "std") for n in (5, 10, 21, 63, 126, 252)}
        self.day = p.price / p.open - 1                                    # open to close
        self.night = (1 + r) / (1 + self.day) - 1
        ma = self.mk[:, None]
        self.beta = {}
        for n in (63, 252):
            cov = roll(r * ma, n, "mean", n // 2) - roll(r, n, "mean", n // 2) * roll(ma, n, "mean", n // 2)
            self.beta[n] = cov / roll(ma, n, "var", n // 2)
        im = np.where(np.isfinite(self.ind_r), self.ind_r, ma) - ma
        gi = roll(r * im, 252, "mean", 126) / roll(im * im, 252, "mean", 126)
        self.res = r - lag(self.beta[252], 1) * ma - np.nan_to_num(lag(gi, 1)) * im      # after market and industry
        self.sv = p.volume / p.split                                       # shares, in today's units of the start


def past(b, n, skip=0):
    return lag(b.c, skip) / lag(b.p.level, n + skip) - 1 if skip else b.c / lag(b.p.level, n) - 1


def f_returns(b):
    r = b.p.r
    for n in (1, 2, 3, 5, 10, 21, 42, 63, 126, 189, 252):
        yield f"ret_{n}", past(b, n), False
    for n, s in ((16, 5), (58, 5), (121, 5), (42, 21), (105, 21), (168, 21), (231, 21), (126, 126)):
        yield f"ret_{n}_skip{s}", past(b, n, s), False
    yield "year_ago_next5", lag(b.p.level, 246) / lag(b.p.level, 251) - 1, False
    yield "year_ago_next21", lag(b.p.level, 230) / lag(b.p.level, 251) - 1, False
    yield "accel_21_63", past(b, 21) - past(b, 63) / 3, False
    yield "accel_63_126", past(b, 63) - past(b, 126) / 2, False
    yield "accel_126_252", past(b, 126) - past(b, 252) / 2, False
    for n in (21, 63):
        yield f"max_day_{n}", roll(r, n, "max"), True
        yield f"min_day_{n}", roll(r, n, "min"), True
        yield f"max_day_{n}_vol", ratio(roll(r, n, "max"), b.vol[63]), False
        yield f"min_day_{n}_vol", ratio(roll(r, n, "min"), b.vol[63]), False
    for n in (10, 21, 63, 126, 252):
        yield f"up_days_{n}", roll(np.where(np.isfinite(r), r > 0, np.nan), n), False
    sg = np.sign(np.nan_to_num(r))
    streak = np.zeros(r.shape)
    for t in range(1, len(r)):
        streak[t] = np.where(sg[t] == 0, 0, np.where(np.sign(streak[t - 1]) == sg[t], streak[t - 1] + sg[t], sg[t]))
    yield "streak", np.where(np.isfinite(r), streak + 0.0, np.nan), False
    a = np.abs(r)
    for n in (5, 21, 63, 126, 252):
        yield f"path_{n}", ratio(roll(r, n, "sum"), roll(a, n, "sum")), False
    for n in (21, 63, 126, 252):
        yield f"ret_{n}_risk", ratio(roll(r, n, "mean"), b.vol[n]), False
    for n in (126, 252):
        yield f"even_path_{n}", np.sign(past(b, n)) * (2 * roll(np.where(np.isfinite(r), r > 0, np.nan), n) - 1), False
    yield "jump_share_63", ratio(roll(np.where(a > 3 * lag(b.vol[63], 1), r, 0 * r), 63, "sum"), b.vol[63]), False


def f_place(b):
    p = b.p
    hi, lo = p.level * p.high / p.price, p.level * p.low / p.price
    for n in (5, 21, 63, 126, 252):
        h, lw = roll(hi, n, "max"), roll(lo, n, "min")
        yield f"off_high_{n}", ratio(b.c, h), False
        yield f"off_low_{n}", ratio(b.c, lw), False
        yield f"place_{n}", ratio(b.c - lw, h - lw), False
    for n in (21, 63, 126, 252):
        yield f"days_high_{n}", days_since_extreme(b.c, n), False
        yield f"days_low_{n}", days_since_extreme(b.c, n, False), False
    ma = {n: roll(b.c, n) for n in (5, 10, 21, 50, 100, 200)}
    for n, m in ma.items():
        yield f"over_ma_{n}", ratio(b.c, m), False
    for a, c in ((10, 50), (21, 100), (50, 200)):
        yield f"ma_{a}_{c}", ratio(ma[a], ma[c]), False
    yield "z_20", ratio(b.c - roll(b.c, 20), roll(b.c, 20, "std")), False
    yield "ma50_slope", ratio(ma[50], lag(ma[50], 10)), False
    for n in (63, 252):
        dd = b.c / roll(b.c, n, "max") - 1
        yield f"worst_fall_{n}", roll(dd, n, "min"), True


def f_bars(b):
    p = b.p
    rng = p.high - p.low
    pos = ratio(p.price - p.low, rng)
    rel = rng / p.price
    for n in (1, 5, 21, 63):
        yield f"close_place_{n}", pos if n == 1 else roll(pos, n), False
    for n in (1, 5, 21, 63):
        yield f"range_{n}", rel if n == 1 else roll(rel, n), True
    for a, c in ((1, 21), (5, 63), (21, 252)):
        yield f"range_{a}_{c}", ratio(rel if a == 1 else roll(rel, a), roll(rel, c)), False
    top = ratio(p.high - np.maximum(p.price, p.open), rng)
    bot = ratio(np.minimum(p.price, p.open) - p.low, rng)
    for n in (1, 5, 21):
        yield f"upper_wick_{n}", top if n == 1 else roll(top, n), False
        yield f"lower_wick_{n}", bot if n == 1 else roll(bot, n), False
    body = ratio(np.abs(p.price - p.open), rng)
    for n in (5, 21):
        yield f"body_{n}", roll(body, n), False
    inside = (p.high <= lag(p.high, 1)) & (p.low >= lag(p.low, 1))
    yield "inside_days_10", roll(np.where(np.isfinite(p.price), inside, np.nan), 10), False
    yield "park_close_21", ratio(roll(np.log(p.high / p.low) ** 2, 21), roll(p.r ** 2, 21)), False


def f_nights(b):
    r, day, night = b.p.r, b.day, b.night
    for n in (1, 5, 21, 63, 126, 252):
        yield f"night_{n}", night if n == 1 else roll(night, n), False
        yield f"session_{n}", day if n == 1 else roll(day, n), False
    for n in (21, 63, 252):
        yield f"night_less_session_{n}", roll(night, n) - roll(day, n), False
    g = night - np.nanmean(np.where(b.before, night, np.nan), axis=1)[:, None]      # less the day's mean gap
    z = ratio(g, lag(b.vol[63], 1))
    yield "gap_1_vol", z, False
    yield "gap_ups_63", roll(np.where(np.isfinite(z), z > 1, np.nan), 63), False
    yield "gap_downs_63", roll(np.where(np.isfinite(z), z < -1, np.nan), 63), False
    for n in (21, 63):
        up, dn = roll(z, n, "max"), roll(z, n, "min")
        yield f"largest_gap_{n}", np.where(up > -dn, up, dn), False
    yield "gap_size_21", ratio(roll(np.abs(g), 21), b.vol[63]), False
    yield "night_vol_share_63", ratio(roll(night, 63, "var"), roll(night, 63, "var") + roll(day, 63, "var")), False
    yield "night_session_corr_63", corr(night, day, 63), False
    yield "tug_63", roll(np.where(np.isfinite(r), (night > 0) & (day < 0), np.nan), 63), False
    yield "gap_kept_21", ratio(roll(day * np.sign(night), 21), b.vol[63]), False


def f_volume(b):
    p, r = b.p, b.p.r
    v = b.sv
    m = {n: roll(v, n) for n in (5, 21, 63, 252)}
    yield "vol_1_21", ratio(v, m[21]), False
    yield "vol_1_63", ratio(v, m[63]), False
    for a, c in ((5, 21), (5, 63), (21, 63), (21, 252), (63, 252)):
        yield f"vol_{a}_{c}", ratio(m[a], m[c]), False
    for n in (21, 63, 252):
        yield f"dollars_{n}", roll(p.dollars, n, "median"), False
    lv = np.log(np.where(v > 0, v, np.nan))
    x = np.broadcast_to(np.arange(len(v), dtype=float)[:, None], v.shape)
    yield "volume_trend_63", corr(lv, x, 63), False
    for n in (21, 63):
        yield f"volume_noise_{n}", ratio(roll(v, n, "std"), m[n]), False
    ill = ratio(np.abs(r), p.dollars / 1e6)
    il = {n: roll(ill, n) for n in (5, 21, 63, 252)}
    for n in (21, 63, 252):
        yield f"illiquid_{n}", il[n], False
    yield "illiquid_5_63", ratio(il[5], il[63]), False
    yield "illiquid_21_252", ratio(il[21], il[252]), False
    sg = np.sign(r) * v
    for n in (5, 21, 63, 126):
        yield f"signed_volume_{n}", ratio(roll(sg, n, "sum"), roll(v, n, "sum")), False
    for n in (21, 63):
        yield f"volume_weighted_ret_{n}", ratio(roll(r * v, n, "sum"), roll(v, n, "sum")) / b.vol[63], False
        yield f"ret_volume_corr_{n}", corr(r, lv, n), False
        yield f"move_volume_corr_{n}", corr(np.abs(r), lv, n), False
    yield "volume_place_50", ratio(v, roll(v, 50, "max")), False
    top = v >= roll(v, 63, "max")
    yield "days_since_top_volume_63", since(top, 63), False
    hot = v > 2 * lag(m[21], 1)
    a = np.where(np.isfinite(r), np.where(hot, r, 0), np.nan)
    c = np.where(np.isfinite(r), np.where(hot, 0, r), np.nan)
    for n in (21, 63):
        yield f"busy_day_ret_{n}", ratio(roll(a, n, "sum"), b.vol[63]), False
        yield f"quiet_day_ret_{n}", ratio(roll(c, n, "sum"), b.vol[63]), False
    yield "zero_days_63", roll(np.where(np.isfinite(r), r == 0, np.nan), 63), False


def f_risk(b):
    r, mk = b.p.r, b.mk[:, None]
    for n, v in b.vol.items():
        yield f"risk_{n}", v, True
    for a, c in ((5, 63), (21, 63), (21, 252), (63, 252)):
        yield f"risk_{a}_{c}", ratio(b.vol[a], b.vol[c]), False
    for n in (63, 252):
        yield f"down_share_{n}", ratio(roll(np.minimum(r, 0) ** 2, n), roll(r * r, n)), False
        yield f"own_risk_{n}", roll(b.res, n, "std", n // 2), True
        yield f"kurt_{n}", roll(r, n, "kurt"), False
        yield f"beta_{n}", b.beta[n], True
        yield f"beta_{n}_vol", ratio(b.beta[n], b.vol[n]), False           # = correlation with the market
    for n in (21, 63, 252):
        yield f"skew_{n}", roll(r, n, "skew"), False
        yield f"own_skew_{n}", roll(b.res, n, "skew", n // 2), False
        yield f"autocorr_{n}", corr(r, lag(r, 1), n), False
    yield "beta_change", b.beta[63] - b.beta[252], False
    yield "risk_of_risk_63", ratio(roll(b.vol[5], 63, "std"), b.vol[63]), False
    dn = np.where(mk < 0, r, np.nan)
    md = np.where(mk < 0, mk, np.nan) + 0 * r
    bd = ratio(roll(dn * md, 252, "mean", 60) - roll(dn, 252, "mean", 60) * roll(md, 252, "mean", 60), roll(md, 252, "var", 60))
    yield "beta_down_less_beta", bd - b.beta[252], False
    dm = mk - roll(mk, 252, "mean", 126)
    yield "coskew_252", ratio(roll(b.res * dm ** 2, 252, "mean", 126), roll(b.res, 252, "std", 126)), False
    r5 = roll(r, 5, "sum")
    yield "variance_ratio_126", ratio(roll(r5, 126, "var"), 5 * roll(r, 126, "var")), False
    yield "market_lag_corr_126", corr(r, np.broadcast_to(lag(mk, 1), r.shape), 126), False


def f_relative(b):
    p, r = b.p, b.p.r
    im = b.ind_r
    l1, li = np.log1p(r), np.log1p(im)
    for n in (1, 5, 21, 63, 126, 252):
        own, peer = roll(l1, n, "sum"), roll(li, n, "sum")
        yield f"industry_ret_{n}", peer, False
        yield f"less_industry_{n}", own - peer, False
    s = roll(b.res, 63, "std")
    for n, k in ((5, 0), (21, 0), (63, 0), (63, 21), (126, 21), (231, 21)):
        yield f"residual_{n}_skip{k}", ratio(lag(roll(b.res, n, "mean"), k) if k else roll(b.res, n, "mean"), s), False
    big = p.lists == 0
    lead = spread_out(group_table(p, r, np.vstack([np.zeros((1, r.shape[1]), bool), (big & p.ok)[:-1]]), p.ind, len(p.inds), 3), p.ind)
    for n in (1, 5, 21):
        yield f"large_peers_{n}", roll(lead, n, "sum"), False
    yield "large_peers_less_own_5", roll(lead, 5, "sum") - roll(r, 5, "sum"), False
    sec = spread_out(group_table(p, r, b.before, p.sec, len(p.secs)), p.sec)
    for n in (5, 21, 126):
        yield f"sector_ret_{n}", roll(sec, n, "sum"), False
    over = np.where(np.isfinite(b.c), b.c > roll(b.c, 50), np.nan)
    yield "industry_breadth_50", spread_out(group_table(p, over, p.ok, p.ind, len(p.inds)), p.ind), False
    mk = np.broadcast_to(b.mk[:, None], r.shape)
    e = r - lag(b.beta[252], 1) * mk
    for n in (63, 252):
        for tag, side in (("falls", mk < 0), ("rises", mk > 0)):
            yield f"strength_in_{tag}_{n}", ratio(roll(np.where(side, e, 0 * e), n, "sum"), b.vol[63]), False
    q = pd.DataFrame(b.mk).rolling(63).quantile(0.16).to_numpy()
    yield "strength_worst_days_63", ratio(roll(np.where(mk <= q, e, 0 * e), 63, "sum"), b.vol[63]), False
    yield "industry_corr_63", corr(r - mk, im - mk, 63), False
    yield "less_industry_mom_skip", lag(roll(l1, 231, "sum") - roll(li, 231, "sum"), 21), False


def f_trades(b):
    p = b.p
    size = np.log(ratio(p.dollars, p.trades))
    size = np.where(np.isfinite(size), size, np.nan)
    base = lag(roll(size, 60, "median"), 1)
    for n in (1, 5, 21):
        yield f"trade_size_{n}_own", (size if n == 1 else roll(size, n)) - base, False
    yield "trade_size_21", roll(size, 21), False
    tr = p.trades
    for a, c in ((1, 21), (5, 63), (21, 252)):
        yield f"trades_{a}_{c}", ratio(tr if a == 1 else roll(tr, a), roll(tr, c)), False
    yield "move_per_trade_21", ratio(roll(np.abs(p.r), 21, "sum"), roll(tr, 21, "sum")), False
    off = ratio(p.price, p.vwap) - 1
    for n in (1, 5, 21, 63):
        yield f"close_over_vwap_{n}", ratio(off if n == 1 else roll(off, n), b.vol[63]), False
    k = p.level * p.vwap / p.price
    for n in (5, 21, 63):
        yield f"over_vwap_{n}d", ratio(b.c, ratio(roll(k * b.sv, n, "sum"), roll(b.sv, n, "sum"))), False
    yield "size_move_corr_63", corr(size, p.r, 63), False
    yield "volume_per_trade_up_21", ratio(roll(np.where(p.r > 0, size - base, 0 * size), 21, "sum") - roll(np.where(p.r < 0, size - base, 0 * size), 21, "sum"), 1.0), False


def pivot(b, frame, col):
    out = np.full(b.p.close.shape, np.nan)
    out[frame["_i"], frame["_j"]] = frame[col].to_numpy(float)
    return np.where(np.isfinite(out), out, np.nan)


def minute_frame(b, folder, cols):
    ix = pd.Index(b.p.names)
    parts = []
    for f in sorted(folder.glob("*.parquet")):
        d = pd.read_parquet(f, columns=["date", "t", *cols], filters=[("date", "<=", b.p.cut)])
        d["_i"], d["_j"] = b.p.days.get_indexer(d["date"]), ix.get_indexer(d["t"].astype(str))
        parts.append(d[(d["_i"] >= 0) & (d["_j"] >= 0)].drop(columns=["t", "date"]))
    return pd.concat(parts, ignore_index=True)


def f_minutes(b):
    """S&P 1500 from February 2017 (S&P 500 names and later members before that): tables of `intraday_stocks` and `pressure`."""
    d = minute_frame(b, SEARCH / "intraday_stocks" / "parts",
                     ["open", "close", "volume", "P_0945", "P_1000", "P_1200", "P_1500", "P_1530", "P_1550", "V_1000", "V_1530", "V_1550", "W_1530", "R_1000"])
    t = {c: pivot(b, d, c) for c in d.columns if c[0] != "_"}
    s = b.vol[63]
    legs = {"first15": t["P_0945"] / t["open"] - 1, "first_half_hour": t["P_1000"] / t["open"] - 1, "morning": t["P_1200"] / t["P_1000"] - 1,
            "afternoon": t["P_1530"] / t["P_1200"] - 1, "last_hour": t["close"] / t["P_1500"] - 1, "last_half_hour": t["close"] / t["P_1530"] - 1,
            "last_ten": t["close"] / t["P_1550"] - 1}
    for k, x in legs.items():
        for n in (1, 5, 21) if k in ("first_half_hour", "last_half_hour") else (5, 21):
            yield f"{k}_{n}", ratio(x if n == 1 else roll(x, n), s), False
    yield "last_less_first_63", ratio(roll(legs["last_half_hour"] - legs["first_half_hour"], 63), s), False
    share = {"open_volume": ratio(t["V_1000"], t["volume"]), "last_volume": 1 - ratio(t["V_1530"], t["volume"])}
    for k, x in share.items():
        for n in (1, 5, 21):
            yield f"{k}_share_{n}_own", (x if n == 1 else roll(x, n)) - lag(roll(x, 60), 1), False
        yield f"{k}_share_21", roll(x, 21), False
    yield "close_over_day_average_5", ratio(roll(t["close"] / t["W_1530"] - 1, 5), s), False
    yield "busy_opening_5", roll(np.log(t["R_1000"]), 5), False
    del t, d
    d = minute_frame(b, SEARCH / "pressure" / "parts",
                     ["pre_dv", "pre_last", "reg_dv", "last", "c_dv", "c_tr", "sg_tick", "sg_bar", "a_dv", "a_px", "post_dv", "post_last", "dv930"])
    t = {c: pivot(b, d, c) for c in d.columns if c[0] != "_"}
    dv = roll(t["reg_dv"], 20, "median")
    auc = ratio(t["a_dv"], t["a_dv"] + t["reg_dv"])
    for n in (1, 5, 21):
        yield f"auction_share_{n}_own", (auc if n == 1 else roll(auc, n)) - lag(roll(auc, 60, "median"), 1), False
    yield "auction_share_21", roll(auc, 21), False
    push = ratio(t["a_px"], t["last"]) - 1
    for n in (1, 5, 21):
        yield f"auction_push_{n}", ratio(push if n == 1 else roll(push, n), s), False
    for k in ("sg_tick", "sg_bar"):
        for n in (5, 21, 63):
            yield f"{k}_{n}", ratio(roll(t[k], n, "sum"), roll(t["c_dv"], n, "sum")), False
    yield "sg_less_ret_21", pct(b, roll(t["sg_bar"], 21, "sum") / roll(t["c_dv"], 21, "sum")) - pct(b, past(b, 21)), False
    size = np.log(t["c_dv"] / t["c_tr"])
    for n in (1, 5, 21):
        yield f"session_trade_size_{n}_own", (size if n == 1 else roll(size, n)) - lag(roll(size, 60, "median"), 1), False
    pre, post = np.nan_to_num(t["pre_dv"]), np.nan_to_num(t["post_dv"])
    seen = np.isfinite(t["reg_dv"])
    for k, x in (("premarket", pre), ("evening", post)):
        x = np.where(seen, x, np.nan)
        for n in (5, 21):
            yield f"{k}_volume_{n}", ratio(roll(x, n), dv), False
    yield "evening_move", ratio(np.where(post > 0.002 * dv, t["post_last"] / t["last"] - 1, np.nan), s), False
    yield "opening_cross_share_5", ratio(roll(t["dv930"], 5), dv), False


def pct(b, x):
    """Rank inside the list on the day, eligible stocks only."""
    p = b.p
    out = np.full(x.shape, np.nan)
    out[p.di, p.sj] = p._pct(np.where(np.isfinite(x), x, np.nan)[p.di, p.sj], p.g_list)
    return out


def events_by_day(b, cik, when_ny):
    """Session on whose evening an event is known: the session itself up to 16:00 New York, else the next one."""
    day = pd.DatetimeIndex(when_ny).normalize()
    late = (pd.DatetimeIndex(when_ny) - day) >= pd.Timedelta(hours=16)
    i = b.p.days.searchsorted(day + pd.to_timedelta(late.astype(int), unit="D"))
    return pd.DataFrame({"cik": np.asarray(cik, dtype=np.int64), "i": i})


def filings(b):
    """Per day x stock: row of the latest filing accepted before 16:00 (company number of the day), at most 300 days old."""
    p = b.p
    cut = (p.cut + pd.Timedelta(hours=16)).tz_localize("America/New_York").tz_convert("UTC")
    f = pd.read_parquet(SEARCH / "us_stocks/v2/filings.parquet", filters=[("accepted", "<", cut)])
    f = f.sort_values(["cik", "accepted"], kind="stable").reset_index(drop=True)
    ny = f["accepted"].dt.tz_convert("America/New_York").dt.tz_localize(None)
    f["i"] = events_by_day(b, f["cik"], ny)["i"].to_numpy()
    f["accepted_ny"] = ny
    per = p.days.values
    out = np.full(p.close.shape, -1, np.int32)
    g = {c: (x.index.to_numpy(), x["i"].to_numpy()) for c, x in f.groupby("cik")}
    for j in range(p.close.shape[1]):
        for c in np.unique(p.cik[:, j]):
            if c in g:
                rows, at = g[c]
                k = np.searchsorted(at, np.arange(len(per)), "right") - 1
                m = (p.cik[:, j] == c) & (k >= 0)
                out[m, j] = rows[k[m]]
    age = (per[:, None] - f["period"].to_numpy().astype("datetime64[ns]")[np.maximum(out, 0)]) / np.timedelta64(1, "D")
    out[age > 300] = -1
    return f, out


def f_filings(b):
    p = b.p
    f, at = filings(b)
    g = np.maximum(at, 0)

    def out(v):
        v = np.asarray(v, float)
        return np.where((at >= 0) & np.isfinite(v[g]), v[g], np.nan)
    z = lambda c: f[c].fillna(0)                                            # noqa: E731
    ta, ta0 = f["total_assets"].where(lambda x: x > 0), f["total_assets_ago"].where(lambda x: x > 0)
    rev, rev0 = f["revenue"].where(lambda x: x > 0), f["revenue_ago"].where(lambda x: x > 0)
    eq = f["total_equity"].where(lambda x: x > 0)
    gp = f["gross_profit"].fillna(f["revenue"] - f["cost_of_revenue"])
    gp0 = f["gross_profit_ago"].fillna(f["revenue_ago"] - f["cost_of_revenue_ago"])
    ocf, ocf0, ni, ni0 = f["operating_cash_flow"], f["operating_cash_flow_ago"], f["net_income"], f["net_income_ago"]
    op, op0, rd = f["operating_income"], f["operating_income_ago"], f["research_and_development"]
    cap, cap0 = f["capital_expenditure"].abs(), f["capital_expenditure_ago"].abs()
    debt, debt0 = z("long_term_debt") + z("short_term_debt"), z("long_term_debt_ago") + z("short_term_debt_ago")
    pure = {
        "cash_profit_assets": (ocf + z("research_and_development") + z("interest_expense")) / ta, "ocf_assets": ocf / ta, "gross_profit_assets": gp / ta,
        "op_income_assets": op / ta, "roa": ni / ta, "roe": ni / eq, "gross_margin": gp / rev, "op_margin": op / rev, "net_margin": ni / rev, "asset_turnover": rev / ta,
        "accruals": (ni - ocf) / ta, "asset_growth": ta / ta0 - 1, "revenue_growth": rev / rev0 - 1, "roa_change": ni / ta - ni0 / ta0,
        "ocf_assets_change": ocf / ta - ocf0 / ta0, "gross_margin_change": gp / rev - gp0 / rev0, "op_margin_change": op / rev - op0 / rev0,
        "turnover_change": rev / ta - rev0 / ta0, "capex_assets": cap / ta, "capex_growth": cap / cap0.where(cap0 > 0) - 1, "rd_assets": rd / ta, "rd_sales": rd / rev,
        "stock_pay_sales": f["share_based_compensation"] / rev, "leverage": f["total_liabilities"] / ta, "leverage_change": f["total_liabilities"] / ta - f["total_liabilities_ago"] / ta0,
        "debt_assets": debt / ta, "debt_change": (debt - debt0) / ta, "cash_assets": f["cash_and_equivalents"] / ta, "cash_change": (f["cash_and_equivalents"] - f["cash_and_equivalents_ago"]) / ta,
        "current_ratio": f["current_assets"] / f["current_liabilities"].where(lambda x: x > 0),
        "receivables_less_sales": f["accounts_receivable"] / f["accounts_receivable_ago"].where(lambda x: x > 0) - rev / rev0,
        "inventory_less_sales": f["inventory"] / f["inventory_ago"].where(lambda x: x > 0) - rev / rev0,
        "goodwill_assets": f["goodwill"] / ta, "goodwill_change": (f["goodwill"] - f["goodwill_ago"]) / ta, "share_growth": f["shares"] / f["shares_ago"].where(lambda x: x > 0) - 1,
        "interest_cover": op / f["interest_expense"].where(lambda x: x > 0), "stock_issued_assets": f["stock_issued"] / ta, "net_debt_raised_assets": (z("debt_issued") - z("debt_repaid").abs()) / ta,
        "liability_cash": f["cash_and_equivalents"] / f["total_liabilities"].where(lambda x: x > 0),
    }
    qr = [f[f"revenue_q{m}"] for m in range(13)]
    qn = [f[f"net_income_q{m}"] for m in range(13)]
    qo = [f[f"operating_income_q{m}"] for m in range(13)]
    qg = [f[f"gross_profit_q{m}"] for m in range(13)]
    gr = [qr[m] / qr[m + 4].where(qr[m + 4] > 0) - 1 for m in range(5)]
    pure["q_revenue_growth"], pure["q_revenue_accel"] = gr[0], gr[0] - gr[1]
    pure["q_revenue_accel_year"] = gr[0] - gr[4]
    for tag, q in (("net_income", qn), ("revenue", qr), ("op_income", qo), ("gross_profit", qg)):
        d = pd.concat([q[m] - q[m + 4] for m in range(9)], axis=1)
        sd = d.iloc[:, 1:].std(axis=1).where(d.iloc[:, 1:].notna().sum(axis=1) >= 6)
        pure[f"surprise_{tag}"] = d.iloc[:, 0] / sd.where(sd > 0)
    pure["income_rises"] = sum((qn[m] > qn[m + 4]).astype(float) for m in range(8)).where(qn[11].notna())
    pure["income_noise"] = pd.concat([qn[m] / ta for m in range(8)], axis=1).std(axis=1).where(qn[7].notna())
    pure["q_op_margin_change"] = qo[0] / qr[0].where(qr[0] > 0) - qo[4] / qr[4].where(qr[4] > 0)
    wait = (f["accepted_ny"] - f["period"]).dt.days.astype(float)
    ago = f[["cik", "period"]].assign(w=wait, period=f["period"] + pd.Timedelta(days=365)).drop_duplicates(["cik", "period"]).sort_values("period")
    m = pd.merge_asof(f[["cik", "period"]].reset_index().sort_values("period"), ago, on="period", by="cik", direction="nearest", tolerance=pd.Timedelta(days=12)).set_index("index")["w"]
    first = ~f.duplicated(["cik", "period"])
    pure["filing_wait"] = wait.where(first).groupby([f["cik"], f["period"]]).transform("first")
    pure["filing_wait_change"] = pure["filing_wait"] - m.reindex(f.index)
    for k, v in pure.items():
        yield k, out(v), False
    yield "days_since_filing", np.where(at >= 0, np.arange(len(at))[:, None] - f["i"].to_numpy()[g], np.nan).astype(float), False
    # against market value: shares of the filing, brought to today's units by the splits since it was filed
    fi = np.minimum(f["i"].to_numpy()[g], len(p.days) - 1)
    then = np.take_along_axis(p.split, fi, axis=0)
    mv = out(f["shares"]) * np.where(np.isfinite(p.split / then), p.split / then, 1.0) * p.price
    mv = np.where((mv > 2e7) & (mv < 4e12), mv, np.nan)
    yield "market_value", mv, False
    value = {"earnings_yield": ni, "book_to_market": f["total_equity"], "sales_to_price": rev, "ocf_to_price": ocf, "free_cash_to_price": ocf - cap, "gross_profit_to_price": gp,
             "rd_to_price": rd, "dividends_to_price": z("dividends_paid").abs(), "buybacks_to_price": z("share_repurchase").abs(),
             "payout_to_price": z("dividends_paid").abs() + z("share_repurchase").abs() - z("stock_issued"), "cash_to_price": f["cash_and_equivalents"], "debt_to_price": debt}
    for k, v in value.items():
        yield k, ratio(out(v), mv), False
    ev = mv + out(debt - f["cash_and_equivalents"].fillna(0))
    yield "op_income_to_ev", np.where(ev > 0, ratio(out(op), ev), np.nan), False
    yield "book_change_year", ratio(out(f["total_equity"]), mv) - lag(ratio(out(f["total_equity"]), mv), 252), False
    b.mv, b.shares_now = mv, mv / p.price
    for n in (21, 63):
        yield f"turnover_{n}", ratio(roll(p.dollars, n), mv), False


def f_calendar(b):
    """Days on which results (8-K item 2.02) and other 8-Ks became known; reactions; insiders."""
    p = b.p
    n, w = p.close.shape
    e = pd.read_parquet(SEARCH / "second_looks/earn.parquet", filters=[("ny", "<=", p.cut + pd.Timedelta(hours=16))])
    ev = events_by_day(b, pd.to_numeric(e["cik"]), e["ny"]).drop_duplicates()
    ev = ev[ev["i"] < n]
    on = np.zeros((n, w), bool)
    where = {c: np.unique(x["i"].to_numpy()) for c, x in ev.groupby("cik")}
    for j in range(w):
        for c in np.unique(p.cik[:, j]):
            if c in where:
                i = where[c]
                on[i[p.cik[i, j] == c], j] = True
    x = np.where(np.isfinite(p.r), p.r - np.broadcast_to(b.mk[:, None], p.r.shape), np.nan)
    z = ratio(x, lag(b.vol[63], 1))
    s = since(on, 100)
    yield "days_since_results", s, False
    last = pd.DataFrame(np.where(on, z, np.nan)).ffill(limit=100).to_numpy()
    yield "results_reaction", last, False
    k = pd.DataFrame(np.where(on, z, np.nan))
    prev = k.shift(1).ffill(limit=130).where(on).ffill(limit=100).to_numpy()
    yield "results_reaction_two", last + prev, False
    cum = np.nancumsum(np.nan_to_num(x), axis=0)
    at = pd.DataFrame(np.where(on, cum, np.nan)).ffill(limit=100).to_numpy()
    yield "drift_since_results", np.where(s >= 1, ratio(cum - at, b.vol[63]), np.nan), False
    yield "results_reaction_fresh", np.where(s <= 21, last, np.nan), False
    vr = ratio(b.sv, lag(roll(b.sv, 21), 1))
    yield "results_volume", pd.DataFrame(np.where(on, vr, np.nan)).ffill(limit=100).to_numpy(), False
    yield "results_gap_less_session", pd.DataFrame(np.where(on, ratio(b.night - b.day, lag(b.vol[63], 1)), np.nan)).ffill(limit=100).to_numpy(), False
    # sessions until the date the company reported a year ago plus 364 days (about 252 sessions)
    near = np.full((n, w), np.nan)
    for back in range(195, 252):
        near = np.where(lag(on.astype(float), back) == 1, 251 - back, near)
    yield "sessions_to_results", near, False
    b.results = on
    k8 = pd.read_parquet(SEARCH / "events/items8k.parquet", columns=["cik", "item_code", "is_amendment", "knowledge_date"],
                         filters=[("knowledge_date", ">=", pd.Timestamp("2015-12-01", tz="UTC")), ("knowledge_date", "<=", (p.cut + pd.Timedelta(hours=16)).tz_localize("America/New_York").tz_convert("UTC"))])
    k8 = k8[~k8["is_amendment"]]
    ny = k8["knowledge_date"].dt.tz_convert("America/New_York").dt.tz_localize(None)
    k8 = events_by_day(b, pd.to_numeric(k8["cik"]), ny).assign(item=k8["item_code"].to_numpy())
    k8 = k8[k8["i"] < n]
    colof = {}
    for j in range(w):
        for c in np.unique(p.cik[:, j]):
            if c >= 0:
                colof.setdefault(int(c), []).append(j)

    def counts(q):
        out = np.zeros((n, w))
        for c, i in q[["cik", "i"]].itertuples(index=False):
            for j in colof.get(int(c), ()):
                if p.cik[i, j] == c:
                    out[i, j] += 1
        return out
    allk = counts(k8[~k8["item"].isin(["2.02", "9.01"])])
    for m in (21, 63, 252):
        yield f"filings_8k_{m}", roll(allk, m, "sum", 1) if m < 252 else roll(allk, m, "sum"), False
    yield "days_since_8k", since(allk > 0, 126), False
    for item, tag in (("5.02", "managers"), ("1.01", "contracts"), ("8.01", "other"), ("7.01", "disclosure")):
        yield f"filings_{tag}_126", roll(counts(k8[k8["item"] == item]), 126, "sum"), False
    ins = pd.read_parquet(SEARCH / "us_stocks/insiders.parquet", filters=[("date", "<=", p.cut)])
    at = np.full((n, w), -1)
    ins = ins.reset_index(drop=True)
    g = {c: (x.index.to_numpy(), p.days.searchsorted(x["date"])) for c, x in ins[ins["date"] >= "2015-12-01"].sort_values("date").groupby("cik")}
    for c, js in colof.items():
        if c in g:
            rows, i = g[c]
            q = np.searchsorted(i, np.arange(n), "right") - 1
            old = np.arange(n) - i[np.maximum(q, 0)]
            m = (q >= 0) & (old <= 23)
            for j in js:
                u = m & (p.cik[:, j] == c)
                at[u, j] = rows[q[u]]
    t = lambda c: np.where(at >= 0, ins[c].to_numpy(float)[np.maximum(at, 0)], 0.0)   # noqa: E731
    mv = b.mv
    yield "insiders_bought", np.where(t("bought") > 0, ratio(t("bought"), mv), np.nan), False
    yield "insiders_sold", np.where(t("sold") > 0, ratio(t("sold"), mv), np.nan), False
    yield "insiders_net_count", t("buyers") - t("sellers"), False


def f_holdings(b):
    """13F figures of the `holdings` area: known on the first session 48 days after the quarter end."""
    p = b.p
    f = pd.read_parquet(SEARCH / "holdings/feat.parquet")
    f = f[(f["quarter"] >= "2014-09-30")]
    names = np.load(HOLD_NAMES)["names"].astype(str)
    to = pd.Index(p.names).get_indexer(names)
    qs = sorted(f["quarter"].unique())
    at = {q: int(p.days.searchsorted(pd.Timestamp(q) + pd.Timedelta(days=48))) for q in qs if pd.Timestamp(q) + pd.Timedelta(days=48) <= p.cut}
    x = {}
    for q in at:
        g = f[f["quarter"] == q].set_index("col").reindex(range(len(names)))
        t = pd.DataFrame(index=g.index)
        t["owners_per_value"] = np.log(g["n_A"].where(g["n_A"] > 0)) - 0.5 * np.log(g["value_A"].where(g["value_A"] > 0))
        t["breadth_change"] = (g["new_A"] - g["exit_A"]) / g["mgrs_A"]
        t["raisers_less_cutters"] = (g["up_A"] - g["down_A"]) / g["n_A"].where(g["n_A"] >= 10)
        t["institutions_shares_change"] = (g["dsh_A"] / g["sh0_A"].where(g["sh0_A"] > 0)).clip(-1, 3)
        t["focused_tilt"] = g["tilt_C"] / g["mgrs_C"].where(g["mgrs_C"] > 0)
        t["focused_best_ideas"] = g["best_C"] / g["n_A"].where(g["n_A"] >= 10)
        t["focused_share"] = g["val_C"] / g["value_A"].where(g["value_A"] > 0)
        t["focused_net_buyers"] = (g["up_C"] - g["down_C"]) / g["n_A"].where(g["n_A"] >= 10)
        t["patient_share"] = g["val_P"] / g["value_A"].where(g["value_A"] > 0)
        t["hasty_share"] = g["val_H"] / g["value_A"].where(g["value_A"] > 0)
        t["hasty_net_buying"] = g["dsh_H"] / g["sh0_A"].where(g["sh0_A"] > 0)
        t["skilled_share"] = g["val_S"] / g["value_A"].where(g["value_A"] > 0)
        t["large_new_positions"] = (g["open2"] - g["exit2"]) / g["n_A"].where(g["n_A"] >= 10)
        t["owner_churn"] = g["owner_churn"]
        t["_shares"] = g["shares_A"]
        x[q] = t
    keys = [k for k in next(iter(x.values())).columns if k[0] != "_"]

    def table(k):
        out = np.full(p.close.shape, np.nan)
        for q in at:
            v = x[q][k].to_numpy(float)
            row = np.full(p.close.shape[1], np.nan)
            row[to[to >= 0]] = v[to >= 0]
            out[at[q]: at[q] + 70] = row
        return out
    for k in keys:
        yield k, table(k), False
    yield "institutions_own", np.where(ratio(table("_shares"), b.shares_now) < 3, ratio(table("_shares"), b.shares_now), np.nan), False


FAMILIES = [("returns", f_returns), ("place", f_place), ("bars", f_bars), ("nights", f_nights), ("volume", f_volume), ("risk", f_risk), ("relative", f_relative),
            ("trades", f_trades), ("minutes", f_minutes), ("filings", f_filings), ("calendar", f_calendar), ("holdings", f_holdings)]


def needed() -> dict:
    import yaml
    names = set()
    for r in yaml.safe_load((HERE / "rules.yaml").read_text())["rules"]:
        names |= {q[0] for q in r["parts"]} if r["kind"] == "pair" else {r["name"]}
    f = pd.read_csv(HERE / "features.csv")
    return dict(names=names, families=set(f[f["name"].isin(names)]["family"]))


def build(stage: str, cut: str) -> None:
    """Rank codes of all features for the rows up to the cut -> one file per feature in the scratch folder."""
    import json
    import time
    out = OUT / f"codes_{stage}"
    out.mkdir(parents=True, exist_ok=True)
    if stage == "final":
        assert (HERE / "rules.yaml").exists(), "the final period opens only for written rules"
    p = Panel(cut, start=STARTS.get(stage, "2016-01-05"))
    b = Base(p)
    t0, book = time.time(), []
    only = needed() if stage == "final" else None                           # the last period: the rules' inputs, nothing else
    for fam, gen in FAMILIES:
        if only and fam not in only["families"]:
            continue
        for name, table, level in gen(b):
            if only and name not in only["names"]:
                continue
            table = np.asarray(table, float)
            if fam == "minutes":                                            # the archive was collected with hindsight outside these limits
                table = np.where((p.lists >= 0) & (p.lists <= 2) & (p.days >= MINUTES_FROM)[:, None], table, np.nan)
            c = p.code(table, level)
            np.save(out / f"{name}.npy", c)
            book.append(dict(name=name, family=fam, level=bool(level), filled=round(float((c != 255).mean()), 3)))
        print(fam, len(book), f"{time.time() - t0:.0f}s", flush=True)
    assert len({x["name"] for x in book}) == len(book)
    np.savez(out / "_rows.npz", di=p.di.astype(np.int32), sj=p.sj.astype(np.int32), li=p.li.astype(np.int8), third=p.third.astype(np.int8), names=p.names, days=p.days.values)
    (out / "_book.json").write_text(json.dumps(dict(cut=cut, panel=p.version, features=book), indent=0))


if __name__ == "__main__":
    import sys
    build(sys.argv[1], sys.argv[2])
