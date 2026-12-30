# ruff: noqa: E501
"""cross_asset-r06: how many bond markets move apart, from blocks of five sessions OUTSIDE the rule's window.

Block = the returns of sessions tau-13 .. tau-9 of a month (the rule holds tau-4 .. tau), same contract, to 31 Dec 2021.
Printed: links, swing of a block, number of months, how many separate cases a pool is worth. No mean, no sign.
Usage: QUANTDESK_STORE=... python r06_links.py
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "nl/data"))
import loaders_xasset  # noqa: E402

END = pd.Timestamp("2021-12-31")
READ = ["US20", "US10", "GILT", "CAD10", "JGB", "CH10"]
OPEN = ["BUND", "BUXL", "BTP", "OAT", "BONO", "KR10"]


def blocks(market: str) -> pd.Series:
    """Month -> compounded return of the block, missing where a return is missing."""
    r = loaders_xasset.load_futures_returns(market)
    r = r[(r.index <= END) & (r.index.day_of_week < 5)]
    month = r.index.to_period("M")
    out = {}
    for tau in np.flatnonzero(np.r_[month[1:] != month[:-1], True]):
        x = r.iloc[tau - 13 : tau - 8] if tau >= 13 else r.iloc[:0]
        if len(x) == 5 and x.notna().all() and x.index[0].to_period("M") == month[tau]:
            out[month[tau]] = float(np.prod(1 + x) - 1)
    return pd.Series(out)


def cases(link: pd.DataFrame) -> float:
    """Independent markets that an equal, equally risky pool is worth."""
    c = link.to_numpy()
    return len(c) ** 2 / c.sum()


def main() -> None:
    b = pd.DataFrame({m: blocks(m) for m in READ + OPEN})
    print("months and swing of a five-session block, % of the contract's value")
    print(pd.DataFrame({"months": b.count(), "swing": (100 * b.std()).round(2)}).T.to_string())
    for start in ("2006-12", "2016-03"):
        c = b[start:].corr(min_periods=36).round(2)
        print(f"\nlinks from {start} to 2021-12")
        print(c.dropna(how="all").dropna(axis=1, how="all").to_string())
    late = b["2016-03":]
    for name, group in {"euro five": ["BUND", "BUXL", "BTP", "OAT", "BONO"], "unread six": OPEN,
                        "read four": ["GILT", "CAD10", "JGB", "CH10"], "read three, no Swiss": ["GILT", "CAD10", "JGB"],
                        "US20 with unread six": ["US20", *OPEN]}.items():
        print(f"{name}: worth {cases(late[group].corr()):.1f} separate markets (2016-03 to 2021-12)")
    z = b / b.std()
    pool = z[OPEN].mean(axis=1).dropna()
    n = z[OPEN].count(axis=1)[pool.index]
    print(f"pool of the unread six: {len(pool)} months from {pool.index[0]}, swing {pool.std():.2f} of one market's; "
          f"months with one market {int((n == 1).sum())}, with three or more {int((n >= 3).sum())}")
    us = z["US20"].reindex(pool.index)
    print(f"link of the pool with US20 {pool.corr(us):.2f}; with GILT {pool.corr(z.GILT.reindex(pool.index)):.2f}")


if __name__ == "__main__":
    main()
