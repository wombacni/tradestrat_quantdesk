# ruff: noqa: E501
"""Which announced delistings had an open Binance perpetual at entry, and for how long? File names and notice dates only, no price file is opened.

Entry: 00:00 UTC two days after the day of the notice. The archive writes one positioning file a day for a living contract; the last one is the day
of settlement (09:00 UTC where known). Exit: the last 00:00 UTC before the settlement, at most six days after entry. Writes `delisting_events.csv`.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
S = Path(os.environ["QUANTDESK_STORE"])
DAY = pd.Timedelta(days=1)


def main() -> None:
    f = pd.read_csv(S / "ext/crypto_archive/plan/files_A.csv.gz", dtype=str)
    m = f[(f.market == "um") & (f.kind == "metrics")]
    days = m.groupby("symbol").date.apply(lambda d: pd.DatetimeIndex(sorted(pd.to_datetime(d.unique()))))
    names: dict[str, list[str]] = {}
    for s in days.index:
        names.setdefault(re.sub(r"USDT.*$", "", re.sub(r"^(10+|1M)(?=[A-Z])", "", s)), []).append(s)
    t = pd.read_csv(HERE / "delisting_notices.csv")
    t = t[t.kind == "delisting"]
    rows = []
    for r in t.itertuples():
        d = pd.Timestamp(r.notice_utc).normalize()
        entry = d + 2 * DAY
        row = {"coin": r.coin, "notice": d.date(), "batch": r.batch, "contract": "", "entry": entry.date()}
        for s in names.get(r.coin, []):
            have = days[s]
            run = have[have >= d - 40 * DAY]
            if len(run) and entry in run:
                gap = np.flatnonzero(np.diff(run.to_numpy()) > np.timedelta64(3, "D"))
                end = run[gap[run[gap] >= entry][0]] if (run[gap] >= entry).any() else run[-1]     # a hole of more than three days ends the contract
                row |= {"contract": s, "settled": end.date(), "exit": min(end, entry + 6 * DAY).date(), "days": min((end - entry).days, 6)}
        if not row["contract"]:
            ever = [days[s] for s in names.get(r.coin, [])]
            row["why out"] = "contract ended before entry" if ever and min(x[0] for x in ever) < entry else ("contract listed later" if ever else "no contract on Binance")
        elif row["days"] < 1:
            row["why out"] = "less than a day to settlement"
        rows.append(row)
    e = pd.DataFrame(rows).sort_values(["notice", "coin"])
    e["in"] = e["why out"].isna()
    e.to_csv(HERE / "delisting_events.csv", index=False)
    e["period"] = np.where(pd.to_datetime(e.notice) >= "2025-01-01", "2025-26", "to 2024")
    for p, g in e.groupby("period"):
        k = g[g["in"]]
        print(p, "announced delistings", len(g), "| in", len(k), "coins in", k.batch.nunique(), "notices | out:", g["why out"].value_counts().to_dict())
        print("   days held", k.days.value_counts().sort_index().to_dict(), "mean", round(k.days.mean(), 1), "| calendar months", pd.to_datetime(k.notice).dt.to_period("M").nunique())
        print("   ", {b: (len(x), sorted(x.days.astype(int).unique().tolist())) for b, x in k.groupby("batch")})


if __name__ == "__main__":
    main()
