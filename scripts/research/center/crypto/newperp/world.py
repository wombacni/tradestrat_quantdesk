# ruff: noqa: E501
"""Made-up markets for `cr_new_perp_short`. No real price is read; the numbers of coins, the scatter and the costs are those the plan states.

`from_bars`  a small market from given 5-minute closes, for cases worked out by hand
`made_up`    a whole period by the hour: about as many new contracts as the real one, 30% scatter a case, every hourly return with mean zero, so that nothing can be earned before
             costs; 5-minute bars are drawn when asked for (Brownian bridge). A lag of the new contracts can be planted.

    python world.py shares 200 0,0.039,0.0195      how often step 1 stops and which word the read gives; rows in <store>/nl_results/center/crypto/newperp/worlds
"""

from __future__ import annotations

import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from cases import HOLD, Market, Period, period

HOUR = pd.Timedelta(hours=1)
CASES = {"dev": {2021: 49, 2022: 20, 2023: 92, 2024: 121}, "read": {2025: 225, 2026: 40}}      # by the names; the read gets the plan's 265
LIFE = 55                                                                                      # days a new contract is drawn for: past the week four weeks later, too short for the ten or an old coin


def from_bars(t0, close5: dict[str, np.ndarray], *, high5: dict | None = None, usd_day: dict | None = None, gap: float | dict = 5e-4, funding: dict | None = None, age0: dict | None = None,
              candidate=(), known=(), late=(), stamps: bool = False, book=None, hourly_high: bool = True, no_file=None) -> Market:
    """nan = no trade. funding: contract -> {hour row: rate}. A contract with a trade in the first bar counts as an old one: 100 days with trades before the tables."""
    names = sorted(close5)
    n = len(close5[names[0]])
    T, N = n // 12, len(names)
    w, close, high = {}, np.full((T, N), np.nan), np.full((T, N), np.nan)
    first, age = [], []
    for i, s in enumerate(names):
        c = np.asarray(close5[s], float)
        h = c if high5 is None or s not in high5 else np.where(np.isfinite(c), np.fmax(np.asarray(high5[s], float), c), np.nan)
        g = gap[s] if isinstance(gap, dict) else gap
        w[i] = [(0, c, h, np.where(np.isfinite(c), g, np.nan))]
        x, y = c.reshape(T, 12), h.reshape(T, 12)
        on = np.isfinite(x)
        r = np.flatnonzero(on.any(axis=1))
        close[r, i] = x[r, 11 - on[r][:, ::-1].argmax(axis=1)]
        high[r, i] = np.nanmax(y[r], axis=1)
        old = bool(np.isfinite(c[0]))
        first.append(pd.Timestamp(t0) + (int(r[0]) + 1) * HOUR - pd.Timedelta(days=500 * old))
        age.append((age0 or {}).get(s, 100 if old else 0))
    q = np.stack([np.broadcast_to((usd_day or {}).get(s, 5e7), T // 24).repeat(24) / 24 for s in names], axis=1)
    f, st = np.zeros((T, N)), np.ones((T, N), bool) if not stamps else np.zeros((T, N), bool)
    for s, v in (funding or {}).items():
        for r, x in v.items():
            f[r, names.index(s)] = x
            st[r, names.index(s)] = True
    return Market(t0, names, close, high if hourly_high else None, np.where(np.isfinite(close), q, np.nan), f, age0=age, first=first, candidate=[s in candidate for s in names], known=[s in known for s in names],
                  late=[s in late for s in names], windows=w, stamp=st, no_file=no_file, book=book)


class MadeUp(Market):
    """5-minute bars are drawn by contract and day on first use, always the same ones."""

    def set_up(self, seed: int, sig: np.ndarray, gap: np.ndarray) -> None:
        self.seed, self.sig, self.gap, self.kept = seed, sig, gap, {}

    def day_bars(self, i: int, d: int) -> np.ndarray:
        if (i, d) not in self.kept:
            rng = np.random.default_rng((self.seed, i, d))
            c = self.close[24 * d : 24 * d + 24, i]
            before = np.r_[self.last(i, 24 * d - 1) if d else np.nan, self.last(i, 24 * d + np.arange(23))]    # the last price before each hour, also after a silent one
            a, b = np.log(np.where(np.isfinite(before), before, c)), np.log(c)
            s = self.sig[i] / 12**0.5
            z = rng.standard_normal((2, 24, 12))
            w, f = np.cumsum(z[0], axis=1) * s, np.arange(1, 13) / 12
            p = a[:, None] + (b - a)[:, None] * f + w - w[:, -1:] * f
            h = np.maximum(np.c_[a, p[:, :-1]], p) + np.abs(z[1]) * s * 0.5
            self.kept[i, d] = np.stack([np.exp(p).ravel(), np.exp(h).ravel(), np.where(np.isfinite(p), self.gap[i], np.nan).ravel()])
        return self.kept[i, d]

    def five(self, i, a, b):
        d0, d1 = a // 288, (max(b, a + 1) - 1) // 288
        x = np.concatenate([self.day_bars(i, d) if d < self.K else np.full((3, 288), np.nan) for d in range(d0, d1 + 1)], axis=1)
        return x[:, a - 288 * d0 : b - 288 * d0]


def made_up(seed: int, which: str = "dev", gain: float = 0.0, *, days: tuple[int, int] | None = None, scatter: float = 0.30, together: float = 0.08, old: int = 40, funding: float = 1e-4) -> tuple[MadeUp, Period]:
    """`gain`: the new contracts lose this share in 168 hours, from the fill to the exit; `days` (a, b): at the same pace from day a to day b of their life instead (day 1 = first full day).
    `scatter`: deviation of a coin's own week; `together`: that of a part all new contracts share."""
    P = period(which)
    rng = np.random.default_rng((20261229, seed, which == "read"))
    t0 = pd.Timestamp(P.tables)
    K = (pd.Timestamp(P.end) - t0).days + 1
    T = 24 * K

    def heavy(n: int, m: int) -> np.ndarray:                                                   # deviation one, tails of a t with five degrees of freedom, calm and wild stretches of six hours
        return rng.standard_normal((n, m)) * np.sqrt(3 / rng.chisquare(5, (n // 6, m))).repeat(6, axis=0)

    market = rng.standard_normal(T) * np.repeat(0.028 * np.exp(rng.normal(-0.06, 0.35, K)), 24) / 24**0.5
    crowd = rng.standard_normal(T) * together / HOLD**0.5
    sig_old = rng.uniform(0.02, 0.05, old) / 24**0.5
    sig_old[0] = 0.004 / 24**0.5
    wild = np.where(rng.random((K, old)) < 0.2, 2.5, 0.8).repeat(24, axis=0)
    c_old = 10 * np.cumprod(1 + np.clip(market[:, None] + sig_old * wild * heavy(T, old), -0.5, 0.5), axis=0)
    usd_old = np.exp(np.r_[np.log(1.5e10), np.linspace(np.log(4e9), np.log(6e8), 13), np.linspace(np.log(4e8), np.log(2.5e7), old - 14)])

    listed = []                                                                                # day of the first bar
    for y, n in CASES[which].items():
        a, b = max(pd.Timestamp(f"{y}-01-01"), pd.Timestamp(P.first)), min(pd.Timestamp(f"{y}-12-31"), pd.Timestamp(P.last))
        d = np.zeros(n, int)
        for j in range(n):                                                                     # three in ten come on the day of the one before
            d[j] = d[j - 1] if j and rng.random() < 0.3 else rng.integers(0, (b - a).days + 1)
        listed += list((a - t0).days - 2 + d)
    listed = np.array(sorted(listed))
    N = len(listed)
    symbols = ["BTCUSDT"] + [f"O{i:03d}USDT" for i in range(1, old)] + [f"X{i:03d}USDT" for i in range(N)]
    close, quote, fund = np.full((T, old + N), np.nan), np.zeros((T, old + N), np.float32), np.zeros((T, old + N), np.float32)
    close[:, :old] = c_old
    quote[:, :old] = (usd_old * np.exp(rng.normal(0, 0.3, (K, old)))).repeat(24, axis=0) / 24
    own = scatter * np.exp(rng.normal(-0.09, 0.3, N)) / HOLD**0.5                              # some coins twice as wild as others
    z = heavy(24 * LIFE, N)
    usd = np.exp(rng.normal(np.log(1.35e8), 0.9, N)).clip(1.05e7)
    begin = rng.integers(5, 16, N)
    for i, d in enumerate(listed):
        a, b = 24 * d, min(24 * (d + LIFE), T)
        r = np.clip(market[a:b] + crowd[a:b] + own[i] * z[: b - a, i], -0.6, 1.0)
        if gain:
            u, v = (24 * (d + 2) + 1, 24 * (d + 2) + 1 + HOLD) if days is None else (24 * (d + days[0]) + 1, 24 * (d + days[1] + 1))
            r[u - a : v - a] = (1 + r[u - a : v - a]) * (1 - gain) ** (1 / HOLD) - 1
        close[a:b, old + i] = np.cumprod(1 + r)
        close[a : a + begin[i], old + i] = np.nan
        quote[a:b, old + i] = (usd[i] * np.maximum(np.arange(b - a) // 24, 1) ** -0.6 / 24)
    fund[7::8] = funding
    M = MadeUp(t0, symbols, close, None, quote, fund, age0=[400] * old + [0] * N, first=[t0 - pd.Timedelta(days=400)] * old + [t0 + (24 * int(d) + int(h) + 1) * HOUR for d, h in zip(listed, begin, strict=True)],
               candidate=[False] * old + [True] * N)
    M.set_up(seed, np.r_[sig_old, own], np.r_[np.full(old, 2e-4), np.exp(rng.normal(np.log(4.5e-4), 0.35, N))])
    return M, P


# ------------------------------------------------------------------ how often the program says what

def one(job) -> dict:
    import report
    seed, which, gain, days = job
    R = report.Run(*made_up(seed, which, gain, days=days))
    out = {"seed": seed, "period": which, "gain": gain, "cases": len(R.keep), "weeks": R.claim["weeks"], "deviation": R.net.std(ddof=1), "before costs": float(np.mean([r.before() for r in R.main.values() if r])),
           "net": R.claim["mean"], "error": R.claim["error"], "p": R.claim["p"], "forced": float(np.mean([r.short.why == "forced" for r in R.main.values() if r])), "lead later": R.lead_later["mean"], "word": R.word()}
    if which == "dev":
        out |= dict(zip(("D1", "D2"), R.gates().values(), strict=True))
    else:
        out |= {"lead like": R.lead_like["mean"], "name": report.name_of_a_find(R.lead_later, R.lead_like)}
    return out


def table(d: pd.DataFrame) -> dict:
    """Step 1 of a world and the read of the same number belong together."""
    a, b = d[d.period == "dev"].set_index("seed"), d[d.period == "read"].set_index("seed")
    ok = (a.D1.astype(bool) & a.D2.astype(bool)).reindex(b.index)
    w = b.word.where(ok, "stopped")
    names = ["stopped", "CONFIRMED", "WORTH WATCHING", "NOT SHOWN", "AGAINST"]
    return {"worlds": len(b), "D1 holds": a.D1.mean(), "both hold": ok.mean()} | {k: (w == k).mean() for k in names} | {f"read alone: {k}": (b.word == k).mean() for k in names[1:]}


def shares(n: int, gains: list[float], days: tuple[int, int] | None = None) -> None:
    import build
    folder = build.home() / "worlds"
    folder.mkdir(parents=True, exist_ok=True)
    for j, g in enumerate(gains):
        t, m, a = time.time(), n if j == 0 else n // 2, 1000 * round(1e4 * g)                  # every lag has its own worlds
        with ProcessPoolExecutor(2) as pool:
            d = pd.DataFrame(list(pool.map(one, [(s, w, g, days) for s in range(a, a + m) for w in ("dev", "read")], chunksize=4)))
        d.to_csv(folder / f"lag{g:.4f}{'' if days is None else f'_days{days[0]}to{days[1]}'}_{m}.csv", index=False)
        print(f"\nlag {g:.2%} in the week{'' if days is None else f', days {days[0]} to {days[1]}'}: {m} worlds, {time.time() - t:.0f} s")
        print("  ", {k: v if k == "worlds" else round(100 * v) for k, v in table(d).items()})
        for w, x in d.groupby("period"):
            print(f"   {w}: cases {x.cases.mean():.0f} in {x.weeks.mean():.0f} weeks, deviation {x.deviation.mean():.1%}, before costs {x['before costs'].mean():+.2%}, net {x.net.mean():+.2%}, deviation of the means {x.net.std():.2%}, mean error {x.error.mean():.2%}, "
                  f"p at most 0.05 in {(x.p <= 0.05).mean():.1%}, closed by force {x.forced.mean():.1%}, lead over four weeks later {x['lead later'].mean():+.2%}" + (f", over a like day {x['lead like'].mean():+.2%}; {x['name'].value_counts().to_dict()}" if w == "read" else ""), flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] != ["shares"]:
        raise SystemExit(__doc__)
    d = tuple(int(x) for x in sys.argv[4].split("-")) if len(sys.argv) > 4 else None
    shares(int(sys.argv[2]), [float(x) for x in sys.argv[3].split(",")], d)
