# ruff: noqa: E501
"""Plan `cr_fall_goes_on`: the market tables in memory, who counts, the median coin, falls, cases, matched coins. Nothing later than 00:00 of the decision
is used, except whether the hour of the fill has a trade.

``python cases.py --desk`` counts the cases of 2020 to 2024 on the desk's tables (no price after a decision, no return).

Times: hour row r ends at t0 + (r + 1) hours; 5-minute bar j ends at t0 + (j + 1) x 5 minutes; day k is 00:00 of t0 + k days, so the hour that ends there is
row 24k - 1 and the hour of the fill (01:00) row 24k. A column is a symbol AND a life.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[5]
CFG = yaml.safe_load((ROOT / "config/research/cr_fall_goes_on.yaml").read_text())
NOT = {"BTCDOM", "DEFI", "FOOTBALL", "BLUEBIRD", "DOTECO", "ALL", "RWUSD", "KGST", "U"}      # as in scripts/research/neutral/crypto_raw.py
DAYS, DEPTHS, HOLDS = CFG["fall"]["days"], CFG["fall"]["depth"], CFG["hold_days"]
SETTINGS = [(n, d, h) for n in DAYS for d in DEPTHS for h in HOLDS]
OPEN_HOURS = 120                                                                 # five days: a longer hole ends a life


def store() -> Path:
    return Path(os.environ["QUANTDESK_STORE"])


def base_of(symbol: str) -> str:
    """The coin's letters: without the quote, `SETTLED` and the multiplier."""
    return re.sub(r"^(1000000|1000|1M)(?=[A-Z0-9])", "", re.sub(r"USDT(SETTLED)*$", "", symbol))


