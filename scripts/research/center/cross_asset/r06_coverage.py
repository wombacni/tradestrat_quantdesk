# ruff: noqa: E501
"""cross_asset-r06: bond futures in ext/futures_proxies, coverage without any return.

Dates, contract changes, holes, stale prices and price steps to 31 Dec 2021. Windows are the last five sessions
of a month (tau-4 .. tau). A price enters only through its smallest step and "same as yesterday"; no price change,
no mean and no sign is printed. Usage: python r06_coverage.py
"""

import os
from pathlib import Path

import numpy as np
import pandas as pd

STORE = Path(os.environ["QUANTDESK_STORE"]) / "ext/futures_proxies"
END = pd.Timestamp("2021-12-31")
READ = ["US20", "US10", "GILT", "CAD10", "JGB", "CH10"]
OPEN = ["BUND", "BUXL", "BTP", "OAT", "BONO", "KR10", "BOBL", "SHATZ", "BTP3", "KR3", "CAD5"]


def step_of(price: pd.Series) -> float:
    """Largest candidate step on which 95 of 100 prices since 2012 lie."""
    p = price[price.index >= "2012"].dropna().to_numpy()
    for step in (1 / 32, 0.02, 1 / 64, 0.01, 1 / 128, 0.005):
        if len(p) and np.mean(np.abs(p / step - np.round(p / step)) < 1e-3) >= 0.95:
            return step
    return float("nan")


def main() -> None:
    m = pd.read_parquet(STORE / "clean/carver_multiple.parquet")
    spread = pd.read_csv(STORE / "raw/carver/csvconfig/spreadcosts.csv").set_index("Instrument")["SpreadCost"]
    info = pd.read_parquet(STORE / "clean/carver_instruments.parquet").set_index("Instrument")
    print("market first months holes roll_months rolls_in_window rolls_day_before_or_after stale% step spread/step fee_points price_med last_hour")
    for name in READ + OPEN:
        d = m[m.market == name].copy()
        d.index = pd.to_datetime(d["date"] if "date" in d else d.index)
        d = d[(d.index <= END) & (d.index.day_of_week < 5)].sort_index()
        roll = d.price_contract.ne(d.price_contract.shift()).to_numpy().copy()
        roll[0] = False
        ym = d.index.to_period("M")
        last = np.flatnonzero(np.r_[ym[1:] != ym[:-1], True])
        months = holes = inside = near = 0
        for tau in last:
            if tau < 5:
                continue
            days = d.index[tau - 5 : tau + 1]
            gap = np.diff(days).max() / np.timedelta64(1, "D")
            late = (days[-1] + pd.offsets.MonthEnd(0) - days[-1]).days
            bad = gap > 5 or late > 5 or d.price.iloc[tau - 5 : tau + 1].isna().any()
            months += 1
            holes += bad
            inside += roll[tau - 4 : tau + 1].any()
            near += bool(roll[tau - 5]) or (tau + 1 < len(roll) and bool(roll[tau + 1]))
        stale = 100 * d.price.diff().eq(0).mean()
        raw = pd.read_csv(STORE / f"raw/carver/multiple_prices_csv/{name}.csv", usecols=[0])
        hour = pd.to_datetime(raw.iloc[:, 0]).loc[lambda s: (s >= "2015") & (s <= END)]
        hours = hour.groupby(hour.dt.date).max().dt.hour.value_counts(normalize=True).head(2)
        step = step_of(d.price)
        fee = float(info.loc[name, "PerBlock"]) / float(info.loc[name, "Pointsize"])
        print(name, d.index[0].date(), months, holes, int(roll.sum()), inside, near, f"{stale:.1f}", step,
              f"{spread[name]}={spread[name] / step:.1f}", f"{fee:.4f}", f"{d.price.median():.0f}",
              " ".join(f"{h}h:{s:.0%}" for h, s in hours.items()))


if __name__ == "__main__":
    main()
