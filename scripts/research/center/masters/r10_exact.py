"""masters-r10: the bill once more with exact fees, pay-out of the impact pot and size of the
pools (ext/ma_pool_house) in place of the borrowed inputs; all else as in the settings file.

`feeUsdForPool` holds the pool's part of trading, borrowing, swap and deposit fees and the
pay-out of the pot of price impact (GMX's published program, gmx-subgraph, entities/fees.ts).
Size of a pool on a day = fees of the day / fees per dollar in it. Sums only, no curve.
"""

import os
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

FOLDER = Path(os.environ["QUANTDESK_STORE"]) / "ext/ma_pool_house"
C = yaml.safe_load(open("config/research/ma_pool_house.yaml"))
Q = C["quarters"]
BTC_ETH = (
    "0x47c031236e19d024b42f8AE6780E44A573170703",
    "0x70d95587d40A2caf56bd97485aB3Eec10Bee6336",
)


def by_quarter(second):
    return pd.to_datetime(second, unit="s").to_period("Q").astype(str)


def main():
    d = pd.read_parquet(FOLDER / "CollectedFeesInfo.parquet")
    print("rows without a size of the pool:", (d.feeUsdPerPoolValue <= 0).sum())
    d["pool"] = (d.feeUsdForPool / d.feeUsdPerPoolValue).where(d.feeUsdPerPoolValue > 0)
    d["pool"] /= 1e30 if d.pool.median() > 1e20 else 1
    size = d.pivot(index="second", columns="address", values="pool").sort_index().ffill()
    fee = d.pivot(index="second", columns="address", values="feeUsdForPool").fillna(0).sort_index()
    inside, short = 1 / (1 + C["coins_in_pool"]), 1 - 1 / (1 + C["coins_in_pool"])
    impact_out = pay_out(fee)
    for name, part in (("all pools", list(size)), ("Bitcoin and Ether pools", list(BTC_ETH))):
        total = size[part].sum(axis=1)
        quarter = by_quarter(total.index)
        earned = (fee[part].sum(axis=1) / total * 100).groupby(quarter).sum()
        print(f"\n{name}: size, million", (total.groupby(quarter).mean() / 1e6).round(0).to_dict())
        print(
            "fees, million", (fee[part].sum(axis=1).groupby(quarter).sum() / 1e6).round(2).to_dict()
        )
        if name != "all pools":
            print("fees, % of the pool", earned.round(1).to_dict())
            continue
        mean = total.groupby(quarter).mean() / 1e6
        rows = {}
        for k, q in enumerate(Q):
            fair = C["traders_gain"][k] + C["impact"][k]
            row = dict(fees=earned[q], traders=-fair / mean[q] * 100, mix=C["mix"][1] / 4)
            row["pool_on_money"] = sum(row.values()) * inside
            row["short"] = C["funding"][k] * short
            row["costs"], row["bills"] = -C["costs"][1] / 4, -C["bills"]
            row["above_bills"] = sum(row[x] for x in ("pool_on_money", "short", "costs", "bills"))
            row["after_loss"] = row["above_bills"] - C["total_loss"] / 4
            row["after_loss_calm"] = (
                row["after_loss"] + (C["funding_calm"] - C["funding"][k]) * short
            )
            row["of_fees_impact_pot"] = impact_out[q] / mean[q] * 100
            row["after_loss_no_pot"] = row["after_loss"] - row["of_fees_impact_pot"] * inside
            row["impact_error"] = C["impact_error"][k] / mean[q] * 100 * inside
            rows[q] = row
        t = pd.DataFrame(rows)
        t["2024"] = t[Q[1:]].sum(axis=1)
        t.loc["impact_error", "2024"] = np.sqrt((t.loc["impact_error", Q[1:]] ** 2).sum())
        print("middle reading, %\n", t.round(1).to_string())


def pay_out(fee):
    """Fees of the pools less all fees booked by trade: the pay-out of the pot (skeptic's way)."""
    p = pd.read_parquet(FOLDER / "PositionFeesInfoWithPeriod.parquet").set_index("second")
    s = pd.read_parquet(FOLDER / "SwapFeesInfoWithPeriod.parquet").set_index("second")
    known = p.totalPositionFeeUsdForPool + s.totalFeeUsdForPool  # the first holds borrowing too
    parts = pd.DataFrame({"all": fee.sum(axis=1), "known": known, "opened": p.totalPositionFeeUsd})
    parts = parts.groupby(by_quarter(parts.index)).sum() / 1e6
    parts["rest"] = parts["all"] - parts["known"]
    parts["fee_by_volume"] = pd.Series(C["volume"], index=Q) * C["trade_fee"]  # second source
    print("million dollars\n", parts.round(2).to_string())
    return parts.rest


if __name__ == "__main__":
    main()
