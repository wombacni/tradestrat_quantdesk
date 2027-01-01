"""models-r11, wall G: waiting bids in shares too thin for large machines. Counts and swing only, 1999 to 2021.

Each evening: US common shares (one line a company, no blank cheque), close from 2 dollars, middle dollars a day of 63 sessions between 0.1 and 2 million in prices of 2021.
A bid rests the next day `x` mean daily ranges (high less low over close, 20 sessions) under the close. Filled if the day's low is more than a cent under it; paid the lower of bid and open.
Held to the close `K` sessions later. Return less the mean of the whole list over the same closes. One random sign a day before anything is printed: the mean is destroyed, the swing is real.
"""
# ruff: noqa: E501 (long report strings)
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

S = Path(os.environ["QUANTDESK_STORE"]) / "ext/sharadar"
K, STAKE, PLACES = 3, 500.0, 50
CPI = {1999: 1.63, 2003: 1.47, 2008: 1.26, 2013: 1.16, 2018: 1.08, 2021: 1.0}


def main() -> None:
    L = pd.read_parquet(S / "panel/lines.parquet")
    L = L[L.common & ~L.blank_cheque & ~L.unit & ~L.reit]
    names = set(L.symbol)
    got = {x: [] for x in (1.0, 1.5, 2.0, 3.0)}
    size = []
    for y in range(1999, 2022):
        t = pq.read_table(S / "clean/stocks.parquet", columns=["ticker", "date", "open", "high", "low", "close", "closeunadj", "volume"],
                          filters=[("date", ">=", pd.Timestamp(f"{y - 1}-08-15")), ("date", "<=", min(pd.Timestamp(f"{y + 1}-01-15"), pd.Timestamp("2021-12-31")))]).to_pandas()
        t = t[t.ticker.isin(names)]
        t["date"] = pd.to_datetime(t.date).astype("datetime64[ns]")
        t = t.drop_duplicates(["ticker", "date"])
        t["ticker"] = t.ticker.astype(str)
        W = {k: t.pivot(index="date", columns="ticker", values=k).sort_index() for k in ("open", "high", "low", "close", "closeunadj", "volume")}
        C, U = W["close"], W["closeunadj"]
        usd = (W["volume"] * C).rolling(63, min_periods=60).median() * CPI[max(k for k in CPI if k <= y)]
        rng = ((W["high"] - W["low"]) / C).rolling(20, min_periods=20).mean()
        ok = (usd >= 1e5) & (usd <= 2e6) & (U >= 2) & (rng > 0.005)
        ok &= (C.pct_change(fill_method=None).abs() < 1).rolling(20, min_periods=1).min().astype(bool)
        on = ok.shift(1, fill_value=False)
        last, room = C.shift(1), rng.shift(1)
        ahead = C.shift(-K)
        ahead = ahead.where(ahead.notna(), C.ffill().shift(-K))       # a share that ends in between keeps its last price
        move = (ahead / C - 1)
        whole = move.where(on).mean(axis=1)
        yr = C.index.year == y
        size.append((y, int(on[yr].sum(axis=1).mean()), float(rng.shift(1).where(on)[yr].stack().dropna().median())))
        cent = 0.01 * (C / U)
        for x in got:
            bid = last * (1 - x * room)
            hit = on & (W["low"] < bid - cent.reindex_like(bid)) & (W["volume"] > 0)
            paid = np.minimum(bid, W["open"])
            r = (ahead / paid - 1).sub(whole, axis=0).where(hit)[yr].stack().dropna()
            part = (STAKE / (W["volume"] * C)).where(hit)[yr].stack().dropna()
            got[x].append(pd.DataFrame({"r": r, "part": part.reindex(r.index)}).assign(year=y))
    size = pd.DataFrame(size, columns=["year", "names", "range"]).set_index("year")
    print("names a day by year:", size.names.to_dict(), "\nmiddle daily range, %:", (size.range * 100).round(1).to_dict())
    rng = np.random.default_rng(20270101)
    for x, g in got.items():
        g = pd.concat(g)
        d = g.index.get_level_values(0)
        day = pd.Series(rng.choice([-1.0, 1.0], d.nunique()), d.unique())
        g["s"] = g.r.clip(-1, 3) * d.map(day)
        n = g.groupby("year").size()
        m = g.groupby(level=0).s.agg(["sum", "size"])
        # one case, and the error of the mean over cases with whole days as units
        err = np.sqrt((m["sum"] ** 2).sum()) / m["size"].sum() * 100
        late = m[m.index.year >= 2010]
        per = m["size"].clip(upper=PLACES / K)
        print(f"\nbid {x} ranges under the close: fills a year {n.min()} to {n.max()}, middle {int(n.median())}; on a middle day {int(m['size'].median())}; share of fills on the busiest tenth of days "
              f"{m['size'].nlargest(len(m) // 10).sum() / m['size'].sum():.2f}; days with a fill {len(m) / g.year.nunique():.0f} a year")
        print(f"  swing of a case {np.sqrt((g.s ** 2).mean()) * 100:.1f}%; error of the mean case {err:.2f}%, 2010 on {np.sqrt((late['sum'] ** 2).sum()) / late['size'].sum() * 100:.2f}%")
        t = per.groupby(per.index.year).sum()
        print(f"  trades an account of {PLACES} places of {STAKE:.0f} dollars could take a year: {t.min():.0f} to {t.max():.0f}; gain a case for 8% a year on all the money: {8 * PLACES / t.median():.2f}%; stake as a share of that day's trade, middle and one in ten: "
              f"{g.part.median() * 100:.2f}%, {g.part.quantile(.9) * 100:.1f}%")


if __name__ == "__main__":
    main()
