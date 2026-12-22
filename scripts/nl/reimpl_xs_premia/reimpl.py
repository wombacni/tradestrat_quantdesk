"""Blind re-implementation of ``xs_premia``, ETF form, development period, from the text alone.

Sources: ``docs/research/next-level/prereg/xs_premia.md``, ``prereg/README.md``, the fill-day
paragraph of ``xa_trend.md`` and clarifications C7. No bench or quantdesk engine is used; only
the data loader, ``read_rates`` and ``tbill_daily``. Nothing after 2018-12-31 is ever loaded into
the computation.

Index convention: ``i`` is the row of session F-1 (the last one a signal may see), so session F-k
is row ``i - (k - 1)``.
"""

from __future__ import annotations

import sys
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata

ROOT = Path(__file__).resolve().parents[3]
OUT = Path("data/store/nl_reimpl/xs_premia")

BUCKETS: dict[str, list[str]] = {
    "country": "SPY EWJ EWG EWU EWQ EWL EWI EWP EWN EWD EWA EWC EWH EWS EWY EWT EWZ EWW "
               "EZA".split(),
    "sector": "XLB XLE XLF XLI XLK XLP XLU XLV XLY".split(),
    "bond": "IEF TLT TIP LQD HYG EMB BWX".split(),
    "commodity": "GLD SLV DBB DBE DBA".split(),
}
SIGNALS: dict[str, tuple[str, ...]] = {
    "country": ("mom", "value", "yield"),
    "sector": ("mom", "value", "yield"),
    "bond": ("mom", "yield"),
    "commodity": ("mom",),
}
TICKERS = [t for names in BUCKETS.values() for t in names]

DEV_START = pd.Timestamp("2009-01-02")
DEV_END = pd.Timestamp("2018-12-31")
MIN_RETURNS = 253
VALUE_RETURNS = 1282
MIN_AVAILABLE = 8
MIN_MEMBERS = 3
FILL_SESSIONS = (1, 6, 11, 16)
COST = 5e-4
BORROW = 0.005

CELLS = [
    (mom, vol, sig)
    for mom, vol, sig in product(("m12", "blend"), ("sd_63", "sd_252"),
                                 ("with_yield", "without_yield"))
]


def cell_name(cell: tuple[str, str, str]) -> str:
    return "__".join(cell)


@dataclass
class Panel:
    dates: pd.DatetimeIndex
    tickers: list[str]
    tr: np.ndarray    # total-return price
    p: np.ndarray     # split-adjusted price without distributions
    div: np.ndarray   # cash distribution on its ex-date, 0 else
    ret: np.ndarray   # daily total return, NaN before the second close
    nret: np.ndarray  # returns available through each row, -1 before the first close


def make_panel(adj: pd.DataFrame, close: pd.DataFrame, div: pd.DataFrame,
               tickers: list[str]) -> Panel:
    """``adj``, ``close``, ``div``: wide frames already on the session calendar."""
    tr = adj[tickers].to_numpy(dtype=float)
    p = close[tickers].to_numpy(dtype=float)
    d = div[tickers].fillna(0.0).to_numpy(dtype=float)
    ret = np.full_like(tr, np.nan)
    ret[1:] = tr[1:] / tr[:-1] - 1.0
    nret = np.full(tr.shape, -1, dtype=int)
    for j in range(tr.shape[1]):
        have = np.flatnonzero(np.isfinite(tr[:, j]))
        if have.size == 0:
            continue
        first = have[0]
        if have.size != len(tr) - first or not np.isfinite(p[first:, j]).all():
            raise ValueError(f"gap in the prices of {tickers[j]}: the text gives no rule")
        nret[first:, j] = np.arange(len(tr) - first)
    return Panel(adj.index, list(tickers), tr, p, d, ret, nret)


# ------------------------------------------------------------------------------ signals
def q_scores(x: np.ndarray) -> np.ndarray:
    """q = 2 (rank - 1)/(n - 1) - 1 over the finite entries (ties averaged); n < 2 = missing."""
    out = np.full(len(x), np.nan)
    ok = np.isfinite(x)
    n = int(ok.sum())
    if n >= 2:
        out[ok] = 2.0 * (rankdata(x[ok]) - 1.0) / (n - 1.0) - 1.0
    return out


def past_return(price: np.ndarray, i: int, k_new: int, k_old: int,
                cols: np.ndarray, ok: np.ndarray) -> np.ndarray:
    """price(F-k_new)/price(F-k_old) - 1 for the columns where ``ok``, NaN elsewhere."""
    out = np.full(len(cols), np.nan)
    c = cols[ok]
    out[ok] = price[i - (k_new - 1), c] / price[i - (k_old - 1), c] - 1.0
    return out


