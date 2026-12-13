"""Opening range breakout simulator: fills, costs, sizing and look-ahead on constructed days."""

import numpy as np
import pandas as pd
import pytest

from quantdesk.strategies import opening as o

WARM = 15          # flat warm-up sessions: range 99-101 each day -> ATR 2.0


def _session(day: str, path: list[tuple], market: str = "US", n: int | None = None,
             step: int = 1) -> pd.DataFrame:
    """Bars of one session: ``path`` gives (o, h, l, c) for the first bars, the rest stay
    flat at the last close. ``n`` bars in total (default: the full session)."""
    s = o.SESSIONS[market]
    start = pd.Timestamp(f"{day} {s['open']}")
    full = {"US": 390, "EU": 510}[market] // step
    n = full if n is None else n
    rows = list(path)
    last = rows[-1][3]
    rows += [(last, last, last, last)] * (n - len(rows))
    idx = pd.date_range(start, periods=n, freq=f"{step}min")
    df = pd.DataFrame(rows, columns=["open", "high", "low", "close"], index=idx)
    df["volume"] = 1000.0
    return df


def _warmup(end: str, market: str = "US") -> list[pd.DataFrame]:
    days = pd.bdate_range(end=pd.Timestamp(end) - pd.Timedelta(days=1), periods=WARM)
    return [_session(d.strftime("%Y-%m-%d"), [(100, 101, 99, 100)], market) for d in days]


def _bars(day: str, path: list[tuple], market: str = "US", **kw) -> pd.DataFrame:
    return pd.concat([*_warmup(day, market), _session(day, path, market, **kw)])


NOCOST = {"spread": 0.0, "slip_market": 0.0, "slip_stop": 0.0, "commission": 0.0}
BASE = {"market": "US", "ticker": "X", "mode": "orb", "or_minutes": 5, "entry": "break",
        "stop_atr": 0.10, "exit": "eod", "costs": NOCOST}

# a bullish 5-minute range: open 100, close 100.5, high 100.6, low 99.9
UP_RANGE = [(100, 100.2, 99.9, 100.1), (100.1, 100.3, 100.0, 100.2),
            (100.2, 100.6, 100.1, 100.4), (100.4, 100.5, 100.3, 100.45),
            (100.45, 100.55, 100.4, 100.5)]


def _day(bars, params):
    g = o.build_grid(bars, params["market"])
    log = o.simulate(g, params)
    return log.iloc[-1], log


def test_atr_from_prior_sessions_only():
    bars = _bars("2024-03-15", UP_RANGE + [(100.5, 110, 90, 100)])
    g = o.build_grid(bars, "US")
    assert g.feats["atr"].iloc[-1] == pytest.approx(2.0)   # the wild day itself is not in it


def test_break_entry_fills_at_level_and_holds_to_close():
    path = UP_RANGE + [(100.5, 100.7, 100.5, 100.65), (100.65, 100.9, 100.6, 100.8)]
    row, _ = _day(_bars("2024-03-15", path), BASE)
    assert row["side"] == 1 and row["entry"] == pytest.approx(100.6)     # not the bar's high
    assert row["stop"] == pytest.approx(100.6 - 0.2)
    assert row["reason"] == "close" and row["exit"] == pytest.approx(100.8)
    assert row["ret_unit"] == pytest.approx(0.2 / 100.6)


def test_gap_through_entry_fills_at_open():
    path = UP_RANGE + [(101.0, 101.2, 100.95, 101.1)]
    row, _ = _day(_bars("2024-03-15", path), BASE)
    assert row["entry"] == pytest.approx(101.0)


def test_gap_through_stop_fills_at_open():
    path = UP_RANGE + [(100.5, 100.7, 100.5, 100.65), (100.0, 100.1, 99.8, 100.0)]
    row, _ = _day(_bars("2024-03-15", path), BASE)
    assert row["reason"] == "stop" and row["exit"] == pytest.approx(100.0)   # below stop 100.4
    assert row["r_gross"] == pytest.approx(-0.6 / 0.2)


def test_same_bar_entry_and_stop_is_a_loss():
    path = UP_RANGE + [(100.5, 100.7, 100.3, 100.65), (100.65, 101.5, 100.6, 101.5)]
    row, _ = _day(_bars("2024-03-15", path), BASE)
    assert row["reason"] == "stop" and row["exit"] == pytest.approx(100.4)
    assert row["r_gross"] == pytest.approx(-1.0)