class Market:
    """Hourly tables (row x column, not traded = NaN), 5-minute windows, dollars in the book.

    windows: column -> list of (first bar, open, high, close)."""

    def __init__(self, t0, symbols, close, high, quote, hs=None, funding=None, lives=None, windows=None, book=None):
        self.t0, self.symbols = pd.Timestamp(t0), list(symbols)
        self.base = [base_of(s) for s in self.symbols]
        self.lives = list(lives) if lives is not None else [1] * len(self.symbols)
        self.close, self.high, self.quote = close, high, quote
        self.traded = np.isfinite(close)
        self.hs, self.funding = hs, funding
        self.windows, self.book = windows, book
        self.T, self.N = close.shape
        self.K = self.T // 24
        self.btc = next(i for i in range(self.N) if self.symbols[i] == "BTCUSDT")
        self.never = np.array([b in CFG["universe"]["no_cases_in"] for b in self.base])
        self.valid = self.traded[:, self.btc]                                    # an hour in which Bitcoin did not trade is no hour
        self._last = None
        self.pieces: dict[int, list[tuple[int, int]]] = {}                       # hours joined from a `...SETTLED` file, which has no funding file

    def day(self, k: int) -> pd.Timestamp:
        return self.t0 + pd.Timedelta(days=int(k))

    def k(self, day) -> int:
        return (pd.Timestamp(day) - self.t0).days

    @property
    def last(self) -> np.ndarray:
        """Last traded close at each hour, within the life, however old."""
        if self._last is None:
            self._last = pd.DataFrame(self.close).ffill().to_numpy()
        return self._last

    def name(self, i: int) -> str:
        return self.symbols[i] + (f"#{self.lives[i]}" if self.lives[i] > 1 else "")

    def after(self, i: int) -> int:
        """The next life of the same symbol, -1 if there is none."""
        got = [j for j in range(self.N) if self.symbols[j] == self.symbols[i] and self.lives[j] == self.lives[i] + 1]
        return got[0] if got else -1

    def five(self, i: int, a: int, b: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Open, high and close of the 5-minute bars a to b - 1 of a column; not traded or not kept = NaN."""
        out = np.full((3, max(b - a, 0)), np.nan)
        for s, *x in self.windows.get(i, ()):
            lo, hi = max(a, s), min(b, s + len(x[0]))
            if lo < hi:
                for f in range(3):
                    out[f, lo - a : hi - a] = x[f][lo - s : hi - s]
        return out[0], out[1], out[2]


def day_rows(M: Market) -> dict[str, np.ndarray]:
    """Per day k = 0..K and column: what is known at 00:00."""
    K, N = M.K, M.N
    tr = M.traded[: K * 24]
    none = np.zeros((1, N))
    q = np.nan_to_num(M.quote[: K * 24], nan=0.0) * tr
    q = np.vstack([none, q.reshape(K, 24, N).sum(axis=1)])                       # row k: the UTC day that ends at day k
    t = np.vstack([none > 0, tr.reshape(K, 24, N).any(axis=1)])
    level = pd.DataFrame(M.close[: K * 24]).ffill(limit=OPEN_HOURS).to_numpy()
    c = np.vstack([none + np.nan, level[23::24]])
    r = np.full(c.shape, np.nan)
    r[1:] = c[1:] / c[:-1] - 1
    r[~t] = np.nan                                                               # plain daily returns of days with trades
    ok = M.valid[: K * 24]
    seen = np.cumsum(tr[ok], axis=0)                                             # over the hours that are hours
    n_ok = np.r_[0, np.cumsum(ok)][np.arange(K + 1) * 24]                        # such hours before each day
    pad = np.vstack([np.zeros((1, N), int), seen])

    def full(m: int) -> np.ndarray:
        lo = np.maximum(n_ok - m, 0)
        return (pad[n_ok] - pad[lo] == m) & (n_ok >= m)[:, None]
    f = pd.DataFrame(r).rolling(30, min_periods=20).std()
    return {"c": c, "med": pd.DataFrame(q).rolling(30, min_periods=30).median().to_numpy(), "age": np.cumsum(t, axis=0), "sd": f.to_numpy(),
            "six": full(CFG["universe"]["traded_hours_before"]), "at_end": full(1)}


class Cases:
    """Who counts, falls and cases of the six pairs of length and depth, over the whole table; matched coins on request."""

    def __init__(self, M: Market):
        self.M, self.D = M, day_rows(M)
        D, U, K = self.D, CFG["universe"], M.K
        self.who, self.fall = {}, {}
        for n in DAYS:
            w = np.zeros(D["c"].shape, bool)
            w[n:] = (D["age"][n:] >= U["least_daily_bars"]) & (D["med"][:-n] >= U["least_median_usd_day"]) & D["six"][n:] & D["at_end"][:-n]
            ret = np.full(D["c"].shape, np.nan)
            ret[n:] = D["c"][n:] / D["c"][:-n] - 1
            w &= np.isfinite(ret)
            mid = np.full(K + 1, np.nan)
            for k in np.flatnonzero(w.any(axis=1)):
                mid[k] = np.median(ret[k, w[k]])
            self.who[n], self.fall[n] = w, (1 + ret) / (1 + mid[:, None]) - 1    # the fall is known for others too; only those who count can be a case
        self.hit = {(n, d): self._first(self.who[n] & ~M.never & (np.nan_to_num(self.fall[n], nan=0.0) <= -d)) for n in DAYS for d in DEPTHS}
        self.any = np.zeros((K + 1, M.N), bool)
        for x in self.hit.values():
            self.any |= x

    def hours(self) -> np.ndarray:
        """For each hour the mean coin's return from the close before to its own: equal parts of those who count (one day) on the day in which the hour ends."""
        M = self.M
        w = np.repeat(self.who[1][: M.K], 24, axis=0)[1:]
        with np.errstate(invalid="ignore"):
            r = M.close[1 : M.K * 24] / M.close[: M.K * 24 - 1] - 1
        w = w & np.isfinite(r)
        return np.r_[np.nan, np.where(w, r, 0.0).sum(axis=1) / np.where(w.any(axis=1), w.sum(axis=1), np.nan)]

    @staticmethod
    def _first(deep: np.ndarray) -> np.ndarray:
        """A case unless the coin had a CASE (not: a deep day) on one of the five days before."""
        out = np.zeros_like(deep)
        for i in np.flatnonzero(deep.any(axis=0)):
            last = -99
            for k in np.flatnonzero(deep[:, i]):
                if k - last > CFG["fall"]["quiet_days_before"]:
                    out[k, i], last = True, k
        return out

    def fills(self, k: int) -> np.ndarray:
        """Columns with a trade in the hour of the fill."""
        return self.M.traded[24 * k] if 24 * k < self.M.T else np.zeros(self.M.N, bool)

    def matched(self, k: int, i: int, n: int, hold: int) -> tuple[list[int], int]:
        """The five for a case, nearest first, and the number of candidates (at 00:00)."""
        D, X = self.D, CFG["matched"]
        can = self.who[n][k] & ~self.M.never
        can[i] = False
        for m in DAYS:
            can &= ~(np.nan_to_num(self.fall[m][k], nan=0.0) < -X["not_fallen_more_than"])
        can &= ~self.any[max(k - hold, 0) : k + 1].any(axis=0)                   # a case that ends today at 01:00 is open at 00:00
        with np.errstate(divide="ignore", invalid="ignore"):
            f = np.log(np.vstack([D["med"][k - n], D["sd"][k - n]]))
        can &= np.isfinite(f).all(axis=0)
        at = np.flatnonzero(can)
        if len(at) < X["number"] or not np.isfinite(f[:, i]).all():
            return [], len(at)
        s = f[:, at].std(axis=1)
        far = (((f[:, at] - f[:, [i]]) / np.where(s > 0, s, 1.0)[:, None]) ** 2).sum(axis=0)
        near = at[np.argsort(far, kind="stable")]
        near = near[self.fills(k)[near]][: X["number"]]
        return ([int(j) for j in near] if len(near) == X["number"] else []), len(at)

    def table(self, a: int, b: int) -> pd.DataFrame:
        """All cases decided on days a to b, one row a (length, depth), largest traded value first within a day."""
        rows = []
        for (n, d), x in self.hit.items():
            for k, i in zip(*np.nonzero(x[a : b + 1]), strict=True):
                rows.append({"k": int(k) + a, "i": int(i), "n": n, "depth": d, "med": self.D["med"][k + a - n, i], "fall": self.fall[n][k + a, i]})
        t = pd.DataFrame(rows, columns=["k", "i", "n", "depth", "med", "fall"])
        return t.sort_values(["n", "depth", "k", "med"], ascending=[True, True, True, False], kind="stable").reset_index(drop=True)

    def needed(self, a: int, b: int) -> dict[int, list[int]]:
        """Column -> days on which it is shorted or bought by a case of some setting (caps not applied): what needs 5-minute bars."""
        out: dict[int, set[int]] = {}
        for r in self.table(a, b).itertuples():
            out.setdefault(r.i, set()).add(r.k)
            for h in HOLDS:
                for j in self.matched(r.k, r.i, r.n, h)[0]:
                    out.setdefault(j, set()).add(r.k)
        return {i: sorted(v) for i, v in out.items()}


def excluded() -> set[str]:
    u = pd.read_csv(store() / "ext/crypto_archive/plan/universe.csv", keep_default_na=False)
    return set(u[(u.market == "um") & (u.excluded != "")].symbol)


def desk_market() -> Market:
    """The desk's tables of 2020 to 2024 (closes, highs, dollar volume), for counts and for checking the builder."""
    dev = store() / "nl_results/crypto_base/dev"
    c = pd.read_csv(dev / "coins.csv", keep_default_na=False)
    um = c[c.market == "um"].reset_index(drop=True)
    out = excluded()
    at = [i for i, s in enumerate(um.symbol) if s not in out and base_of(s) not in NOT]
    X = {k: np.asarray(np.load(dev / f"um_60/{k}.npy", mmap_mode="r")[at], np.float64).T for k in ("close", "quote", "trades")}
    close, symbols = np.where(X["trades"] > 0, X["close"], np.nan), list(um.symbol[at])
    clock, gone = np.cumsum(np.isfinite(close[:, symbols.index("BTCUSDT")])), []
    for c, s in enumerate(symbols):                                              # the end of a contract under `...SETTLED` joined to it, as in build.py
        if s.endswith("SETTLED"):
            r = np.flatnonzero(np.isfinite(close[:, c]))
            for p in [j for j, x in enumerate(symbols) if x == s.replace("SETTLED", "")]:
                q = np.flatnonzero(np.isfinite(close[:, p]))
                q = q[q < r[0]] if len(r) else q[:0]
                if len(q) and clock[r[0]] - clock[q[-1]] <= 1 and not np.isfinite(close[r[0] : r[-1] + 1, p]).any():
                    close[r, p], X["quote"][r, p] = close[r, c], X["quote"][r, c]
                    print(f"joined: {s} to {symbols[p]}, {pd.Timestamp('2020-01-01') + pd.Timedelta(hours=int(r[0]) + 1)} to {pd.Timestamp('2020-01-01') + pd.Timedelta(hours=int(r[-1]) + 1)}")
                    gone.append(c)
                    break
    keep = [c for c in range(len(symbols)) if c not in gone]
    life = [int(x.rsplit("/", 1)[1]) + 1 for x in um.coin[at]]
    return Market("2020-01-01", [symbols[c] for c in keep], close[:, keep], None, X["quote"][:, keep], lives=[life[c] for c in keep])


def main() -> None:
    if sys.argv[1:] != ["--desk"]:
        raise SystemExit("cases.py --desk: counts on the desk's tables of 2020 to 2024")
    M = desk_market()
    C = Cases(M)
    year = np.array([M.day(k).year for k in range(M.K + 1)])
    a, b = 0, M.k("2024-12-31")
    print("cases by year of the decision, before caps")
    for (n, d), x in C.hit.items():
        print(f"  {n} days {d:.0%}:", {int(y): int(x[(year == y) & (np.arange(M.K + 1) <= b)].sum()) for y in range(2020, 2025)})
    print("who counts, mean a day:", {n: {int(y): round(float(w[(year == y)].sum(axis=1).mean())) for y in range(2020, 2025)} for n, w in C.who.items()})
    t = C.table(a, b)
    no_fill = [not C.fills(r.k)[r.i] for r in t.itertuples()]
    few = [(M.name(r.i), str(M.day(r.k).date()), r.n, h) for r in t.itertuples() for h in HOLDS if not C.matched(r.k, r.i, r.n, h)[0]]
    print("cases", len(t), "| coin-days", len(t.drop_duplicates(["k", "i"])), "| no trade in the hour of the fill", sum(no_fill), "| (case, hold) without five matched coins", len(few), few[:12])
    pause, end = [], []
    for r in t.drop_duplicates(["k", "i"]).itertuples():
        live = np.flatnonzero(M.traded[:, r.i])
        inside = live[(live >= 24 * r.k) & (live <= min(24 * (r.k + 6) + OPEN_HOURS, M.T - 1))]
        hours = np.cumsum(M.valid)
        gap = [(int(p), int(q)) for p, q in zip(inside[:-1], inside[1:], strict=True) if hours[q] - hours[p] > 1 and p < 24 * (r.k + 6)]
        if gap:
            pause.append((M.name(r.i), str(M.day(r.k).date()), f"{gap[0][1] - gap[0][0] - 1} h"))
        if live[-1] < min(24 * (r.k + 6), M.T - 1):
            end.append((M.name(r.i), str(M.day(r.k).date())))
    print("coin-days with a pause of the hourly bars inside six days:", len(pause), pause[:40])
    print("coin-days whose life ends inside six days:", len(end), end)


if __name__ == "__main__":
    main()
