# ruff: noqa: E501
"""crypto-r07, skeptic: checks of the finished look on the 35 most traded perpetuals. Forms fixed in notes/crypto-r07_skeptic.md.

Prices end on 1 January 2025, 00:00. No setting is searched; no result here is a variant to pass on.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from r07_edge import YEARS, B, S, fifths, flat, load, on_contracts, traded, universe  # noqa: E402


def ols(y, x, lags=7):
    """Coefficients and Newey-West errors; a constant is added in front."""
    X = np.column_stack([np.ones(len(y)), x])
    inv = np.linalg.inv(X.T @ X)
    b = inv @ X.T @ y
    u = X * (y - X @ b)[:, None]
    m = u.T @ u
    for q in range(1, lags + 1):
        g = u[q:].T @ u[:-q]
        m += (1 - q / (lags + 1)) * (g + g.T)
    return b, np.sqrt(np.diag(inv @ m @ inv))


def prices(days):
    get = {q: np.load(B / f"um_60/{q}.npy", mmap_mode="r") for q in ("open", "close", "funding")}
    n, hours = get["close"].shape
    row = ((days - (pd.Timestamp("2025-01-01") - pd.Timedelta(hours=hours))) // pd.Timedelta(hours=1)).to_numpy() - 1
    o = np.asarray(get["open"], float)
    c = pd.DataFrame(np.asarray(get["close"], float).T).ffill(limit=72).to_numpy().T
    cf = np.concatenate([np.zeros((n, 1)), np.cumsum(np.nan_to_num(np.asarray(get["funding"], float)), 1)], 1)
    return o, c, cf, row


def shifted(o, c, cf, row, late):
    """Return less funding from (01:00 + late) of the day to the same hour of the next; days whose end lies after 2024 are cut at the last hour."""
    last = c.shape[1] - 1
    a, b = row[:-1] + 2 + late, np.minimum(row[1:] + 2 + late, last)
    pa = np.where(np.isfinite(o[:, a]), o[:, a], c[:, a - 1])
    pb = np.where(np.isfinite(o[:, b]), o[:, b], c[:, b - 1])
    return (pb / pa - 1).T, (cf[:, b] - cf[:, a]).T


def line(word, y, yr):
    print(f"  {word:44s} {y.mean():6.1f} +- {y.std() / np.sqrt(len(y)):4.1f} |", "  ".join(f"{q}: {y[yr == q].mean():5.1f}" for q in YEARS))


def main():
    d = load()
    u, days = universe(d), d["days"]
    yr = days.year.to_numpy()[:-1]
    n = flat(np.where(u, d["z"], np.nan), d["vol"], d["beta"])
    x = on_contracts(fifths(n), d["pick"])
    o, c, cf, row = prices(days)
    ret, fund = shifted(o, c, cf, row, 0)
    w, pl = x[:-1], None
    pl = np.nan_to_num(w * (ret - fund)) * 1e4
    edge = pl.sum(1)
    t = np.r_[np.abs(x[0]).sum(), traded(x)][:-1]
    net = (edge - 2.5 * t) / 2
    print("0. AS IT STANDS (must be 35.0; 49.1, 41.4, 14.7)")
    line("edge", edge, yr)
    b, e = ols(edge, np.zeros((len(edge), 0)))
    print(f"  Newey-West error of the mean {e[0]:.1f}; link of a day with the day before {np.corrcoef(edge[1:], edge[:-1])[0, 1]:.2f}")

    print("\n1. BESIDE THE WEEK BOOK (bp a day; % a year = x 3.65)")
    k = pd.read_parquet(S / "center/ml_coin_week_rank_v2/check/daily.parquet", filters=[("date", "<", pd.Timestamp("2025-01-01"))])
    wk = k[k.form == "stakes"].set_index("date")["net"].astype(float) * 1e4
    day = pd.Series(net, days[:-1])
    j = pd.concat([day.rename("day"), wk.rename("week")], axis=1).dropna()
    y = j.index.year.to_numpy()
    print(f"  {len(j)} days {j.index[0].date()} to {j.index[-1].date()}; a year: day {j.day.mean() * 3.65:.1f}, week {j.week.mean() * 3.65:.1f}; swing {j.day.std() * .191:.1f}, {j.week.std() * .191:.1f}")
    print("  link, day book with the week book of the day before, same day, day after:", [round(day.corr(wk.shift(q)), 2) for q in (1, 0, -1)])
    print("  by year", {q: round(j[y == q].corr().iloc[0, 1], 2) for q in YEARS}, "; months", round(j.groupby(j.index.to_period("M")).sum().corr().iloc[0, 1], 2), "; ranks", round(j.corr("spearman").iloc[0, 1], 2))
    for a, z in (("week", "day"), ("day", "week")):
        bad = j[a] <= j[a].quantile(.05)
        print(f"  on the worst 5% of days of the {a} book ({bad.sum()}): it {j[a][bad].mean():.0f}, the {z} book {j[z][bad].mean():.0f} bp; other below zero {100 * (j[z][bad] < 0).mean():.0f}%; link there {j[bad].corr().iloc[0, 1]:.2f}")
    for word, q in (("2022-24", y > 0), ("2022", y == 2022), ("2023", y == 2023), ("2024", y == 2024), ("2023-24", y > 2022)):
        for a, z in (("day", "week"), ("week", "day")):
            b, e = ols(j[a][q].to_numpy(), j[[z]][q].to_numpy())
            print(f"  {word:8s} {a:4s} on {z:4s}: alpha {b[0] * 3.65:6.1f}% a year +- {e[0] * 3.65:4.1f} (t {b[0] / e[0]:5.2f}), slope {b[1]:.2f}")
    h = (j.day / j.day.std() + j.week / j.week.std()) / 2 * j.week.std()
    print("  Sharpe ratio day, week, half and half at equal swing:", [round(v.mean() / v.std() * np.sqrt(365), 2) for v in (j.day, j.week, h)], "2024:", [round(v[y == 2024].mean() / v[y == 2024].std() * np.sqrt(365), 2) for v in (j.day, j.week, h)])

    print("\n2. LATE: the same targets every day, bp of the spread")
    base = edge
    for late in (3, 6, 12):
        r, f = shifted(o, c, cf, row, late)
        v = np.nan_to_num(w * (r - f)).sum(1) * 1e4
        line(f"{late} hours late", v, yr)
        e_ = ols(v - base, np.zeros((len(v), 0)))[1][0]
        print(f"      less than on time {(base - v).mean():.1f} +- {e_:.1f}")
    print("3. A DAY MISSED")
    v = np.nan_to_num(x[:-2] * (ret - fund)[1:]).sum(1) * 1e4
    line("yesterday's positions on today", v, yr[1:])
    gap = edge[1:] - v
    print(f"      the edge lost on a missed day {gap.mean():.1f} +- {ols(gap, np.zeros((len(gap), 0)))[1][0]:.1f}; swing of that difference {gap.std():.0f}")
    saved = (np.abs(x[1:-1] - x[:-2]).sum(1) + np.abs(x[2:] - x[1:-1]).sum(1) - np.abs(x[2:] - x[:-2]).sum(1))
    print(f"      trading saved {saved.mean():.2f} = {saved.mean() * 2.5:.1f} bp; positions held on from one day to the next {100 * np.minimum(np.abs(x[1:]), np.abs(x[:-1]))[np.sign(x[1:]) == np.sign(x[:-1])].sum() / np.abs(x[:-1]).sum():.0f}%")

    print("\n4. HIDDEN BETS: one regression of the edge")
    pool = on_contracts(u * 1.0, d["pick"])[:-1] > 0
    mean = np.nanmean(np.where(pool, ret - fund, np.nan), 1) * 1e4
    um = pd.read_csv(B / "coins.csv", dtype=str, keep_default_na=False)
    um = um[um.market == "um"].coin.str.split("/").str[0].to_numpy()
    btc = ret[:, np.flatnonzero(um == "BTCUSDT")[0]] * 1e4
    pick, rows = np.maximum(d["pick"], 0), np.broadcast_to(row[:, None], u.shape)
    now = c[pick, rows]
    sig = {f"return {q} d": now / c[pick, rows - 24 * q] - 1 for q in (1, 7, 28)}
    sig |= {"funding 7 d": cf[pick, rows + 1] - cf[pick, rows - 167], "volume": d["volu"], "volatility": d["vol"]}
    fac = {"mean of the 35": mean, "Bitcoin": btc}
    print("  beta of the edge to the mean coin, to Bitcoin alone:", [round(ols(edge, v[:, None])[0][1], 3) for v in (mean, btc)])
    for q, v in sig.items():
        f = np.nan_to_num(on_contracts(fifths(np.where(u, v, np.nan)), d["pick"])[:-1] * (ret - fund)).sum(1) * 1e4
        fac[q] = f
        line(f"fifths by {q}, high less low", f, yr)
        a = np.isfinite(n) & np.isfinite(v)
        print(f"      rank link with the ranking {np.nanmean([pd.Series(n[i][a[i]]).corr(pd.Series(v[i][a[i]]), method='spearman') for i in range(0, 1096, 5)]):.2f}")
    X = np.column_stack(list(fac.values()))
    for word, q in (("all", yr > 0), ("2024", yr == 2024)):
        b, e = ols(edge[q], X[q])
        print(f"  {word}: alpha {b[0]:.1f} +- {e[0]:.1f} (t {b[0] / e[0]:.1f});", ", ".join(f"{s} {v:.2f} (t {v / z:.1f})" for s, v, z in zip(fac, b[1:], e[1:], strict=True)))

    print("\n5. NAMES, DAYS, NEW CONTRACTS")
    by = pl.sum(0) / len(pl)
    order = np.argsort(-by)
    print("  best coins, bp a day:", [(um[q], round(by[q], 1)) for q in order[:6]], "worst:", [(um[q], round(by[q], 1)) for q in order[-4:]], "coins held", int((np.abs(w).sum(0) > 0).sum()))
    for q in (3, 5):
        line(f"without the best {q} coins", pl.sum(1) - pl[:, order[:q]].sum(1), yr)
    line("without the best 3 and the worst 3", pl.sum(1) - pl[:, np.r_[order[:3], order[-3:]]].sum(1), yr)
    first = np.array([np.flatnonzero(np.isfinite(q))[0] if np.isfinite(q).any() else 10 ** 9 for q in c])
    young = (row[:-1, None] - first[None]) < 24 * 90
    line("part of contracts under 90 days old", np.where(young, pl, 0).sum(1), yr)
    print(f"      share of the money in them {100 * np.abs(w)[young].sum() / np.abs(w).sum():.0f}%; by year", {q: round(100 * np.abs(w)[(yr == q)[:, None] & young].sum() / np.abs(w)[yr == q].sum()) for q in YEARS})
    print("  long, short, bp a day before costs, by year:", {q: (round(np.where(w > 0, pl, 0).sum(1)[yr == q].mean(), 1), round(np.where(w < 0, pl, 0).sum(1)[yr == q].mean(), 1)) for q in YEARS})
    half = pd.Series(edge, days[:-1]).resample("QS").agg(["mean", "std", "count"])
    print("  quarters", {f"{q.year}Q{q.quarter}": round(v, 1) for q, v in half["mean"].items()})
    so = np.sort(edge)
    print(f"  without the best 11 days {so[:-11].sum() / 1095:.1f}; without the best and the worst 11 {so[11:-11].sum() / 1095:.1f}; middle day {np.median(edge):.1f}; days above zero {100 * (edge > 0).mean():.0f}%; middle day by year", {q: round(np.median(edge[yr == q]), 1) for q in YEARS})
    slope, es = ols(edge, (np.arange(len(edge)) / 365)[:, None])
    print(f"  straight line through the days: {slope[1]:.1f} bp a year +- {es[1]:.1f}; it stands at {slope[0] + slope[1] * 3.96:.1f} in the middle of the 23 months; 2024 less 2022-23 {edge[yr == 2024].mean() - edge[yr < 2024].mean():.1f} +- {np.sqrt(edge[yr == 2024].var() / 365 + edge[yr < 2024].var() / 730):.1f}")
    high = np.load(B / "um_60/high.npy", mmap_mode="r") if (B / "um_60/high.npy").exists() else None
    ti, ji = np.nonzero(w < 0)
    peak = np.array([np.nanmax((high if high is not None else c)[q, row[i] + 2:row[i] + 26]) / (o[q, row[i] + 2] if np.isfinite(o[q, row[i] + 2]) else c[q, row[i] + 1]) - 1 for i, q in zip(ti, ji, strict=True)])
    print(f"  shorts that rose by the whole stake within the day: {(peak >= 1).sum()} of {len(peak)}; by half {(peak >= .5).sum()} (highs used: {high is not None})")
    a = np.argsort(pl.ravel())[:4]
    print("  worst single positions, bp of the spread:", [(str(days[q // 395].date()), um[q % 395], round(pl.ravel()[q])) for q in a])

    print("\n6. ALL COINS WITH A PERPETUAL, by year")
    xa = on_contracts(fifths(flat(np.where(d["have"], d["z"], np.nan), d["vol"], d["beta"])), d["pick"])
    ea = np.nan_to_num(xa[:-1] * (ret - fund)).sum(1) * 1e4
    line("edge", ea, yr)
    print("  share of 2024 in the mean: all", round(ea[yr == 2024].mean() / ea.mean(), 2), "the 35", round(edge[yr == 2024].mean() / edge.mean(), 2), "; coins with forecast and contract a day, middle and least, by year", {q: (int(np.median(d["have"][:-1][yr == q].sum(1))), int(d["have"][:-1][yr == q].sum(1).min())) for q in YEARS})
    rng = np.random.default_rng(7)
    r = []
    for _ in range(4000):
        i = [rng.choice(np.flatnonzero(yr == q), 365) for q in YEARS]
        r.append([edge[i[2]].mean() / np.mean([edge[q].mean() for q in i]), ea[i[2]].mean() / np.mean([ea[q].mean() for q in i])])
    print("  range (90%) of that share when days are drawn again: the 35", np.quantile(r, [.05, .95], 0)[:, 0].round(2), "all", np.quantile(r, [.05, .95], 0)[:, 1].round(2))

    print("\n7. ARITHMETIC")
    g = np.nan_to_num(ret)
    drift = [np.abs(x[i] - x[i - 1] * (1 + g[i - 1])).sum() for i in range(1, 1095)]
    print(f"  traded a day with drift {np.mean(drift):.2f} against {t[1:].mean():.2f}")
    r = net / 1e4
    eq = np.cumprod(1 + r)
    print(f"  compounding: {100 * (eq[-1] ** (365 / 1095) - 1):.1f}% a year, largest loss {100 * (1 - eq / np.maximum.accumulate(np.r_[1, eq])[1:]).max():.1f}%; 2024 alone {100 * (np.prod(1 + r[yr == 2024]) - 1):.1f}%, fixed stake {100 * r[yr == 2024].sum():.1f}%")
    for q in YEARS:
        cu = np.r_[0, np.cumsum(r[yr == q])]
        print(f"  {q}: swing {np.std(r[yr == q]) * 1911:.1f}%, largest loss {100 * (np.maximum.accumulate(cu) - cu).max():.1f}%")
    from r06_chances import book
    for e_ in (14.7, 10.0, 6.1):
        z = book(1.0, 2.0, t.mean(), e_, 2.5, edge.std() / 2, np.random.default_rng(1))
        print(f"  at {e_}: {z['% a year']:.1f}% a year, largest loss {z['loss, middle']:.0f}; {z['loss, 1 in 10']:.0f}; seen {z['seen 23 months']:.0f}")
    pd.DataFrame({"date": days[:-1], "edge": edge, "traded": t}).to_csv(sys.argv[1], index=False)


if __name__ == "__main__":
    main()
