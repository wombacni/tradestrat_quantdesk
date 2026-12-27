"""Recheck of crypto_models, step 4: what is left of the 24-hour finds when they are pushed.

    python scripts/nl/tests_crypto_models_recheck/probes.py
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from own import (
    FEE,
    WORK,
    Data,
    average,
    costs,
    flat,
    forecasts,
    hold,
    rank,
    readings,
    spread,
    verdict,
)

MODELS, H = ("M0", "M1", "M2", "M3"), 24


class Day:
    """One holding time of 24 hours, decisions at one hour of the day."""

    def __init__(self, x: Data, hour: int = 0):
        self.x = x
        k = self.k = np.flatnonzero(np.asarray(x.time.hour == hour))
        self.time, self.use, self.cls = x.time[k], x.use[k], x.cls[k]
        self.beta, self.vol, self.day = x.beta[k], x.vol[k], x.day[k]
        self.f, self.hs = x["f24"][k], x["hs"][k]
        self.e = readings(self.f, self.use, self.cls, self.beta)

    def held(self, z) -> np.ndarray:
        return hold(z, self.use, 1, self.day)

    def net(self, held, fee=FEE, times=1.0, f=None, hs=None, e=None) -> dict:
        f, hs = self.f if f is None else f, self.hs if hs is None else hs
        e = self.e if e is None else e
        paid = times * costs(held, f, hs, 1, self.day, fee)[0]
        return {n: average(e[n], held) - paid for n in ("e1", "eb")}


def cell(r: dict) -> str:
    return f"{r['estimate'] * 1e4:.1f} (p {r['p']:.3f})"


def both(d: Day, s: dict) -> str:
    a, b = (verdict(s[n], d.time, "week") for n in ("e1", "eb"))
    return f"{a['estimate'] * 1e4:.1f} / {b['estimate'] * 1e4:.1f} (p {max(a['p'], b['p']):.3f})"


def mean(v) -> str:
    return f"{np.nanmean(v) * 1e4:.1f}"


def contributions(d: Day, held) -> tuple[np.ndarray, np.ndarray]:
    """(gain of every coin-day held against its class, number of coins held that day)."""
    n = held.sum(axis=1)
    t, i = np.nonzero(held & np.isfinite(d.e["e1"]))
    return d.e["e1"][t, i], n[t]


def without_best(d: Day, s: np.ndarray, held) -> dict:
    month = np.asarray(d.time.year * 12 + d.time.month)
    adds = pd.Series(np.nan_to_num(s)).groupby(month).sum()
    v, n = contributions(d, held)
    per = v / n
    k = max(int(len(v) * 0.01), 1)
    order, days, total = np.argsort(v), len(s), np.nansum(per)
    paid = np.nansum(average(d.e["e1"], held)) - np.nansum(s)
    top, low = per[order[-k:]].sum(), per[order[:k]].sum()
    best_days = np.sort(np.nan_to_num(s))
    coin = pd.Series(per).groupby(np.nonzero(held & np.isfinite(d.e["e1"]))[1]).sum().sort_values()
    five = coin.iloc[-5:].sum()
    return {"without the best month": mean(s[month != adds.idxmax()]),
            "without the best 1% of coin-days": f"{(total - top - paid) / days * 1e4:.1f}",
            "without the best and worst 1%": f"{(total - top - low - paid) / days * 1e4:.1f}",
            "without the best 1% of days": mean(best_days[:-max(len(s) // 100, 1)]),
            "without the five best coins": f"{(total - five - paid) / days * 1e4:.1f}",
            "months above zero": f"{(adds > 0).sum()} of {len(adds)}"}


def shifted(d: Day, z: np.ndarray, real: float, times: int = 300) -> dict:
    """The same forecasts moved by 30 to 700 days (in a circle): what a lasting taste for some coins
    earns without any timing."""
    rng, got, gross = np.random.default_rng(4), [], []
    for _ in range(times):
        moved = np.roll(z, int(rng.integers(30, len(z) - 30)), axis=0)
        # a coin that had no forecast then gets the middle
        r = np.where(d.use, np.nan_to_num(rank(moved)), np.nan)
        h = d.held(r)
        s = d.net(h)["e1"]
        got.append(np.nanmean(s))
        gross.append(np.nanmean(average(d.e["e1"], h)))
    got = np.array(got)
    return {"moved in time, mean": f"{got.mean() * 1e4:.1f}",
            "moved in time, before costs": f"{np.mean(gross) * 1e4:.1f}",
            "moved at least as good": f"{np.mean(got >= real) * 100:.0f}%"}


def dealt(d: Day, z: np.ndarray, real: float, times: int = 300) -> str:
    """Whole histories of forecasts handed to another coin of the same class of that day's book."""
    rng, got = np.random.default_rng(6), []
    mode = np.array([np.bincount(c[u], minlength=3).argmax() if u.any() else -1
                     for c, u in zip(d.cls.T, d.use.T, strict=True)])
    for _ in range(times):
        p = np.arange(z.shape[1])
        for c in range(3):
            j = np.flatnonzero(mode == c)
            p[j] = rng.permutation(j)
        r = np.where(d.use, np.nan_to_num(rank(z[:, p])), np.nan)
        got.append(np.nanmean(d.net(d.held(r))["e1"]))
    return f"{np.mean(np.array(got) >= real) * 100:.0f}%"


