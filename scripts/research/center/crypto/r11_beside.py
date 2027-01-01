# ruff: noqa: E501
"""crypto-r11, beside the bill: is there a gap of ONE place at all? No move over time, so no return.

    python r11_beside.py

1. Binance's twin against Kraken's pair of the same money in the same hour (ext/crypto, hourly, to 2024), weekend and Tuesday to Thursday.
   Both are turned to dollars with Kraken's own USDT price. Kraken's hourly close still has its bounce in it, so the figure is an upper bound.
2. The twin against the central bank's rate of the day (ext/fx_rates, 14:15 Frankfurt), Tuesday to Thursday: how far from the bank is the twin while the market is open?
Sizes only; gold stands in part 1 as a difference of two places, no level.
"""
import os
from pathlib import Path

import numpy as np
import pandas as pd
import r11_bill as r

EXT = Path(os.environ["QUANTDESK_STORE"]) / "ext"


def kraken(pair: str) -> pd.DataFrame:
    d = pd.read_parquet(EXT / f"crypto/clean/kraken_hourly/{pair}.parquet", columns=["bar_start", "bar_end", "close", "trades"],
                        filters=[("bar_start", ">=", pd.Timestamp("2020-01-01", tz="UTC")), ("bar_start", "<", pd.Timestamp("2024-12-31 23:00", tz="UTC"))])
    return d.set_index(d.bar_end.dt.tz_localize(None).astype("datetime64[ns]"))


def sums(pair: str) -> pd.DataFrame:
    return r.read(pair)[["vol", "quote", "n", "buy_vol", "buy_quote"]].cumsum()


def show(name: str, x: pd.Series, when: str) -> None:
    x = x.dropna().abs()
    years = "  ".join(f"{y}: {1e4 * v.median():.0f}/{1e4 * v.quantile(.8):.0f}" for y, v in x.groupby(x.index.year) if len(v) >= 30)
    print(f"  {name:9s} {when:8s} n {len(x):6d}  middle {1e4 * x.median():6.1f}  fifth {1e4 * x.quantile(.8):6.1f}  | {years}")


def main() -> None:
    tether = kraken("USDTUSD")
    print("1. Binance against Kraken, same hour, basis points (upper bound, Kraken's bounce is in it)")
    for p, k in (("EURUSDT", "EURUSD"), ("GBPUSDT", "GBPUSD"), ("AUDUSDT", "AUDUSD"), ("PAXGUSDT", "PAXGUSD")):
        d = kraken(k)
        d = d[d.trades >= 5].join(np.log(tether.close).rename("tether"), how="inner")
        gap = pd.Series(r.moment(sums(p), d.index, 30, False), d.index) + d.tether - np.log(d.close)
        show(p, gap[d.index.day_of_week >= 5], "weekend")
        show(p, gap[d.index.day_of_week.isin([1, 2, 3])], "Tue-Thu")
    print("2. The twin against the central bank's rate of the day, Tuesday to Thursday, basis points, in dollars by Kraken's USDT")
    ecb = pd.read_parquet(EXT / "fx_rates/clean/ecb_eur.parquet")
    ecb.index = pd.to_datetime(ecb.index)
    ecb = ecb.loc["2020":"2024"]
    ecb = ecb[ecb.index.day_of_week.isin([1, 2, 3])]
    until = (ecb.index + pd.Timedelta("14h30min")).tz_localize("Europe/Berlin").tz_convert("UTC").tz_localize(None)
    t = np.log(tether.close).reindex(until.floor("h"), method="ffill", limit=3).to_numpy()
    for p in [q for q in r.FREE + r.CONTROLLED if q != "PAXGUSDT"]:
        money = p.replace("USDT", "")
        if money != "EUR" and (money not in ecb or not (r.RAW / p / "1m").exists()):
            continue
        bank = np.log(ecb.USD) - (0 if money == "EUR" else np.log(ecb[money]))
        show(p, pd.Series(r.moment(sums(p), until, 30, p not in r.LARGE) + t - bank.to_numpy(), ecb.index), "Tue-Thu")


if __name__ == "__main__":
    main()
