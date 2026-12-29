# ruff: noqa: E501
"""models-r02: daily series of ml_coin_week_rank_v2 for the strategy record, check and read in one file of the store:
date, part (check, read), form, net, net_2x, gross, rf, exposure. Only the main run of the read. Prints rows and spans, no figure."""
import os
from pathlib import Path

import pandas as pd

S = Path(os.environ["QUANTDESK_STORE"]) / "nl_results/center/ml_coin_week_rank_v2"
COLUMNS = ["date", "part", "form", "net", "net_2x", "gross", "rf", "exposure"]
check = pd.read_parquet(S / "check/daily.parquet").assign(part="check")
read = pd.read_parquet(S / "read/series/daily.parquet")
read = read[read["run"] == "main"].assign(part="read")
out = pd.concat([check, read])[COLUMNS]
if out.duplicated(["date", "form"]).any() or out[["net", "net_2x", "gross", "exposure"]].isna().any().any():
    raise SystemExit("a day twice or without a value")
out.to_parquet(S / "daily_check_and_read.parquet", index=False)
print(out.groupby(["part", "form"])["date"].agg(["size", "min", "max"]).to_string())
