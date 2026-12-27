# ruff: noqa: E501
"""Third pass: books in staggered parts on a 6-hourly grid, costs with the shared half-spreads, the owner's measure.

Grid row i is the time ``T[i]`` (00, 06, 12, 18 UTC); prices are the last trade before it. A target set at row i uses rows
up to i and is traded at row i + lag. Everything ends at the close of 31 Dec 2024.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from base import H, _hourly, log, nw, tables  # noqa: F401

SCRATCH = tables.Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/crypto_other")
Z = np.load(SCRATCH / "p3.npz", allow_pickle=True)
T = pd.DatetimeIndex(Z["times"])
NAMES = [str(x) for x in Z["names"]]
P, HS, DAY = Z["price"].astype(float), Z["hs"].astype(float), Z["day"]
BTC, ETH = NAMES.index("BTCUSDT/BTC/0"), NAMES.index("ETHUSDT/ETH/0")
END = T[-1]
assert END == pd.Timestamp("2025-01-01"), "the close of 31 Dec 2024"
START = pd.Timestamp("2018-01-03")
S0 = int(np.flatnonzero(T == START)[0])
FEE, RETAIL = 10e-4, 25e-4
PRE = 4 * 1000                                                       # 6-hourly rows of older venues put before the tables


def _signal_prices() -> tuple[pd.DatetimeIndex, np.ndarray]:
    """Prices for signals: the archive, with Bitstamp and Kraken before the first archive bar of BTC and ETH."""
    old = pd.date_range(end=T[0] - 6 * H, periods=PRE, freq="6h")
    full = old.append(T)
    x = np.vstack([np.full((PRE, P.shape[1]), np.nan), P])
    for j, s in ((BTC, _hourly("bitstamp_hourly.parquet", "BTC")), (ETH, _hourly("kraken_hourly/ETHUSD.parquet", None))):
        gap = np.isnan(x[:, j])
        x[gap, j] = s.reindex(full).to_numpy()[gap]
    return full, x


FULL, X = _signal_prices()
ENDED = np.array([pd.Timestamp(z) < END - pd.Timedelta(days=5) for z in Z["last"]])
LAST = pd.DatetimeIndex(Z["last"])
DEAD = np.array([(T > LAST[j] + pd.Timedelta(days=5)) if ENDED[j] else np.zeros(len(T), bool) for j in range(len(NAMES))]).T
ELIG = np.where(DAY[:, None] >= 0, Z["eligible"][np.maximum(DAY, 0)], False) & ~DEAD
VOL = np.where(DAY[:, None] >= 0, Z["volume"][np.maximum(DAY, 0)], np.nan)
AGE = np.where(DAY[:, None] >= 0, Z["age"][np.maximum(DAY, 0)], 0)
COST = np.where(np.isfinite(HS), HS, 30e-4)                          # a coin without an estimate is never bought


def past(days: float) -> np.ndarray:
    k = int(days * 4)
    out = np.full(X.shape, np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        out[k:] = X[k:] / X[:-k] - 1
    return out[PRE:]


def vol(days: int, of: np.ndarray | None = None) -> np.ndarray:
    """A year's deviation from daily returns of the last ``days`` days, at every 6-hourly row."""
    r = past(1) if of is None else of
    full = np.vstack([np.full((PRE, r.shape[1]), np.nan), r])
    if of is None:
        full[4:PRE] = X[4:PRE] / X[: PRE - 4] - 1
    x = np.stack([full[k: len(full) - (days - 1) * 4 + k] for k in range(0, days * 4, 4)])
    out = np.full(full.shape, np.nan)
    out[(days - 1) * 4:] = x.std(axis=0, ddof=1)
    return out[PRE:] * 365 ** .5


def single(j: int, w: np.ndarray) -> np.ndarray:
    out = np.zeros(P.shape)
    out[:, j] = np.nan_to_num(w)
    return out


def equal(member: np.ndarray) -> np.ndarray:
    n = member.sum(axis=1, keepdims=True)
    return np.divide(member, n, out=np.zeros(member.shape), where=n > 0)


D = [("daily", 4, k) for k in range(4)]                              # rows decided: every 4th, from offset k
W = [("weekly", 28, 4 * k + 3) for k in range(7)]                     # 00 UTC (row 0 is 06 UTC)


