"""models-r11, wall B: what the hedge of a BNB holding costs. Funding of BNB's perpetual to the end of 2024, no price, no return.

Payment rates only (positive = the short receives). Files dated 2025 or later are refused by name.
"""
# ruff: noqa: E501 (long report strings)
import os
import re
import zipfile
from pathlib import Path

import pandas as pd

ARCHIVE = Path(os.environ["QUANTDESK_STORE"]) / "ext/crypto_archive/raw/data/futures/um/monthly/fundingRate"


def rates(symbol: str) -> pd.Series:
    out = []
    for f in sorted((ARCHIVE / symbol).glob("*.zip")):
        if int(re.search(r"(\d{4})-\d{2}\.zip$", f.name)[1]) >= 2025:
            continue
        with zipfile.ZipFile(f) as z:
            out.append(pd.read_csv(z.open(z.namelist()[0])))
    d = pd.concat(out)
    s = pd.Series(d.iloc[:, -1].astype(float).values, pd.to_datetime(d.iloc[:, 0], unit="ms"))
    return s[~s.index.duplicated()].sort_index()


if __name__ == "__main__":
    for sym in ("BNBUSDT", "BTCUSDT", "ETHUSDT"):
        s = rates(sym) * 100
        print(sym, "sum of rates paid to a short, % a year:", s.groupby(s.index.year).sum().round(1).to_dict(),
              "| share of payments below zero:", (s < 0).groupby(s.index.year).mean().round(2).to_dict())
    b = rates("BNBUSDT") * 100
    print("BNB by month since 2023:", {str(k): v for k, v in b["2023":].groupby(b["2023":].index.to_period("M")).sum().round(2).items()})
