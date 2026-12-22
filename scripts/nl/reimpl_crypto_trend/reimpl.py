"""Independent re-implementation of ``crypto_trend`` (team T4, worker 3).

Written from ``prereg/crypto_trend.md``, the conventions of ``prereg/README.md``, the
clarifications C4 (2, 10 to 13) and C10, and ``data/crypto.md`` alone. No bench, no engine.
Development period only (2015-01-01 to 2022-12-31); the data are cut right after loading.

Timing: row d = the UTC day that has ended. Decision with closes through d, fill at the close of
d+1, the position earns from d+2.

Where the text leaves something open (the reading used here; see ``MODES`` for reading 1):

1. Row content: a row carries the full target book (README), so on an order day both coins that
   traded that day go to target. Alternatives ``coin`` and ``drift_rows`` are computed as checks.
2. Exit and entry condition true on one day: state 0 (one state change a day, re-entry from the
   next day).
3. "State changes": the state of day d differs from that of d-1. Only a trade of non-zero size is
   an order.
4. An order whose fill day has no trade for the coin lapses; it is decided again on the next
   traded day. The state machine runs on carried closes too.
5. Channel states start when n closes of the warm-up exist. Positions are built during the warm-up
   as soon as a coin is usable; results count from 2015-01-01.
6. Returns start inside the warm-up (no return on its first day).
7. ETH: all Bitstamp days from 2017-08-16, each cell with its own need of n closes and 90 returns.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

COINS = ("BTC", "ETH")
CELLS = (5, 10, 20, 30, 60, 90, 150, 250, 360)
DEV_START = pd.Timestamp("2015-01-01")
DEV_END = pd.Timestamp("2022-12-31")
WARMUP_DAYS = 451
VOL_N = 90
TARGET_VOL = 0.25
HALF = 0.5
BAND = 0.2
COST = 0.00275
SPREAD = 0.025
PPY = 365
MODES = ("full", "coin", "drift_rows")
EPS = 1e-12

ROOT = Path(__file__).resolve().parents[3]
OUT = Path("data/store/nl_reimpl/crypto_trend")


# ------------------------------------------------------------------------------ data
def to_calendar(series: dict[str, pd.Series], end: pd.Timestamp
                ) -> tuple[pd.DataFrame, pd.DataFrame]:
    """All UTC days from the first BTC day: carried closes and a flag for days with a trade."""
    cal = pd.date_range(series["BTC"].index[0], end, freq="D")
    raw = pd.DataFrame({c: series[c].reindex(cal) for c in COINS}, index=cal)
    return raw.ffill(), raw.notna()


def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.Series]:
    sys.path.insert(0, str(ROOT / "scripts" / "nl" / "data"))
    sys.path.insert(0, str(ROOT))
    from loaders_crypto import load_crypto_daily

    from quantdesk.store import read_rates

    series = {}
    for coin in COINS:
        s = load_crypto_daily(coin, "bitstamp").loc[:DEV_END, "close"]
        if coin == "BTC":
            s = s.loc[DEV_START - pd.Timedelta(days=WARMUP_DAYS):]
        series[coin] = s
    close, traded = to_calendar(series, DEV_END)
    rates = read_rates().loc[:DEV_END]
    return close, traded, rates


def rf_daily(rates: pd.Series, index: pd.DatetimeIndex) -> pd.Series:
    """One calendar day of interest (actual/360) at the last rate dated on or before d-1."""
    r = rates.dropna().sort_index()
    pos = r.index.searchsorted(index - pd.Timedelta(days=1), side="right") - 1
    val = np.where(pos >= 0, r.to_numpy("float64")[np.clip(pos, 0, None)], 0.0)
    return pd.Series(val / 100.0 / 360.0, index=index, name="rf")


# ------------------------------------------------------------------------------ signal
def channel_state(close: np.ndarray, n: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Donchian state with a mid-channel trailing stop.

    Returns state (0/1), the stop that applies on the NEXT day (NaN when out) and a flag for days
    on which the exit and the entry condition were both true. ``close`` may start with NaN.
    """
    s = pd.Series(close)
    up = s.rolling(n, min_periods=n).max().to_numpy()
    down = s.rolling(n, min_periods=n).min().to_numpy()
    mid = (up + down) / 2.0
    state = np.zeros(len(close), dtype=int)
    stops = np.full(len(close), np.nan)
    both = np.zeros(len(close), dtype=bool)
    on, stop = 0, np.nan
    for t in range(len(close)):
        if np.isnan(up[t]):
            continue
        if on:
            # ``stop`` holds stop(t), which does not yet include Mid(t)
            if close[t] <= stop:
                on = 0
                both[t] = close[t] >= up[t]
                stop = np.nan
            else:
                stop = max(stop, mid[t])
        elif close[t] >= up[t]:
            on, stop = 1, mid[t]
        state[t] = on
        stops[t] = stop
    return state, stops, both


def volatility(close: pd.Series, n: int = VOL_N) -> pd.Series:
    ret = close / close.shift(1) - 1.0
    return ret.rolling(n, min_periods=n).std(ddof=1) * np.sqrt(PPY)


