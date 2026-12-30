# ruff: noqa: E501
"""Count for the extension of models-r05: US shares that trade 0.1 to 2 million dollars a day (prices of 2021), from 2 dollars, 1999 to 2021.
COST, COUNTS, SCATTER OF BOOKS DRAWN BY LOT AND TURNOVER ONLY; no return of a rule or signal. Returns after a decision day are used in `lots` alone,
with each calendar year's mean taken out. The spread estimate (Abdi and Ranaldo 2017, from high, low and close) is a cost.

    QUANTDESK_STORE=... python scripts/research_center.py run -- python scripts/research/center/models/r05_thin.py
"""
from __future__ import annotations

from math import sqrt

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import r05_count as c

w = c.w
LOW, HIGH, PRICE, YEAR = 1e5, 2e6, 2.0, c.YEAR
BANDS = [(1e5, 2.5e5), (2.5e5, 5e5), (5e5, 1e6), (1e6, 2e6), (2e6, 5e6)]
PERIODS = [(1999, 2000), (2001, 2002), (2003, 2007), (2008, 2011), (2012, 2015), (2016, 2021)]
# median effective half spread of all CRSP shares from trade data, per cent (Ardia, Guidotti, Kroencke 2022, table 3; models-r05_costs_borrow.md S1). Their first period begins in 1997.
TRADES = {(1999, 2000): .84, (2001, 2002): .63, (2003, 2007): .155, (2008, 2011): .125, (2012, 2015): .09, (2016, 2021): .09}


def thin(D: c.Data, t: int, price: float = PRICE, low: float = LOW, high: float = HIGH) -> np.ndarray:
    P = D.P
    seen = P.row[t - YEAR + 1 : t + 1].all(axis=0)
    m = P.mark[t - YEAR + 1 : t + 1]
    clean = ~((m & w.HUGE) > 0).any(axis=0) & ~((m[:-1] & w.SPIKE) > 0).any(axis=0) & (P.mark[t] & c.BAD == 0)
    usd = D.dollars(t) / (c.CPI[P.days[t].year] / c.CPI[2021])
    return np.flatnonzero(P.row[t] & P.primary[t] & (P.exch[t] < 3) & (np.nan_to_num(P.price[t]) >= price) & seen & clean & (usd >= low) & (usd < high))


def spreads(D: c.Data) -> pd.DataFrame:
    """Half spread by share and year, per cent: root of 4 x mean of (close - middle)(close - next middle), below zero set to zero, halved."""
    P, L, out = D.P, D.L, []
    sec = dict(zip(L.symbol, L.index, strict=True))
    col = {s: i for i, s in enumerate(P.secs)}
    f = w.panel.store() / "clean/stocks.parquet"
    for y in range(1999, 2022):
        x = pq.read_table(f, columns=["ticker", "date", "high", "low", "close", "volume"], filters=[("date", ">=", pd.Timestamp(y, 1, 1).date()), ("date", "<=", pd.Timestamp(y, 12, 31).date())]).to_pandas(date_as_object=False)
        x["sec"] = x.ticker.map(sec)
        x = x[x.sec.notna() & (x.low > 0) & (x.close > 0) & (x.high >= x.low)].sort_values(["sec", "date"])
        h = (np.log(x.high) + np.log(x.low)) / 2
        cl, v = np.log(x.close), x.volume.to_numpy() > 0
        same = (x.sec.to_numpy()[1:] == x.sec.to_numpy()[:-1]) & v[1:] & v[:-1]
        k = 4 * (cl.to_numpy()[:-1] - h.to_numpy()[:-1]) * (cl.to_numpy()[:-1] - h.to_numpy()[1:])
        g = pd.Series(k[same]).groupby(x.sec.to_numpy()[:-1][same]).agg(["mean", "size"])
        g = g[g["size"] >= 100]
        t = P.ends[(P.days[P.ends].year == y)][-1]
        i = np.array([col[int(s)] for s in g.index])
        usd = np.nanmedian(np.where(P.exch[t - 240 : t + 1][:, i] == 1, P.usd[t - 240 : t + 1][:, i] / D.div[t - 240 : t + 1, None], P.usd[t - 240 : t + 1][:, i]), axis=0) / (c.CPI[y] / c.CPI[2021])
        price = np.nanmedian(P.price[t - 240 : t + 1][:, i], axis=0)
        listed = (P.exch[t - 240 : t + 1][:, i] < 3).mean(axis=0) > .5
        out.append(pd.DataFrame({"year": y, "half": 50 * np.sqrt(np.maximum(g["mean"].to_numpy(), 0)), "usd": usd, "price": price, "listed": listed}))
    return pd.concat(out)


def cost(D: c.Data) -> None:
    s = spreads(D)
    s = s[s.listed]
    print("\n## Half spread a side in per cent, by dollars a day in prices of 2021 (price from 2 dollars)")
    print("Scaled = estimate times (median from trade data over median estimate, both over all listed shares of the period).")
    body = []
    for a, b in PERIODS:
        q = s[s.year.between(a, b)]
        ratio = TRADES[a, b] / q.half.median()
        row = [f"{a}-{b}", f"{q.half.median():.2f}", f"{TRADES[a, b]:.3f}", f"{ratio:.2f}"]
        for lo, hi in BANDS:
            z = q[(q.usd >= lo) & (q.usd < hi) & (q.price >= PRICE)]
            row.append(f"{z.half.median():.2f} / {z.half.mean():.2f} -> {z.half.median() * ratio:.2f} / {z.half.mean() * ratio:.2f} (tick {np.median(.5 / z.price):.2f})")
        body.append(row)
    c.table(["Years", "all listed: estimate", "trade data", "ratio", *[f"{lo / 1e6:g} to {hi / 1e6:g} m: median / mean -> scaled" for lo, hi in BANDS]], body)


