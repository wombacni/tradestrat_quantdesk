# ruff: noqa: E501
"""masters-r04: one price a day for every (good, delivery month) in the store. No return of a rule.

Joins price, carry and forward columns of all sister files of one good (pysystemtrade) and says how
well the sisters agree. Years to 2021 only.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "scripts/nl/data"))
import common  # noqa: E402

END = "2021-12-31"
GOODS = {
    "beans": ["SOYBEAN", "SOYBEAN_mini"], "meal": ["SOYMEAL"], "soyoil": ["SOYOIL"],
    "corn": ["CORN", "CORN_mini"], "wheat": ["WHEAT", "WHEAT_mini"], "kwheat": ["REDWHEAT"],
    "live": ["LIVECOW"], "feeder": ["FEEDCOW"], "hogs": ["LEANHOG"],
    "crude": ["CRUDE_W", "CRUDE_W_mini", "CRUDE_W_micro"], "brent": ["BRENT_W"],
    "heat": ["HEATOIL"], "gasoline": ["GASOILINE", "GASOILINE_micro"], "gasoil": ["GASOIL"],
    "gas": ["GAS_US", "GAS_US_mini"], "gold": ["GOLD", "GOLD-mini"], "silver": ["SILVER"],
    "plat": ["PLAT"], "pallad": ["PALLAD"], "copper": ["COPPER", "COPPER-mini", "COPPER-micro"],
    "sugar": ["SUGAR11"], "cotton": ["COTTON2"], "cocoa": ["COCOA"], "cocoa_ldn": ["COCOA_LDN"],
    "canola": ["CANOLA"], "oj": ["OJ"], "oats": ["OATIES"], "milk": ["MILK"], "rice": ["RICE"],
    "millwheat": ["MILLWHEAT"], "ukwheat": ["WHEAT_ICE"], "robusta": ["ROBUSTA"], "coffee": ["COFFEE"],
}


def month_no(c: pd.Series) -> pd.Series:
    """Delivery month as year*12+month."""
    c = c.astype(float)
    return (c // 10000) * 12 + (c % 10000) // 100


def panel() -> pd.DataFrame:
    """Columns good, file, col, date, m (delivery month number), p; longest file first."""
    d = common.read_clean("futures_proxies", "carver_multiple")
    d = d[d.index <= END]
    out = []
    for good, files in GOODS.items():
        for f in files:
            x = d[d.market == f]
            for col in ("price", "carry", "forward"):
                y = pd.DataFrame({"date": x.index, "m": month_no(x[f"{col}_contract"]).to_numpy(),
                                  "p": x[col].to_numpy()}).dropna()
                y["good"], y["file"], y["col"] = good, f, col
                out.append(y)
    return pd.concat(out, ignore_index=True)


def wide(long: pd.DataFrame, good: str) -> pd.DataFrame:
    """date x delivery month, median over the columns and files that quote the same contract."""
    x = long[long.good == good]
    return x.pivot_table(index="date", columns="m", values="p", aggfunc="median")


if __name__ == "__main__":
    lg = panel()
    lg.to_parquet(sys.argv[1])
    g = lg.groupby(["good", "date", "m"]).p
    dis = (g.max() / g.min() - 1)[g.size() > 1]
    print("same contract, same day, different file or column: relative disagreement")
    print(dis.groupby("good").describe(percentiles=[.5, .9, .99]).round(5).to_string())
    n = lg.groupby(["good", "date"]).m.nunique()
    y = n.groupby(["good", (n.index.get_level_values("date").year // 5) * 5]).mean().unstack().round(1)
    print("mean number of delivery months quoted a day, by five years")
    print(y.to_string())
    print(np.round(lg.p.describe(), 3).to_string())
