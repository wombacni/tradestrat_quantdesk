# ruff: noqa: E501
"""events_flow-r06: how much of the ending Bitcoin options falls on days with much open interest near the price. No return.

    python -I r06_share.py $QUANTDESK_STORE/ext/ef_deribit_expiries/samples   -> prints; copy in notes/events_flow-r06_share.txt

Sample pages of get_last_settlements_by_currency (type delivery), 2021 to 2024 only. The price is the settlement itself. Up to 21 September 2021 positions are halved.
"""
import collections
import datetime as dt
import glob
import json
import sys

import numpy as np

days = collections.defaultdict(dict)
for f in glob.glob(sys.argv[1] + "/*"):
    try:
        d = json.load(open(f))
    except ValueError:
        continue
    r = d.get("result", d) if isinstance(d, dict) else d
    r = r.get("settlements", []) if isinstance(r, dict) else r
    for x in r if isinstance(r, list) else []:
        if not isinstance(x, dict) or x.get("type") != "delivery" or not x["instrument_name"].startswith("BTC-") or x["instrument_name"].count("-") != 3:
            continue
        t = dt.datetime.fromtimestamp(x["timestamp"] / 1000, dt.UTC)
        if 2021 <= t.year <= 2024:
            days[t.date()][x["instrument_name"]] = x
rows, even = [], collections.defaultdict(list)
for day, g in sorted(days.items()):
    half = .5 if day < dt.date(2021, 9, 22) else 1.
    p = np.array([x["position"] for x in g.values()])
    even["to 21 Sep 2021" if half < 1 else "after"].append(np.mean(np.round(p * 10) % 2 == 0))
    price = next(iter(g.values()))["index_price"]
    k = np.array([float(n.split("-")[2]) for n in g])
    call = np.array([n.endswith("-C") for n in g])
    pays = np.where(call, k < price, k > price)
    rows.append((day, half * p.sum(), half * p[pays].sum(), *[half * p[abs(k / price - 1) <= w].sum() for w in (.01, .02, .05)]))
print(len(rows), "days,", rows[0][0], "to", rows[-1][0], "| share of even positions", {a: round(float(np.mean(b)), 2) for a, b in even.items()})
for label, y in (("2021 to 2023", (2021, 2022, 2023)), ("2024", (2024,))):
    a = [r for r in rows if r[0].year in y]
    x = np.array([r[1:] for r in a], float)
    friday = np.array([r[0].weekday() == 4 for r in a])
    print(f"\n{label}: {len(a)} days, {x[:, 0].mean():.0f} contracts end a day, middle {np.median(x[:, 0]):.0f}; pay out at settlement {100 * x[:, 1].sum() / x[:, 0].sum():.0f}%; Fridays hold {100 * x[friday, 0].sum() / x[:, 0].sum():.0f}% of all")
    for j, w in ((2, "1%"), (3, "2%"), (4, "5%")):
        s = x[:, j] >= np.quantile(x[:, j], .9)
        print(f"  within {w} of the price: {100 * x[:, j].sum() / x[:, 0].sum():.0f}% of all; top tenth {s.sum()} days, {friday[s].sum()} of them Fridays, holds {100 * x[s, 0].sum() / x[:, 0].sum():.0f}% of all and {100 * x[s, 1].sum() / x[:, 1].sum():.0f}% of those that pay out; near the price: strong day middle {np.median(x[s, j]):.0f}, other days {np.median(x[~s, j]):.0f}")
