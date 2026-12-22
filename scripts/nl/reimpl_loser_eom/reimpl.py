"""Independent re-implementation of ``loser_eom``, development period 2005-01-03 to 2018-12-31.

Written from docs/research/next-level/prereg/loser_eom.md (with the universe filters of mom_div,
CLARIFICATIONS C5.1-2, C5.9-13, C11) and the timing and cost formulas of bench/DESIGN.md. Own data
handling and own engine; no developer or bench code is used.

Timing: fill day F = orders fill at the close of F and earn from the next session. Signals use
data through F-1 (the ranking and the weights use data through S, the last session of the previous
month, which lies before F-1).

Run: ``python reimpl.py`` with QUANTDESK_STORE set and PYTHONPATH=scripts/nl/data:.
"""

from __future__ import annotations

import datetime as dt
import os
from fractions import Fraction
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
import yaml

DEV_START = pd.Timestamp("2005-01-03")
DEV_END = pd.Timestamp("2018-12-31")
PANEL_START = pd.Timestamp("2000-01-03")
HERE = Path(__file__).resolve().parent
CORRECTIONS = HERE.parent / "tests_mom_div" / "price_corrections.yaml"  # the one permitted file

CELLS = [(cut, weighting, window)
         for cut in ("decile", "quintile")
         for weighting in ("dv", "eq")
         for window in ("w9_4", "w8_3")]
CUT_DIVISOR = {"decile": 10, "quintile": 5}
BPS_STOCK, BPS_SPY, BORROW, FIN_SPREAD = 5.0, 2.0, 0.005, 0.025
VERSIONS = ("deciding", "frozen_adj")

# Reverse split and spin-off (booked as a dividend) on one day: the factor step is
# split / (1 - D/P), so the split ratio alone is set by hand (public terms of the events).
MIXED_SPLITS = {
    ("JCI", "2007-07-02"): 0.25,     # Tyco 1:4
    ("RIG", "2007-11-27"): 0.6996,   # Transocean / GlobalSantaFe exchange ratio
    ("MSI", "2011-01-04"): 1 / 7,    # Motorola 1:7
    ("EXPE", "2011-12-21"): 0.5,     # Expedia 1:2
    ("TMUS", "2013-05-01"): 0.5,     # MetroPCS 1:2
    ("HLT", "2017-01-04"): 1 / 3,    # Hilton 1:3
}
# Spin-offs the vendor evidently booked into the share count with a ratio that is not a round
# number: the store's volume falls by the whole factor at the event.
VENDOR_SPINOFF_SPLITS = {("ITT", "2011-11-01"), ("MTW", "2016-03-04")}


# ------------------------------------------------------------------------------- calendar
def _easter(y: int) -> dt.date:
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    el = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * el) // 451
    month = (h + el - 7 * m + 114) // 31
    day = (h + el - 7 * m + 114) % 31 + 1
    return dt.date(y, month, day)


def _nth_weekday(y: int, m: int, weekday: int, n: int) -> dt.date:
    first = dt.date(y, m, 1)
    shift = (weekday - first.weekday()) % 7
    return first + dt.timedelta(days=shift + 7 * (n - 1))


def nyse_holidays(y: int) -> set[dt.date]:
    """Regular (planned) NYSE holidays of year ``y``; special closures are not included."""
    out = {_nth_weekday(y, 1, 0, 3), _nth_weekday(y, 2, 0, 3),
           _easter(y) - dt.timedelta(days=2), _nth_weekday(y, 9, 0, 1),
           _nth_weekday(y, 11, 3, 4)}
    last_may = dt.date(y, 5, 31)
    out.add(last_may - dt.timedelta(days=last_may.weekday()))
    new_year = dt.date(y, 1, 1)
    if new_year.weekday() == 6:
        out.add(dt.date(y, 1, 2))
    elif new_year.weekday() != 5:          # Saturday: the NYSE takes no day off
        out.add(new_year)
    fixed = [(7, 4), (12, 25)] + ([(6, 19)] if y >= 2022 else [])
    for month, day in fixed:
        d = dt.date(y, month, day)
        if d.weekday() == 5:
            d -= dt.timedelta(days=1)
        elif d.weekday() == 6:
            d += dt.timedelta(days=1)
        out.add(d)
    return out


