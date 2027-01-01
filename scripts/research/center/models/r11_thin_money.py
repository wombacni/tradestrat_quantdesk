"""models-r11, wall G, second count: how much of a fully paid account works when every waiting bid has to be covered by cash, and whether a second vendor saw the same lows.

No return at all is computed. Same list as `r11_thin_bids.py`. Share of bids filled a day, by distance; then the steady state of an account whose free places each carry one bid,
held three sessions: work = 3p(1 - work). The gain a case that 8% a year on all the money would need follows from it.
"""
# ruff: noqa: E501 (long report strings)
import os
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

S = Path(os.environ["QUANTDESK_STORE"]) / "ext"
K = 3
CPI = {1999: 1.63, 2003: 1.47, 2008: 1.26, 2013: 1.16, 2018: 1.08, 2021: 1.0}
DIST = (0.25, 0.5, 1.0, 1.5, 2.0)


def main() -> None:
    L = pd.read_parquet(S / "sharadar/panel/lines.parquet")
    names = set(L[L.common & ~L.blank_cheque & ~L.unit & ~L.reit].symbol)
    rows, second = [], []
    have = {f.stem: f for f in (S / "alpaca_daily/bars/raw").glob("*.parquet")}
    for y in range(2003, 2022):
        t = pq.read_table(S / "sharadar/clean/stocks.parquet", columns=["ticker", "date", "open", "high", "low", "close", "closeunadj", "volume"],
                          filters=[("date", ">=", pd.Timestamp(f"{y - 1}-08-15")), ("date", "<=", pd.Timestamp(f"{y}-12-31"))]).to_pandas()
        t = t[t.ticker.isin(names)].assign(ticker=lambda d: d.ticker.astype(str))
        t["date"] = pd.to_datetime(t.date).astype("datetime64[ns]")
        W = {k: t.drop_duplicates(["ticker", "date"]).pivot(index="date", columns="ticker", values=k).sort_index() for k in ("open", "high", "low", "close", "closeunadj", "volume")}
        C, U = W["close"], W["closeunadj"]
        usd = (W["volume"] * C).rolling(63, min_periods=60).median() * CPI[max(k for k in CPI if k <= y)]
        rng = ((W["high"] - W["low"]) / C).rolling(20, min_periods=20).mean()
        ok = (usd >= 1e5) & (usd <= 2e6) & (U >= 2) & (rng > 0.005)
        on = ok.shift(1, fill_value=False) & (C.index.year == y)[:, None]
        for x in DIST:
            bid = C.shift(1) * (1 - x * rng.shift(1))
            hit = on & (W["low"] < bid - 0.01 * C / U) & (W["volume"] > 0)
            rows.append((x, y, hit.sum().sum() / on.sum().sum(), (hit & (W["open"] > bid)).sum().sum() / hit.sum().sum(), hit.sum().sum(), on.sum().sum()))
            if y >= 2016 and x == 1.5:
                z = pd.DataFrame({"f": C.shift(1).where(hit).stack().dropna()})
                z["bid"] = (bid * U / C).where(hit).stack().dropna()
                z["low"] = (W["low"] * U / C).where(hit).stack().dropna()
                z = z.reset_index().rename(columns={"ticker": "symbol"})
                a = []
                for s in set(z.symbol) & set(have):
                    b = pd.read_parquet(have[s], columns=["ts", "low", "trades"]).rename(columns={"ts": "date", "low": "low_a"})
                    a.append(b.assign(symbol=s, date=pd.to_datetime(b.date).astype("datetime64[ns]")))
                second.append(z.merge(pd.concat(a), on=["symbol", "date"]))
    r = pd.DataFrame(rows, columns=["x", "y", "p", "day", "n", "all"])
    day = r.groupby("x").day.mean()
    r = r.groupby("x").p.mean()
    print("bid, mean daily ranges under the close | bids filled a day, % | share of the account at work, % | trades a year per place | gain a case needed for 8% a year, %")
    for x, p in r.items():
        w = K * p / (1 + K * p)
        n = w * 252 / K
        print(f"{x:>5} | {p * 100:.1f} | {w * 100:.0f} | {n:.0f} | {8 / n:.2f}")
    print("filled during the day and not already at the opening, % of fills:", (day * 100).round(0).to_dict())
    if second:
        z = pd.concat(second)
        print(f"second vendor, 2016 to 2021, bids at 1.5: {len(z)} fills found there, its low is under the bid in {(z.low_a < z.bid).mean() * 100:.1f}%; the two lows agree within 0.1% in {((z.low_a / z.low - 1).abs() < 0.001).mean() * 100:.1f}%; trades on such a day, middle {z.trades.median():.0f}")


if __name__ == "__main__":
    main()
