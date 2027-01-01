"""models-r12: months to 2024 in which a perpetual traded and the archive has no file of funding.

File names and traded dollars only; no rate is opened. In the development tables such a
month reads as funding of zero.
"""

from __future__ import annotations

import r12_door as door

if __name__ == "__main__":
    usd, listed, usual = door._usd("um"), door.listed(), door.usual("um")
    p, have = door.pairs(), door._funding_months()
    days = (usd[p.index] > 0).groupby(usd.index.to_period("M")).sum()
    quarters = listed.groupby(listed.index.to_period("Q")).sum()
    print("coin | months that traded without a file | quarters with 45 days on the list | trade")
    n = 0
    for name in p.index:
        seen = days.index[days[name] >= 3]
        gone = [m for m in seen if m not in have.get(p.symbol[name], set())]
        if not gone:
            continue
        q = {m.asfreq("Q") for m in gone}
        q = sorted(k for k in q if k in quarters.index and quarters.loc[k, name] >= 45)
        n += len(q)
        mid = usual.loc[gone[0].start_time : gone[-1].end_time, name].median() / 1e6
        print(
            f"{name} | {gone[0]} to {gone[-1]} ({len(gone)}) | {', '.join(map(str, q))} | {mid:.0f}"
        )
    print("coin-quarters hit:", n, "of", int((quarters >= 45).sum().sum()))
    print("coin-months:", sum(int((days[x] >= 3).sum()) for x in p.index), "with trade")
    every = listed.sum(axis=1).groupby(listed.index.to_period("Q")).median()
    print("coins on the list, middle day:", {str(k): int(v) for k, v in every.items()})
