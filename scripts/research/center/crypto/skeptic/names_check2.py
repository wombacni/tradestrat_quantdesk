# ruff: noqa: E501, E731, UP031, B023, B905, I001
"""Skeptic: spot pairs that ended in the archive against the list; gaps in the positioning files; names only."""
import os
import re
from pathlib import Path

import numpy as np
import pandas as pd

H = Path(__file__).resolve().parents[1]
S = Path(os.environ["QUANTDESK_STORE"])
f = pd.concat([pd.read_csv(S / f"ext/crypto_archive/plan/files_{x}.csv.gz", dtype=str) for x in "ABC"])
L = set(pd.read_csv(H / "delisting_list.csv").iloc[:, 0])
s = f[(f.market == "spot") & (f.kind == "klines")]
print(s.tier.value_counts().to_dict(), s.interval.value_counts().to_dict())
sp = s.groupby("symbol").date.max()
print("last spot file, pairs by month (2026):", sp[sp >= "2026"].value_counts().sort_index().to_dict())
m = f[(f.market == "um") & (f.kind == "metrics")]
last = m.groupby("symbol").date.max()
base = lambda x: re.sub(r"USDT.*$", "", re.sub(r"^(10+|1M)(?=[A-Z])", "", x))
end = last[(last >= "2025-01-01") & (last < "2026-12-22")]
miss = {c: d for c, d in end.items() if base(c) not in L}
print("contracts ended 2025/26", len(end), "| coin not in the list", len(miss))
usdt = {base(c): d for c, d in sp.items()}
print({c: (d, "spot", usdt.get(base(c))) for c, d in sorted(miss.items(), key=lambda x: x[1])})
for c in ("MDTUSDT", "IDEXUSDT", "QUICKUSDT", "SNTUSDT", "BTCSTUSDT"):
    x = pd.DatetimeIndex(sorted(m[m.symbol == c].date.unique()))
    g = np.flatnonzero(np.diff(x) > np.timedelta64(1, "D"))
    print(c, "gaps", [(str(x[i].date()), str(x[i + 1].date())) for i in g][:8], "last", x[-1].date())
    k = f[(f.market == "um") & (f.symbol == c) & (f.kind.isin(["klines", "fundingRate"]))]
    print("   bars, funding files", k.groupby(["kind", "interval"], dropna=False).date.agg(["min", "max", "size"]).to_dict("index"))
