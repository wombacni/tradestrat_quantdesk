# ruff: noqa: E501
"""Made-up markets for the tests of `cr_fall_goes_on`. No real price is read.

`made_up`     a whole market by the hour, with 5-minute bars drawn when asked for (Brownian bridge between the hours): coins with calm and wild times and a
              common factor, every hourly return with mean zero, so nothing can be earned before costs; a lag after falls can be planted, and crashes that hit wild coins harder
`from_bars`   a small market from given 5-minute bars, for cases worked out by hand

``python world.py shares WORLDS LAGS CRASHES STEPS``, for example ``shares 200 0,0.0055,0.01155 0 step1,step3``: how often step 1 passes and the read says SHOWN,
for lags planted after falls (share of the price a day, for six days). Every world is a row with all its figures and gates in <store>/nl_results/center/crypto/falls/worlds/.
"""

from __future__ import annotations

import sys
import time
from concurrent.futures import ProcessPoolExecutor

import build
import numpy as np
import pandas as pd
import report
from cases import HOLDS, SETTINGS, Cases, Market

# number of coins that count, about as many as at Binance: 134, 170, 253 in 2022 to 2024 (cases.py --desk), and 1.47 and 1.86 times 2024 for 2025 and 2026 (skeptic)
SIZES = {"step1": ("2022-01-01", "2024-12-31", "2024-12-31", [134, 170, 253]), "step3": ("2025-01-01", "2026-11-23", "2026-11-29", [372, 470])}


class MadeUp(Market):
    """5-minute bars are drawn per coin and day on first use, always the same ones."""

    def set_up(self, seed: int, sig: np.ndarray) -> None:
        self.seed, self.sig, self.kept = seed, sig, {}

    def day_bars(self, i: int, d: int) -> np.ndarray:
        if (i, d) not in self.kept:
            rng = np.random.default_rng((self.seed, i, d))
            c = self.close[24 * d : 24 * d + 24, i]
            before = self.close[24 * d - 1, i] if d else np.nan
            a, b = np.log(np.r_[before if np.isfinite(before) else c[0], c[:-1]]), np.log(c)
            s = self.sig[d, i] / 12**0.5
            w = np.cumsum(rng.standard_normal((24, 12)), axis=1) * s
            f = np.arange(1, 13) / 12
            p = a[:, None] + (b - a)[:, None] * f + w - w[:, -1:] * f
            o = np.c_[a, p[:, :-1]]
            h = np.maximum(o, p) + np.abs(rng.standard_normal((24, 12))) * s * 0.5
            self.kept[i, d] = np.exp(np.stack([o.ravel(), h.ravel(), p.ravel()]))
        return self.kept[i, d]

    def five(self, i, a, b):
        d0, d1 = a // 288, (max(b, a + 1) - 1) // 288
        x = np.concatenate([self.day_bars(i, d) if d < self.K else np.full((3, 288), np.nan) for d in range(d0, d1 + 1)], axis=1)
        x = x[:, a - 288 * d0 : b - 288 * d0]
        return x[0], x[1], x[2]


def lag(close: np.ndarray, hit: np.ndarray, gain: float) -> np.ndarray:
    """The coins of `hit` (day x coin) lose `gain` a day against what they did, from the fill to six days later."""
    T = len(close)
    slow = np.zeros(close.shape, bool)
    for k, i in zip(*np.nonzero(hit), strict=True):
        slow[24 * k + 1 : min(24 * (k + max(HOLDS)) + 1, T), i] = True
    return close * np.cumprod(np.where(slow, 1 - gain / 24, 1.0), axis=0)


