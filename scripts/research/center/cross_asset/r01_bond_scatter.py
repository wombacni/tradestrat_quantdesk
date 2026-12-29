# ruff: noqa: E501, B007
"""Scatter of bond returns on EVERY day, for the power line of the card on bond sales. No auction date is used, no mean is printed.
Computed total returns (yield curves) of the store, to 31 Dec 2021. After = five sessions after a day, before = five up to it."""

import os

import pandas as pd

S = os.environ["QUANTDESK_STORE"] + "/ext/"
for d in ("ust_gsw", "bund_curve", "boe_curves", "jgb_mof"):
    x = pd.read_parquet(f"{S}{d}/clean/total_return_computed.parquet").reset_index()
    dc = next(c for c in x.columns if "date" in c.lower())
    m = next(
        (c for c in x.columns if c.lower() in ("maturity", "tenor", "years", "maturity_years")),
        None,
    )
    v = next(
        (c for c in x.columns if c.lower() in ("ret", "return", "total_return", "tr", "value")),
        None,
    )
    print(d, x.columns.tolist())
    w = (
        x.pivot_table(index=dc, columns=m, values=v)
        if m and v
        else x.set_index(dc).select_dtypes("number")
    )
    w.index = pd.to_datetime(w.index)
    w = w.loc[:"2021-12-31"]
    for c in w:
        r = w[c].dropna()
        if len(r) < 500 or c == "index":
            continue
        a, b = r.rolling(5).sum().shift(-5), r.rolling(5).sum()
        for lo in ("1998", "2009"):
            z = slice(lo, None)
            print(
                f"  {c!s:12s} from {max(str(r.index[0])[:10], lo):10s} day {r[z].std() * 1e4:5.0f} bp  after 5 {a[z].std() * 1e4:5.0f}"
                f"  after less before {(a - b)[z].std() * 1e4:5.0f}  ten days {r.rolling(10).sum()[z].std() * 1e4:5.0f}"
            )
