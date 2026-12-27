# ruff: noqa: E501
"""Third pass, part 2: basis of the dated coin-margined futures as a state (co31) and carry as a measurement (co32).

Files are named by month and refused from 2025 on before they are opened; hourly bars ending after 08:00 UTC of the expiry
day are dropped (the data sheet's warning). Coin-margined contracts are in dollars, so spot is Binance's USDT price times
the dollar price of USDT (Kraken). Writes p3_basis.csv without prices."""
import sys

import numpy as np
import p3_lib as p
import p3_limiters as q
import pandas as pd

DIR = p.tables.archive() / "dated_futures/raw/data/futures/cm/monthly/klines"
AT = np.flatnonzero(p.T.hour == 0)
USDT = p.tables.tether("2024-12-31")


def contract(folder) -> tuple[pd.Timestamp, pd.Series]:
    """(delivery, last traded price at each 00 UTC) of one contract."""
    end = pd.Timestamp("20" + folder.name.split("_")[1]) + pd.Timedelta(hours=8)
    parts = []
    for f in sorted((folder / "1h").glob("*.zip")):
        month = pd.Timestamp("-".join(f.stem.split("-")[-2:]) + "-01")
        if month >= pd.Timestamp("2025-01-01"):
            raise p.tables.LockedDates(f.name)
        d = pd.read_csv(f, header=None, dtype=str)
        d = d[d[0] != "open_time"]
        parts.append(pd.DataFrame({"t": pd.to_datetime(d[0].astype("int64"), unit="ms") + pd.Timedelta(hours=1), "c": d[4].astype(float), "n": d[8].astype(float)}))
    x = pd.concat(parts)
    x = x[(x["n"] > 0) & (x["t"] <= end)].set_index("t")["c"].sort_index()
    return end, x.reindex(pd.date_range(x.index[0].ceil("D"), min(end.normalize(), pd.Timestamp("2025-01-01"))), method="ffill", limit=None)


def spot(j: int) -> pd.Series:
    s = pd.Series(p.P[AT, j], p.T[AT])
    return s * USDT.reindex(s.index - pd.Timedelta(days=1)).to_numpy()


def basis(name: str, j: int, left: int = 30) -> tuple[pd.DataFrame, dict]:
    """Per 00 UTC: the nearest contract with at least ``left`` days to delivery, its annualised premium, 7-day mean, high or not."""
    all_ = dict(sorted(contract(f) for f in DIR.glob(f"{name}USD_*") if (f / "1h").exists()))
    s, rows = spot(j), {}
    for d in s.index:
        near = [e for e in all_ if (e - d).days >= left and d in all_[e].index]
        if near:
            e = min(near)
            rows[d] = (e, all_[e][d] / s[d] - 1, (all_[e][d] / s[d] - 1) * 365 / ((e - d) / pd.Timedelta(days=1)))
    b = pd.DataFrame(rows, index=["end", "raw", "annual"]).T
    b["mean7"] = b["annual"].astype(float).rolling(7).mean()
    line = b["mean7"].rolling(365, min_periods=180).quantile(0.8)
    b["high"] = (b["mean7"] > line).astype(float).where(line.notna())
    return b, all_


