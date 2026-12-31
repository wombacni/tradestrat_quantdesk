# ruff: noqa: E501, B905
"""How much of each rule's stake is renewed a month among US shares: signals and memberships only, no return of a rule.

US common shares of ext/sharadar, vanished ones too, at least one million dollars a day; thirds by the signal, equal stakes.
"trades" is the sum of all weights changed, as in ``r09_build.book``: 4 would be both sides sold and bought anew.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).parent))
import r09_build as B  # noqa: E402


def matrices(names: set, start, end) -> tuple[np.ndarray, np.ndarray, pd.DatetimeIndex]:
    """Adjusted price and dollars traded, days x shares, read in pieces to stay small."""
    f = pq.ParquetFile(B.store() / "sharadar/clean/stocks.parquet")
    col = {n: i for i, n in enumerate(sorted(names))}
    days = pd.bdate_range(start, end)
    price, dollars = (np.full((len(days), len(col)), np.nan, "float32") for _ in range(2))
    for part in f.iter_batches(1_000_000, columns=["ticker", "date", "close", "closeadj", "volume"]):
        d = part.to_pandas()
        d["date"] = pd.to_datetime(d["date"])
        d = d[d.date.between(start, end) & d.ticker.isin(names)]
        i, j = days.get_indexer(d.date), d.ticker.map(col).to_numpy()
        price[i, j], dollars[i, j] = d.closeadj, d.close * d.volume
    open_ = np.isfinite(price).any(1)
    return price[open_], dollars[open_], days[open_]


def main() -> None:
    cfg = B.config()
    c = cfg["turnover"]
    t = pd.read_parquet(
        B.store() / "sharadar/clean/tickers.parquet", columns=["table", "ticker", "category"]
    )
    names = set(
        t[(t.table == "stocks") & t.category.str.startswith("Domestic Common Stock")].ticker
    )
    price, dollars, days = matrices(names, pd.Timestamp(c["start"]), pd.Timestamp(cfg["end"]))
    ok = pd.DataFrame(dollars).fillna(0).rolling(63).mean().to_numpy("float32") >= c["dollars"]
    keep = ok.any(0)
    price, ok = price[:, keep], ok[:, keep]
    x = np.full(price.shape, np.nan, "float32")
    with np.errstate(all="ignore"):
        x[1:] = np.clip(price[1:] / price[:-1] - 1, -0.9, 3)
    del price, dollars
    ends = B.month_ends(days)
    mr = B.monthly(x, ends)
    mk = np.nanmean(np.where(ok, x, np.nan), axis=1)
    mk[~np.isfinite(mk)] = 0
    mm = B.monthly(mk[:, None], ends)[:, 0]
    seen, last, count = [], {}, []
    for h in range(1, len(ends)):
        s = ends[h - 1] - 1
        if days[s] < pd.Timestamp(c["from"]):
            continue
        k = np.flatnonzero(ok[s] & np.isfinite(x[s]))
        sig = B.signals(x[: s + 1, k], mk, mr[:, k], mm, s, h, cfg["rules"])
        count.append(len(k))
        row = {}
        for name, (_, sign) in cfg["rules"].items():
            w = B.thirds(
                sig[name],
                sign,
                np.ones(len(k)),
                cfg["build"]["parts"],
                cfg["build"]["least_members"],
            )
            if w is None:
                continue
            now = pd.Series(w, k)
            if name in last:
                a, b = now.align(last[name], fill_value=0.0)
                row[name] = float((a - b).abs().sum())
            last[name] = now
        seen.append(row)
    out = pd.DataFrame(seen).mean().rename("trades").rename_axis("rule").round(3)
    f = B.ROOT / "docs/research/center/departments/cross_asset/notes/cross_asset-r09_turnover.csv"
    out.to_csv(f)
    print(f"{len(seen)} months, {np.mean(count):.0f} shares on average")
    print(out.to_string())


if __name__ == "__main__":
    main()
