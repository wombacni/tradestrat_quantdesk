"""events_flow-r11: the saved daily series of ef_gotobi_fix_later for its strategy record.

Two figures shown beside the result: the official interest over New York's close, by year.
Nothing is tested again: the series are those `proof` and `read` of r11_later.py left behind.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from r11_calendar import calendar
from r11_later import FOLDER, OUT


def record() -> pd.DataFrame:
    parts = [pd.read_parquet(OUT / f"{name}.parquet") for name in ("proof", "read")]
    table = pd.concat(parts).rename(columns={"net_double": "net_2x", "bills": "rf"})
    table.index.name = "date"
    return table[["net", "net_2x", "rf", "exposure"]]


def interest() -> pd.DataFrame:
    """Overnight rate of the Federal Reserve less Japan's call money, days/360, bp a trade.

    One night a trade; the Thursday morning in Tokyo carries three (settlement over the weekend).
    Holidays in between are left out.
    """
    fred = pd.read_parquet(FOLDER.parent / "fx_rates" / "clean" / "fred.parquet")

    def rate(code: str) -> pd.Series:
        x = fred[fred.series == code].value.dropna()
        return x.set_axis(pd.DatetimeIndex(x.index)).sort_index()

    cal = calendar(2000, 2021)
    days = cal.index[cal.pay & (cal.index.day_of_week > 0) & (cal.index >= "2000-06-01")]
    here = rate("DFF").reindex(days - pd.Timedelta("1D"), method="ffill").to_numpy()
    there = rate("IRSTCI01JPM156N").reindex(days, method="ffill").to_numpy()
    nights = [3 if d.day_of_week == 3 else 1 for d in days]
    got = pd.Series((here - there) / 360 * 100 * nights, days)
    year = got.groupby(days.year)
    return pd.DataFrame({"bp a trade": year.mean(), "per cent a year": year.sum() / 100}).round(2)


if __name__ == "__main__":
    table = record()
    table.to_parquet(OUT / "record.parquet")
    for name, part in (("to 2014", table[:"2014-12-31"]), ("2015 on", table["2015-01-01":])):
        x = part.net - part.rf
        print(
            name,
            part.index[0].date(),
            part.index[-1].date(),
            round(x.mean() / x.std() * 252**0.5, 3),
        )
    print(interest().T.to_string())