def momentum_signal(pan: Panel, i: int, cols: np.ndarray, kind: str) -> np.ndarray:
    """The value that is ranked: the 12-1 return, or the mean of three return ranks."""
    ok = pan.nret[i, cols] >= MIN_RETURNS
    if kind == "m12":
        return past_return(pan.tr, i, 22, 253, cols, ok)
    ranks = np.full((3, len(cols)), np.nan)
    for row, k in enumerate((64, 127, 253)):
        r = past_return(pan.tr, i, 22, k, cols, ok)
        ranks[row, ok] = rankdata(r[ok])
    return ranks.mean(axis=0)


def value_signal(pan: Panel, i: int, cols: np.ndarray) -> np.ndarray:
    ok = pan.nret[i, cols] >= VALUE_RETURNS
    return -past_return(pan.p, i, 22, 1282, cols, ok)


def yield_signal(pan: Panel, i: int, cols: np.ndarray) -> np.ndarray:
    """Distributions with ex-date in the 252 sessions through F-1, over P(F-1)."""
    ok = pan.nret[i, cols] >= MIN_RETURNS
    out = np.full(len(cols), np.nan)
    c = cols[ok]
    out[ok] = pan.div[i - 251:i + 1][:, c].sum(axis=0) / pan.p[i, c]
    return out


def composite(pan: Panel, i: int, cols: np.ndarray, signals: tuple[str, ...],
              momentum: str) -> np.ndarray:
    """z = mean of the available q of each name; NaN for a name without any signal."""
    qs = []
    for s in signals:
        if s == "mom":
            x = momentum_signal(pan, i, cols, momentum)
        elif s == "value":
            x = value_signal(pan, i, cols)
        else:
            x = yield_signal(pan, i, cols)
        qs.append(q_scores(x))
    q = np.vstack(qs)
    count = np.isfinite(q).sum(axis=0)
    z = np.full(len(cols), np.nan)
    z[count > 0] = np.nansum(q[:, count > 0], axis=0) / count[count > 0]
    return z


# ------------------------------------------------------------------------------ weights
def neutral_u(z: np.ndarray, s: np.ndarray) -> np.ndarray:
    """u = (z - k)/s with k = sum(z/s)/sum(1/s), so that u sums to zero."""
    k = np.sum(z / s) / np.sum(1.0 / s)
    return (z - k) / s


def tranche_target(pan: Panel, i: int, cell: tuple[str, str, str],
                   buckets: dict[str, list[str]] = BUCKETS) -> np.ndarray:
    """Target book of one tranche from data through row ``i``; columns in ``pan.tickers``."""
    momentum, vol, sigset = cell
    n_vol = {"sd_63": 63, "sd_252": 252}[vol]
    col_of = {t: j for j, t in enumerate(pan.tickers)}
    w = np.zeros(len(pan.tickers))
    for name, members in buckets.items():
        cols = np.array([col_of[t] for t in members])
        cols = cols[pan.nret[i, cols] >= MIN_RETURNS]
        if cols.size == 0:
            continue
        signals = SIGNALS[name]
        if sigset == "without_yield":
            signals = tuple(s for s in signals if s != "yield")
        z = composite(pan, i, cols, signals, momentum)
        have = np.isfinite(z)
        if have.sum() < MIN_MEMBERS:
            continue
        cols, z = cols[have], z[have]
        if np.ptp(z) < 1e-12:  # all scores equal: u is zero, no rounding noise may be scaled up
            continue
        s = pan.ret[i - n_vol + 1:i + 1][:, cols].std(axis=0, ddof=1)
        u = neutral_u(z, s)
        cov = np.cov(pan.ret[i - 251:i + 1][:, cols], rowvar=False, ddof=1)
        bucket_vol = float(np.sqrt(u @ cov @ u))
        w[cols] = u / bucket_vol
    gross = np.abs(w).sum()
    return w / gross if gross > 0 else w


# ------------------------------------------------------------------------------ calendar
def session_numbers(dates: pd.DatetimeIndex) -> np.ndarray:
    """1, 2, 3 ... within each calendar month."""
    s = pd.Series(1, index=dates)
    return s.groupby([dates.year, dates.month]).cumsum().to_numpy()


@dataclass
class Order:
    fill: int            # row of the fill day F; data through row fill - 1
    target: np.ndarray   # full book: mean of the four latest tranche targets


def order_rows(dates: pd.DatetimeIndex, available: Callable[[int], int],
               target: Callable[[int], np.ndarray]) -> list[Order]:
    """``available(i)`` = instruments usable with data through row i, ``target(i)`` = tranche."""
    numbers = session_numbers(dates)
    latest: deque[np.ndarray] = deque(maxlen=4)
    out: list[Order] = []
    for f in range(1, len(dates)):
        if numbers[f] not in FILL_SESSIONS:
            continue
        i = f - 1
        if not latest:
            if available(i) < MIN_AVAILABLE:
                continue
            latest.extend([target(i)] * 4)
        else:
            latest.append(target(i))
        out.append(Order(f, np.mean(np.vstack(latest), axis=0)))
    return out


def cell_orders(pan: Panel, cell: tuple[str, str, str]) -> list[Order]:
    return order_rows(pan.dates,
                      lambda i: int((pan.nret[i] >= MIN_RETURNS).sum()),
                      lambda i: tranche_target(pan, i, cell))


