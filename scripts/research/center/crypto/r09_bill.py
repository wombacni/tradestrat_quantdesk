# ruff: noqa: E501, B905
"""crypto-r09: scatter by the minute of the two forms, chances, money, largest loss. No signed mean is computed.

    python r09_bill.py     -> notes/crypto-r09_bill.txt, <store>/nl_results/center/crypto/r09/cases.csv (no price in it)
"""
import numpy as np
import pandas as pd
import r09_quality as ql
import r09_scatter as s

NOTE = s.NOTE.with_name("crypto-r09_bill.txt")
FORMS = {"form 1, -5 to +1": (-5, 1), "form 2, +1 to +15": (1, 15)}
MIN = pd.Timedelta("1min")
rng = np.random.default_rng(s.SEED)


def cases() -> pd.DataFrame:
    """Stamps expected at -0.3% or lower 15 minutes ahead, the filter in dollars, both moves unsigned and unprinted."""
    k = pd.read_parquet(s.OUT / "known.parquet")
    k = k[(k.e15 <= -0.003) & ~(k.day < 1e6) & (k.stamp <= "2024-12-31 20:00")]
    rows = []
    for sym, g in k.groupby("plain"):
        days = sorted({d for x in g.stamp for d in ((x - 20 * MIN).normalize(), (x + 60 * MIN).normalize())})
        files = [ql.EXT / f"raw/data/futures/um/daily/klines/{sym}/1m/{sym}-1m-{d:%Y-%m-%d}.zip" for d in days]
        b = pd.concat([ql.bars(f) for f in files if f.exists()]).drop_duplicates("at").set_index("at").sort_index()
        o, q = b.open.where(b.quote > 0), b.quote
        for x in g.itertuples():
            r = {"plain": sym, "stamp": x.stamp, "e15": x.e15, "e5": x.e5, "rate": x.rate, "hours": x.hours,
                 "usd": q.reindex(pd.date_range(x.stamp - 20 * MIN, periods=5, freq="1min")).sum(),
                 "minute": q.reindex([x.stamp + MIN]).sum()}
            for f, (a, z) in FORMS.items():
                p = o.reindex([x.stamp + a * MIN, x.stamp + z * MIN]).to_numpy()
                r[f] = 1e4 * (p[1] / p[0] - 1)
            rows.append(r)
    t = pd.DataFrame(rows)
    t = t[t.usd >= 1e5].sort_values(["stamp", "e15"]).reset_index(drop=True)
    return t[t.groupby("stamp").cumcount() < 5].reset_index(drop=True)


def worst(x: pd.DataFrame, form: str, net: float, a_year: float, stake: float = 0.2) -> tuple[float, float]:
    """Largest loss within a year, share of the capital, fixed stakes: middle and 1 in 10 of 4,000 years.
    Whole case-days are drawn, each time with a new sign, as many as give `a_year` cases."""
    g = x.groupby(x.stamp.dt.normalize())[form].agg(["sum", "size"])
    move, n = g["sum"].to_numpy() * stake / 1e4, g["size"].to_numpy()
    out = []
    for _ in range(4000):
        many = rng.poisson(a_year / n.mean() / 365, 365)
        i = rng.integers(0, len(g), many.sum())
        pnl = rng.choice([-1.0, 1.0], len(i)) * move[i] + net * n[i] * stake / 1e4
        day = np.bincount(np.repeat(np.arange(365), many), weights=pnl, minlength=365)
        path = 1 + np.r_[0, day.cumsum()]
        out.append((1 - path / np.maximum.accumulate(path)).max())
    return float(np.median(out)), float(np.quantile(out, 0.9))


def main() -> None:
    lines = []

    def say(x: str) -> None:
        lines.append(x)
        print(x)

    t = cases()
    t[["plain", "stamp", "e15", "e5", "rate", "hours", "usd"]].to_csv(s.OUT / "cases.csv", index=False)
    day = t.stamp.dt.normalize()
    sign = pd.Series(rng.choice([-1.0, 1.0], day.nunique()), index=sorted(day.unique()))
    x = t.copy()
    for f in FORMS:
        x[f] = t[f] * day.map(sign)
    del t
    say("bp; every move times one random sign a day, no mean computed, payment left out; at most five contracts a stamp")
    for lab, y in (("2021-2023", x.stamp < "2024"), ("2024", x.stamp >= "2024"), ("2021-2024", x.stamp >= "2021")):
        g = x[y]
        say(f"\n{lab}: {len(g)} cases, {day[y].nunique()} days, {g.plain.nunique()} contracts, {g.stamp.nunique()} moments; expected {1e4 * g.e15.mean():.0f}, paid {1e4 * g.rate.mean():.0f} (middle {1e4 * g.rate.median():.0f})")
        for f in FORMS:
            v = g[f].dropna()
            e = s.error(v, day)
            say(f"  {f:18s} n {len(v):5d} sd {v.std():5.0f} | 1 in 100 {v.quantile(.01):6.0f}, worst {v.min():6.0f} | error {e:5.1f} | seen net 5, 10, 20 bp: {s.chance(5, e):3.0f} {s.chance(10, e):3.0f} {s.chance(20, e):3.0f} | seen in 80 of 100: {2.49 * e:.0f} bp")
    a = x[x.stamp >= "2024"]
    say(f"\nUSD 2,000 as a share of the dollars traded in the five minutes used by the filter: middle {2000 / a.usd.median():.2%}, 90% {2000 / a.usd.quantile(.1):.2%}; of the second minute after the stamp {2000 / a.minute.median():.2%}, {2000 / a.minute.quantile(.1):.2%}")
    say("\nmoney on USD 10,000, five places of 2,000, cases a year as in 2024 and in 2026 (paid at -0.3% or lower, at most five a stamp, tradability unknown)")
    n24, n26 = len(a), 6911 * 365 / 334
    for f in FORMS:
        for net in (0, 5, 10, 20):
            y = x.dropna(subset=[f])
            (m, w), (m6, w6) = worst(y, f, net, n24), worst(y, f, net, n26)
            say(f"  {f:18s} net {net:2d} bp: {n24 * 2000 * net / 1e4:6.0f} USD a year ({n24 * 0.2 * net / 1e4:.0%}), largest loss middle {m:.0%}, 1 in 10 {w:.0%} | count of 2026: {n26 * 2000 * net / 1e4:6.0f} ({n26 * 0.2 * net / 1e4:.0%}), {m6:.0%}, {w6:.0%}")
    NOTE.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
