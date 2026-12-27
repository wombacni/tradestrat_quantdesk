# ruff: noqa: E501
"""Step 3, small tables for the avoid list: owner churn by label, earnings sessions by company, promotions to the S&P 500."""

import sys

import pandas as pd
import sl

sys.path.insert(0, str(sl.SEARCH / "holdings"))
import hlib as h  # noqa: E402

names = h.stocks()["names"]
f = pd.read_parquet(h.OUT / "feat.parquet", columns=["quarter", "col", "owner_churn"]).dropna()
f["label"] = names[f["col"].astype(int)]
f[["quarter", "label", "owner_churn"]].to_parquet(sl.OUT / "churn.parquet")
e = pd.read_parquet(
    "/private/tmp/claude-501/s/458681496549/scratchpad/search/events/items8k.parquet",
    filters=[("item_code", "==", "2.02"), ("is_amendment", "==", False)],
)
e["ny"] = e["knowledge_date"].dt.tz_convert("America/New_York").dt.tz_localize(None)
e = e[(e["ny"] >= "2014-01-01") & (e["ny"] <= sl.CUT)][["cik", "ny"]].drop_duplicates()
e.to_parquet(sl.OUT / "earn.parquet")
d = sl.EXT / "index_changes_zenodo/raw"
s = pd.read_excel(d / "S&P 500 Composition Changes 1970 - 2023.xlsx", header=None).iloc[2:, :8]
s.columns = ["an", "label", "ap", "rn", "rt", "rp", "chg", "ann"]
m = pd.read_excel(d / "S&P MidCap 400 Component Changes 1995 - 2022.xlsx", header=None).iloc[2:, :7]
m.columns = ["at", "an", "ap", "rt", "rn", "rp", "chg"]
for q, c in ((s, "chg"), (s, "ann"), (m, "chg")):
    q[c] = pd.to_datetime(q[c], errors="coerce")
s = s[s["label"].notna() & (s["label"] != "-") & s["chg"].between("2016-01-05", sl.CUT) & s["ann"].notna()]
r = m[m["rt"].notna()]
s = s[[((r["rt"] == t) & ((r["chg"] - c).abs().dt.days <= 10)).any() for t, c in zip(s["label"], s["chg"], strict=True)]]
s[["label", "ann", "chg"]].astype({"label": str}).to_parquet(sl.OUT / "promoted.parquet")
print(len(f), len(e), e["cik"].nunique(), len(s))