def names(D: c.Data) -> dict:
    P, rows, choice = D.P, {}, {}
    for t in P.ends[12:]:
        u = thin(D, t)
        if not len(u):
            continue
        usd = D.dollars(t)
        pool = np.flatnonzero(P.row[t] & P.primary[t] & (P.exch[t] < 3))
        rank = np.full(len(P.secs), 10**6)
        rank[pool[np.argsort(-usd[pool], kind="stable")]] = np.arange(1, len(pool) + 1)
        choice[t] = (u, rank)
        soon = D.ended[u] & (D.last[u] <= t + YEAR)
        bad = np.isin(D.reason[u], ["bankruptcy", "regulatory", "distress", "unknown", "voluntary"])
        z = min(t + YEAR, len(P.days) - 1)
        off = ((P.exch[t + 1 : z + 1][:, u] == 3) & P.row[t + 1 : z + 1][:, u]).any(axis=0)
        idle = (P.mark[t - 62 : t + 1][:, u] & w.NOVOL > 0).mean()
        rows.setdefault(P.days[t].year, []).append([len(u), len(thin(D, t, price=5.0)), len(thin(D, t, price=1.0)), D.ended[u].mean(), soon.mean(), (soon & bad).mean(), off.mean(), idle, np.median(P.price[t, u]), (P.price[t, u] < 5).mean(), np.median(usd[u] / (c.CPI[P.days[t].year] / c.CPI[2021])) / 1e6])
    print("\n## Names")
    c.table(["Year", "from 2 dollars", "from 5", "from 1", "gone by 2021", "gone within a year", "of these badly", "over the counter within a year", "days without trade", "middle price", "under 5 dollars", "middle, million a day"],
            [[y, *[f"{v:.0f}" for v in np.mean(r, axis=0)[:3]], *[f"{v:.1%}" for v in np.mean(r, axis=0)[3:8]], f"{np.mean(r, axis=0)[8]:.1f}", f"{np.mean(r, axis=0)[9]:.0%}", f"{np.mean(r, axis=0)[10]:.2f}"] for y, r in rows.items() if y >= 1999])
    return choice


def lots(D: c.Data, choice: dict, draws: int = 300) -> None:
    """Books of 150 names by lot: spread against the whole thin list and against a fund on the Russell 2000 (IWM), at one to one and at the best fixed ratio."""
    P, rng = D.P, np.random.default_rng(20261231)
    x = pq.read_table(w.panel.store() / "clean/funds.parquet", columns=["date", "closeadj"], filters=[("ticker", "==", "IWM"), ("date", "<=", pd.Timestamp("2021-12-31").date())]).to_pandas(date_as_object=False)
    iwm = pd.Series(x.closeadj.to_numpy(float), pd.to_datetime(x.date)).sort_index().reindex(P.days).to_numpy()
    ts, A, B, H, yrs = list(choice), [], [], [], []
    for t, z in zip(ts[:-1], ts[1:], strict=True):
        a, b = t + 1, min(z + 1, len(P.days) - 1)
        if not np.isfinite(iwm[a]):
            continue
        u = choice[t][0]
        r = np.minimum(c.month_after(D, t, z, u), 3.0)
        pick = np.argsort(rng.random((draws, len(u))), axis=1)[:, :150]
        A.append(r[pick].mean(axis=1))
        B.append(r.mean())
        H.append(iwm[b] / iwm[a] - 1)
        yrs.append(P.days[t].year)
    A, B, H, yrs = np.array(A), np.array(B), np.array(H), np.array(yrs)
    cen = lambda v, y: v - pd.DataFrame(v).groupby(y).transform("mean").to_numpy().reshape(np.shape(v))  # noqa: E731
    print("\n## Spread a year of long-only books of 150 names by lot (each year's mean taken out)")
    body = []
    for a, b in ((2003, 2009), (2010, 2021), (2003, 2021)):
        m = (yrs >= a) & (yrs <= b)
        q, k, h = cen(A[m], yrs[m]), cen(B[m], yrs[m]), cen(H[m], yrs[m])
        sd = lambda v: f"{sqrt((v**2).mean() * 12 / 11 * 12):.1%}"  # noqa: E731
        beta = (k * h).sum() / (h * h).sum()
        body.append([f"{a}-{b}", int(m.sum()), sd(q), sd(q - k[:, None]), sd(q - h[:, None]), f"{beta:.2f}", sd(q - beta * h[:, None]), sd(k - h)])
    c.table(["Span", "months", "unhedged", "less the thin list", "less IWM, one to one", "best ratio (known only afterwards)", "less IWM at that ratio", "thin list less IWM"], body)


def main() -> None:
    D = c.Data()
    print("Panel:", w.stamp())
    cost(D)
    choice = names(D)
    lots(D, choice)
    print("\n## Turnover and make-up, thin list")
    c.turnover_1999_2009(D, choice)


if __name__ == "__main__":
    main()
