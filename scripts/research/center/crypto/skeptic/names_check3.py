# ruff: noqa: E501, E731, UP031, B023, B905, I001
"""Skeptic: file names, dates and file SIZES of the archive list only (no file opened). A month of hourly bars of a dead contract is a tiny file."""
import os
import re
from pathlib import Path

import pandas as pd

H = Path(__file__).resolve().parents[1]
S = Path(os.environ["QUANTDESK_STORE"])
f = pd.read_csv(S / "ext/crypto_archive/plan/files_A.csv.gz", dtype=str)
g = pd.concat([f] + [pd.read_csv(S / f"ext/crypto_archive/plan/files_{x}.csv.gz", dtype=str) for x in "BC"])
f["size"], g["size"] = f["size"].astype(int), g["size"].astype(int)
m = f[(f.market == "um") & (f.kind == "metrics")].groupby("symbol").date.agg(["min", "max", "size"])
k = g[(g.market == "um") & (g.kind == "klines") & (g.interval == "5m")]
for s in ("AERGOUSDTSETTLED", "AERGOUSDTSETTLEDSETTLED", "MDTUSDTSETTLED", "SXPUSDTSETTLED"):
    x = k[k.symbol == s]
    print(s, "metrics", m.loc[s].tolist() if s in m.index else None, "5-minute files", x.date.min(), x.date.max(), len(x))
for s, a, b in (("AERGOUSDT", "2025-02", "2025-06"), ("AERGOUSDTSETTLED", "2025-01", "2025-06"), ("IDEXUSDT", "2024-04", "2024-07"), ("IDEXUSDT", "2026-01", "2026-04"), ("MDTUSDT", "2026-02", "2026-05"), ("MDTUSDT", "2026-09", "2026-12"), ("MDTUSDTSETTLED", "2026-02", "2026-05"), ("QUICKUSDT", "2025-10", "2026-01"),
                ("QUICKUSDT", "2026-08", "2026-11"), ("SXPUSDT", "2025-11", "2026-04"), ("SNTUSDT", "2025-02", "2025-05"), ("NFPUSDT", "2026-05", "2026-08"), ("HEIUSDT", "2026-11", "2026-12-24"), ("MOVRUSDT", "2026-11", "2026-12-24")):
    x = k[(k.symbol == s) & (k.date >= a) & (k.date <= b)].drop_duplicates("date").set_index("date")["size"]
    print(s, x.to_dict() if len(x) < 9 else {d: v for d, v in x.items() if d >= "2026-12-07" or len(d) == 7})
e = pd.read_csv(H / "delisting_events.csv")
e = e[e["in"] & (e.notice >= "2025")]
names = {}
for s in m.index:
    names.setdefault(re.sub(r"USDT.*$", "", re.sub(r"^(10+|1M)(?=[A-Z])", "", s)), []).append(s)
print("events with more than one contract name:", {r.coin: (r.contract, names[r.coin]) for r in e.itertuples() if len(names[r.coin]) > 1})
