# ruff: noqa: E501
"""Sharadar's zips to parquet, nothing changed but the form: ext/sharadar/clean/<table>.parquet.

    QUANTDESK_STORE=... python scripts/research/sharadar/clean.py
"""
import os
import time
import zipfile
from pathlib import Path

import pyarrow as pa
import pyarrow.csv as pc
import pyarrow.parquet as pq

D = Path(os.environ["QUANTDESK_STORE"]) / "ext/sharadar"
F = pa.float64()
PRICES = {k: F for k in ("open", "high", "low", "close", "volume", "closeadj", "closeunadj")}


def table(name: str) -> None:
    t0, rows = time.time(), 0
    out = D / "clean" / f"{name}.parquet"
    kinds = {"ticker": pa.string()} | (PRICES if name in ("stocks", "funds") else {"value": F})
    if name == "tickers":
        kinds = {k: pa.string() for k in ("cusips", "siccode", "relatedtickers", "firstquarter", "lastquarter")}
    with zipfile.ZipFile(D / "raw" / f"{name}.zip") as z, z.open(z.namelist()[0]) as f:
        r = pc.open_csv(f, read_options=pc.ReadOptions(block_size=1 << 25),
                        convert_options=pc.ConvertOptions(column_types=kinds, null_values=["", "N/A"],
                                                          strings_can_be_null=True))
        with pq.ParquetWriter(out, r.schema, compression="zstd") as w:
            for b in r:
                w.write_batch(b)
                rows += b.num_rows
    print(f"{name}: {rows:,} rows, {out.stat().st_size / 1e6:,.0f} MB, {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    (D / "clean").mkdir(exist_ok=True)
    for n in ("actions", "sp500", "tickers", "stocks", "funds"):
        table(n)
