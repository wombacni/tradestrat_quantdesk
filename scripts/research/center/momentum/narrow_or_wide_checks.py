# ruff: noqa: E501
"""Checks of narrow_or_wide.py before any real figure (section 8 of the plan, additions e and f). Made-up numbers only.

    python narrow_or_wide_checks.py engine            (vi) redrawn books, (vii) look-ahead, (viii) same path as best_stock
    python narrow_or_wide_checks.py null N SEED       (ii), (iii), (v): N markets without order in every place
    python narrow_or_wide_checks.py plant N SEED      (iv): N markets with a planted lead of the best three
    python narrow_or_wide_checks.py real              phase 2 only: the two checks that touch real returns

Made-up markets, monthly steps, the engine and the choices of the screen: stocks 380 names, 252 dates; own volatility of the names in
the slice 35% a year; industries 49 names, 1,134 months, own volatility 16.6%; countries 24 names, 420 months, 13.0% (both from the
plan's growth costs of 0.4 and 0.2). "Unequal": own volatility differs between names (log spread 0.4, 0.3, 0.25, the skeptic's
assumption). One common factor, 8% a year with 16% volatility; every name the same expected return at every time.
"""

from __future__ import annotations

import sys
import time

import narrow_or_wide as nw
import numpy as np
import pandas as pd
from scipy.stats import binomtest, chisquare

MARKET = {"stocks": dict(U=380, n=252, own=0.35, own_unequal=0.285, spread=0.4), "industries": dict(U=49, n=1134, own=0.166, own_unequal=0.166, spread=0.3),
          "countries": dict(U=24, n=420, own=0.130, own_unequal=0.130, spread=0.25)}
BOOKS = 400
FOUND = (nw.CFG["reading"]["joined_score"], nw.CFG["reading"]["single_place_score"])


def market(name: str, unequal: bool, boost: float, rng) -> nw.Place:
    """``boost``: extra return a year of a name in every month after it was among the best three at a date whose book still runs."""
    a, c = MARKET[name], nw.CFG["places"][name]
    w, s, H, U = c["watch_months"], c["skip_months"], c["hold_months"], a["U"]
    T = w + a["n"] + 1
    v = np.exp(a["spread"] * rng.standard_normal(U)) if unequal else np.ones(U)
    v = (a["own_unequal"] if unequal else a["own"]) * v / (v**2).mean() ** 0.5
    f = 0.08 / 12 + 0.16 / 12**0.5 * rng.standard_normal(T)
    r = np.maximum(0.003 + f[:, None] + v / 12**0.5 * rng.standard_normal((T, U)), -0.95)
    r[0] = 0
    if boost:
        px, extra = np.ones(U), np.zeros((T + H + 1, U), bool)
        level = np.ones((T, U))
        for t in range(1, T):
            r[t] += boost / 12 * extra[t]
            px = px * (1 + r[t])
            level[t] = px
            if t >= w:
                extra[t + 1 : t + 1 + H, np.argsort(-(level[t - s] / level[t - w]), kind="stable")[:3]] = True
    else:
        level = np.cumprod(1 + r, axis=0)
    days = pd.date_range(end="2021-12-31", periods=T, freq="ME")
    return nw.Place(name, days, level, np.ones((T, U), bool), np.arange(T), 0, [f"n{i}" for i in range(U)], None, None, lambda m: level[m - s] / level[m - w] - 1, w, c)


def one(name: str, unequal: bool, boost: float, rng) -> dict:
    pl = market(name, unequal, boost, rng)
    sel = nw.choices(pl, pl.cfg["slice"], BOOKS, int(rng.integers(1 << 31)), 3)
    S, R, B = (nw.run(pl, sel, w, 3, draws=d)["V"] for w, d in (("slice", 1), ("real", 1), ("random", BOOKS)))
    out = {}
    spans = {"full": (0, len(pl.marks) - 1)} | ({"2016": (175, len(pl.marks) - 1), "2001": (0, 175)} if name == "stocks" else {})
    for k, v in spans.items():
        for kind, g in {pl.main: pl.groups[pl.main], "one": [[0]]}.items():
            f, r = nw.figures(B, S, g, v), nw.figures(R, S, g, v)
            o = nw.order_score(f, r)
            tag = "one" if kind == "one" else "main"
            out |= {f"{k} {tag} {i}": o[i] for i in ("place mean", "place growth", "score", "k", "sd")}
            out[f"{k} {tag} growth score"] = float((r["growth"][0, 0] - np.median(f["growth"][0])) / (f["growth"][0].std() * max(1, o["k"])))
            out[f"{k} {tag} lead"] = float(r["mean"][0, 0] - nw.figures(S, S, g, v)["mean"][0, 0])
            out[f"{k} {tag} active"] = float(np.median(f["active"][0]))
    t = nw.spread_table(pl, sel)
    out["own"] = float((t.S2.mean() * 12 / pl.hold) ** 0.5)
    return out