def planned_sessions(first_year: int, last_year: int) -> pd.DatetimeIndex:
    days = pd.bdate_range(f"{first_year}-01-01", f"{last_year}-12-31")
    hol = set().union(*(nyse_holidays(y) for y in range(first_year, last_year + 1)))
    return pd.DatetimeIndex([d for d in days if d.date() not in hol])


def window_days(planned: pd.DatetimeIndex, month: pd.Period, window: str):
    """(entry fill day, exit fill day, earning sessions) of ``window`` in ``month``."""
    in_month = np.flatnonzero(planned.to_period("M") == month)
    tau = in_month[-1]
    first, last = (9, 4) if window == "w9_4" else (8, 3)
    if window == "w9_4" and month >= pd.Period("2024-05", "M"):
        first, last = 8, 3                   # settlement shift of the frozen rule
    earn = planned[tau - first: tau - last + 1]
    return planned[tau - first - 1], planned[tau - last], earn


# ------------------------------------------------------------------------------ splits
def split_ratio(step: float) -> float | None:
    """Vendor split ratio behind one step of close_raw/close, or None for a dividend.

    step = f(t-1)/f(t). Dividends give a step a little above 1 and never a round number. A step
    below 1 cannot come from a dividend. Above 1.03, a step that is p/q (q <= 20), or has three or
    four decimals exactly, is a split (real ones and spin-offs the vendor books as splits).
    """
    if step < 0.997:
        return step
    if step < 1.03:
        return None
    frac = float(Fraction(step).limit_denominator(20))
    if abs(step / frac - 1) < 4e-6:
        return frac
    if abs(step / (round(step * 1000) / 1000) - 1) < 1e-6:
        return round(step * 1000) / 1000
    if abs(step / (round(step * 10000) / 10000) - 1) < 4e-7:
        return round(step * 10000) / 10000
    return None


def split_events(close: pd.Series, close_raw: pd.Series, ticker: str,
                 mode: str = "main") -> pd.Series:
    """Split ratios by effective date. ``mode``: main, rule_only (no hand entries), wide (every
    step of 1.2 or more counts as a split too)."""
    f = close_raw / close
    step = (f.shift(1) / f).dropna()
    step = step[(step - 1).abs() > 0.003]
    out = {}
    for day, s in step.items():
        key = (ticker, str(day.date()))
        r = split_ratio(float(s))
        if mode != "rule_only":
            if key in MIXED_SPLITS:
                r = MIXED_SPLITS[key]
            elif key in VENDOR_SPINOFF_SPLITS:
                r = float(s)
        if mode == "wide" and r is None and s >= 1.2:
            r = float(s)
        if r is not None:
            out[day] = r
    return pd.Series(out, dtype=float)


def product_after(index: pd.DatetimeIndex, events: pd.Series) -> pd.Series:
    """Product of the split ratios effective strictly after each date of ``index``."""
    ratio = pd.Series(1.0, index=index)
    ratio.loc[events.index] = events.to_numpy()
    return ratio[::-1].cumprod()[::-1].shift(-1, fill_value=1.0)


# -------------------------------------------------------------------------------- data
def apply_corrections(ticker: str, close: pd.Series, table: list[dict]) -> pd.Series:
    """Corrected adjusted close. Entries dated after the series' end are skipped (they only
    rescale all earlier levels by one constant)."""
    out = close.copy()
    for c in table:
        day = pd.Timestamp(c["date"])
        if c["ticker"] != ticker or day not in out.index:
            continue
        if c["action"] == "drop_row":
            out = out.drop(day)
            continue
        i = out.index.get_loc(day)
        if c["action"] in ("set_return", "neutral"):
            k = out.iloc[i] / (out.iloc[i - 1] * (1 + float(c["value"])))
            out.iloc[:i] = out.iloc[:i] * k
        elif c["action"] == "set_value":
            out.iloc[i] = float(c["value"])
    return out


def load_market():
    import loaders_xasset

    from quantdesk import store

    spy = loaders_xasset.load_etf_panel("adj_close", ["SPY"], str(PANEL_START.date()),
                                        str(DEV_END.date()))["SPY"].dropna()
    sessions = spy.index
    rates = pd.read_csv(store.meta_dir() / "rates.csv", parse_dates=["date"]).set_index("date")
    rate = rates["dtb3"].astype(float).dropna()
    known = rate.reindex(sessions.union(rate.index)).ffill().reindex(sessions)
    days = pd.Series(sessions, index=sessions).diff().dt.days
    rf = (known.shift(1) / 100 * days / 360).fillna(0.0)
    return spy, rf


