# ruff: noqa: E501
"""SL1, co36 a on coins and years the third pass did not read. Rule unchanged: see SECOND_LOOKS.md."""

import pandas as pd
from sl import EXT, log

H = pd.Timedelta(hours=1)


def hourly(path, coin, last):
    cut = pd.Timestamp(last, tz="UTC").to_pydatetime()
    f = [("bar_end", "<=", cut)] + ([("coin", "==", coin)] if coin else [])
    d = pd.read_parquet(
        EXT / "crypto/clean" / path, columns=["bar_end", "close", "volume"], filters=f
    )
    d = d[d["volume"] > 0]
    s = pd.Series(
        d["close"].to_numpy(), pd.DatetimeIndex(d["bar_end"]).tz_convert("UTC").tz_localize(None)
    )
    s = s[~s.index.duplicated()].sort_index()
    return s.reindex(pd.date_range(s.index[0], pd.Timestamp(last), freq="h")).ffill(limit=12)


def look(name, s, first, last, cost=21):
    mon = pd.date_range(first, last, freq="W-MON")
    x = lambda t: s.reindex(t).to_numpy()  # noqa: E731
    z = pd.DataFrame(
        {
            "r": (x(mon) / x(mon - 51 * H) - 1) * 1e4,
            "week": x(mon - 54 * H) / x(mon - 168 * H) - 1,
        },
        index=mon,
    ).dropna()
    a, b = z["r"][z["week"] > 0], z["r"][z["week"] <= 0]
    t = (a.mean() - b.mean()) / (a.var() / len(a) + b.var() / len(b)) ** 0.5
    fig = (
        f"after rise {a.mean():.0f} bp (n {len(a)}, t {a.mean() / a.std() * len(a) ** 0.5:.1f}, net of 21 bp {a.mean() - cost:.0f}, "
        f"median {a.median():.0f}, without best 5 {a.sort_values()[:-5].mean():.0f}); after fall {b.mean():.0f} (n {len(b)}); "
        f"difference {a.mean() - b.mean():.0f}, t {t:.1f}; by year after rise {a.groupby(a.index.year).mean().round(0).to_dict()}"
    )
    log("co36 a", name, f"{z.index[0].date()} to {z.index[-1].date()}", fig)
    return z


btc = look(
    "SL1 Bitcoin, Bitstamp, unread years",
    hourly("bitstamp_hourly.parquet", "BTC", "2015-03-02"),
    "2012-01-09",
    "2015-02-23",
)
eth = look(
    "SL1 Ether, Kraken",
    hourly("kraken_hourly/ETHUSD.parquet", None, "2018-01-01"),
    "2015-08-24",
    "2018-01-01",
)
ltc = look(
    "SL1 Litecoin, Kraken",
    hourly("kraken_hourly/LTCUSD.parquet", None, "2018-01-01"),
    "2013-11-11",
    "2018-01-01",
)