# ------------------------------------------------------------------------------ account
def simulate(ret: np.ndarray, rf: np.ndarray, orders: list[Order]) -> dict[str, np.ndarray]:
    """One account. Weights of row t-1 earn on t; a fill at the close of t is costed on t."""
    n_days, n = ret.shape
    at = {o.fill: o.target for o in orders}
    w = np.zeros(n)
    net, turn = np.zeros(n_days), np.zeros(n_days)
    longs, shorts = np.zeros(n_days), np.zeros(n_days)
    for t in range(n_days):
        r = np.nan_to_num(ret[t], nan=0.0)
        long_, short = w[w > 0].sum(), -w[w < 0].sum()
        pre = float(w @ r) + max(0.0, 1.0 - long_) * rf[t] - short * BORROW / 252.0
        drifted = w * (1.0 + r) / (1.0 + pre)
        longs[t], shorts[t] = long_, short
        if t in at:
            turn[t] = np.abs(at[t] - drifted).sum()
            net[t] = (1.0 + pre) * (1.0 - COST * turn[t]) - 1.0
            w = at[t].copy()
        else:
            net[t] = pre
            w = drifted
    return {"net": net, "turnover": turn, "long": longs, "short": shorts}


def stats(net: pd.Series, rf: pd.Series) -> dict[str, float]:
    ex = net - rf
    return {
        "sharpe_excess": float(ex.mean() / ex.std(ddof=1) * np.sqrt(252)),
        "mean_net": float(net.mean() * 252),
        "mean_excess": float(ex.mean() * 252),
        "vol_excess": float(ex.std(ddof=1) * np.sqrt(252)),
    }


# ------------------------------------------------------------------------------ data
def load() -> tuple[Panel, pd.Series]:
    """Everything through DEV_END and nothing after it; the calendar is SPY's dates."""
    sys.path[:0] = [str(ROOT), str(ROOT / "scripts/nl/data")]
    from loaders_xasset import load_etf_panel

    from quantdesk.store import read_rates
    from quantdesk.strategies.momentum_rotation import tbill_daily

    end = str(DEV_END.date())
    adj, close, div = (load_etf_panel(f, TICKERS, end=end)
                       for f in ("adj_close", "close", "dividend"))
    cal = adj["SPY"].dropna().index
    assert cal.max() <= DEV_END
    pan = make_panel(adj.reindex(cal), close.reindex(cal), div.reindex(cal), TICKERS)
    rates = read_rates()
    rates = rates[rates.index <= DEV_END]
    return pan, tbill_daily(rates, cal)


def order_frame(pan: Panel, orders: list[Order]) -> pd.DataFrame:
    """Rows dated d = F-1, with the fill date and the target weight of every ticker."""
    df = pd.DataFrame(np.vstack([o.target for o in orders]), columns=pan.tickers,
                      index=pd.DatetimeIndex([pan.dates[o.fill - 1] for o in orders], name="date"))
    df.insert(0, "fill_date", [pan.dates[o.fill] for o in orders])
    return df


def main() -> None:
    pan, rf = load()
    OUT.mkdir(parents=True, exist_ok=True)
    dev = (pan.dates >= DEV_START) & (pan.dates <= DEV_END)
    dates = pan.dates[dev]
    rf_dev = rf[dev]
    years = len(dates) / 252.0
    nets: dict[str, pd.Series] = {}
    table = {}
    for cell in CELLS:
        name = cell_name(cell)
        orders = cell_orders(pan, cell)
        order_frame(pan, orders).to_parquet(OUT / f"orders__{name}.parquet")
        res = simulate(pan.ret, rf.to_numpy(), orders)
        nets[name] = pd.Series(res["net"][dev], index=dates)
        gross = res["long"] + res["short"]
        table[name] = {
            **stats(nets[name], rf_dev),
            "turnover_year": float(res["turnover"][dev].sum() / years),
            "fill_days": int(sum(dev[o.fill] for o in orders)),
            "first_fill": str(pan.dates[orders[0].fill].date()),
            "gross_mean": float(gross[dev].mean()),
            "long_max": float(res["long"].max()),
        }
    net = pd.DataFrame(nets)
    net["grid_average"] = net.mean(axis=1)
    excess = net.sub(rf_dev, axis=0)
    net.index.name = excess.index.name = "date"
    net.to_parquet(OUT / "daily_net.parquet")
    excess.to_parquet(OUT / "daily_excess.parquet")

    avg = stats(net["grid_average"], rf_dev)
    avg["turnover_year"] = float(np.mean([v["turnover_year"] for v in table.values()]))
    table["grid_average"] = avg
    pd.set_option("display.width", 200)
    print(f"sessions {len(dates)} ({dates[0].date()} to {dates[-1].date()}), "
          f"T-bill mean {rf_dev.mean() * 252:.4%} a year")
    print(pd.DataFrame(table).T.to_string())


if __name__ == "__main__":
    main()