def members_by_month(months: pd.PeriodIndex, sessions: pd.DatetimeIndex) -> dict:
    import loaders_store_audit as audit

    out = {}
    for m in months:
        s = sessions[sessions.to_period("M") == m - 1][-1]
        out[m] = (s, audit.clean_members_on(s, "sp500", recover=True))
    return out


def load_stocks(tickers: list[str], sessions: pd.DatetimeIndex, split_mode: str,
                corrected: bool) -> dict:
    """Wide frames over ``sessions``. Rows after DEV_END are read from close and close_raw only,
    for the split ratios, and dropped at once."""
    from quantdesk import store

    table = yaml.safe_load(CORRECTIONS.read_text())["corrections"] if corrected else []
    frames = {k: {} for k in ("close", "raw", "dv", "dv_adj", "count")}
    events = {}
    for t in tickers:
        path = store.daily_path(t)
        if not path.exists():
            continue
        full = pd.read_parquet(path, columns=["close", "close_raw"]).astype(float)
        ev = split_events(full["close"], full["close_raw"], t, split_mode)
        after = product_after(full.index, ev)
        keep = full.index <= DEV_END
        px = full[keep]
        after = after[keep]
        events[t] = ev
        del full
        if px.empty:
            continue
        vol = pd.read_parquet(path, columns=["volume"],
                              filters=[("date", "<=", DEV_END)])["volume"].astype(float)
        close = apply_corrections(t, px["close"], table)
        frames["close"][t] = close
        frames["raw"][t] = px["close_raw"]
        frames["dv"][t] = px["close_raw"] * vol / after
        frames["dv_adj"][t] = close * vol
        frames["count"][t] = close.notna().cumsum()
    out = {k: pd.DataFrame(v).reindex(sessions) for k, v in frames.items()}
    out["events"] = events
    out["off_calendar"] = {t: int((~s.index.isin(sessions)).sum())
                           for t, s in frames["close"].items()
                           if (~s.index.isin(sessions)).any()}
    return out


def median60(frame: pd.DataFrame) -> pd.DataFrame:
    """Median of the values present among the last 60 sessions."""
    return frame.rolling(60, min_periods=1).median()


# ------------------------------------------------------------------------------ signal
def rank_losers(close: pd.DataFrame, raw: pd.DataFrame, med: pd.DataFrame,
                count: pd.DataFrame, s: pd.Timestamp, members: list[str]):
    """Eligible names at S, ordered from the worst momentum up (ties by ticker)."""
    i = close.index.get_loc(s)
    names = [t for t in members if t in close.columns]
    p0, p21, p252 = close.iloc[i][names], close.iloc[i - 21][names], close.iloc[i - 252][names]
    ok = (p0.notna() & p21.notna() & p252.notna() & (raw.iloc[i][names] > 5)
          & (med.iloc[i][names] > 20e6) & (count.iloc[i][names] >= 253))
    mom = (p21[ok] / p252[ok] - 1)
    order = sorted(mom.index, key=lambda t: (mom[t], t))
    return order, mom


def entry_weights(order: list[str], cut: str, weighting: str, med_at_s: pd.Series,
                  close_before_fill: pd.Series) -> pd.Series:
    """Positive weights summing to 1 over the losers that have a close at F-1."""
    k = len(order) // CUT_DIVISOR[cut]
    names = [t for t in order[:k] if pd.notna(close_before_fill[t])]
    base = med_at_s[names] if weighting == "dv" else pd.Series(1.0, index=names)
    return base / base.sum()


