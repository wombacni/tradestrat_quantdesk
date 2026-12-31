"""masters-r10, step one: what the traders of GMX version 2 paid and won, by quarter, to 2024.

Reads only months up to 2024-12 of ext/ma_gmx_accounts and Binance hourly bars. Prints sums over all
accounts, no row and no account. No price of a pool share and no curve is computed.

Money of all traders in a market = tokens held at the end x price - tokens held at the start x price
- what was paid for the tokens in between. `sizeDeltaInTokens` x `executionPrice` is dollars x 1e30.
"""

import os
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

STORE = Path(os.environ["QUANTDESK_STORE"])
UM = STORE / "ext/crypto_archive/raw/data/futures/um/monthly"
HERE = Path(__file__).parent
MONTHS = [str(m) for m in pd.period_range("2023-08", "2024-12", freq="M")]
LEFT_OUT = 32 / 31  # one account in 32 is not in the store


def bars(contract):
    parts = []
    for month in MONTHS:
        path = UM / "klines" / contract / "1h" / f"{contract}-1h-{month}.zip"
        if not path.exists():
            continue
        with zipfile.ZipFile(path) as z:
            raw = pd.read_csv(z.open(z.namelist()[0]), header=None, low_memory=False)
        raw = raw[pd.to_numeric(raw[0], errors="coerce").notna()].astype({0: "int64", 4: float})
        parts.append(pd.Series(raw[4].to_numpy(), pd.to_datetime(raw[0], unit="ms")))
    return pd.concat(parts).sort_index() if parts else None


def funding(contract):
    parts = []
    for month in MONTHS:
        path = UM / "fundingRate" / contract / f"{contract}-fundingRate-{month}.zip"
        with zipfile.ZipFile(path) as z:
            raw = pd.read_csv(z.open(z.namelist()[0]))
        parts.append(
            pd.Series(raw.iloc[:, 2].to_numpy(), pd.to_datetime(raw.iloc[:, 0], unit="ms"))
        )
    return pd.concat(parts).sort_index()


def rows():
    folder = STORE / "ext/ma_gmx_accounts"
    d = pd.concat([pd.read_parquet(folder / f"changes_{m}.parquet") for m in MONTHS])
    d = d.sort_values("block", kind="stable").reset_index(drop=True)
    d["side"] = np.where(d.isLong, 1, -1)
    d["up"] = np.where(d.type.eq("increase"), 1, -1)
    d["tok"] = d.side * d.up * d.sizeDeltaInTokens
    d["paid"] = d.tok * d.executionPrice / 1e30
    d["hour"] = pd.to_datetime(d.timestamp, unit="s").dt.floor("h")
    return d


def main():
    d = rows()
    names = pd.read_csv(HERE / "follow/markets.csv").set_index("market")
    # checks of the tokens column
    up = d[(d.up == 1) & (d.sizeDeltaUsd > 10)]
    gap = (up.paid.abs() / up.sizeDeltaUsd - 1).abs()
    print(
        "increase: tokens x price against size, gap median, 99%:", gap.median(), gap.quantile(0.99)
    )
    group = d.groupby(["account", "market", "isLong"])
    last = group.tail(1)
    left = group.tok.sum().abs()
    big = d.tok.abs().groupby([d.account, d.market, d.isLong]).max()
    shut = last[last.sizeInUsd < 1].set_index(["account", "market", "isLong"]).index
    ratio = (left / big).loc[shut]
    print("closed groups whose tokens are not back to zero (over 0.1%):", (ratio > 1e-3).mean())

    hours = pd.date_range("2023-08-01", "2024-12-31 23:00", freq="h")
    out, exposure, skipped = [], {}, 0.0
    for market, g in d.groupby("market"):
        if market not in names.index or (p := bars(names.contract[market])) is None:
            skipped += g.sizeDeltaUsd.sum()
            continue
        p = p.reindex(hours).ffill().bfill()
        at = p.reindex(g.hour).to_numpy()
        scale = 10.0 ** np.round(np.median(np.log10(g.executionPrice.to_numpy() / at)))
        unit = scale / 1e30  # raw tokens x dollars of the coin x unit = dollars
        flow = g.groupby("hour")[["tok", "paid"]].sum().reindex(hours, fill_value=0.0)
        held = flow.tok.cumsum()
        value = held * p * unit
        exposure[market] = value
        gain = value.diff().fillna(value.iloc[0]) - flow.paid
        # what the net position alone earned, known an hour (a day) earlier
        step = p.diff().fillna(0) * unit
        hourly = held.shift(2).fillna(0) * step
        day = held[held.index.hour == 0].reindex(hours).ffill().shift(1).fillna(0) * step
        # the same trades at the close of their Binance hour instead of the price on GMX
        at_close = value.diff().fillna(value.iloc[0]) - flow.tok * p * unit
        out.append(
            pd.DataFrame(
                dict(gain=gain, hourly=hourly, day=day, close=at_close), index=hours
            ).assign(market=names.name[market], net=value.abs(), turn=value.diff().abs())
        )
    print("size without a price, share:", skipped / d.sizeDeltaUsd.sum())
    t = pd.concat(out)
    q = t.index.to_period("Q")
    table = t.groupby(q)[["gain", "hourly", "day", "close"]].sum() / 1e6 * LEFT_OUT
    table["left_hourly"] = table.gain - table.hourly
    table["left_day"] = table.gain - table.day
    dq = pd.to_datetime(d.timestamp, unit="s").dt.to_period("Q")
    table["volume"] = d.sizeDeltaUsd.groupby(dq).sum() / 1e6 * LEFT_OUT
    total = pd.DataFrame(exposure)
    table["net_long"] = total.sum(axis=1).groupby(total.index.to_period("Q")).mean() / 1e6
    table["net_abs"] = total.abs().sum(axis=1).groupby(total.index.to_period("Q")).mean() / 1e6
    daily = total[total.index.hour == 0]
    table["net_turn_day"] = (
        daily.diff().abs().sum(axis=1).groupby(daily.index.to_period("Q")).sum() / 1e6
    )
    print(table.round(2).to_string())
    print("sum", table.sum().round(2).to_dict())
    m = t.groupby("market")[["gain", "hourly", "day"]].sum() / 1e6
    print(m.sort_values("gain").round(2).iloc[[0, 1, 2, 3, 4, -5, -4, -3, -2, -1]].to_string())
    month = (t.gain - t.day).groupby(t.index.to_period("M")).sum() / 1e6
    print("left_day by month", month.round(2).to_dict())
    month = t.gain.groupby(t.index.to_period("M")).sum() / 1e6
    print("gain by month", month.round(2).to_dict())
    print("Binance funding, sum by quarter, % (a short receives it)")
    f = pd.DataFrame(
        {
            c: funding(c).groupby(lambda x: x.to_period("Q")).sum() * 100
            for c in ("BTCUSDT", "ETHUSDT", "SOLUSDT", "ARBUSDT")
        }
    )
    print(f.round(2).to_string())
    move = pd.DataFrame({c: bars(c) for c in ("BTCUSDT", "ETHUSDT", "SOLUSDT", "ARBUSDT")})
    r = move[move.index.hour == 0].pct_change()
    print(
        "mean absolute daily move, %",
        (r.abs().groupby(r.index.to_period("Q")).mean() * 100).round(2).to_string(),
    )
    print("yearly swing", (r.std() * 365**0.5).round(2).to_dict())


if __name__ == "__main__":
    sys.exit(main())