def test_target_hit_and_same_bar_stop_wins():
    p = {**BASE, "exit": "target", "target_r": 2.0}                  # target 100.6 + 0.4
    path = UP_RANGE + [(100.5, 100.7, 100.5, 100.65), (100.65, 101.2, 100.6, 101.1)]
    row, _ = _day(_bars("2024-03-15", path), p)
    assert row["reason"] == "target" and row["exit"] == pytest.approx(101.0)
    assert row["r_gross"] == pytest.approx(2.0)
    path = UP_RANGE + [(100.5, 100.7, 100.5, 100.65), (100.65, 101.2, 100.3, 101.1)]
    row, _ = _day(_bars("2024-03-15", path), p)
    assert row["reason"] == "stop"
    # a target is never filled inside the entry bar
    path = UP_RANGE + [(100.5, 101.3, 100.5, 101.2)]
    row, _ = _day(_bars("2024-03-15", path), p)
    assert row["reason"] == "target" and row["exit"] == pytest.approx(101.0)


def test_no_breakout_no_trade():
    path = UP_RANGE + [(100.5, 100.55, 100.0, 100.2)]
    row, _ = _day(_bars("2024-03-15", path), BASE)
    assert row["side"] == 0 and row["ret_unit"] == 0 and row["ret_risk"] == 0
    flat = [(100, 100.2, 99.9, 100.0)] * 5 + [(100, 101, 99, 100)]   # doji range: no bias
    row, _ = _day(_bars("2024-03-15", flat), BASE)
    assert row["side"] == 0


def test_open_entry_and_range_stop_paper_rule():
    p = {**BASE, "entry": "open", "stop_atr": None, "exit": "target", "target_r": 10.0}
    path = UP_RANGE + [(100.55, 100.6, 100.5, 100.6)]
    row, _ = _day(_bars("2024-03-15", path), p)
    assert row["entry"] == pytest.approx(100.55)      # open of the first bar after the range
    assert row["stop"] == pytest.approx(99.9)         # low of the range
    assert row["risk"] == pytest.approx(0.65)


def test_either_side_same_bar_takes_nearer_side_and_loses():
    p = {**BASE, "entry": "either", "stop_atr": None}
    path = UP_RANGE + [(100.55, 100.7, 99.8, 100.0)]  # touches both ends, open nearer the high
    row, _ = _day(_bars("2024-03-15", path), p)
    assert row["side"] == 1 and row["reason"] == "stop" and row["r_gross"] == pytest.approx(-1)


def test_trailing_stop_uses_completed_bars_only():
    p = {**BASE, "exit": "trail", "trail_atr": 0.25}               # 0.5 behind the best close
    # bar 6 closes at 102 but dips to 101.4 inside the bar: no stop from its own close
    path = UP_RANGE + [(100.5, 100.7, 100.5, 100.65), (100.7, 102.0, 101.4, 102.0),
                       (102.0, 102.1, 101.45, 101.6)]
    row, _ = _day(_bars("2024-03-15", path), p)
    assert row["reason"] == "stop" and row["exit"] == pytest.approx(101.5)  # 102 - 0.5, bar 7


def test_half_day_exits_at_last_bar_and_holes_are_skipped():
    day = "2025-11-28"                                              # day after Thanksgiving
    path = UP_RANGE + [(100.5, 100.7, 100.5, 100.65), (100.65, 100.9, 100.6, 100.9)]
    row, _ = _day(_bars(day, path, n=210), BASE)
    assert row["valid"] and row["reason"] == "close" and row["exit"] == pytest.approx(100.9)
    # an ordinary day that ends at 13:00 is a data hole: skipped
    row, log = _day(_bars("2025-11-26", path, n=210), BASE)
    assert not row["valid"] and row["side"] == 0
    g = o.build_grid(_bars("2025-11-26", path, n=210), "US")
    assert g.skip_reason[-1] == "session ends early"


def test_costs_and_cost_multiplier():
    c = {"spread": 0.02, "slip_market": 0.005, "slip_stop": 0.01, "commission": 0.001}
    path = UP_RANGE + [(100.5, 100.7, 100.5, 100.65), (100.65, 100.9, 100.6, 100.8)]
    row, _ = _day(_bars("2024-03-15", path), {**BASE, "costs": c})
    cost = (0.01 + 0.01 + 0.001) + (0.01 + 0.005 + 0.001)          # stop entry, close exit
    assert row["cost"] == pytest.approx(cost)
    assert row["ret_unit"] == pytest.approx((0.2 - cost) / 100.6)
    assert row["r_cost"] == pytest.approx(cost / 0.2)
    row2, _ = _day(_bars("2024-03-15", path), {**BASE, "costs": c, "cost_mult": 2})
    assert row2["cost"] == pytest.approx(2 * cost)
    # stop exit pays stop slippage, target exit pays half the spread only
    path_s = UP_RANGE + [(100.5, 100.7, 100.5, 100.65), (100.6, 100.6, 100.2, 100.3)]
    row3, _ = _day(_bars("2024-03-15", path_s), {**BASE, "costs": c})
    assert row3["cost"] == pytest.approx((0.01 + 0.01 + 0.001) + (0.01 + 0.01 + 0.001))
    tgt = {**BASE, "costs": c, "exit": "target", "target_r": 1.0}
    path_t = UP_RANGE + [(100.5, 100.7, 100.5, 100.65), (100.65, 100.9, 100.6, 100.8)]
    row4, _ = _day(_bars("2024-03-15", path_t), tgt)
    assert row4["reason"] == "target"
    assert row4["cost"] == pytest.approx((0.01 + 0.01 + 0.001) + (0.01 + 0.001))


