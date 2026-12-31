# ruff: noqa: E501
"""Scatter of the Korean rule's own cases to 31 December 2024, centred within each year. No mean, no sign, no share of
wins or stops is printed; files of 2025 and 2026 are not opened.

Rule of the card: after the first day that closes lower (listing day or one of the next two, 00:00 UTC), short one hour
later, out after three days, stop at the highest price since the listing day began, at most 25% above the entry.
"""

import os
import pickle
import sys
import zipfile

import numpy as np
import pandas as pd

UM = os.environ["QUANTDESK_STORE"] + "/ext/crypto_archive/raw/data/futures/um/monthly/"
H = pd.Timedelta(hours=1)
D = pd.Timedelta(days=1)


def table(folder, perp, day, cols):
    """The files of the month of the listing and of the next one, never later than December 2024."""
    parts = []
    for m in pd.period_range(day - 2 * D, day + 9 * D, freq="M"):
        if m.year > 2024:
            continue
        name = f"{perp}USDT-{'1h' if folder == 'klines' else 'fundingRate'}-{m}.zip"
        f = UM + (f"klines/{perp}USDT/1h/" if folder == "klines" else f"fundingRate/{perp}USDT/") + name
        if not os.path.exists(f):
            continue
        with zipfile.ZipFile(f) as z, z.open(z.namelist()[0]) as h:
            x = pd.read_csv(h, header=None, low_memory=False)
        x = x[pd.to_numeric(x[0], errors="coerce").notna()].astype({c: float for c in cols})
        parts.append(x[list(cols)])
    if not parts:
        return None
    x = pd.concat(parts)
    x.index = pd.to_datetime(x[0].astype("int64"), unit="ms").dt.floor("h")
    return x[~x.index.duplicated()].sort_index()


def case(perp, day):
    k = table("klines", perp, day, (0, 1, 2, 4))
    if k is None or k.index.min() > day or k.index.max() < day + 3 * D:
        return "no hourly bars"
    o, hi = k[1], k[2]
    for i in (1, 2, 3):  # the three closes at 00:00 UTC: price at the open of the hour that begins then
        if o.asof(day + i * D) < o.asof(day + (i - 1) * D):
            break
    else:
        return "no lower close"
    t = day + i * D + H
    if t + 3 * D + H > k.index.max():
        return "ends after 2024 or the contract ended"
    p = o.asof(t)
    stop = min(hi[(hi.index >= day) & (hi.index < t)].max(), 1.25 * p)
    held = k[(k.index >= t) & (k.index < t + 3 * D)]
    free = 1 - o.asof(t + 3 * D) / p
    hit = held[held[2] >= stop]
    out = 1 - max(stop, hit[1].iloc[0]) / p if len(hit) else free
    f = table("fundingRate", perp, day, (0, 2))
    fund = f[2][(f.index > t) & (f.index <= t + 3 * D)].sum() if f is not None else np.nan
    late = o.asof(t + H) / p - 1
    return dict(stop=out, free=free, fund=fund, late=late, night=o.asof(t) / o.asof(t - H) - 1)


with open(sys.argv[1] + "/cases.pkl", "rb") as f:
    c = pickle.load(f)
c = c[(c.day <= "2024-12-24") & (c.day >= "2021-01-01")]
rows, why = [], {}
for r in c.itertuples():
    x = case(r.perp, r.day)
    if isinstance(x, str):
        why[x] = why.get(x, 0) + 1
    else:
        rows.append(dict(year=r.year, day=r.day, venue=r.venue, **x))
t = pd.DataFrame(rows)
print("cases to 24 Dec 2024:", len(c), "| with an entry:", len(t), "| none:", why)
print("entries by year", t.groupby("year").size().to_dict(), "distinct days", t.day.nunique())
for name, g in [("all", t), ("2024", t[t.year == 2024]), ("Upbit", t[t.venue == "upbit"]), ("Bithumb", t[t.venue == "bithumb"])]:
    line = f"{name:8s} n {len(g):3d}"
    for col in ("stop", "free", "fund", "late"):
        x = g.dropna(subset=[col])
        e = x[col] - x.groupby("year")[col].transform("mean")
        sd = np.sqrt((e**2).sum() / (len(x) - x.year.nunique()))
        line += f" | {col} {100 * sd:.2f}%"
    print(line)
# are cases of one day alike? correlation of the centred outcomes of pairs that share a day
t["e"] = t["stop"] - t.groupby("year")["stop"].transform("mean")
num = [(a, b) for _, g in t.groupby("day") for i, a in enumerate(g.e) for b in list(g.e)[i + 1 :]]
if num:
    n = np.array(num)
    print("pairs on one day", len(n), "link of their outcomes", round(float((n[:, 0] * n[:, 1]).mean() / t.e.var()), 2))