def simulate(target: np.ndarray, every: int, offset: int, fee: float = FEE, times: float = 1.0, lag: int = 4,
             limiter: bool = False, start: int = S0, band: float = 0.2, prices: np.ndarray | None = None, cost=None) -> dict:
    """One book. ``limiter``: exposure by the book's own loss from its 365-day high (co09 b), target = base weights."""
    p, hs = (P if prices is None else prices), (COST if cost is None else cost)
    use = np.flatnonzero((np.abs(np.nan_to_num(target)) > 0).any(axis=0))
    p, hs, tw, dead = np.nan_to_num(p[:, use]), hs[:, use], target[:, use], DEAD[:, use] if prices is None else np.zeros((len(p), len(use)), bool)
    n = len(p)
    value, expo = np.ones(n), np.zeros(n)
    units, cash, traded, trips, sales, days_traded = np.zeros(len(use)), 1.0, 0.0, 0, 0, 0
    plan: dict[int, np.ndarray] = {}
    due = np.zeros(n, bool)
    due[start + (offset - start) % every:: every] = True
    def wish(i, v):
        w = np.nan_to_num(tw[i])
        if limiter:                                                  # own high of the last 365 daily marks
            high = max(v, value[start: i + 1][::-1][:: 4][:365].max()) if i > start else v
            w = w * np.clip((v / high - 0.6) / 0.4, 0, 1)
        return w

    plan[start] = wish(start - lag, 1.0)                             # every part begins on the first day
    for i in range(start, n):
        v = cash + units @ p[i]
        w = plan.pop(i, None)
        if w is None and dead[i].any() and (units[dead[i]] > 0).any():
            w = np.where(dead[i], 0.0, units * p[i] / v)
        if w is not None:
            now = units * p[i] / v
            w = np.where(dead[i] | (p[i] <= 0), 0.0, w)
            if limiter:
                go = abs(w.sum() - now.sum()) > 0.1 or ((w.sum() < 1e-9 or w.sum() > 1 - 1e-9) and abs(w.sum() - now.sum()) > 1e-9)
                go = np.full(len(use), go)
            else:
                go = np.abs(w - now) > band * np.maximum(w, 0)
                go |= ((w <= 0) & (now > 0)) | ((w > 0) & (now <= 0))
            new = np.where(go, w * v, now * v)
            if new.sum() > v:                                        # never borrowed: buys give way
                new *= v / new.sum()
            step = new - now * v
            c = (fee + hs[i]) * times * np.where(dead[i], 3, 1)
            paid = np.abs(step) @ c
            traded += np.abs(step).sum() / v
            trips += int(((new <= 1e-9 * v) & (now > 1e-9)).sum())
            sales += int((step < -1e-6 * v).sum())
            days_traded += bool(np.abs(step).sum() > 1e-6 * v)
            if new.sum() + paid > v:
                new = new * (v - paid) / new.sum()
            units = np.divide(new, p[i], out=np.zeros_like(new), where=p[i] > 0)
            cash = v - new.sum() - paid
            v = cash + new.sum()
        value[i], expo[i] = v, (units @ p[i]) / v
        if due[i] and i + lag < n:
            plan[i + lag] = wish(i, v)
    y = (n - 1 - start) / 1461
    return {"value": value[start:], "expo": expo[start:], "turn": traded / y, "trips": trips / y, "sales": sales / y, "order_days": days_traded / y}


def book(target, books, **kw) -> dict:
    """``target``: one table for all parts, or one per part. Returns the mean of the parts' daily returns and their spread."""
    many = isinstance(target, list)
    start = kw.get("start", S0)
    t = T[start:]
    at = np.flatnonzero(t.hour == 0)
    parts = [simulate(target[k] if many else target, b[1], b[2], **kw) for k, b in enumerate(books)]
    r = np.stack([q["value"][at][1:] / q["value"][at][:-1] - 1 for q in parts])
    out = {"r": pd.Series(r.mean(axis=0), t[at][1:] - pd.Timedelta(days=1)), "parts": r,
           "expo": pd.Series(np.stack([q["expo"] for q in parts]).mean(axis=0), t)}
    return out | {k: float(np.mean([q[k] for q in parts])) for k in ("turn", "trips", "sales", "order_days")}


def figures(r: np.ndarray) -> tuple:
    """(return a year, largest loss) of daily returns in the first axis."""
    v = np.cumprod(1 + r, axis=0)
    return v[-1] ** (365.25 / len(r)) - 1, (v / np.maximum(np.maximum.accumulate(v, axis=0), 1) - 1).min(axis=0)


def flat_days(expo: pd.Series) -> float:
    best = run = 0
    for z in expo.to_numpy() < 1e-6:
        run = run + 1 if z else 0
        best = max(best, run)
    return best / 4


def months(index: pd.DatetimeIndex, block: int, draws: int = 5000, seed: int = 11) -> list[np.ndarray]:
    """Row numbers of resampled histories: runs of ``block`` whole calendar months, drawn with replacement."""
    m = (index.year * 12 + index.month).to_numpy()
    rows = [np.flatnonzero(m == k) for k in np.unique(m)]
    n, g = len(rows), np.random.default_rng(seed)
    out = []
    for _ in range(draws):
        at = g.integers(0, n, -(-n // block))
        out.append(np.concatenate([rows[(a + k) % n] for a in at for k in range(block)][:n]))
    return out


def resampled(r: np.ndarray, holds: dict, draws: list) -> dict:
    """Share of histories in which return >= holding's and loss <= 2/3 of holding's (both, and each alone)."""
    got = {k: [] for k in ("rule", *holds)}
    for a in draws:
        got["rule"].append(figures(r[a]))
        for k, h in holds.items():
            got[k].append(figures(h[a]))
    x = {k: np.array(v) for k, v in got.items()}
    return {k: (float(((x["rule"][:, 0] >= x[k][:, 0]) & (x["rule"][:, 1] >= x[k][:, 1] * 2 / 3)).mean()),
                float((x["rule"][:, 0] >= x[k][:, 0]).mean()), float((x["rule"][:, 1] >= x[k][:, 1] * 2 / 3).mean())) for k in holds}


def ratio(r) -> float:
    return float(np.mean(r) / np.std(r) * 365 ** .5)