def row_corr(a, b, use) -> float:
    p, q = (rank(np.where(use & np.isfinite(a) & np.isfinite(b), v, np.nan)) for v in (a, b))
    p, q = (v - np.nanmean(v, axis=1, keepdims=True) for v in (p, q))
    return float(np.nanmean(np.nansum(p * q, axis=1) / np.sqrt(np.nansum(p * p, axis=1)
                                                              * np.nansum(q * q, axis=1))))


def absolute(d: Day, held) -> dict:
    """The book as money: every day the coins held in equal parts, fills and costs as tested."""
    w = held / np.maximum(held.sum(axis=1, keepdims=True), 1)
    r = (w * np.nan_to_num(d.f)).sum(axis=1) - costs(held, d.f, d.hs, 1, d.day)[0]
    v = np.cumprod(1 + r)
    top = np.maximum.accumulate(np.r_[1, v])[1:]
    return {"return a year": f"{(v[-1] ** (365 / len(r)) - 1) * 100:.0f}%",
            "largest loss": f"{(1 - v / top).max() * 100:.0f}%",
            "mean over deviation, a year": f"{r.mean() / r.std() * 365**0.5:.2f}"}


def probe(x: Data, z: dict, m: str) -> dict:
    d, c = Day(x), 1
    own = z["monthly"][m][d.k][:, :, c]
    held = d.held(own)
    net = d.net(held)
    paid, traded = costs(held, d.f, d.hs, 1, d.day)
    real, out = float(np.nanmean(net["e1"])), {}
    out["as tested: class / net of beta"] = both(d, net)
    out["before costs"] = " / ".join(mean(average(d.e[n], held)) for n in ("e1", "eb"))
    out["coins held; traded a day"] = f"{held.sum(axis=1).mean():.0f}; {traded.mean():.2f}"
    for y in (2022, 2023, 2024):
        k = np.asarray(d.time.year == y)
        out[str(y)] = " / ".join(mean(net[n][k]) for n in ("e1", "eb"))
    for q, word in enumerate(("large", "middle", "small")):
        k = d.cls == q
        w = held / np.maximum(held.sum(axis=1, keepdims=True), 1)
        inside = held & k
        out[f"{word} coins, before costs"] = mean(average(d.e["e1"], inside))
        out[f"share of the book in {word} coins"] = f"{(w * k).sum(axis=1).mean() * 100:.0f}%"
        alone = np.where(k, own, np.nan)
        h = hold(alone, d.use & k, 1, d.day)
        if (d.use & k).sum(axis=1).mean() >= 15:
            out[f"book of {word} coins alone"] = both(d, d.net(h))
    out |= without_best(d, net["e1"], held)
    out["double costs"] = both(d, d.net(held, times=2.0))
    out["25 bp a side"] = both(d, d.net(held, fee=0.0025))
    g = x["g24"][d.k]
    out["entry one hour later"] = both(d, d.net(held, f=g, hs=x["hs_late"][d.k],
                                                e=readings(g, d.use, d.cls, d.beta)))
    late = np.vstack([np.full((1, own.shape[1]), np.nan), own[:-1]])
    out["forecast one day old"] = both(d, d.net(d.held(np.where(d.use, late, np.nan))))
    for back in (1, 3):                                       # decisions, four hours each
        old = z["monthly"][m][np.maximum(d.k - back, 0)][:, :, c]
        out[f"forecast {4 * back} hours old"] = both(d, d.net(d.held(np.where(d.use, old, np.nan))))
    k = np.asarray(d.time.year >= 2023)
    part = [verdict(net[n][k], d.time[k], "week") for n in ("e1", "eb")]
    a, b = (f"{q['estimate'] * 1e4:.1f}" for q in part)
    out["2023 and 2024 together"] = f"{a} / {b} (p {max(q['p'] for q in part):.3f})"
    paid_a_unit = np.nansum(average(d.e["e1"], held)) / traded.sum()
    out["cost a side that eats the gain, bp"] = f"{paid_a_unit * 1e4:.1f}"
    out["cost a side as charged, bp"] = f"{paid.sum() / traded.sum() * 1e4:.1f}"
    p = x["p24"][d.k]
    on = d.use & np.isfinite(p)
    e = readings(p, on, d.cls, d.beta)
    out["perpetuals, 5 bp, funding paid"] = both(d, d.net(held & on, 0.0005, f=p, hs=x["p_hs"][d.k],
                                                          e=e))
    spot = readings(d.f, on, d.cls, d.beta)
    out["spot, only coins with a perpetual"] = both(d, d.net(held & on, e=spot))
    out["without the band"] = both(d, d.net(hold(own, d.use, 1, d.day, stay=4)))
    # forecasts at other hours of the day, same rule
    for hour in (4, 8, 12, 16, 20):
        o = Day(x, hour)
        out[f"decided at {hour:02d}:00"] = both(o, o.net(o.held(z["monthly"][m][o.k][:, :, c])))
    for s in ("quarterly", "yearly"):
        out[f"fitted {s}"] = both(d, d.net(d.held(z[s][m][d.k][:, :, c])))
    out |= shifted(d, own, real)
    out["histories of other coins at least as good"] = dealt(d, own, real)
    use = d.use
    for word, v in (("beta", d.beta), ("volatility", d.vol), ("return of 24 h", x["past24"][d.k]),
                    ("return of 7 days", x["past168"][d.k]), ("return of 28 days",
                                                              x["past672"][d.k]),
                    ("bought less sold, 24 h", x["imb24"][d.k])):
        out[f"forecast goes with {word}"] = f"{row_corr(own, v, use):.2f}"
    b = np.where(held, d.beta, np.nan)
    everyone = np.nanmean(np.where(use, d.beta, np.nan))
    out[f"mean beta held (all: {everyone:.2f})"] = f"{np.nanmean(b):.2f}"
    market = average(d.f, use)
    s = net["e1"]
    ok = np.isfinite(s) & np.isfinite(market)
    out["slope of the gain on the market"] = f"{np.polyfit(market[ok], s[ok], 1)[0]:.3f}"
    up = market > 0
    out["days the market rose; fell"] = f"{mean(s[up])}; {mean(s[~up])}"
    n = flat(own, d.vol, d.beta, use)
    sp = spread(n, d.e["eb"])
    out["neutral spread"] = cell(verdict(sp, d.time, "week"))
    out |= absolute(d, held)
    return out