def contrast(y: pd.Series, hi: pd.Series, draws=4000) -> tuple:
    """High minus other days of an overlapping outcome; interval by resampled whole months (blocks of 3)."""
    z = pd.DataFrame({"y": y, "h": hi}).dropna()
    m = (z.index.year * 12 + z.index.month).to_numpy()
    keys = np.unique(m)
    h, v = z["h"].to_numpy(bool), z["y"].to_numpy(float)
    s = np.array([[v[(m == k) & h].sum(), ((m == k) & h).sum(), v[(m == k) & ~h].sum(), ((m == k) & ~h).sum()] for k in keys])
    g = np.random.default_rng(2)
    at = (g.integers(0, len(keys), (draws, len(keys) // 3 + 1))[:, :, None] + np.arange(3)).reshape(draws, -1)[:, : len(keys)] % len(keys)
    t = s[at].sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        d = t[:, 0] / t[:, 1] - t[:, 2] / t[:, 3]
    return v[h].mean(), v[~h].mean(), v[h].mean() - v[~h].mean(), *np.nanpercentile(d, [2.5, 97.5]), int(h.sum()), int((np.diff(h.astype(int)) == 1).sum()), len(z)


def main():
    out, gates = [], {}
    for name, j in (("BTC", p.BTC), ("ETH", p.ETH)):
        b, cs = basis(name, j)
        s = pd.Series(p.P[AT, j], p.T[AT])
        print(name, "basis from", b.index[0].date(), "mean by year", b["annual"].astype(float).groupby(b.index.year).mean().round(3).to_dict(), "state from", b["high"].first_valid_index().date(),
              "share high by year", b["high"].astype(float).groupby(b.index.year).mean().round(2).to_dict())
        entry = s.shift(-1)                                          # bought a day after the state is known
        x = {"next 7 days": s.shift(-8) / entry - 1, "next 28 days": s.shift(-29) / entry - 1}
        low = pd.concat([s.shift(-k) for k in range(1, 30)], axis=1).min(axis=1)
        x["worst fall in 28 days"] = (low / entry - 1).where(s.shift(-29).notna())
        for k, y in x.items():
            r = contrast(y.reindex(b.index), b["high"])
            out.append({"coin": name, "outcome": k, "high": r[0], "other": r[1], "difference": r[2], "low95": r[3], "high95": r[4], "days_high": r[5], "spells": r[6], "days": r[7]})
        tr, vo = s / s.shift(28) - 1, s.pct_change().rolling(30).std() * 365 ** .5
        for k in ("next 28 days", "worst fall in 28 days"):
            z = pd.DataFrame({"y": x[k], "b": b["mean7"], "t": tr, "v": vo}).loc[b.index[0]:].dropna().astype(float)
            zz = (z[["b", "t", "v"]] - z[["b", "t", "v"]].mean()) / z[["b", "t", "v"]].std()
            c, t = p.nw(z["y"].to_numpy(), zz.to_numpy(), lags=40)
            print(name, k, "per standard deviation (basis, 28-day return, volatility):", c[1:].round(3), "t", t[1:].round(1), "n", len(z))
        gates[name] = b["high"]
        # carry: spot long, the contract short, from the day it becomes the nearest to the day the next one does
        rows, usd = {}, spot(j)                                      # the number of coins is fixed for each contract
        for e, g in b.groupby("end"):
            days = b.index[(b.index >= g.index[0]) & (b.index <= g.index[-1] + pd.Timedelta(days=1))]
            pnl = (usd[days] - cs[e][days]) / usd[days[0]]
            step = pnl.diff().dropna().astype(float)
            step.iloc[0] -= 11e-4 + (10.5e-4 if not rows else 0)     # the future sold and bought back, spot bought once
            rows |= {d - pd.Timedelta(days=1): v for d, v in step.items()}
        c = pd.Series(rows)
        tb = p.tables.bills("2024-12-31")
        yr = c.groupby(c.index.year).sum()
        print(name, "carry per dollar of spot, by year", yr.round(3).to_dict(), "T-bills", tb.reindex(c.index).groupby(c.index.year).sum().round(3).to_dict(),
              "worst cumulative fall", round(float((c.cumsum() - c.cumsum().cummax()).min()), 3), "all, a year", round(float(c.mean() * 365), 3))
    f = pd.DataFrame(out)
    print(f.round(3).to_string())
    f.round(4).to_csv(p.tables.Path(__file__).with_name("p3_basis.csv"), index=False)
    # the gate, one form: 28-day trend and out while the basis is high
    for name, j in (("BTC", p.BTC), ("ETH", p.ETH)):
        g = gates[name].reindex(p.T, method="ffill").astype(float)
        start = int(np.flatnonzero(p.T == g.first_valid_index() + pd.Timedelta(days=1))[0])
        one = p.single(j, np.ones(len(p.T)))
        h, a, w = (p.book(x, bk, start=start, **kw)["r"].to_numpy() for x, bk, kw in (
            (one, p.D[:1], {"band": 9}), (one * q.up, p.D, {}), (one * q.up * (g != 1).to_numpy()[:, None], p.D, {})))
        n = p.book(one * (g != 1).to_numpy()[:, None], p.D, start=start)["r"].to_numpy()
        c, t = p.nw(w - a, np.zeros((len(a), 0)))
        for k, r in (("hold", h), ("trend", a), ("trend and gate", w), ("gate alone", n)):
            print(name, p.T[start].date(), k, "return, loss, Sharpe", np.round([*p.figures(r), p.ratio(r)], 2))
        print("   gate minus trend, a year", round(c[0] * 365, 3), "t", round(t[0], 2))
        if "--log" in sys.argv:
            p.log("co31", f"c gate {name}", "2021..2024", f"trend with gate {p.figures(w)[0]:.1%} dd {p.figures(w)[1]:.0%}; trend {p.figures(a)[0]:.1%} dd {p.figures(a)[1]:.0%}; hold {p.figures(h)[0]:.1%} dd {p.figures(h)[1]:.0%}")
    if "--log" in sys.argv:
        for _, x in f.iterrows():
            p.log("co31", f"{'a' if '7' in x.outcome else 'b'} {x.coin} {x.outcome}", "2021..2024", f"high {x.high:.1%} other {x.other:.1%} difference {x.difference:.1%} [{x.low95:.1%} {x.high95:.1%}] {x.spells} spells")
        p.log("co32", "measurement, daily rescaled", "2020-06..2024", "BTC 4.7% a year, ETH 3.3%; replaced, coins must stay fixed for a contract")
        p.log("co32", "measurement, coins fixed for each contract", "2020-06..2024", "see catalogue")


if __name__ == "__main__":
    main()