def build_targets(data: dict, dv_key: str, sessions: pd.DatetimeIndex, months: pd.PeriodIndex,
                  members: dict, planned: pd.DatetimeIndex):
    """Orders per cell: {cell: {fill day: {ticker: weight}}}, plus a monthly info table."""
    close, raw, count = data["close"], data["raw"], data["count"]
    med = median60(data[dv_key])
    orders = {c: {} for c in CELLS}
    info = []
    for m in months:
        s, mem = members[m]
        order, _ = rank_losers(close, raw, med, count, s, mem)
        n = len(order)
        med_s = med.loc[s]
        row = {"month": str(m), "S": s, "members": len(mem),
               "with_price": int(close.reindex(columns=mem).loc[s].notna().sum()),
               "eligible": n, "decile": n // 10, "quintile": n // 5, "no_close_F1": 0}
        for cell in CELLS:
            cut, weighting, window = cell
            entry, exit_, _ = window_days(planned, m, window)
            f1 = close.index[close.index.get_loc(entry) - 1]
            w = entry_weights(order, cut, weighting, med_s, close.loc[f1])
            row["no_close_F1"] += n // CUT_DIVISOR[cut] - len(w)
            book = {t: -float(v) for t, v in w.items()}
            book["SPY"] = 1.0
            orders[cell][entry] = book
            orders[cell][exit_] = {}
        info.append(row)
    return orders, pd.DataFrame(info)


# ------------------------------------------------------------------------------ engine
def run_cell(prices: pd.DataFrame, rf: pd.Series, orders: dict, bps: pd.Series,
             delist: float = 0.0):
    """Daily path of one book. ``prices`` has NaN where there is no close; ``orders`` maps a fill
    day to the full target book. Returns (daily frame from DEV_START, diagnostics)."""
    days = prices.index
    names = list(prices.columns)
    pos = {t: j for j, t in enumerate(names)}
    px = prices.to_numpy()
    filled = prices.ffill().to_numpy()
    ret = np.zeros_like(filled)
    ret[1:] = filled[1:] / filled[:-1] - 1
    ret = np.nan_to_num(ret)
    valid = ~np.isnan(px)
    last = len(days) - 1 - valid[::-1].argmax(axis=0)
    cost_bps = bps.reindex(names).to_numpy() / 1e4
    w = np.zeros(len(names))
    rows, diag = [], {"skipped": [], "delisted": [], "carried": []}
    start = days.searchsorted(DEV_START)
    for i in range(start, len(days)):
        day = days[i]
        r = ret[i]
        gone = np.flatnonzero((w != 0) & (last < i))
        if len(gone):
            r = r.copy()
            r[gone] = delist
            diag["delisted"] += [(day, names[j]) for j in gone]
        diag["carried"] += [(day, names[j])
                            for j in np.flatnonzero((w != 0) & ~valid[i] & (last >= i))]
        rf_t = rf.iloc[i]
        long = w[w > 0].sum()
        short = -w[w < 0].sum()
        gross_pos = float(w @ r)
        cash_income = max(0.0, 1.0 - long) * rf_t
        financing = max(0.0, long - 1.0) * (rf_t + FIN_SPREAD / 252)
        borrow = short * BORROW / 252
        pre = gross_pos + cash_income - financing - borrow
        w = w * (1 + r) / (1 + pre)
        w[gone] = 0.0
        cost = 0.0
        book = orders.get(day)
        if book is not None:
            target = np.zeros(len(names))
            for t, v in book.items():
                target[pos[t]] = v
            blocked = ~valid[i] & (np.abs(target - w) > 0)
            diag["skipped"] += [(day, names[j]) for j in np.flatnonzero(blocked)]
            new = np.where(valid[i], target, w)
            cost = float(np.abs(new - w) @ cost_bps)
            w = new
        rows.append((day, (1 + pre) * (1 - cost) - 1, (1 + pre) * (1 - 2 * cost) - 1,
                     gross_pos + cash_income, cost, borrow, short, long))
    cols = ["date", "net", "net_2x", "gross", "cost", "borrow", "short", "long"]
    return pd.DataFrame(rows, columns=cols).set_index("date"), diag


def run_grid(data: dict, spy: pd.Series, rf: pd.Series, orders: dict, delist: float = 0.0):
    used = sorted({t for book in orders.values() for o in book.values() for t in o} - {"SPY"})
    prices = data["close"][used].copy()
    prices["SPY"] = spy
    bps = pd.Series(BPS_STOCK, index=prices.columns)
    bps["SPY"] = BPS_SPY
    results, diags = {}, {}
    for cell in CELLS:
        results[cell], diags[cell] = run_cell(prices, rf, orders[cell], bps, delist)
    avg = sum(results[c] for c in CELLS) / len(CELLS)
    results["grid_average"] = avg
    return results, diags


# ------------------------------------------------------------------------------- stats
def name_of(cell) -> str:
    return cell if isinstance(cell, str) else "_".join(cell)


def nw_lags(n: int) -> int:
    return int(np.floor(4 * (n / 100) ** (2 / 9)))


def ols_hac(y: np.ndarray, x: np.ndarray):
    model = sm.OLS(y, sm.add_constant(x))
    return model.fit(cov_type="HAC", cov_kwds={"maxlags": nw_lags(len(y))})


def summarise(daily: pd.DataFrame, rf: pd.Series, spy_excess: pd.Series) -> dict:
    r = rf.reindex(daily.index)
    out = {}
    for tag, col in (("", "net"), ("_2x", "net_2x"), ("_gross", "gross")):
        x = daily[col] - r
        out[f"sharpe{tag}"] = x.mean() / x.std(ddof=1) * np.sqrt(252)
        out[f"mean_excess{tag}"] = x.mean() * 252
        out[f"mean_net{tag}"] = daily[col].mean() * 252
    x = daily["net"] - r
    out["vol"] = x.std(ddof=1) * np.sqrt(252)
    for tag, col in (("", "net"), ("_2x", "net_2x")):
        fit = ols_hac((daily[col] - r).to_numpy(), spy_excess.reindex(daily.index).to_numpy())
        out[f"alpha{tag}"] = fit.params[0] * 252
        out[f"alpha_t{tag}"] = fit.tvalues[0]
        out[f"beta{tag}"] = fit.params[1]
    curve = (1 + daily["net"]).cumprod()
    out["max_dd"] = (curve / curve.cummax().clip(lower=1.0) - 1).min()
    out["total"] = curve.iloc[-1] - 1
    out["cost_year"] = daily["cost"].mean() * 252
    return out


# --------------------------------------------------------------------------- falsifier 3
def basket_returns(prices: pd.DataFrame, weights: pd.Series, days: pd.DatetimeIndex,
                   drift: bool) -> pd.Series:
    """Daily return of the loser basket on ``days`` (one month). drift=True: bought with
    ``weights`` at the close of S, the session before ``days``, and held. drift=False: weights
    reset every day. The anchor is S, never a later close: share numbers fixed at the entry price
    and carried back would use a later price to weight earlier days."""
    i = prices.index.get_loc(days[0]) - 1
    block = prices[weights.index].iloc[i: i + len(days) + 1]
    if drift:
        shares = weights / block.iloc[0]
        value = block.mul(shares, axis=1).sum(axis=1)
        return (value / value.shift(1) - 1).iloc[1:]
    return (block / block.shift(1) - 1).iloc[1:].mul(weights, axis=1).sum(axis=1)


def falsifier3(data: dict, spy: pd.Series, orders: dict, months: pd.PeriodIndex,
               planned: pd.DatetimeIndex, window: str, drift: bool) -> dict:
    """Losers minus SPY (gross), mean of the four cells: window days against the other days."""
    prices = data["close"].ffill()
    sessions = spy.index
    spy_r = spy.pct_change()
    cells = [c for c in CELLS if c[2] == window]
    parts = []
    for m in months:
        entry, _, earn = window_days(planned, m, window)
        days = sessions[sessions.to_period("M") == m]
        cols = {}
        for c in cells:
            w = -pd.Series({t: v for t, v in orders[c][entry].items() if t != "SPY"})
            cols[name_of(c)] = basket_returns(prices, w, days, drift) - spy_r[days]
        frame = pd.DataFrame(cols)
        frame["in_window"] = days.isin(earn)
        parts.append(frame)
    x = pd.concat(parts)
    flag = x.pop("in_window").to_numpy()
    mean4 = x.mean(axis=1)
    fit = ols_hac(mean4.to_numpy(), flag.astype(float))
    a, b = mean4[flag], mean4[~flag]
    welch = (a.mean() - b.mean()) / np.sqrt(a.var() / len(a) + b.var() / len(b))
    return {"window_mean_bp": a.mean() * 1e4, "other_mean_bp": b.mean() * 1e4,
            "diff_bp": (a.mean() - b.mean()) * 1e4, "t_nw": fit.tvalues[1], "t_welch": welch,
            "n_window": len(a), "n_other": len(b),
            "cells_diff_bp": {k: (x.loc[flag, k].mean() - x.loc[~flag, k].mean()) * 1e4
                              for k in x.columns}}


# -------------------------------------------------------------------------------- main
def targets_frame(version: str, orders: dict) -> pd.DataFrame:
    rows = []
    for cell, book in orders.items():
        held: list[str] = []
        for day in sorted(book):
            o = book[day]
            if o:
                rows += [(version, name_of(cell), day, t, w) for t, w in o.items()]
                held = list(o)
            else:
                rows += [(version, name_of(cell), day, t, 0.0) for t in held]
    return pd.DataFrame(rows, columns=["version", "cell", "fill_date", "ticker", "weight"])


def main() -> None:
    pd.set_option("display.width", 250)
    spy, rf = load_market()
    sessions = spy.index
    planned = planned_sessions(2000, 2019)
    cal = planned[(planned >= PANEL_START) & (planned <= DEV_END)]
    print("planned but no SPY row:", [str(d.date()) for d in cal.difference(sessions)])
    print("SPY row but not planned:", [str(d.date()) for d in sessions.difference(cal)])
    months = pd.period_range("2005-01", "2018-12", freq="M")
    members = members_by_month(months, sessions)
    tickers = sorted(set().union(*(m for _, m in members.values())))
    spy_excess = spy.pct_change() - rf

    def prepare(split_mode="main", corrected=True):
        return load_stocks(tickers, sessions, split_mode, corrected)

    data = prepare()
    print("member tickers:", len(tickers), "with a file:", data["close"].shape[1],
          "rows off the SPY calendar:", data["off_calendar"])
    out_dir = Path(os.environ["QUANTDESK_STORE"]) / "ext" / "_reimpl" / "loser_eom"
    out_dir.mkdir(parents=True, exist_ok=True)
    daily_out = pd.DataFrame({"rf": rf[sessions >= DEV_START],
                              "spy_excess": spy_excess[sessions >= DEV_START]})
    targets_out, tables, keep = [], {}, {}
    for version, dv_key in zip(VERSIONS, ("dv", "dv_adj"), strict=True):
        orders, info = build_targets(data, dv_key, sessions, months, members, planned)
        results, diags = run_grid(data, spy, rf, orders)
        table = {name_of(c): summarise(d, rf, spy_excess) for c, d in results.items()}
        tables[version] = pd.DataFrame(table).T
        keep[version] = (orders, info, results, diags)
        for c, d in results.items():
            for col in ("net", "net_2x"):
                daily_out[f"{version}__{name_of(c)}__{col}"] = d[col]
            daily_out[f"{version}__{name_of(c)}__excess"] = d["net"] - rf.reindex(d.index)
        targets_out.append(targets_frame(version, orders))
        print(f"\n================ {version} ================")
        print(tables[version].round(4).to_string())
        for window in ("w9_4", "w8_3"):
            for drift in (True, False):
                print("falsifier3", window, "held from S" if drift else "daily reset",
                      falsifier3(data, spy, orders, months, planned, window, drift))
        by_year = info.assign(year=info["month"].str[:4]).groupby("year")[
            ["members", "with_price", "eligible", "decile", "quintile"]].mean()
        print(by_year.round(1).to_string())
        print("losers without a close at F-1 (sum over cells):", int(info["no_close_F1"].sum()))
        for key in ("skipped", "delisted", "carried"):
            items = sorted({x for d in diags.values() for x in d[key]})
            print(key, len(items), items[:20])

    daily_out.to_parquet(out_dir / "daily.parquet")
    pd.concat(targets_out, ignore_index=True).to_parquet(out_dir / "targets.parquet", index=False)
    print("\nsaved to", out_dir)

    print("\n================ checks (not headline) ================")
    checks = {
        "split_rule_only": dict(split_mode="rule_only"),
        "split_wide": dict(split_mode="wide"),
        "no_corrections": dict(corrected=False),
    }
    base = keep["deciding"]
    for label, kw in checks.items():
        d2 = prepare(**kw)
        orders, info = build_targets(d2, "dv", sessions, months, members, planned)
        results, _ = run_grid(d2, spy, rf, orders)
        s = summarise(results["grid_average"], rf, spy_excess)
        diff = results["grid_average"]["net"] - base[2]["grid_average"]["net"]
        print(label, {k: round(float(s[k]), 4) for k in
                      ("sharpe", "sharpe_2x", "mean_net", "alpha", "alpha_t")},
              "max abs daily diff", float(diff.abs().max()),
              "mean eligible", round(float(info["eligible"].mean()), 2))
    results, _ = run_grid(data, spy, rf, base[0], delist=-0.30)
    s = summarise(results["grid_average"], rf, spy_excess)
    print("delisting_-30%", {k: round(float(s[k]), 4) for k in ("sharpe", "sharpe_2x", "alpha_t")})


if __name__ == "__main__":
    main()
