# ruff: noqa: E501
"""crypto-r07: does the stored day-ahead ranking earn twice its cost on the 35 most traded perpetuals, at 2.5 bp a trade?

    python r07_edge.py --counts   turnover, coins, and the swing of RANDOM fifths; no return of the ranking -> notes/crypto-r07_counts.txt
    python r07_edge.py            the one look of the plan on rounds/crypto-r07.md                         -> notes/crypto-r07_edge.txt

Read: stored forecasts (trees, 24 hours, fitted monthly) and tables that end on 1 January 2025, 00:00. Nothing later exists in them.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "scripts/research/center/models"), str(Path(__file__).parent)]
from r02_arithmetic import B, S, fifths, flat  # noqa: E402
from r06_chances import book, phi  # noqa: E402

COST, TOP, NEW_DAYS = 2.5, 35, 699
USDC = ROOT / "docs/research/center/departments/crypto/notes/crypto-r07_usdc_contracts.csv"
YEARS = (2022, 2023, 2024)


def load():
    T, f = np.load(S / "center/ml_coin_rank_ls/tables.npz", allow_pickle=True), np.load(S / "crypto_models/run/forecasts.npz")
    days, have = pd.DatetimeIndex(T["days"]), T["have"]
    assert len(days) == 1096 and days[-1] == pd.Timestamp("2024-12-31")
    times = pd.DatetimeIndex(f["times"])
    at = np.full(len(times), -1)
    at[times.get_indexer(days)] = np.arange(len(days))
    k = at[f["m"]] >= 0
    z = np.full(have.shape, np.nan)
    z[at[f["m"]][k], f["i"][k]] = f["monthly M1"][k][:, 1]
    return {"days": days, "have": have, "z": z, "names": T["names"], **{q: T[q] for q in ("volu", "vol", "beta", "pick")}}


def universe(d, n=TOP):
    """The n perpetuals with the largest median daily volume of the 30 days before the decision, among coins with a forecast."""
    v = np.where(d["have"], d["volu"], np.nan)
    return d["have"] & (pd.DataFrame(v).rank(axis=1, ascending=False, method="first").to_numpy() <= n)


def on_contracts(w, pick, n=395):
    out = np.zeros((len(w), n))
    t, j = np.nonzero(w)
    np.add.at(out, (t, pick[t, j]), w[t, j])
    return out


def outcomes(days):
    """Return and funding of every contract from 01:00 of the day to 01:00 of the next; the last day has no end and stays empty."""
    get = {q: np.load(B / f"um_60/{q}.npy", mmap_mode="r") for q in ("open", "close", "funding")}
    n, hours = get["close"].shape
    row = ((days - (pd.Timestamp("2025-01-01") - pd.Timedelta(hours=hours))) // pd.Timedelta(hours=1)).to_numpy() - 1   # hour that ends at 00:00
    ret, fund = np.full((len(days), n), np.nan), np.full((len(days), n), np.nan)
    for j in range(n):
        o, c = np.asarray(get["open"][j], float), pd.Series(np.asarray(get["close"][j], float)).ffill(limit=72).to_numpy()
        cf = np.r_[0, np.cumsum(np.nan_to_num(np.asarray(get["funding"][j], float)))]
        a, b = row[:-1] + 2, row[1:] + 2                                                 # the hour from 01:00 to 02:00
        pa, pb = np.where(np.isfinite(o[a]), o[a], c[a - 1]), np.where(np.isfinite(o[b]), o[b], c[b - 1])
        ret[:-1, j], fund[:-1, j] = pb / pa - 1, cf[b] - cf[a]
    return ret, fund


def traded(x):
    return np.abs(np.diff(x, axis=0)).sum(1)


def swing(v):
    return np.nanstd(v) * np.sqrt(365) * 100


def counts(d, u, ret, fund):
    yr = d["days"].year.to_numpy()
    w = fifths(flat(np.where(u, d["z"], np.nan), d["vol"], d["beta"]))
    x = on_contracts(w, d["pick"])
    t = traded(x)
    print("coins ranked a day; each side; traded a day (long side 1, short side 1); cost bp a day at 2.5; edge needed for twice")
    for y in ("all", *YEARS):
        k = np.ones(1096, bool) if y == "all" else yr == y
        m = t[k[1:]].mean()
        print(f"  {y}: {u[k].sum(1).mean():.1f}; {(w[k] > 0).sum(1).mean():.1f}; {m:.2f}; {m * COST:.2f}; {2 * m * COST:.2f}")
    print("least traded coin of the 35, USD million a day, median by year:", {y: round(float(np.median([np.nanmin(np.where(u[q], d['volu'][q], np.nan)) for q in np.flatnonzero(yr == y)]) / 1e6), 1) for y in YEARS})
    print("different coins by year:", {y: int(u[yr == y].any(0).sum()) for y in YEARS})
    rng, s = np.random.default_rng(20261231), []
    for _ in range(20):
        r = on_contracts(fifths(flat(np.where(u, rng.random(u.shape), np.nan), d["vol"], d["beta"])), d["pick"])
        s.append(np.nansum(r * (ret - fund), 1)[:-1] / 2)
    s = np.array(s)
    a = float(np.mean([swing(v) for v in s]))
    print(f"\nSWING of 20 books of RANDOM fifths (no forecast), fully paid: {a:.1f}% a year; by year", {y: round(float(np.mean([swing(v[yr[:-1] == y]) for v in s])), 1) for y in YEARS})
    sd = a * 100 / np.sqrt(365)                                                          # bp a day, fully paid
    m, cost = t.mean(), t.mean() * COST
    print(f"one day {sd:.0f} bp. Mean of 1,095 days known to +-{1.96 * 2 * sd / np.sqrt(1095):.1f} bp of the spread, of one year +-{1.96 * 2 * sd / np.sqrt(365):.1f}")
    need = {p: q * sd / np.sqrt(NEW_DAYS) for p, q in ((50, 1.645), (80, 1.645 + .842))}
    for p, v in need.items():
        print(f"  seen in {p} of 100 in 23 months: net {v * 3.65:.0f}% a year = spread of {2 * v + cost:.1f} bp a day before costs")
    for word, e in (("published, all coins on perpetuals, three years", 29.98), ("the same at 2024's strength", 20.5), ("half of that", 10.25)):
        net = (e - cost) / 2
        print(f"  {word}: spread {e:.1f}, net {net * 3.65:.0f}% a year, seen in {100 * phi(net * np.sqrt(NEW_DAYS) / sd - 1.645):.0f} of 100, edge over cost {e / cost:.1f}")
    return m


def look(d, u, ret, fund):
    yr = d["days"].year.to_numpy()[:-1]
    month = (yr - 2022) * 12 + d["days"].month.to_numpy()[:-1] - 1
    def run(pool):
        x = on_contracts(fifths(flat(np.where(pool, d["z"], np.nan), d["vol"], d["beta"])), d["pick"])
        held = x[:-1] != 0
        lost = (held & ~np.isfinite(ret[:-1])).sum()
        price = np.nansum(x * ret, 1)[:-1] * 1e4
        funding = -np.nansum(x * fund, 1)[:-1] * 1e4
        t = np.r_[np.abs(x[0]).sum(), traded(x)][:-1]
        return x, price, funding, t, lost
    late = pd.read_csv(ROOT / "docs/research/next-level/results/crypto_models/models.csv").query("schedule == 'monthly' and model == 'M1' and horizon == 24").iloc[0]
    fade = late.spread_year_2024 / late.spread_estimate
    rng = np.random.default_rng(20261230)
    draw = rng.integers(0, 36, (10_000, 36))
    x, price, funding, t, lost = run(u)
    edge = price + funding
    def ends(v):
        a, n = np.bincount(month, v, 36), np.bincount(month, minlength=36)
        return np.quantile(a[draw].sum(1) / n[draw].sum(1), [.025, .975])
    print(f"MAIN FORM. Days {len(edge)}; positions without a price, earning nothing: {lost}; fade used {fade:.3f}")
    print("bp a day of the spread, before costs: price + funding = edge; range (months drawn again); traded; cost at 2.5; edge over cost")
    for word, k in (("2022 to 2024", yr > 0), ("2022", yr == 2022), ("2023", yr == 2023), ("2024", yr == 2024), ("2023 and 2024", yr > 2022)):
        c = t[k].mean() * COST
        print(f"  {word}: {price[k].mean():.1f} + {funding[k].mean():.1f} = {edge[k].mean():.1f}; one error {edge[k].std() / np.sqrt(k.sum()):.1f}; {t[k].mean():.2f}; {c:.1f}; {edge[k].mean() / c:.2f}")
    print("  range of the three years", ends(edge).round(1))
    side = [np.nansum(np.where(x * s > 0, x, 0) * (ret - fund - np.nanmean(np.where(on_contracts(u * 1.0, d["pick"]) > 0, ret - fund, np.nan), axis=1, keepdims=True)), 1)[:-1].mean() * 1e4 for s in (1, -1)]
    print(f"  best fifth over the mean coin {side[0]:.1f}, worst fifth under it {side[1]:.1f}")
    sd, m = edge.std() / 2, t.mean()
    full = edge.mean() * fade
    print(f"\nJUDGED: three-year edge {edge.mean():.1f} x {fade:.3f} = {full:.1f} bp a day; twice the cost is {2 * m * COST:.1f}")
    print(f"swing of the fully paid book {sd * np.sqrt(365) / 100:.1f}% a year")
    out = [{"edge": word, **book(1.0, 2.0, m, e, c, sd, np.random.default_rng(1))} for word, e in (("three years", edge.mean()), ("strength of 2024", full), ("half of that", full / 2)) for c in (COST, 2 * COST)]
    print(pd.DataFrame(out).drop(columns="way").round(2).to_string(index=False))
    net = (edge - t * COST) / 2 / 1e4
    cum = np.r_[0, np.cumsum(net)]
    print(f"\nas it ran, 2.5 bp: {net.mean() * 36500:.1f}% a year on the fixed stake; largest loss {100 * (np.maximum.accumulate(cum) - cum).max():.1f}% of it; by year", {y: round(float(net[yr == y].sum() * 100), 1) for y in YEARS})
    print("best single month, bp a day of the spread it adds to the whole:", round(float(np.bincount(month, edge, 36).max() / len(edge)), 1), "; best 1% of days:", round(float(np.sort(edge)[-11:].sum() / len(edge)), 1))
    print("\nBESIDE IT, decides nothing: 2024, only coins that have a USDC contract since the month before (hindsight: they were chosen for being popular)")
    first = {a[:-4]: pd.Period(b) for a, b, _ in pd.read_csv(USDC).itertuples(index=False)}
    base = [str(n).split("/")[0].removesuffix("USDT") for n in d["names"]]
    um = pd.read_csv(B / "coins.csv", dtype=str, keep_default_na=False)
    um = um[um.market == "um"].coin.str.split("/").str[0].str.removesuffix("USDT").to_numpy()
    mon = d["days"].to_period("M")
    has = np.array([[p >= 0 and um[p] in first and first[um[p]] < mon[q] for p in d["pick"][q]] for q in range(1096)]) & d["have"]
    ok = has.sum(1) >= 20
    x, price, funding, t, lost = run(has & ok[:, None])
    k = ok[:-1]
    e = (price + funding)[k]
    print(f"  days {k.sum()} from {d['days'][:-1][k][0].date()}, coins {has[ok].sum(1).mean():.0f}, a side {(x[ok] > 0).sum(1).mean():.1f}; edge {e.mean():.1f}, one error {e.std() / np.sqrt(k.sum()):.1f}, traded {t[k].mean():.2f}; coins in the archive's list {len(base) and len(first)}")
    x0, p0, f0, _, _ = run(u)
    print(f"  the 35 most traded on the same days: {(p0 + f0)[k].mean():.1f}")


def main():
    d = load()
    u = universe(d)
    ret, fund = outcomes(d["days"])
    (counts if "--counts" in sys.argv else look)(d, u, ret, fund)


if __name__ == "__main__":
    main()