def main() -> None:
    x = Data()
    z = {s: forecasts(x, s, (1, 2) if s == "quarterly" else (1, 2, 3, 4, 5))
         for s in ("monthly", "quarterly", "yearly")}
    t = pd.DataFrame({m: probe(x, z, m) for m in MODELS})
    t.to_csv(WORK / "probes.csv")
    print(t.to_string())
    d = Day(x)
    seeds = {}
    for s in (1, 2, 3, 4, 5):
        one = forecasts(x, "monthly", seeds=(s,), models=("M2",))["M2"][d.k][:, :, 1]
        seeds[f"M2, seed {s} alone"] = {"book": both(d, d.net(d.held(one))), "spread": cell(
            verdict(spread(flat(one, d.vol, d.beta, d.use), d.e["eb"]), d.time, "week"))}
    dense = forecasts(x, "yearly", models=("MF",))["MF"][d.k][:, :, 1]
    seeds["MF, yearly (beside)"] = {"book": both(d, d.net(d.held(dense))), "spread": cell(
        verdict(spread(flat(dense, d.vol, d.beta, d.use), d.e["eb"]), d.time, "week"))}
    seeds = pd.DataFrame(seeds).T
    seeds.to_csv(WORK / "seeds.csv")
    print(seeds.to_string())
    # holding all coins and Bitcoin, on the same days
    held = d.use & np.isfinite(d.f)
    print("all coins in equal parts", absolute(d, held))
    btc = np.zeros_like(held)
    btc[:, int(x.d["btc"])] = True
    print("Bitcoin", absolute(d, btc))


if __name__ == "__main__":
    main()
