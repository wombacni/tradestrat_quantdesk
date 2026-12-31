# ruff: noqa: E501, E731, E741, UP031, B905
"""momentum-r08: scatter without direction, chances, cost and money. One random sign per day is multiplied in before any sum, no seed, not kept;
only spreads are printed. 2022 and later: number of cases and the swing of the 60 days before, nothing after an opening."""

import numpy as np
import pandas as pd
from r08_build import OUT, S
from r08_cases import il
from scipy.stats import norm

LIM = pd.Timestamp("2022-01-01")
YEARS = {"2017 to 2021": 1238 / 252, "2022 to 2026": 1243 / 252}


def excess(c):
    """Auction-to-auction move of each case less like shares, times one random sign a day. Returns the signed-at-random values only."""
    a = pd.read_parquet(OUT / "auctions.parquet", columns=["label", "date", "o_px", "c_px"])
    days = pd.DatetimeIndex(np.sort(a.date.unique()))
    a["r"] = (a.c_px / a.o_px - 1) * 1e4
    px = pd.read_parquet(S / "ext/us_panel/close.parquet", filters=[("date", "<", LIM)])
    px = px if px.index.name == "date" else px.set_index("date")
    sig = (px / px.shift() - 1).rolling(60, min_periods=42).std().shift(1).stack().rename("sg").rename_axis(["date", "label"]).reset_index()
    g = il.members(days).stack().rename("gr").rename_axis(["date", "label"]).reset_index()
    a = a.merge(g[g.gr > 0], on=["date", "label"]).merge(sig, on=["date", "label"])
    a = a[a.r.abs() < 5000]
    a["third"] = np.ceil(a.groupby(["date", "gr"]).sg.rank(pct=True) * 3)
    a = a.merge(c[["date", "label"]].assign(case=True), on=["date", "label"], how="left")
    pool = a[a.case.isna()].groupby(["date", "gr", "third"]).r.agg(["mean", "size"]).reset_index()
    x = a[a.case.eq(True)].merge(pool, on=["date", "gr", "third"], how="left")
    x = x[x["size"] >= 5]
    s = pd.Series(np.random.default_rng().choice([-1., 1.], len(days)), index=days)
    f = x.date.map(s).to_numpy()
    return x.assign(e=(x.r - x["mean"]) * f, raw=x.r * f)[["date", "label", "e", "raw"]]


def main():
    x = pd.read_parquet(OUT / "cases_prices.parquet")
    x = x[x.res & (x.form == "known") & ~x.r201]
    c, late = x[(x.side == "down") & (x.date < LIM)], x[(x.side == "down") & (x.date >= LIM)]
    e = excess(c)
    e = e.merge(c[["date", "label", "ex", "list", "sig"]], on=["date", "label"])
    print("cases with both prints, like shares and no Rule 201:", len(e), "of", len(c), "on", e.date.nunique(), "days")

    def errors(q, col="e"):
        day = q.groupby("date")[col].agg(["mean", "sum", "size"])
        by_day = (day["mean"] ** 2).mean() ** .5 / len(day) ** .5
        by_case = (day["sum"] ** 2).sum() ** .5 / len(q)
        return by_day, by_case

    print("\nspread of a case, less like shares: %.0f bp; plain %.0f; of a day's mean %.0f" % ((e.e ** 2).mean() ** .5, (e.raw ** 2).mean() ** .5, (e.groupby("date").e.mean() ** 2).mean() ** .5))
    print("cases that moved over 10, 20, 30%% either way: %s in 100" % [round(100 * (e.raw.abs() > k).mean(), 1) for k in (1000, 2000, 3000)], "; largest %.0f%%" % (e.raw.abs().max() / 100))
    grow = late.sig.pow(2).mean() ** .5 / c.sig.pow(2).mean() ** .5
    print("swing of the cases before the day, closed against open years: x%.2f" % grow)
    rows = []
    for name, q, l in (("all", e, late), ("NYSE", e[e.ex == "NYSE"], late[late.exs == "NYSE"]), ("Nasdaq", e[e.ex == "Nasdaq"], late[late.exs == "Nasdaq"]),
                       ("Nasdaq-100 cross", e[e.ex == "Nasdaq"], late[late.cross])):
        d, k = errors(q)
        n1, n2 = q.date.nunique(), l.date.nunique()
        f = grow * (n1 / n2) ** .5, grow * (len(q) / len(l)) ** .5
        rows += [(name, "2017 to 2021", len(q), n1, d, k)] * (name != "Nasdaq-100 cross") + [(name, "2022 to 2026", len(l), n2, d * f[0], k * f[1])]
    r = pd.DataFrame(rows, columns=["shares", "years", "cases", "days", "err_day", "err_case"])
    for v in (55, 38, 27, 20, 15):
        r[f"see{v}_day"], r[f"see{v}_case"] = (100 * norm.cdf(v / r.err_day - 1.645)).round(), (100 * norm.cdf(v / r.err_case - 1.645)).round()
    print("\nerror of the mean in bp and chance in 100 to see a true net effect (days equal / cases equal)\n", r.round(1).to_string(index=False))
    print("\ncost, bp there and back: mean / 90th percentile")
    for place in (1000, 2500, 5000, 10000):
        for n, q in (("open", c), ("closed", late)):
            z = np.maximum(7, 1 + 50 * np.sqrt(100 * place / q.dv))
            print(f"  place {place:6d} {n:6s} {z.mean():.1f} / {z.quantile(.9):.1f}", end="")
        print()
    easy = lambda q: ((q.grp.isin([1, 2]) | (q.dv >= 5e7)) & (q.yc >= 10))
    print("stand-in for easy to borrow (S&P 500, Nasdaq-100, 400 or 50 million a day, from 10 dollars): %.0f and %.0f in 100 cases" % (100 * easy(c).mean(), 100 * easy(late).mean()))
    print("\nmoney: percent a year on the whole account, fully paid, before cost 10 / 25 / 50 bp a case; cost of the place in an account of 25,000")
    for (n, y), q in zip(YEARS.items(), (c, late)):
        k = q.groupby("date").size()
        for p in (3, 5, 10):
            took = k.clip(upper=p).sum() / y
            co = np.maximum(7, 1 + 50 * np.sqrt(100 * 25000 / p / q.dv)).mean()
            sd = ""
            if n == "2017 to 2021":
                z = e.sort_values(["date", "label"]).groupby("date").head(p).groupby("date").raw.sum() / p
                sd = f"; swing a year {((z ** 2).sum() / y) ** .5 / 100:.1f}%, largest day either way {z.abs().max() / 100:.1f}%"
            print(f"  {n}, {p:2d} places: {took:.0f} cases a year on {len(k) / y:.0f} days, places full on {100 * (k >= p).sum() / y / 252:.0f} in 100 days, money at work {100 * took / p / 252:.0f}%, cost {co:.1f} bp: "
                  + " / ".join(f"{took / p * (g - co) / 100:.1f}" for g in (10, 25, 50)) + " ; at twice the cost " + " / ".join(f"{took / p * (g - 2 * co) / 100:.1f}" for g in (10, 25, 50)) + sd)


if __name__ == "__main__":
    main()
