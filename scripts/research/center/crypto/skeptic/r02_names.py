# ruff: noqa: E501
"""Skeptic, crypto-r02: names.csv against the archive's plan folder. Names, months and kinds of files only; no price file is opened."""
import os
from pathlib import Path

import pandas as pd

S = Path(os.environ["QUANTDESK_STORE"]) / "ext/crypto_archive/plan"
d = pd.read_csv("scripts/research/center/crypto/newperp/names.csv", keep_default_na=False)
k = d[d["in"] == "in"].copy()
k["later"] = k.first_month >= "2025"
A = pd.read_csv(S / "files_A.csv.gz", keep_default_na=False)
B = pd.read_csv(S / "files_B.csv.gz", keep_default_na=False)
A, B = A[A.market == "um"], B[B.market == "um"]


def nxt(m, n=1):
    return str(pd.Period(m, "M") + n)


kinds = {"hourly": A[(A.kind == "klines") & (A.interval == "1h")], "5 minutes": B[B.interval == "5m"], "funding": A[A.kind == "fundingRate"]}
for nm, f in kinds.items():
    have = f.assign(m=f.date.str[:7]).groupby("symbol").m.agg(set).to_dict()
    for late, g in k.groupby("later"):
        none = [r.symbol for r in g.itertuples() if r.symbol not in have]
        first = [r.symbol for r in g.itertuples() if r.symbol in have and r.first_month not in have[r.symbol]]
        second = [r.symbol for r in g.itertuples() if r.symbol in have and r.first_month < "2026-11" and nxt(r.first_month) not in have[r.symbol]]
        print(f"{nm:10s} {'2025-26' if late else '2021-24'}: no file at all {len(none)} {none[:12]}; first month missing {len(first)} {first[:12]}; second month missing {len(second)} {second[:12]}")
print("names in, first seen to 2025-11:", ((k.first_month >= "2025") & (k.first_month < "2025-12")).sum(), "| from 2025-12:", (k.first_month >= "2025-12").sum())
z = k[k.first_month >= "2025-12"]
print("  of these: spot pair in a later month", (z.spot_first_month > z.first_month).sum(), ", same month", (z.spot_first_month == z.first_month).sum(), ", earlier", ((z.spot_first_month != "") & (z.spot_first_month < z.first_month)).sum(), ", none (kept by the list from memory)", (z.spot_first_month == "").sum())
h = kinds["hourly"]
for c in ("PUMP", "BOB", "1000000BOB", "AERGO", "AIA", "BDXN", "LIT", "CAT", "1000CAT", "ALL", "MAVIA", "BTCST", "SXP", "PUMPBTC"):
    for s in sorted(x for x in h.symbol.unique() if x.startswith(c + "USDT")):
        m = sorted(set(h[h.symbol == s].date.str[:7]))
        holes = [a for a, b in zip(m, m[1:], strict=False) if nxt(a) != b]
        r = d[d.symbol == s].iloc[0]
        print(f"  {s:26s} {m[0]} to {m[-1]}, holes after {holes} | {r['in'] or r['why_not']}")
