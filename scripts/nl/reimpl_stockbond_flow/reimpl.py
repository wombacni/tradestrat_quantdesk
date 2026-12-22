"""Independent re-implementation of `stockbond_flow`, development period only.

Written from the text alone (prereg/stockbond_flow.md, prereg/README.md, CLARIFICATIONS C6.13-21,
PROTOCOL sections 3-4 and amendments, data/etf_daily.md, docstring of bench/engine.py). pandas and
numpy only. No row dated after 2023-03-17 is loaded (parquet filter).

Reading choices, written down BEFORE the first run and before any comparison:
 R1  Session = date with a SPY price. Recursions and weights start at 0.6 on 2002-07-30; no signal
     exists on that date (Thr = Cal = 0, so sign(0) = 0).
 R2  Threshold: the 26 values d = k/1000, k = 0..25. Sig_d(t) is computed from w(t-1) before the
     reset; the reset at t looks at |w(t-1) - 0.6| >= d (as printed, with the absolute value).
 R3  Calendar weight resets to 0.6 at t when t-1 = tau (planned last session of its month).
 R4  Planned NYSE calendar built from holiday rules. Row dated s (last session with data) targets
     the next PLANNED session F after s; the window rank of F and F-4 are counted on the planned
     calendar. If F turns out closed, the order fills at the next open session's close. F-4 closed:
     last session with data on or before it.
 R5  A clipped to [-1, 1] before `both` = (A + B) / 2.
 R6  Band: |target SPY - held SPY| > 0.05 (strict), or target exactly 0 while something is held.
     "Held" = the signal's own book at the close of F-1: the last order's target, drifted from its
     FILL close (not from the row date) as w(1+r)/(1 + sum w r), no costs, cash or borrow.
     For `both` the band applies to the combined position, one book per cell.
 R7  An order writes both legs: SPY = w, IEF = -w or TLT = -0.5 w.
 R8  T-bill of session t = last DTB3 observation dated on or before the previous session,
     /100/252 (the convention given in the task).
 R9  Accounting as in the engine docstring: cash income on max(0, 1 - long), financing above 1 at
     T-bill + 2.5% (amendment A1, not the 1.5% of the front matter), borrow 50 bp/252 on the short
     weight held over the day, costs on |target - drifted weight|, SPY 2 bp, TLT 2 bp, IEF 5 bp.
 R10 Headline = arithmetic mean of the six cells' daily returns (cells not netted against each
     other). Its turnover = mean of the cells' turnover.
 R11 Sharpe = mean/sd(ddof=1) * sqrt(252) over ALL sessions 2002-08-01..2023-03-17, flat days
     included. Turnover a year = sum |target - drifted| (both legs) / (sessions/252).
 R12 C6.16/C6.17 (252 returns, volatility multiplier) belong to the replication futures, which have
     a multiplier; the ETF rule has none, so no waiting period is applied here.
 R13 No closing trade at the end of the sample. A row dated 2023-03-17 would fill after the period
     and is not written.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
STORE = Path("data/store")
OUT = ROOT / "docs/research/next-level/results/reimpl_stockbond_flow"

SIG_START = pd.Timestamp("2002-07-30")
DEV_START = pd.Timestamp("2002-08-01")
DEV_END = pd.Timestamp("2023-03-17")

BPS = {"SPY": 2.0, "IEF": 5.0, "TLT": 2.0}
BOND_RATIO = {"IEF": 1.0, "TLT": 0.5}
BORROW = 0.005
SPREAD = 0.025
PPY = 252
DELTAS = np.arange(26) / 1000.0
LEGS = ("threshold", "calendar", "both")
BONDS = ("IEF", "TLT")
CELLS = [(leg, bond) for leg in LEGS for bond in BONDS]
UNPLANNED = {"2004-06-11", "2007-01-02", "2012-10-29", "2012-10-30", "2018-12-05"}


# ---------------------------------------------------------------- planned NYSE calendar

def easter(year: int) -> dt.date:
    a, b, c = year % 19, year // 100, year % 100
    d, e = divmod(b, 4)
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    el = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 19 * el) // 433
    month = (h + el - 7 * m + 90) // 25
    day = (h + el - 7 * m + 33 * month + 19) % 32
    return dt.date(year, month, day)


def nth_weekday(year: int, month: int, weekday: int, n: int) -> dt.date:
    first = dt.date(year, month, 1)
    return first + dt.timedelta(days=(weekday - first.weekday()) % 7 + 7 * (n - 1))


def observed(day: dt.date) -> dt.date:
    if day.weekday() == 5:
        return day - dt.timedelta(days=1)
    if day.weekday() == 6:
        return day + dt.timedelta(days=1)
    return day


def holidays(year: int) -> set[dt.date]:
    out = set()
    new_year = dt.date(year, 1, 1)
    if new_year.weekday() != 5:  # NYSE does not close on Friday 31 Dec for a Saturday holiday
        out.add(observed(new_year))
    out.add(nth_weekday(year, 1, 0, 3))                      # Martin Luther King
    out.add(nth_weekday(year, 2, 0, 3))                      # Washington
    out.add(easter(year) - dt.timedelta(days=2))             # Good Friday
    last_may = dt.date(year, 5, 31)
    out.add(last_may - dt.timedelta(days=last_may.weekday()))  # Memorial Day
    if year >= 2022:
        out.add(observed(dt.date(year, 6, 19)))              # Juneteenth
    out.add(observed(dt.date(year, 7, 4)))
    out.add(nth_weekday(year, 9, 0, 1))                      # Labor Day
    out.add(nth_weekday(year, 11, 3, 4))                     # Thanksgiving
    out.add(observed(dt.date(year, 12, 25)))
    return out


def planned_sessions(first_year: int, last_year: int) -> pd.DatetimeIndex:
    closed = set()
    for year in range(first_year, last_year + 1):
        closed |= holidays(year)
    days = pd.bdate_range(f"{first_year}-01-01", f"{last_year}-12-31")
    return pd.DatetimeIndex([d for d in days if d.date() not in closed])


# ---------------------------------------------------------------- data

def load():
    px = pd.read_parquet(
        STORE / "ext/etf_daily/clean/daily.parquet",
        columns=["ticker", "adj_close", "date"],
        filters=[("ticker", "in", ["SPY", "IEF", "TLT"]), ("date", ">=", SIG_START),
                 ("date", "<=", DEV_END)],
    ).reset_index()
    px["ticker"] = px["ticker"].astype(str)
    wide = px.pivot(index="date", columns="ticker", values="adj_close").sort_index()
    wide = wide.loc[wide["SPY"].notna()]
    assert wide.index.max() <= DEV_END and wide.index.min() == SIG_START
    assert not wide[["SPY", "IEF", "TLT"]].isna().any().any(), "missing ETF prices"

    tb = pd.read_parquet(
        STORE / "ext/fx_rates/clean/fred.parquet",
        columns=["series", "value", "date"],
        filters=[("series", "==", "DTB3"), ("date", "<=", DEV_END)],
    ).reset_index()
    tb = tb.set_index("date")["value"].dropna().sort_index()
    assert tb.index.max() <= DEV_END

    # T-bill of session t: last observation dated on or before the previous session
    at_session = tb.reindex(tb.index.union(wide.index)).ffill().reindex(wide.index)
    rf = (at_session.shift(1) / 100.0 / PPY)
    return wide, rf


# ---------------------------------------------------------------- signals

def drift_paper(w, rs, rb):
    return w * (1 + rs) / (w * (1 + rs) + (1 - w) * (1 + rb))


def signals(rs: np.ndarray, rb: np.ndarray, is_tau: np.ndarray):
    """Thr(t) and Cal(t) for every session, data through t."""
    n = len(rs)
    thr, cal = np.zeros(n), np.zeros(n)
    w_thr = np.full(len(DELTAS), 0.6)
    w_cal = 0.6
    for t in range(1, n):
        drifted = drift_paper(w_thr, rs[t], rb[t])
        thr[t] = np.mean(drifted - 0.6)
        w_thr = np.where(np.abs(w_thr - 0.6) >= DELTAS, 0.6, drifted)
        d_cal = drift_paper(w_cal, rs[t], rb[t])
        cal[t] = d_cal - 0.6
        w_cal = 0.6 if is_tau[t - 1] else d_cal
    return thr, cal


def calendar_info(sessions: pd.DatetimeIndex):
    plan = planned_sessions(2002, 2023)
    in_range = plan[(plan >= sessions[0]) & (plan <= sessions[-1])]
    closed = {str(d.date()) for d in in_range.difference(sessions)}
    extra = sessions.difference(plan)
    assert len(extra) == 0, f"sessions not in planned calendar: {list(extra)}"
    assert closed <= UNPLANNED, f"unexplained closures: {sorted(closed - UNPLANNED)}"
    month = plan.to_period("M")
    pos = pd.Series(np.arange(len(plan)), index=plan)
    from_start = pos - pos.groupby(month).transform("min")
    from_end = pos.groupby(month).transform("max") - pos
    return plan, from_start, from_end, sorted(closed)


def targets(leg, thr, cal, sessions, plan, from_start, from_end):
    """target[s] = SPY weight decided on row date s for the next planned session."""
    n = len(sessions)
    out = np.zeros(n)
    for s in range(n):
        p = plan.searchsorted(sessions[s], side="right")     # next planned session F
        f = plan[p]
        a = float(np.clip(-thr[s] / 0.015, -1.0, 1.0))
        if from_end[f] <= 4:
            b = float(np.sign(-cal[s]))
        elif from_start[f] == 0:
            f4 = plan[p - 4]
            i = sessions.searchsorted(f4, side="right") - 1
            b = float(np.sign(cal[i])) if i >= 0 else 0.0
        else:
            b = 0.0
        out[s] = {"threshold": a, "calendar": b, "both": (a + b) / 2.0}[leg]
    return out


# ---------------------------------------------------------------- simulation

def simulate(target, sessions, rs, rb, rf, bond):
    n = len(sessions)
    ratio = BOND_RATIO[bond]
    rates = np.array([BPS["SPY"], BPS[bond]]) / 1e4
    book = np.zeros(2)   # engine weights (with cash income, borrow, financing in the drift)
    held = np.zeros(2)   # the signal's own drifted book, costs ignored
    pending = None       # (target vector, row index)
    net = np.zeros(n)
    net2 = np.zeros(n)
    turn = np.zeros(n)
    short_interest = np.zeros(n)
    rows = np.zeros(n, dtype=int)
    fills = np.zeros(n, dtype=int)
    log = []
    for t in range(n):
        if t >= 1:
            r = np.array([rs[t], rb[t]])
            long = book[book > 0].sum()
            short = -book[book < 0].sum()
            cash = max(0.0, 1.0 - long) * rf[t]
            financing = max(0.0, long - 1.0) * (rf[t] + SPREAD / PPY)
            borrow = short * BORROW / PPY
            pre = float(book @ r) + cash - financing - borrow
            drifted = book * (1 + r) / (1 + pre)
            short_interest[t] = short * rf[t]
            if pending is not None:
                tgt, s = pending
                trade = np.abs(tgt - drifted)
                cost = float(trade @ rates)
                turn[t] = trade.sum()
                net[t] = (1 + pre) * (1 - cost) - 1
                net2[t] = (1 + pre) * (1 - 2 * cost) - 1
                fills[t] = 1
                log.append({"row": sessions[s], "fill": sessions[t], "target_spy": tgt[0],
                            "target_bond": tgt[1], "before_spy": drifted[0],
                            "before_bond": drifted[1], "cost": cost, "net": net[t]})
                book, held = tgt.copy(), tgt.copy()
                pending = None
            else:
                net[t] = net2[t] = pre
                book = drifted
                held = held * (1 + r) / (1 + float(held @ r))
        # decision at the close of session t; it fills at the next session of the sample
        if t + 1 < n:
            w = target[t]
            if w == 0.0:
                order = bool(np.any(held != 0.0))
            else:
                order = abs(w - held[0]) > 0.05
            if order:
                pending = (np.array([w, -ratio * w]), t)
                rows[t] = 1
    return {"net": net, "net2": net2, "turn": turn, "rows": rows, "fills": fills,
            "short_interest": short_interest, "log": log}


def sharpe(x: pd.Series) -> float:
    return float(x.mean() / x.std(ddof=1) * np.sqrt(PPY))


def run():
    wide, rf = load()
    sessions = wide.index
    ret = wide.pct_change()
    rs = ret["SPY"].to_numpy()
    plan, from_start, from_end, closed = calendar_info(sessions)
    tau = set(plan[from_end.to_numpy() == 0])
    is_tau = np.array([d in tau for d in sessions])
    # in this sample every tau traded, so "t-1 = tau" equals "month changes"
    assert all(is_tau[i] == (sessions[i].month != sessions[i + 1].month)
               for i in range(len(sessions) - 1))
    rf_a = rf.to_numpy()

    sig, sims = {}, {}
    for bond in BONDS:
        rb = ret[bond].to_numpy()
        sig[bond] = signals(rs, rb, is_tau)
        for leg in LEGS:
            tgt = targets(leg, *sig[bond], sessions, plan, from_start, from_end)
            sims[(leg, bond)] = simulate(tgt, sessions, rs, rb, rf_a, bond)
            sims[(leg, bond)]["target"] = tgt
    return wide, rf, sims, sig, closed


def main():
    wide, rf, sims, sig, closed = run()
    sessions = wide.index
    dev = (sessions >= DEV_START) & (sessions <= DEV_END)
    idx = sessions[dev]
    years = len(idx) / PPY
    rf_dev = rf[dev]
    assert not rf_dev.isna().any()

    daily = pd.DataFrame(index=idx)
    daily.index.name = "date"
    ex2 = pd.DataFrame(index=idx)
    stats = {}
    for leg, bond in CELLS:
        name = f"{leg}_{bond}"
        s = sims[(leg, bond)]
        daily[f"excess_{name}"] = s["net"][dev] - rf_dev.to_numpy()
        daily[f"net_{name}"] = s["net"][dev]
        ex2[name] = s["net2"][dev] - rf_dev.to_numpy()
    cells = [f"{leg}_{bond}" for leg, bond in CELLS]
    daily["excess_mean"] = daily[[f"excess_{c}" for c in cells]].mean(axis=1)
    daily["net_mean"] = daily[[f"net_{c}" for c in cells]].mean(axis=1)
    for leg, bond in CELLS:
        name = f"{leg}_{bond}"
        daily[f"row_{name}"] = sims[(leg, bond)]["rows"][dev]
    daily["weights_rows"] = daily[[f"row_{c}" for c in cells]].sum(axis=1)

    any_fill = np.zeros(len(sessions), dtype=bool)
    for leg, bond in CELLS:
        name = f"{leg}_{bond}"
        s = sims[(leg, bond)]
        x, x2 = daily[f"excess_{name}"], ex2[name]
        fills = s["fills"][dev]
        any_fill |= s["fills"].astype(bool)
        stats[name] = {
            "sharpe": sharpe(x), "sharpe_2x_cost": sharpe(x2),
            "mean_excess_pa": float(x.mean() * PPY), "vol_pa": float(x.std(ddof=1) * np.sqrt(PPY)),
            "turnover_pa": float(s["turn"][dev].sum() / years),
            "order_days": int(fills.sum()),
            "weights_rows_dated_in_dev": int(s["rows"][dev].sum()),
            "first_fill": str(s["log"][0]["fill"].date()),
            "short_proceeds_interest_not_credited_pa":
                float(s["short_interest"][dev].sum() / years),
        }
    x, x2 = daily["excess_mean"], ex2.mean(axis=1)
    stats["mean"] = {
        "sharpe": sharpe(x), "sharpe_2x_cost": sharpe(x2),
        "mean_excess_pa": float(x.mean() * PPY), "vol_pa": float(x.std(ddof=1) * np.sqrt(PPY)),
        "turnover_pa": float(np.mean([stats[c]["turnover_pa"] for c in cells])),
        "order_days_any_cell": int(any_fill[dev].sum()),
        "order_days_mean_of_cells": float(np.mean([stats[c]["order_days"] for c in cells])),
        "weights_rows_all_cells": int(sum(stats[c]["weights_rows_dated_in_dev"] for c in cells)),
        "short_proceeds_interest_not_credited_pa": float(np.mean(
            [stats[c]["short_proceeds_interest_not_credited_pa"] for c in cells])),
    }
    meta = {"first_day": str(idx[0].date()), "last_day": str(idx[-1].date()), "sessions": len(idx),
            "unplanned_closures_seen": closed}

    checked = hand_check(sims, daily)
    OUT.mkdir(parents=True, exist_ok=True)
    daily.to_csv(OUT / "reimpl_daily.csv", float_format="%.12g")
    (OUT / "reimpl.json").write_text(json.dumps(
        {"meta": meta, "cells": stats, "hand_checked_orders": checked}, indent=2) + "\n")
    print(json.dumps({"meta": meta, "cells": stats, "hand_checked_orders": checked}, indent=2))


# ---------------------------------------------------------------- hand check
#
# Scalar arithmetic on prices typed in from the store; no function of the simulation is used.
# x, y, z = SPY - 0.6 after one step: w(1+rs)/(w(1+rs)+(1-w)(1+rb)) - 0.6.
#
# threshold_IEF
#   07-31: rs = +0.0024189, rb = +0.0091713. All 26 weights are 0.6, so Thr = x = -0.0016123.
#     Order 1 (row 07-31, fill 08-01): A = 0.0016123/0.015 = 0.107489. Book empty, cost
#     0.107489 x (2+5)bp = 0.0000752; net = (1 + 1.68/25200)(1 - cost) - 1 = -0.0000086.
#   08-01: rs = -0.0261074, rb = +0.0041214. d = 0: y0 = -0.0073580 (from 0.6); d > 0:
#     y1 = -0.0089798 (from 0.6+x). Thr = (y0 + 25 y1)/26 = -0.0089174.
#     Order 2 (row 08-01, fill 08-02): A = 0.594496.
#   08-02: rs = -0.0224151, rb = +0.0077231. d = 0 and 0.001 (|x| >= 0.001, so reset on 08-01)
#     start from 0.6: z0 = -0.0073089; the other 24 from 0.6+y1: z1 = -0.0163389.
#     Thr = (2 z0 + 24 z1)/26 = -0.0156443; -Thr/0.015 = 1.043, clipped to 1.
#     Order 3 (row 08-02, fill 08-05): A = 1.
#   Books before the fills: 08-02 (+0.105415, -0.108665), cost 0.0003407, net -0.0035229;
#     08-05 (+0.587717, -0.611967), cost 0.0002765, net -0.0239326.
#
# calendar_TLT (weight reset to 0.6 at the 08-01 close, so Cal = .6Gs/(.6Gs+.4Gb) - .6)
#   08-23: Gs = 1.06556, Gb = 1.03494, Cal > 0. F = 08-26 is tau-4 of August: order 1, SPY -1,
#     TLT +0.5. Cost 1.5 x 2bp = 0.0003; net = (1 + 1.62/25200)(1 - 0.0003) - 1 = -0.0002357.
#   F = 08-27, 08-28: same sign; held SPY -1.0000 then -0.9802, inside the band: no order.
#   08-28: held SPY -0.93637, gap 0.064 > 0.05, Cal = +0.00065: order 2 (fill 08-29), back to
#     (-1, +0.5). Book before fill (-0.933486, +0.485803), cost 0.0000161, net +0.0034786.
#   08-29: Cal = -0.00116: order 3 (fill 08-30), flip to (+1, -0.5). Before (-0.989244,
#     +0.499545), cost 0.0005978, net +0.0063214.
#   F = 09-03, first session: sign(Cal(F-4 = 08-27)) = +1, held = +1: no order.
#   F = 09-04: B = 0, order 4 (row 09-03): close. Before (+1.007844, -0.524350), cost 0.0003064,
#     financing on long above 1 = 0.0000013, net +0.0141860.

HAND = {
    ("threshold", "IEF"): [
        ("2002-07-31", "2002-08-01", 0.107489, 0.0, 0.0, 0.0000752, -0.0000086),
        ("2002-08-01", "2002-08-02", 0.594496, 0.105415, -0.108665, 0.0003407, -0.0035229),
        ("2002-08-02", "2002-08-05", 1.0, 0.587717, -0.611967, 0.0002765, -0.0239326),
    ],
    ("calendar", "TLT"): [
        ("2002-08-23", "2002-08-26", -1.0, 0.0, 0.0, 0.0003, -0.0002357),
        ("2002-08-28", "2002-08-29", -1.0, -0.933486, 0.485803, 0.0000161, 0.0034786),
        ("2002-08-29", "2002-08-30", 1.0, -0.989244, 0.499545, 0.0005978, 0.0063214),
        ("2002-09-03", "2002-09-04", 0.0, 1.007844, -0.524350, 0.0003064, 0.0141860),
    ],
}


def hand_check(sims, daily) -> int:
    count = 0
    for key, orders in HAND.items():
        name = "_".join(key)
        for got, hand in zip(sims[key]["log"], orders, strict=False):
            row, fill, target, b_spy, b_bond, cost, net = hand
            assert (str(got["row"].date()), str(got["fill"].date())) == (row, fill), (name, got)
            for k, v, tol in [("target_spy", target, 1e-6), ("before_spy", b_spy, 1e-6),
                              ("before_bond", b_bond, 1e-6), ("cost", cost, 1e-7),
                              ("net", net, 1e-7)]:
                assert abs(got[k] - v) <= tol, (name, fill, k, float(got[k]), v)
            if pd.Timestamp(fill) in daily.index:
                assert abs(daily.at[pd.Timestamp(fill), f"net_{name}"] - net) <= 1e-7
            count += 1
    return count


if __name__ == "__main__":
    main()
