# ruff: noqa: E501, E731, UP031, B023, B905, I001
"""Skeptic, plan cr_delisting_short: names and dates only (file list, notice table). No price file is opened."""
import os
from pathlib import Path

import pandas as pd

H = Path(__file__).resolve().parents[1]
S = Path(os.environ["QUANTDESK_STORE"])
f = pd.read_csv(S / "ext/crypto_archive/plan/files_A.csv.gz", dtype=str)
print(f.head(3).to_string())
print(f.groupby(["market", "kind"]).date.agg(["min", "max", "size"]).to_string())
m = f[(f.market == "um") & (f.kind == "metrics")]
last = m.groupby("symbol").date.agg(["min", "max", "size"])
t, e = pd.read_csv(H / "delisting_notices.csv"), pd.read_csv(H / "delisting_events.csv")
print("dates in the table after files:", last["max"].max())
k = t[t.perp_settle_utc.notna()].merge(e[["coin", "contract", "settled", "in", "why out"]], on="coin", how="left")
k["same"] = pd.to_datetime(k.perp_settle_utc, format="mixed").dt.strftime("%Y-%m-%d") == k.settled
print("settlement day in the table against last file:\n", k[["coin", "kind", "notice_utc", "perp_notice_utc", "perp_settle_utc", "settled", "same", "in"]].to_string())
i = e[e["in"] & (e.notice >= "2025")].merge(t[["coin", "perp_notice_utc", "perp_settle_utc", "notice_precision", "source_1", "day_check"]], on="coin")
i["early"] = (pd.to_datetime(i.settled) - pd.to_datetime(i.entry)).dt.days < 6
print("events in:", len(i), "with perp notice", i.perp_notice_utc.notna().sum(), "with settle day", i.perp_settle_utc.notna().sum(), "| early exit", i.early.sum(), "of these without a perp notice", (i.early & i.perp_notice_utc.isna()).sum(),
      "without a settlement day", (i.early & i.perp_settle_utc.isna()).sum())
print(i[i.early & i.perp_notice_utc.isna()].groupby("notice").coin.apply(list))
print("notice day precision", i.notice_precision.value_counts().to_dict())
print("out for ended before entry:")
for c in e[e["why out"] == "contract ended before entry"].coin:
    r = e[e.coin == c].iloc[0]
    print(c, r.notice, last[last.index.str.contains(rf"^(?:1000)?{c}USDT")].to_dict("index"))
for c in ("GLMR", "GNS", "HEI", "MOVR", "FUN", "DATA", "ELF", "D"):
    print(c, last[last.index.str.fullmatch(rf"(?:1000)?{c}USDT")].to_dict("index"))
n = i.groupby("batch").size()
print("coins a notice", n.to_dict())
w = (0.05 * n).clip(upper=0.20)
print("money share by notice", (w / w.sum()).round(3).to_dict())
alive = last[(last["max"] >= "2026-06-01")].index
print(len(alive), sorted(alive))
