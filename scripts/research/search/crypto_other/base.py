# ruff: noqa: E501, E731, E402, I001, B008, B023, B007
"""Data and accounting of the search area ``crypto_other`` (exploratory screens, in-sample only).

Every read is cut at the end of the development period BEFORE anything is computed: coins at 31 Dec 2024,
US funds at 31 Dec 2021 (parquet filters; the archive only through the development tables of
``scripts/nl/crypto_base``, which hold nothing later). Nothing here writes to a test folder.

Time: hourly grid of bar ENDS (UTC). ``target[t]`` is what is held from t to the next target; the caller must
have built it from data that ended a full lag before t. Cash earns nothing. Costs are paid on traded value.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
for p in (ROOT, ROOT / "scripts" / "nl"):
    sys.path.insert(0, str(p))
from crypto_base import tables  # noqa: E402

COIN_END = pd.Timestamp("2024-12-31")
FUND_END = pd.Timestamp("2021-12-31")
H = pd.Timedelta(hours=1)
STORE = tables.quant_store.root()
START = pd.Timestamp("2016-04-01")
GRID = pd.date_range(pd.Timestamp("2015-01-01"), COIN_END + pd.Timedelta(days=1), freq="h")


def _hourly(path: str, coin: str | None) -> pd.Series:
    cut = (COIN_END + pd.Timedelta(days=1)).tz_localize("UTC").to_pydatetime()
    f = [("bar_end", "<=", cut)] + ([("coin", "==", coin)] if coin else [])
    d = pd.read_parquet(STORE / "ext/crypto/clean" / path, columns=["bar_end", "close", "volume"], filters=f)
    d = d[d["volume"] > 0]
    s = pd.Series(d["close"].to_numpy(), pd.DatetimeIndex(d["bar_end"]).tz_convert("UTC").tz_localize(None))
    return s[~s.index.duplicated()].sort_index().reindex(GRID).ffill()


def majors() -> pd.DataFrame:
    """Bitcoin (Bitstamp) and Ether (Kraken) in dollars, last trade at each hour's end."""
    return pd.DataFrame({"BTC": _hourly("bitstamp_hourly.parquet", "BTC"),
                         "ETH": _hourly("kraken_hourly/ETHUSD.parquet", None)})


def fund(ticker: str) -> pd.DataFrame:
    return pd.read_parquet(STORE / "ext/etf_daily/clean/daily.parquet",
                           columns=["ticker", "adj_open", "adj_close"],
                           filters=[("ticker", "==", ticker), ("date", "<=", FUND_END.to_pydatetime())]
                           ).reset_index().set_index("date").sort_index()


def archive(market: str, field: str, coins=None) -> pd.DataFrame:
    """Hourly development table (time x coin) of the programme's shared base, read only."""
    t = tables.coin_table()
    t = t[t["market"] == market].reset_index(drop=True)
    pick = t.index if coins is None else [t.index[t["asset"] == c][0] for c in coins]
    x = np.load(tables.folder() / f"{market}_60" / f"{field}.npy", mmap_mode="r")
    return pd.DataFrame(np.array(x[list(pick)]).T, tables.grid(market, 60), list(t.loc[pick, "coin"]))


def bills() -> pd.Series:
    """T-bill return per calendar day (from Aug 2017 the desk's; before, the same file)."""
    from quantdesk.strategies.momentum_rotation import tbill_daily
    r = pd.read_csv(STORE / "meta/rates.csv", parse_dates=["date"])
    r = r[r["date"] <= COIN_END].set_index("date")["dtb3"].dropna()
    return tbill_daily(r, pd.date_range(START, COIN_END))


def account(prices: pd.DataFrame, target: pd.DataFrame, bps: float) -> tuple[pd.Series, pd.Series, float]:
    """(value, exposure, traded value a year). Trades when the target changes and on the first of a month."""
    p, w = prices.to_numpy(float), target.to_numpy(float)
    first = (prices.index.day == 1) & (prices.index.hour == 0)
    due = np.flatnonzero(np.r_[True, (np.abs(np.diff(w, axis=0)) > 1e-9).any(axis=1)] | first)
    value, expo, traded, v = np.empty(len(p)), np.empty(len(p)), 0.0, 1.0
    units, cash = np.zeros(p.shape[1]), 1.0
    for i, a in enumerate(due):
        b = due[i + 1] if i + 1 < len(due) else len(p) - 1
        px = np.nan_to_num(p[a])
        v = cash + units @ px
        new = np.divide(w[a] * v, px, out=np.zeros_like(px), where=px > 0)
        size = np.abs(new - units) @ px
        traded += size / v
        units, cash = new, v - new @ px - size * bps / 1e4
        value[a:b + 1] = cash + np.nan_to_num(p[a:b + 1]) @ units
        expo[a:b + 1] = np.nan_to_num(p[a:b + 1]) @ units / value[a:b + 1]
    years = len(p) / 8766
    return pd.Series(value, prices.index), pd.Series(expo, prices.index), traded / years


def nw(y: np.ndarray, X: np.ndarray, lags: int = 7) -> tuple[np.ndarray, np.ndarray]:
    X = np.column_stack([np.ones(len(y)), X])
    inv = np.linalg.inv(X.T @ X)
    b = inv @ X.T @ y
    u = X * (y - X @ b)[:, None]
    s = u.T @ u
    for k in range(1, lags + 1):
        g = u[k:].T @ u[:-k]
        s += (1 - k / (lags + 1)) * (g + g.T)
    return b, b / np.sqrt(np.diag(inv @ s @ inv))


