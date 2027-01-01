# ruff: noqa: E501
"""crypto-r11, after the bill (thought of after its figures, decides nothing): how much hangs on the fee and on the year, what share of a
gap would have to come back, and the gaps of three pairs again by other means (middle of the minutes' closing prices). No return, no sign."""
import zipfile

import numpy as np
import pandas as pd
import r11_bill as r

SPREAD = {"EURUSDT": .9, "GBPUSDT": 7.4, "AUDUSDT": 1.4, "PAXGUSDT": 5.0, "USDTTRY": 2.9, "USDTBRL": 1.9, "USDTZAR": 5.5, "USDTPLN": 2.5, "USDTRON": 4.3, "USDTMXN": 7.7, "USDTCZK": 8.6, "USDTCOP": 7.2}  # from the note of the bill
g, a = (pd.read_parquet(r.OUT / f).abs() * 1e4 for f in ("gaps.parquet", "act.parquet"))
FEES = (20, 15)


def fifth(x):
    x = x.to_numpy().ravel()
    x = x[np.isfinite(x)]
    return np.quantile(x, .8) if len(x) else np.nan


print("1. Pairs over twice the round trip by year, whole gap / part one may act on (spread of all years)")
for fee in FEES:
    for name, lo, hi in (("all", 2020, 2024), ("2020", 2020, 2020), ("2021", 2021, 2021), ("2022", 2022, 2022), ("2023", 2023, 2023), ("2024", 2024, 2024), ("without 2021", 2020, 2024)):
        out = []
        for t in (g, a):
            ok = []
            for p, s in SPREAD.items():
                x = t.loc[p]
                x = x[(x.index.year >= lo) & (x.index.year <= hi) & ((x.index.year != 2021) | (name != "without 2021"))]
                if fifth(x) > 2 * (fee + s):
                    ok.append(p.replace("USDT", ""))
            out.append(f"{len(ok)} {' '.join(ok) or '-'}")
        print(f"  fee 0.{fee}%  {name:13s} {out[0]:36s} | {out[1]}")
print("2. Separate weekends with an hour over twice the round trip at 0.15% (part one may act on): four pairs that pass there; lira and real alone")
for who in (["USDTTRY", "USDTBRL", "USDTMXN", "USDTCOP"], ["USDTTRY", "USDTBRL"]):
    h = pd.concat([(a.loc[p] > 2 * (15 + SPREAD[p])).any(axis=1) for p in who], axis=1).any(axis=1)
    print("  ", len(who), "pairs", int(h.sum()), h.groupby(h.index.year).sum().to_dict())
print("3. The widest fifth of the hours: mean size (part one may act on), and the share that must come back to pay one round trip at 0.20% and 0.15%")
for p, s in SPREAD.items():
    x = a.loc[p].to_numpy().ravel()
    x = x[np.isfinite(x)]
    m = x[x >= np.quantile(x, .8)].mean()
    print(f"  {p:9s} mean {m:6.1f}  share {(20 + s) / m:4.0%} {(15 + s) / m:4.0%}")
print("4. The gap again from closing prices alone (middle of 30 and 60 minutes), fifth against the bill")
days, close = r.spans()
for p in ("EURUSDT", "USDTTRY", "USDTBRL"):
    parts = []
    for f in sorted((r.RAW / p / "1m").glob("*.zip")):
        with zipfile.ZipFile(f) as z:
            parts.append(pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 4, 8]))
    d = pd.concat(parts)
    c = np.log(pd.Series(d[4].to_numpy(), pd.to_datetime(d[0].to_numpy(), unit="ms"))[d[8].to_numpy() > 0])
    got = []
    for day, end in zip(days, close, strict=True):
        base = c[end - pd.Timedelta("60min"): end - pd.Timedelta("1s")].median()
        for h in r.HOURS:
            t = day + pd.Timedelta(days=1, hours=int(h))
            got.append(abs(c[t - pd.Timedelta("30min"): t - pd.Timedelta("1s")].median() - base) * 1e4)
    got = np.array(got)
    print(f"  {p:9s} {np.nanquantile(got, .8):.1f} against {fifth(g.loc[p]):.1f}")