def test_risk_sizing_and_leverage_cap():
    path = UP_RANGE + [(100.5, 100.7, 100.5, 100.65), (100.65, 100.9, 100.6, 100.8)]
    row, _ = _day(_bars("2024-03-15", path), {**BASE, "max_leverage": 4.0})
    # risk 0.2 on 100.6: 1% risk would need 5.03x -> capped at 4x
    assert row["lev"] == pytest.approx(4.0)
    assert row["ret_risk"] == pytest.approx(4.0 * row["ret_unit"])
    row, _ = _day(_bars("2024-03-15", path), {**BASE, "stop_atr": 0.5})   # risk 1.0
    assert row["lev"] == pytest.approx(0.01 * 100.6 / 1.0)


def test_filters_side_and_rvol():
    path = UP_RANGE + [(100.5, 100.7, 100.5, 100.65)]
    row, _ = _day(_bars("2024-03-15", path), {**BASE, "side": "short"})
    assert row["side"] == 0
    row, _ = _day(_bars("2024-03-15", path), {**BASE, "rvol_min": 1.5})  # same volume: rvol 1
    assert row["side"] == 0
    row, _ = _day(_bars("2024-03-15", path), {**BASE, "rvol_min": 1.0})
    assert row["side"] == 1
    row, _ = _day(_bars("2024-03-15", path), {**BASE, "gap_min_atr": 0.1})  # no gap
    assert row["side"] == 0


def test_five_minute_bars_give_the_same_range():
    from quantdesk.store import resample_session
    path = UP_RANGE + [(100.5, 100.7, 100.5, 100.65), (100.65, 100.9, 100.6, 100.8)]
    b1 = _bars("2024-03-15", path)
    b5 = resample_session(b1, "5min", "US")
    r1, _ = _day(b1, BASE)
    r5, _ = _day(b5, BASE)
    assert r1["first"] == pytest.approx(r5["first"]) and r5["entry"] == pytest.approx(100.6)


def _random_bars(days=40, seed=3, step=1):
    rng = np.random.default_rng(seed)
    out, px = [], 100.0
    for d in pd.bdate_range("2024-01-02", periods=days):
        n = 390 // step
        r = rng.normal(0, 0.0008 * np.sqrt(step), n)
        c = px * np.exp(np.cumsum(r))
        op = np.concatenate([[px * np.exp(rng.normal(0, 0.004))], c[:-1]])
        hi = np.maximum(op, c) * (1 + np.abs(rng.normal(0, 0.0003, n)))
        lo = np.minimum(op, c) * (1 - np.abs(rng.normal(0, 0.0003, n)))
        idx = pd.date_range(f"{d.date()} 09:30", periods=n, freq=f"{step}min")
        out.append(pd.DataFrame({"open": op, "high": hi, "low": lo, "close": c,
                                 "volume": rng.uniform(1e3, 1e4, n)}, index=idx))
        px = c[-1]
    return pd.concat(out)


@pytest.mark.parametrize("entry", ["open", "break", "either"])
@pytest.mark.parametrize("ex", ["eod", "target", "trail"])
def test_no_look_ahead(entry, ex):
    p = {**BASE, "entry": entry, "exit": ex, "target_r": 2.0, "rvol_min": 0.5,
         "atr_rank_min": None, "costs": o.DEFAULT_COSTS}
    bars = _random_bars()
    g = o.build_grid(bars, "US")
    a = o.simulate(g, p)
    # 1) a later day changes: earlier days' P&L and decisions are identical
    b2 = bars.copy()
    late = b2.index.normalize() >= g.days[30]
    b2.loc[late, ["open", "high", "low", "close"]] *= 1.07
    b2.loc[late, "volume"] *= 5
    b = o.simulate(o.build_grid(b2, "US"), p)
    cols = ["side", "entry", "exit", "ret_unit", "ret_risk", "atr", "rvol"]
    pd.testing.assert_frame_equal(a.iloc[:30][cols], b.iloc[:30][cols])
    # 2) bars after the decision time change: side and entry of that day are identical
    day = a[(a["side"] != 0) & a["valid"]].index[-5]
    jbar = int(a.loc[day, "entry_bar"])
    t_dec = day + pd.Timedelta(hours=9, minutes=30 + jbar)     # entry bar start
    b3 = bars.copy()
    after = (b3.index.normalize() == day) & (b3.index > t_dec)
    b3.loc[after, ["open", "high", "low", "close"]] *= 0.97
    c = o.simulate(o.build_grid(b3, "US"), p)
    assert c.loc[day, "side"] == a.loc[day, "side"]
    assert c.loc[day, "entry"] == pytest.approx(a.loc[day, "entry"])
    assert c.loc[day, "stop"] == pytest.approx(a.loc[day, "stop"])
    assert c.loc[day, "first"] == pytest.approx(a.loc[day, "first"])