def made_up(seed: int, first: str, last: str, counts: list[int], gain: float = 0.0, crashes: int = 0, rough: float = 0.014, jumps: float = 3e-4, unrest: float = 3.0) -> Market:
    """`counts`: coins that count, by year. `crashes`: days on which the market falls by about a quarter within some hours and wild coins by up to three times as much."""
    rng = np.random.default_rng((77, seed))
    t0 = pd.Timestamp(first) - pd.Timedelta(days=100)
    K = (pd.Timestamp(last) - t0).days + 1
    N, T = max(counts), 24 * K
    year = np.clip(np.array([(t0 + pd.Timedelta(days=d)).year for d in range(K)]) - pd.Timestamp(first).year, 0, len(counts) - 1)
    level = rng.normal(0, 0.35, N)                                               # wild coins and calm ones
    wave = np.zeros((K, N))
    shock = rng.standard_normal((K, N)) * 0.22
    for d in range(1, K):
        wave[d] = 0.93 * wave[d - 1] + shock[d]                                  # wild and calm times of a coin
    sudden = rng.random((K - 1, N)) < jumps
    sudden[:, :2] = False
    after = np.zeros((K, N))                                                     # after a sudden move a coin is wild for some days, whichever way it went
    for d in range(1, K):
        after[d] = np.maximum(after[d - 1] * 0.88, unrest * sudden[d - 1])
    daily = np.minimum(rough * np.exp(level + wave + after), 0.35)
    daily[:, :2] = 0.012                                                         # Bitcoin and Ether
    sig = daily / 24**0.5
    beta = np.clip(1 + 0.6 * level + rng.normal(0, 0.15, N), 0.4, 2.5)
    m = rng.standard_normal(T) * np.repeat(0.03 * np.exp(rng.normal(0, 0.4, K)), 24) / 24**0.5
    z = rng.standard_normal((T, N), dtype=np.float32) * np.sqrt(4 / rng.chisquare(6, (T // 6, N)).repeat(6, axis=0)).astype(np.float32)
    r = np.repeat(sig, 24, axis=0) * z + m[:, None] * beta
    if crashes:
        for d in rng.choice(np.arange(105, K - 10), crashes, replace=False):
            h = 24 * d + rng.integers(2, 18)
            r[h : h + 4] += -0.07 * np.exp(1.2 * level) * (1 + 0.3 * rng.standard_normal(N)) * (np.arange(N) > 1)
    for d, i in zip(*np.nonzero(sudden), strict=True):                           # sudden moves of one coin, up as often and as far as down
        h = 24 * d + rng.integers(0, 20)
        r[h : h + 4, i] += rng.choice([-1, 1]) * (0.1 + rng.exponential(0.13)) * rng.dirichlet(np.ones(4))
    r = np.clip(r, -0.6, 0.6)
    close = 10 * np.cumprod(1 + r, axis=0)
    rank = np.r_[-1, -1, rng.permutation(N - 2) + 2]
    begin = np.zeros(N, int)
    for y in range(1, len(counts)):                                              # later coins start 65 days before the year they are counted from
        begin[rank >= counts[y - 1]] = max(int(np.argmax(year == y)) - 95, 0)
    live = np.arange(T)[:, None] >= 24 * begin
    close[~live] = np.nan
    usd = np.exp(rng.normal(np.log(2.5e7), 1.1, N)).clip(1.6e6) / 24
    quote = (usd * np.exp(rng.normal(0, 0.4, (K, N)))).repeat(24, axis=0).astype(np.float32)
    symbols = ["BTCUSDT", "ETHUSDT"] + [f"X{i:03d}USDT" for i in range(2, N)]
    fund = np.zeros((T, N), np.float32)
    fund[7::8] = 0.00005
    hs = np.broadcast_to(np.exp(rng.normal(np.log(2.5e-4), 0.4, N)).astype(np.float32), (T, N))

    def market(c: np.ndarray) -> MadeUp:
        M = MadeUp(t0, symbols, c, None, quote, hs, fund)
        M.set_up(seed, sig)
        return M
    M = market(close)
    if gain:
        for _ in range(2):                                                       # the lag moves later falls a little: plant it on the cases there are then
            hit = Cases(M).any
            M = market(lag(close, hit, gain))
    return M


def from_bars(t0, close5: dict[str, np.ndarray], high5: dict[str, np.ndarray] | None = None, open5: dict[str, np.ndarray] | None = None, usd_day: dict[str, float] | None = None,
              hs: float = 0.0, funding: dict[str, dict[int, float]] | None = None, lives: dict[str, tuple[str, int]] | None = None, book=None) -> Market:
    """Coins from 5-minute closes (NaN = no trade); opens are the close before, highs the larger of the two unless given. lives: column -> (symbol, life)."""
    names = list(close5)
    n = len(close5[names[0]])
    T, N = n // 12, len(names)
    w, close, high = {}, np.full((T, N), np.nan), np.full((T, N), np.nan)
    for i, s in enumerate(names):
        c = np.asarray(close5[s], float)
        before = pd.Series(c).ffill().shift(1).fillna(c[np.flatnonzero(np.isfinite(c))[0]]).to_numpy()
        o = np.where(np.isfinite(c), before, np.nan) if open5 is None or s not in open5 else np.asarray(open5[s], float)
        h = np.maximum(o, c) if high5 is None or s not in high5 else np.asarray(high5[s], float)
        w[i] = [(0, o, h, c)]
        x, y = c.reshape(T, 12), h.reshape(T, 12)
        for r in np.flatnonzero(np.isfinite(x).any(axis=1)):
            close[r, i], high[r, i] = x[r][np.isfinite(x[r])][-1], np.nanmax(y[r])
    q = np.array([(usd_day or {}).get(s, 1e7) / 24 for s in names])
    f = np.zeros((T, N), np.float32)
    for s, v in (funding or {}).items():
        for r, x in v.items():
            f[r, names.index(s)] = x
    at = [(lives or {}).get(s, (s, 1)) for s in names]
    return Market(t0, [a for a, _ in at], close, high, np.where(np.isfinite(close), q, np.nan), np.full((T, N), hs), f, [b for _, b in at], w, book)


# ------------------------------------------------------------------ how often a step passes

def one(job) -> dict:
    step, seed, gain, crashes = job
    first, last, series, counts = SIZES[step]
    M = made_up(seed, first, last, counts, gain, crashes)
    P = report.Period(M, first, last, series)
    f, R = P.figures(), P.main
    net = R.by_case()
    per = R.cases.drop_duplicates(["n", "depth", "k", "i"])
    c = P.C.table(R.a, M.k(last)).groupby(["n", "depth"]).size()
    out = {"step": step, "seed": seed, "gain": gain, "crashes": crashes, "net a case": net.mean() if len(net) else np.nan, "gross a case": R.by_case(costs=False, funding=False).mean() if len(net) else np.nan,
           "a year": f["mean"] * 365, "deviation": P.x.std() * 365**0.5, "falls": len(set(P.fall)), "cases": len(set(P.one)), "taken": len(net) / len(SETTINGS), "found": len(per),
           "stops": float((R.cases.why == "stop").mean()) if len(net) else 0, "stressed": int((P.harsh.cases.why == "stress").sum())}
    out |= {f"figure {k}": v for k, v in f.items()}
    out |= {f"{n}d {d:.0%}": int(c.get((n, d), 0)) for n, d in dict.fromkeys((n, d) for n, d, _ in SETTINGS)}
    if step == "step1":
        g = report.step1(f)
        out |= g | {"pass": all(g.values())}
    else:
        v, g = report.step3(f)
        out |= g | {"pass": v == "SHOWN", "against": v == "AGAINST"}
    return out


def many(jobs: list, processes: int = 2) -> pd.DataFrame:
    with ProcessPoolExecutor(processes) as pool:
        return pd.DataFrame(list(pool.map(one, jobs, chunksize=2)))


def main() -> None:
    n = int(sys.argv[2])
    gains = [float(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else [0.0]
    crashes = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    steps = sys.argv[5].split(",") if len(sys.argv) > 5 else ["step1", "step3"]
    pd.set_option("display.width", 250, "display.max_columns", 60)
    for step in steps:
        for g in gains:
            t = time.time()
            x = many([(step, s, g, crashes) for s in range(n)])
            folder = build.home() / "worlds"
            folder.mkdir(parents=True, exist_ok=True)
            x.to_csv(folder / f"{step}_lag{g:.4%}_crashes{crashes}_{n}.csv", index=False)
            print(f"\n{step}, {n} worlds, lag {g:.2%} a day for six days after a fall, {crashes} crashes: passes {x['pass'].mean():.1%} (error {(x['pass'].mean() * (1 - x['pass'].mean()) / n) ** 0.5:.1%}); {(time.time() - t) / n:.1f} s a world")
            print("  ", x.drop(columns=["step", "seed", "gain", "crashes"]).mean().round(4).to_dict(), flush=True)


if __name__ == "__main__":
    main()
