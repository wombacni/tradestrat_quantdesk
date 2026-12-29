"""Count and scatter of the sample `ma_gmx_accounts`, step 1. No mean, no past against later.

Prints statistics over many accounts only. `SHARE` turns the sample into all accounts.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

SHARE = 256
SEED = 20261229


def load(folder):
    table = pd.read_parquet(Path(folder) / "AccountStat.parquet")
    money = ["volume", "realizedPnl", "realizedFees", "realizedPriceImpact", "realizedSwapFees"]
    table[money] = table[money].astype(float) / 1e30
    table["month"] = pd.to_datetime(table["dayTimestamp"], unit="s").dt.to_period("M")
    table["net"] = table["realizedPnl"] - table["realizedFees"] + table["realizedPriceImpact"]
    return table


def main(folder):
    table = load(folder)
    month = (
        table.groupby(["month", "account"])
        .agg(
            closed=("closedCount", "sum"),
            days=("dayTimestamp", "nunique"),
            volume=("volume", "sum"),
            net=("net", "sum"),
        )
        .reset_index()
    )
    busy = month[(month.closed >= 5) & (month.volume >= 1e4)]
    print("accounts in the sample", table.account.nunique(), "months", month.month.nunique())
    print("busy accounts (5 closed, 10,000 dollars traded in the month), all accounts estimated:")
    count = busy.groupby("month").size()
    print((count.groupby(count.index.year).mean() * SHARE).round(0).to_dict(), "a month by year")
    print("different busy accounts, estimated", busy.account.nunique() * SHARE)
    pairs = busy.merge(
        busy.assign(month=busy.month - 1)[["account", "month"]], on=["account", "month"]
    )
    print("busy again next month:", len(pairs), "of", len(busy), "sample account-months")

    # Spread of the total gain: only shares, no sign of the whole
    life = table.groupby("account")["net"].sum()
    for name, part in (("winners", life[life > 0]), ("losers", -life[life < 0])):
        big = np.sort(part.to_numpy())[::-1]
        tail = max(10, len(big) // 20)
        hill = 1 / np.mean(np.log(big[:tail] / big[tail]))
        print(
            name,
            len(big),
            "accounts; share of their sum: first",
            round(big[0] / big.sum(), 2),
            "first ten",
            round(big[:10].sum() / big.sum(), 2),
            "tail index",
            round(hill, 2),
        )
        # what the ten largest of all accounts would hold if the tail goes on like that
        rng = np.random.default_rng(SEED)
        shares = []
        for _ in range(400):
            draw = big[tail] * rng.pareto(hill, tail * SHARE) + big[tail]
            top = np.sort(draw)[::-1][:10].sum()
            shares.append(top / (draw.sum() + big[tail:].sum() * SHARE))
        spread = np.quantile(shares, [0.5, 0.1, 0.9]).round(2)
        print("  ten largest of all, middle and 10 to 90 in 100:", spread)

    # Scatter of the net gain for each dollar traded, centred within each month
    rate = 1e4 * busy.net / busy.volume
    centred = rate - rate.groupby(busy.month).transform("mean")
    print("scatter of net gain a month, bp of volume, centred: sd", round(centred.std(), 0))
    print("  middle half", centred.quantile([0.25, 0.75]).round(0).tolist())


if __name__ == "__main__":
    main(sys.argv[1])
