"""events_flow-r11: the daily series of ef_gotobi_fix_now2 for its strategy record.

2015 to 2021 at the measured cost, and the book that the one read of 2022 to October 2026 left
behind. Idle money earns the bill rate, on payment days nothing (the desk's rule). Nothing is
tested again.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r11_now2


def table(book: pd.DataFrame) -> pd.DataFrame:
    idle = book.bills * (1 - book.invested)
    out = pd.DataFrame({"net": book.once + idle, "net_2x": book.twice + idle})
    out["rf"], out["exposure"] = book.bills, book.invested
    out.index.name = "date"
    return out


if __name__ == "__main__":
    now = r11_now2.now
    before = now.old("read")[0]
    joined = pd.concat([table(before), table(pd.read_parquet(now.OUT / "read.parquet"))])
    joined.to_parquet(now.OUT / "record.parquet")
    for name, part in (("to 2021", joined[:"2021-12-31"]), ("2022 on", joined["2022-01-01":])):
        for column in ("net", "net_2x"):
            x = part[column] - part.rf
            print(name, column, len(part), round(x.mean() / x.std() * 252**0.5, 3))