def daily(value: pd.Series) -> pd.Series:
    return value[value.index.hour == 0].pct_change().dropna()


def stats(value: pd.Series, rf: pd.Series | None = None) -> dict:
    r = daily(value)
    x = r - (0 if rf is None else rf.reindex(r.index - pd.Timedelta(days=1)).ffill().bfill().to_numpy())
    dd = (value / value.cummax() - 1).min()
    yr = len(r) / 365.25
    return {"ret": (value.iloc[-1] / value.iloc[0]) ** (1 / yr) - 1, "vol": r.std() * 365 ** .5,
            "sharpe": x.mean() / x.std() * 365 ** .5, "maxdd": dd}


PERIODS = {"16-18": ("2016-04-01", "2018-12-31"), "19-21": ("2019-01-01", "2021-12-31"),
           "22-24": ("2022-01-01", "2024-12-31")}


def judge(name: str, prices: pd.DataFrame, target: pd.DataFrame, rf: pd.Series, known: pd.Series | None,
          start=START, end=COIN_END + pd.Timedelta(days=1), bps: float = 26, shifts: int = 1000,
          base: pd.DataFrame | None = None) -> dict:
    """One row: the rule after costs, double costs, holding, holding at the same average exposure, alpha on holding,
    alpha on holding and the known 28-day trend, and the share of time-shifted copies that did better (gross)."""
    p, w = prices.loc[start:end], target.loc[start:end]
    hold = pd.DataFrame(0.5, p.index, p.columns) if base is None else base.loc[start:end]
    v, e, turn = account(p, w, bps)
    v2, _, _ = account(p, w, 2 * bps)
    vh, _, _ = account(p, hold, bps)
    avg = float(w.sum(axis=1).mean())
    vs, _, _ = account(p, hold * avg, bps)
    s, sh, ss = stats(v, rf), stats(vh, rf), stats(vs, rf)
    r, rh = daily(v), daily(vh)
    b, t = nw(r.to_numpy(), rh.to_numpy()[:, None])
    out = {"rule": name, "from": str(p.index[0].date()), "to": str((p.index[-1] - H).date()), "expo": avg,
           "turn_y": turn, "trades_y": float((w.diff().abs().sum(axis=1) > 1e-9).sum() / (len(p) / 8766)),
           **s, "sharpe_2x": stats(v2, rf)["sharpe"], "ret_2x": stats(v2, rf)["ret"],
           "hold_ret": sh["ret"], "hold_sharpe": sh["sharpe"], "hold_dd": sh["maxdd"],
           "same_expo_ret": ss["ret"], "same_expo_sharpe": ss["sharpe"], "same_expo_dd": ss["maxdd"],
           "beta": b[1], "alpha": b[0] * 365, "alpha_t": t[0]}
    if known is not None:
        k = known.reindex(r.index).fillna(0).to_numpy()
        b, t = nw(r.to_numpy(), np.column_stack([rh, k]))
        out |= {"alpha_known": b[0] * 365, "alpha_known_t": t[0]}
    # time-shifted copies of the same positions, gross, sharpe of the hourly products
    x = p.pct_change().fillna(0).to_numpy()[1:]
    ww = w.to_numpy()[:-1]
    g = np.random.default_rng(1)
    own = (ww * x).sum(axis=1)
    days = len(x) // 24
    F = [np.fft.rfft(np.r_[x[:, j]]) for j in range(x.shape[1])]
    # mean of the product at every shift by a circular correlation; the spread is nearly the same for all shifts
    corr = sum(np.fft.irfft(F[j] * np.conj(np.fft.rfft(ww[:, j])), len(x)) for j in range(x.shape[1])) / len(x)
    at = (g.integers(30, days - 30, shifts) * 24) % len(x)
    out["shift_p"] = float((corr[at] >= own.mean()).mean())
    out["gross_y"] = own.mean() * 8766
    ex = r - rh * (np.cov(r, rh)[0, 1] / rh.var())
    for k, (a, z) in PERIODS.items():
        q, qh = r.loc[a:z], rh.loc[a:z]
        if len(q) > 200:
            out[f"S {k}"], out[f"hold S {k}"] = (y.mean() / y.std() * 365 ** .5 if y.std() else np.nan for y in (q, qh))
            out[f"a {k}"] = nw(q.to_numpy(), qh.to_numpy()[:, None])[0][0] * 365
    yearly = ex.groupby(ex.index.year).sum()
    out["best_year"], out["best_share"] = int(yearly.idxmax()), float(yearly.max() / ex.sum()) if ex.sum() > 0 else np.nan
    return out


def lagged(signal: pd.Series, hours: int = 24, index=GRID) -> pd.Series:
    """A value known at its stamp, used ``hours`` later and held until the next one."""
    s = signal.dropna().copy()
    s.index = s.index + hours * H
    return s.reindex(index, method="ffill")


def log(idea: str, variant: str, period: str, seen: str) -> None:
    f = Path(__file__).with_name("trials.csv")
    if not f.exists():
        f.write_text("idea,variant,period,figure_seen,date\n")
    with f.open("a") as h:
        h.write(f'{idea},{variant},{period},"{seen}",{pd.Timestamp.now().date()}\n')