def many(name: str, unequal: bool, boost: float, n: int, seed: int) -> pd.DataFrame:
    rng = np.random.default_rng([seed, list(MARKET).index(name), int(unequal), round(boost * 1e4)])
    return pd.DataFrame([one(name, unequal, boost, rng) for _ in range(n)])


def pc(x) -> str:
    x = np.asarray(x)
    a = binomtest(int(x.sum()), len(x)).proportion_ci(0.95, "wilson")
    return f"{x.mean():.1%} [{a.low:.1%}, {a.high:.1%}]"


def tenths(x) -> str:
    h = np.histogram(x, np.linspace(0, 1, 11))[0]
    return " ".join(f"{v / len(x):.3f}" for v in h) + f"  chi-square p {chisquare(h).pvalue:.2f}"


def null(n: int, seed: int) -> None:
    for unequal in (False, True):
        t0, out = time.time(), {}
        print(f"\n===== no order, own volatility {'UNEQUAL' if unequal else 'equal'}, {n} markets a place, {BOOKS} books each", flush=True)
        for name in MARKET:
            x = out[name] = many(name, unequal, 0.0, n, seed)
            x.to_parquet(nw.OUT / f"checks/checks_null_{name}_{'unequal' if unequal else 'equal'}_{seed}.parquet")
            print(f"{name:11s} own volatility in the slice {x.own.mean():.3f}; active volatility of the random threes {x['full main active'].mean():.4f}, one start {x['full one active'].mean():.4f}")
            print(f"   mean-return score: mean {x['full main score'].mean():+.3f} (s.e. {x['full main score'].std() / n**0.5:.3f}), sd {x['full main score'].std():.2f}; k {x['full main k'].median():.2f}; "
                  f"above 1.645 {pc(x['full main score'] > FOUND[0])}, above 2.13 {pc(x['full main score'] > FOUND[1])}; growth score mean {x['full main growth score'].mean():+.2f}")
            print("   one start, place in mean return by tenths:", tenths(x["full one place mean"]))
            print("   one start, place in growth by tenths:     ", tenths(x["full one place growth"]))
            print("   headline book, place in mean by tenths:   ", tenths(x["full main place mean"]))
            print(f"   lead of the real three over the slice: {x['full main lead'].mean():+.4f} (s.e. {x['full main lead'].std() / n**0.5:.4f})", flush=True)
        j = sum(x["full main score"].to_numpy() for x in out.values()) / 3**0.5
        anyone = np.maximum.reduce([x["full main score"].to_numpy() for x in out.values()]) >= FOUND[1]
        print(f"joined score: mean {j.mean():+.3f}, sd {j.std():.2f}, reaches 1.645: {pc(j >= FOUND[0])}; any single place reaches 2.13: {pc(anyone)}; either: {pc(anyone | (j >= FOUND[0]))}")
        x = out["stocks"]
        a, b, e = x["full main place mean"] < 0.2, x["2016 main place mean"] < 0.2, x["2001 main place mean"] < 0.2
        print(f"FIRE RATE, six parts below the 20th percentile in mean return: 2001-2021 {pc(a)}; 2016-2021 {pc(b)}; BOTH {pc(a & b)}; (2001-2015 and 2016-2021, which share no month: {pc(e & b)}); took {time.time() - t0:.0f} s", flush=True)


