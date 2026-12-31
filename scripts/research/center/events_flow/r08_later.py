# ruff: noqa: E501
"""events_flow-r08: the number of pauses after falls in 2022 to 2026 (from a file without any price) and among the 300 funds 2016 to 2021. Counts only.
Run: python r08_later.py > docs/research/center/departments/events_flow/notes/events_flow-r08_later.txt"""

import numpy as np
import pandas as pd
import r08_find as f
from r08_common import OUT


def marked(name):
    h = pd.read_parquet(OUT / name).rename(columns={"empty": "gap"})
    h["size"] = np.where(h.side < 0, -h.dn, h.up)
    mw = np.array([f.market_wide(d, a, b) for d, a, b in h[["date", "a", "b"]].itertuples(index=False)])
    h["base"] = (h.lively >= .9) & (h.quiet <= 1) & (h["size"] >= f.SHARE * h.band) & ~mw & (h.b < 950) & (h.end == 960)
    h["pause"] = h.base & h.gap.between(4, 29)
    return h


def show(h, title):
    print(title)
    for s, n in ((-1, "falls"), (1, "rises")):
        q = h[h.pause & (h.side == s)]
        one = q.drop_duplicates(["date", "label"])
        print(f"  {n}: {len(q)} on {q.date.nunique()} days, first of the share that day {len(one)}, names {q.label.nunique()}; ten fullest days {q.groupby('date').size().nlargest(10).sum() / max(len(q), 1):.0%}")
        print("    by year (pauses, days):", {int(y): (len(x), x.date.nunique()) for y, x in q.groupby(q.date.dt.year)}, "by list", q.groupby("grp").size().to_dict())
        print("    holes of 1, 2, 3, 4, 5 empty minutes under the same conditions:", [int((h.base & (h.side == s) & (h.gap == k)).sum()) for k in range(1, 6)])


if __name__ == "__main__":
    show(marked("holes_later.parquet"), "SHARES 2022 to 22 December 2026, any price (the file holds none)")
    if (OUT / "holes_funds.parquet").exists():
        h = marked("holes_funds.parquet")
        sp = h.date.between("2020-02-01", "2020-04-30")
        show(h[~sp], "FUNDS 2016 to 2021 outside February to April 2020 (band taken as 5%; funds with a lever have a wider one)")
        show(h[sp], "FUNDS February to April 2020")