def test_run_intraday_extras_keep_dashboard_keys():
    out = o.run_intraday(_random_bars(step=5), {**BASE, "costs": o.DEFAULT_COSTS})
    st = out.extras["stats"]
    for k in ("hit_rate", "trades", "sessions", "profit_factor", "avg_win", "avg_loss",
              "t_stat", "bias_holds", "first_date", "last_date"):
        assert k in st
    assert set(out.extras["sessions"][0]) == {"date", "side", "first", "rest", "ret"}
    assert out.extras["n_trades"] == st["trades"] and out.extras["cost_bps"] > 0
    assert o.rules({**BASE, "costs": o.DEFAULT_COSTS})


def _reference_day(op, hi, lo, cl, nk, atr, p):
    """Plain per-bar loop of the same fill rules (independent of the vectorised code)."""
    T = len(cl)
    o0, rh, rl = op[0], hi[:nk].max(), lo[:nk].min()
    bias = np.sign(cl[nk - 1] - o0)
    side, j = 0, None
    if p["entry"] == "open":
        side, j, e = bias, nk, op[nk]
    else:
        for t in range(nk, T):
            up, dn = hi[t] >= rh, lo[t] <= rl
            if p["entry"] == "break":
                if (bias > 0 and up) or (bias < 0 and dn):
                    side, j = bias, t
                    break
            elif up or dn:
                if up and dn:
                    side = 1 if abs(rh - op[t]) <= abs(op[t] - rl) else -1
                else:
                    side = 1 if up else -1
                j = t
                break
        if j is not None:
            e = max(op[j], rh) if side > 0 else min(op[j], rl)
    if side == 0 or j is None:
        return 0, np.nan
    stop0 = (rl if side > 0 else rh) if p["stop_atr"] is None else e - side * p["stop_atr"] * atr
    risk = side * (e - stop0)
    if risk <= 0:
        return 0, np.nan
    tgt = e + side * p["target_r"] * risk
    best = -np.inf
    for t in range(j, T):
        st = stop0
        if p["exit"] == "trail" and best > -np.inf:
            lvl = side * (best - p["trail_atr"] * atr)
            st = max(stop0, lvl) if side > 0 else min(stop0, lvl)
        if (side > 0 and lo[t] <= st) or (side < 0 and hi[t] >= st):
            px = st if t == j else (min(op[t], st) if side > 0 else max(op[t], st))
            return side, side * (px - e)
        if p["exit"] == "target" and t > j and ((side > 0 and hi[t] >= tgt)
                                                 or (side < 0 and lo[t] <= tgt)):
            return side, side * (tgt - e)
        best = max(best, side * cl[t])
    return side, side * (cl[-1] - e)


@pytest.mark.parametrize("entry", ["open", "break", "either"])
@pytest.mark.parametrize("stop_atr", [None, 0.05, 0.25])
@pytest.mark.parametrize("ex", ["eod", "target", "trail"])
def test_vectorised_simulator_matches_reference_loop(entry, stop_atr, ex):
    bars = _random_bars(days=45, seed=11, step=5)
    p = {**BASE, "entry": entry, "stop_atr": stop_atr, "exit": ex, "target_r": 2.0,
         "trail_atr": 0.2, "or_minutes": 15}
    g = o.build_grid(bars, "US")
    log = o.simulate(g, p)
    nk = 3
    n_checked = 0
    for i, d in enumerate(g.days):
        atr = g.feats["atr"].iloc[i]
        if not np.isfinite(atr):
            continue
        side, gross = _reference_day(g.Op[i], g.H[i], g.L[i], g.C[i], nk, atr, p)
        assert log["side"].iloc[i] == side, d
        if side:
            assert log["gross"].iloc[i] == pytest.approx(gross, abs=1e-9), d
            n_checked += 1
    assert n_checked > 10