def plant(n: int, seed: int) -> None:
    # boost needed for a lead over the slice: pilot, then the run with other random numbers
    for unequal in (False, True):
        print(f"\n===== planted lead of the best three over their slice, own volatility {'UNEQUAL' if unequal else 'equal'}, {n} markets", flush=True)
        for name, leads in (("stocks", (0.15, 0.069)), ("industries", (0.023,)), ("countries", (0.024,))):
            for lead in leads:
                share = 1.3 if name == "stocks" else 1.2
                m = max(60, n // 5)
                for _ in range(2):
                    got = many(name, unequal, lead * share, m, seed + 100)["full main lead"].mean()
                    share *= float(np.clip(lead / got, 0.6, 1.6))
                x = many(name, unequal, lead * share, n, seed)
                s = x["full main score"]
                print(f"{name:11s} lead wanted {lead:.3f}, measured {x['full main lead'].mean():.4f} (boost {lead * share:.3f}); score mean {s.mean():+.2f} sd {s.std():.2f}, k {x['full main k'].median():.2f}, active {x['full main active'].mean():.3f}; "
                      f"found at 1.645 {pc(s >= FOUND[0])}, at 2.13 {pc(s >= FOUND[1])}; middle place in mean {x['full main place mean'].median():.2f}; one start at 1.645 {pc(x['full one score'] >= FOUND[0])}", flush=True)


# ---------------------------------------------------------------- engine
def same_path(mk, pl, first, last) -> None:
    """(viii) the best three, one start: the new books against ``book`` of best_stock, day by day, after costs of 5 bp."""
    import run as bs

    sel = nw.choices(pl, pl.cfg["slice"], 2, 1, 3)
    b = nw.run(pl, sel, "real", 3, cost=5e-4, keep_daily=True)
    worst, days, mine = 0.0, 0, []
    for p in range(6):
        v, log = bs.book(mk, 6, 6, 3, first, last, p, lag=1, cost=5e-4)
        x = pd.Series(b["daily"][p, :, 0], mk.days).loc[: v.index[-1]].dropna()
        assert x.index.equals(v.index), (p, len(x), len(v))
        gap = (x / x.iloc[0] / (v / v.iloc[0]) - 1).abs().max()
        worst, days = max(worst, float(gap)), days + len(v)
        names = [[pl.names[k] for k in s["cols"][:3]] for s in sel[p::6]][: len(log)]
        assert names == [z[1] for z in log], p
        mine.append(x)
    print(f"(viii) same path as book of best_stock: six starts, {days} days, all choices equal, largest relative gap {worst:.1e}")
    start = max(x.index[0] for x in mine)
    r = pd.concat([(x.loc[start:]).pct_change() for x in mine], axis=1).mean(axis=1).iloc[1:]
    q = bs.mean_book(mk, 6, 6, 3, first, last)[0]
    print(f"       mean of the starts against mean_book: largest gap of a daily return {float((r - q).abs().max()):.1e}")


def engine() -> None:
    c = nw.CFG["places"]["stocks"]
    d = nw.made_up_stocks(np.random.default_rng(5), 0.4)
    pl = nw.stock_place(d, d["sector"])
    same_path(pl.market, pl, pd.Timestamp(c["first"]), pl.days[-1])

    # turnover against the sum over all names, and the value against holdings of shares, for 40 random books, one part
    sel = nw.choices(pl, c["slice"], 40, 3, 5)
    b = nw.run(pl, sel, "random", 5, cost=5e-4, draws=40, keep_daily=True)
    worst = 0.0
    for q in range(40):
        money, held, prev = 1.0, np.zeros(pl.px.shape[1]), None
        for s in sel[2::6]:
            now = np.nan_to_num(pl.px[s["a"]]) * held
            if prev is not None:
                money = now.sum()
            w = np.zeros_like(held)
            w[s["cols"][s["top"][q, :5]]] = 0.2
            money *= 1 - 5e-4 * np.abs(w - now / max(now.sum(), 1e-300) * (prev is not None)).sum()
            with np.errstate(invalid="ignore"):
                held = np.where(w > 0, w * money / pl.px[s["a"]], 0)
            prev = s
        worst = max(worst, abs((np.nan_to_num(pl.px[-1]) * held).sum() / b["daily"][2, -1, q] - 1))
    print(f"       random fives kept as numbers of shares, one part, costs on every trade: largest gap of the final value {worst:.1e}")

    # (vi) mean return of the books against the slice, holding time by holding time, before costs
    for lab, redraw in (("redrawn at every date", True), ("numbers kept (the rule of the plan)", False)):
        for N in (1, 3, 10):
            s = nw.choices(pl, c["slice"], nw.CFG["draws"], [nw.CFG["seed"], 9], 10, redraw)
            g = np.array([(pl.px[z["b"], z["cols"]] / pl.px[z["a"], z["cols"]])[z["top"][:, :N]].mean(axis=1) - (pl.px[z["b"], z["cols"]] / pl.px[z["a"], z["cols"]]).mean() for z in s])
            m = g.mean(axis=0)                                                       # one figure a book
            print(f"(vi)   {lab}, {N:2d} names: mean return of a holding time less the slice's {1e4 * m.mean():+.2f} bp, standard error over books {1e4 * m.std() / len(m) ** 0.5:.2f} bp")
    s = nw.choices(pl, c["slice"], nw.CFG["draws"], nw.CFG["seed"], 3)
    f = np.concatenate([np.bincount(z["top"][:, :3].ravel(), minlength=len(z["cols"])) / z["top"][:, :3].size * len(z["cols"]) for z in s[20:]])
    print(f"       numbers kept: how often a name is held against an even draw, over names and dates: mean {f.mean():.3f}, sd {f.std():.3f} (chance alone {((len(s[30]['cols']) / 3 - 1) / nw.CFG['draws']) ** 0.5:.3f})")

    # (vii) look-ahead
    rng = np.random.default_rng(11)
    base = nw.choices(pl, c["slice"], 200, 7, 20)
    bad = checked = 0
    for t in (900, 2500, 4100, 5000):
        for how in ("prices", "membership and ends"):
            z = {k: (v.copy() if hasattr(v, "copy") else v) for k, v in d.items()}
            if how == "prices":
                z["close"].iloc[t + 1 :] *= np.exp(0.6 * rng.standard_normal((len(z["close"]) - t - 1, z["close"].shape[1])))
            else:
                k = rng.choice(z["close"].shape[1], 150, replace=False)
                z["close"].iloc[t + 1 :, k] = np.nan
                z["member"].iloc[t + 1 :, k] = False
            new = nw.choices(nw.stock_place(z, d["sector"]), c["slice"], 200, 7, 20)
            day = pl.days[t]
            old = [x for x in base if x["day"] <= day]
            for x, y in zip(old, new, strict=False):
                checked += 1
                bad += not (x["day"] == y["day"] and np.array_equal(x["cols"], y["cols"]) and np.array_equal(x["top"], y["top"]))
            after = sum(not np.array_equal(x["cols"], y["cols"]) for x, y in zip(base[len(old) :], new[len(old) :], strict=False))
            print(f"(vii)  {how} changed after {day.date()}: {len(old)} choices up to that day, {bad} differ; later ones that differ {after} of {len(base) - len(old)}")
    for name in ("industries", "countries"):
        a = nw.load_made_up(name, 4)
        s0 = nw.choices(a, a.cfg["slice"], 200, 7, 5)
        for t in (150, 300):
            b2 = nw.load_made_up(name, 4)
            b2.px[t + 1 :] *= np.exp(0.3 * rng.standard_normal(b2.px[t + 1 :].shape))
            s1 = nw.choices(b2, a.cfg["slice"], 200, 7, 5)
            same = [np.array_equal(x["cols"], y["cols"]) and np.array_equal(x["top"], y["top"]) for x, y in zip(s0, s1, strict=True)]
            n = sum(x["day"] <= a.days[t] for x in s0)
            print(f"(vii)  {name}, prices changed after {a.days[t].date()}: {n} choices up to that day, {n - sum(same[:n])} differ; the one a month later {'is the same (the ranking ends a month earlier)' if same[n] else 'differs'}, then {sum(not z for z in same[n + 1 : n + 25])} of 24 differ")


def real() -> None:
    """Phase 2: the same path on real prices, and the 12.2% a year of 2001 to 2014."""
    import run as bs

    pl = nw.load_real("stocks", own_table=True)
    same_path(pl.market, pl, pd.Timestamp("2001-01-01"), pl.days[-1])
    r = bs.mean_book(pl.market, 6, 6, 3, pd.Timestamp("2001-01-01"), pd.Timestamp("2014-12-31"))[0]
    print(f"mean of the starts 2001 to 2014: {bs.figures(r, pl.market)['a year']:.1%} a year, best_stock says 12.2%")


if __name__ == "__main__":
    (nw.OUT / "checks").mkdir(parents=True, exist_ok=True)
    k = sys.argv[1]
    if k in ("null", "plant"):
        {"null": null, "plant": plant}[k](int(sys.argv[2]), int(sys.argv[3]))
    else:
        {"engine": engine, "real": real}[k]()