def signal(close: pd.DataFrame, n: int, trend: bool, need_n: bool, vol_n: int = VOL_N
           ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Target weight and state per day and coin, plus the both-conditions flag.

    ``trend=False`` is the benchmark (state always 1). ``need_n``: a coin is usable only with n
    closes (always so for the trend cells; for the benchmark this is the extra of C10.3).
    """
    target = np.zeros(close.shape)
    state = np.zeros(close.shape, dtype=int)
    both = np.zeros(close.shape, dtype=bool)
    for j, coin in enumerate(close.columns):
        c = close[coin]
        if trend:
            state[:, j], _, both[:, j] = channel_state(c.to_numpy("float64"), n)
        else:
            state[:, j] = c.notna().to_numpy().astype(int)
        v = volatility(c, vol_n).to_numpy()
        usable = ~np.isnan(v)
        if need_n:
            usable &= c.notna().cumsum().to_numpy() >= n
        with np.errstate(divide="ignore", invalid="ignore"):
            size = np.minimum(TARGET_VOL / v, 1.0)
        target[:, j] = np.where(usable, HALF * state[:, j] * size, 0.0)
    return target, state, both


# ------------------------------------------------------------------------------ account
@dataclass
class Run:
    net: pd.Series          # daily return after cost
    pre: pd.Series          # daily return before cost
    turnover: pd.Series     # sum |target - drifted| of the fill on that day
    weights: pd.DataFrame   # account weights at the close, after the fill
    rows: pd.DataFrame      # one row per decision day with an order; NaN = coin not in the row
    triggers: pd.DataFrame  # same index: which coin's own condition fired
    lapsed: list            # (fill date, coin) of orders that found no trade


def simulate(index: pd.DatetimeIndex, returns: np.ndarray, traded: np.ndarray, rf: np.ndarray,
             target: np.ndarray, state: np.ndarray, mode: str = "full") -> Run:
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    n_days, k = target.shape
    w = np.zeros(k)          # the account
    book = np.zeros(k)       # the signal's own drift: no cost, no T-bill
    pending = None
    net, pre, turn = np.zeros(n_days), np.zeros(n_days), np.zeros(n_days)
    weights = np.zeros((n_days, k))
    rows, trig_rows, dates, lapsed = [], [], [], []
    prev_state = np.zeros(k, dtype=int)
    for t in range(n_days):
        r = np.nan_to_num(returns[t])
        cash = 1.0 - w.sum()
        pre[t] = (w @ r + max(cash, 0.0) * rf[t]
                  - max(-cash, 0.0) * (rf[t] + SPREAD / PPY))
        w = w * (1.0 + r) / (1.0 + pre[t])
        book = book * (1.0 + r) / (1.0 + book @ r)
        if pending is not None:
            mask, val = pending
            fill = mask & traded[t]
            for j in np.flatnonzero(mask & ~traded[t]):
                if abs(val[j] - book[j]) > EPS:
                    lapsed.append((index[t], j))
            new = np.where(fill, val, w)
            turn[t] = np.abs(new - w).sum()
            w = new
            book = np.where(fill, val, book)
            pending = None
        net[t] = (1.0 + pre[t]) * (1.0 - COST * turn[t]) - 1.0
        weights[t] = w
        # decision at the close of day t
        tg = target[t]
        diff = np.abs(tg - book)
        trig = traded[t] & (diff > EPS) & ((state[t] != prev_state) | (diff > BAND * tg))
        prev_state = state[t]
        if trig.any():
            if mode == "full":
                mask, val = traded[t].copy(), tg.copy()
            elif mode == "coin":
                mask, val = trig.copy(), tg.copy()
            else:
                mask, val = traded[t].copy(), np.where(trig, tg, book)
            pending = (mask, val)
            rows.append(np.where(mask, val, np.nan))
            trig_rows.append(trig.copy())
            dates.append(index[t])
    idx = pd.DatetimeIndex(dates)
    return Run(
        net=pd.Series(net, index=index),
        pre=pd.Series(pre, index=index),
        turnover=pd.Series(turn, index=index),
        weights=pd.DataFrame(weights, index=index, columns=list(COINS)[:k]),
        rows=pd.DataFrame(np.array(rows).reshape(-1, k), index=idx, columns=list(COINS)[:k]),
        triggers=pd.DataFrame(np.array(trig_rows, dtype=bool).reshape(-1, k), index=idx,
                              columns=list(COINS)[:k]),
        lapsed=lapsed,
    )


def run_cell(close: pd.DataFrame, traded: pd.DataFrame, rf: pd.Series, n: int, trend: bool = True,
             need_n: bool = True, mode: str = "full", vol_n: int = VOL_N) -> Run:
    ret = (close / close.shift(1) - 1.0).to_numpy("float64")
    target, state, _ = signal(close, n, trend, need_n, vol_n)
    return simulate(close.index, ret, traded.to_numpy(bool), rf.to_numpy("float64"), target,
                    state, mode)


def run_all(close: pd.DataFrame, traded: pd.DataFrame, rf: pd.Series, mode: str = "full"
            ) -> dict[str, Run]:
    runs = {f"cell_{n}": run_cell(close, traded, rf, n, mode=mode) for n in CELLS}
    runs["benchmark"] = run_cell(close, traded, rf, 1, trend=False, need_n=False, mode=mode)
    for n in CELLS:
        runs[f"extra_{n}"] = run_cell(close, traded, rf, n, trend=False, mode=mode)
    return runs


def net_table(runs: dict[str, Run]) -> pd.DataFrame:
    cells = [f"cell_{n}" for n in CELLS]
    extras = [f"extra_{n}" for n in CELLS]
    net = pd.DataFrame({k: v.net for k, v in runs.items()})
    net["average"] = net[cells].mean(axis=1)
    net["extra"] = net[extras].mean(axis=1)
    return net[cells + ["average", "benchmark", "extra"] + extras]


# ------------------------------------------------------------------------------ report
def sharpe(x: pd.Series) -> float:
    return float(x.mean() / x.std(ddof=1) * np.sqrt(PPY))


def in_period(x):
    return x.loc[DEV_START:DEV_END]


def cell_stats(run: Run) -> dict:
    turn = in_period(run.turnover)
    w = in_period(run.weights)
    # rows of the period: by the date of the fill (d+1)
    fill_dates = run.rows.index + pd.Timedelta(days=1)
    sel = (fill_dates >= DEV_START) & (fill_dates <= DEV_END)
    filled = sel & np.asarray(turn.reindex(fill_dates).fillna(0.0) > EPS)
    trig = run.triggers[filled]
    return {
        "turnover_per_year": float(turn.sum() / (len(turn) / PPY)),
        "order_days": int(filled.sum()),
        "coin_orders": {c: int(trig[c].sum()) for c in trig.columns},
        "mean_invested": float(w.sum(axis=1).mean()),
        "days_above_100pct": int((w.sum(axis=1) > 1.0).sum()),
        "lapsed_orders": int(sum(DEV_START <= d <= DEV_END for d, _ in run.lapsed)),
    }


def main() -> None:
    close, traded, rates = load_data()
    assert close.index.max() <= DEV_END and rates.index.max() <= DEV_END
    rf = rf_daily(rates, close.index)
    from quantdesk.strategies.momentum_rotation import tbill_daily
    other = tbill_daily(rates.dropna(), close.index)
    rf_gap = float((in_period(rf) - in_period(other)).abs().max())

    tables, stats = {}, {}
    for mode in MODES:
        runs = run_all(close, traded, rf, mode)
        tables[mode] = in_period(net_table(runs))
        stats[mode] = {k: cell_stats(v) for k, v in runs.items()}
        if mode == "full":
            rows = pd.concat(
                {k: v.rows.join(v.triggers.add_suffix("_trigger")) for k, v in runs.items()},
                names=["run", "date"])

    net = tables["full"]
    excess = net.sub(in_period(rf), axis=0)
    net.index.name = excess.index.name = "date"
    OUT.mkdir(parents=True, exist_ok=True)
    net.to_parquet(OUT / "net.parquet")
    excess.to_parquet(OUT / "excess.parquet")
    rows.to_parquet(OUT / "rows.parquet")
    for mode in MODES[1:]:
        tables[mode].to_parquet(OUT / f"net_reading_{mode}.parquet")

    both = {}
    for n in CELLS:
        flag = signal(close, n, True, True)[2]
        both[n] = int(in_period(pd.DataFrame(flag, index=close.index)).to_numpy().sum())

    out = {
        "period": [str(net.index[0].date()), str(net.index[-1].date()), len(net)],
        "warmup_first_day": str(close.index[0].date()),
        "carried_days_in_period": {c: int((~in_period(traded[c]) & in_period(close[c]).notna()
                                           ).sum()) for c in COINS},
        "max_abs_rf_gap_to_tbill_daily": rf_gap,
        "exit_and_entry_same_day": both,
        "modes": {},
    }
    for mode in MODES:
        ex = tables[mode].sub(in_period(rf), axis=0)
        keys = [f"cell_{n}" for n in CELLS] + ["average", "benchmark", "extra"]
        out["modes"][mode] = {
            "excess_sharpe": {k: round(sharpe(ex[k]), 4) for k in keys},
            "corr_with_full": {k: round(float(ex[k].corr(excess[k])), 5)
                               for k in ("average", "benchmark", "extra")},
            "stats": stats[mode],
        }
    out["mean_excess_pa"] = {k: round(float(excess[k].mean() * PPY), 4)
                             for k in ("average", "benchmark", "extra")}
    out["vol_pa"] = {k: round(float(excess[k].std(ddof=1) * np.sqrt(PPY)), 4)
                     for k in ("average", "benchmark", "extra")}
    out["max_drawdown_net"] = {}
    for k in ("average", "benchmark", "extra"):
        eq = np.concatenate([[1.0], (1.0 + net[k]).cumprod().to_numpy()])
        out["max_drawdown_net"][k] = round(float((eq / np.maximum.accumulate(eq) - 1).min()), 4)
    (OUT / "summary.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
