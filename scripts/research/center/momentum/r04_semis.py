# ruff: noqa: E501, B023, B905
"""momentum-r04, step 6: what the open years 2017 to 2021 could say about the mechanism in semiconductor shares.

Counts and scatter only (one random sign a day). Order per member = sum L(L-1) x size of SOXL and SOXS x weight x index move
to 15:40 (SMH), against the member's usual dollars of 15:30-16:00. Weights: SOXL's own share lines at the last report; sizes at report ends, not rolled.
"""

import glob
import os

import numpy as np
import pandas as pd

from quantdesk import minute_store as ms

R = os.environ["QUANTDESK_STORE"] + "/ext/sec_nport_holdings/raw/data/"
A, B = "2019-09-01", "2021-12-31"


def bars(s):
    b = ms.read_bars(s, A, B, session="regular", adjusted=False, source="alpaca")
    m, d = b.index.hour * 60 + b.index.minute, b.index.normalize()
    u = (b.close * b.volume)[m >= 930]
    o = pd.DataFrame(
        {
            "p": b.close[m < 940].groupby(d[m < 940]).last(),
            "c": b.close.groupby(d).last(),
            "half": u.groupby(d[m >= 930]).sum(),
        }
    )
    o["mv"] = o.p / o.c.shift() - 1
    o["r"] = 1e4 * np.log(o.c / o.p)
    o["h20"] = o.half.shift().rolling(20, min_periods=10).median()
    return o[o.mv.abs() < 0.4]


F = pd.concat(
    [
        pd.read_parquet(f, columns=["accession_number", "series_name", "report_date", "net_assets"])
        for f in glob.glob(R + "filings/**/*.parquet", recursive=True)
    ]
)
F["report_date"] = pd.to_datetime(F.report_date)
F = F[F.report_date <= B]
bull, bear = (
    F[F.series_name.str.contains(f"Direxion Daily Semiconductor {x} 3X", na=False)]
    .sort_values("report_date")
    .drop_duplicates("report_date", keep="last")
    .set_index("report_date")
    for x in ("Bull", "Bear")
)
print(
    "SOXL reports",
    len(bull),
    "size $m",
    (bull.net_assets / 1e6).round(0).astype(int).tolist(),
    "SOXS",
    (bear.net_assets / 1e6).round(0).astype(int).tolist(),
)
t = pd.read_parquet(
    os.environ["QUANTDESK_STORE"] + "/ext/sharadar/clean/tickers.parquet",
    columns=["table", "ticker", "cusips"],
)
t = t[t.table.eq("stocks")].dropna()
cu = {c: x for x, cs in zip(t.ticker, t.cusips) for c in str(cs).split()}
W, K = {}, {}
for d, r in bull.iterrows():
    h = pd.concat(
        [
            pd.read_parquet(
                f,
                columns=["accession_number", "cusip", "value_usd", "asset_category"],
                filters=[("accession_number", "==", r.accession_number)],
            )
            for f in glob.glob(R + "holdings/**/*.parquet", recursive=True)
        ]
    )
    h = h[h.asset_category.fillna("").str.upper().str.startswith("EC") & (h.value_usd > 0)]
    w = h.groupby(h.cusip.map(cu)).value_usd.sum()
    if len(w) > 15:
        W[d], K[d] = w / w.sum(), 6 * r.net_assets + 12 * bear.net_assets.get(d, 0.0)
names = sorted(set().union(*[set(w.index) for w in W.values()]) & set(ms.tickers(source="alpaca")))
print(
    "members ever", len(set().union(*[set(w.index) for w in W.values()])), "with bars", len(names)
)
smh, qqq = bars("SMH"), bars("QQQ")
k = pd.Series(K).sort_index().reindex(smh.index, method="ffill")
rows = []
for s in names:
    b = bars(s)
    w = (
        pd.Series({d: x.get(s, np.nan) for d, x in W.items()})
        .sort_index()
        .reindex(b.index, method="ffill")
    )
    rows.append(pd.DataFrame({"share": s, "w": w * k * smh.mv.abs() / b.h20, "r": b.r, "mv": b.mv}))
X = pd.concat(rows).rename_axis("date").reset_index().dropna()
rng = np.random.default_rng(4)
q = X.set_index("date")
X["h"] = X.r - 1.2 * X.date.map(qqq.r)
for th in (0.02, 0.03):
    d = smh.index[(smh.mv.abs() > th) & k.notna()]
    h = X[X.date.isin(d)]
    day = h.groupby("date").h.mean()
    hi = (
        h[h.w > h.groupby("date").w.transform("median")].groupby("date").r.mean()
        - h[h.w <= h.groupby("date").w.transform("median")].groupby("date").r.mean()
    )
    print(
        f"index move over {int(th * 100)}%: days {len(d)} {pd.Series(d.year).value_counts().to_dict()}, order / usual half hour median {h.w.median():.2f}"
    )
    for lab, x in (
        ("members with the move, less 1.2 QQQ", day),
        ("larger half of the orders less smaller half", hi),
    ):
        x = x * rng.choice([-1, 1], len(x))
        e = np.sqrt((x**2).mean() / len(x))
        print(
            f"   {lab:45s} sd a day {np.sqrt((x**2).mean()):4.0f} error {e:4.1f} smallest {2.8 * e:4.1f} bp"
        )
