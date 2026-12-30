# ruff: noqa: E501
"""events_flow-r05: token transfers on Ethereum from Amazon's open bucket (request ef_eth_flows), read by column ranges, one connection, nothing raw kept.

    r05_load.py trial              one day and ten footers
    r05_load.py days 2021-01-05 …  the reduced transfers of these days into the store (ext/ef_eth_flows/days/)

The export pads from and to with zeros to 32 bytes: the last 20 count. value is in the smallest unit, not divided by the decimals.
Reduced day: transfers of the listed coins only, with from, to, value, second of the day. Addresses stand as 20 bytes. Stops on 403, 429 and 451."""
import io
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
import requests

ROOT = Path(__file__).resolve().parents[4]
import os  # noqa: E402

OUT = Path(os.environ["QUANTDESK_STORE"]) / "ext/ef_eth_flows"
HOST = "https://aws-public-blockchain.s3.us-east-2.amazonaws.com/"
WANT = ["token_address", "from_address", "to_address", "value", "block_timestamp"]
NET = requests.Session()
NET.headers["User-Agent"] = "python-requests"


def get(url: str, **kw):
    for k in range(4):
        r = NET.get(url, timeout=120, **kw)
        if r.status_code in (403, 429, 451):
            raise SystemExit(f"refused: {r.status_code}, stopped")
        if r.status_code in (200, 206):
            return r
        time.sleep(5 * (k + 1))
    raise SystemExit(f"failed: {r.status_code}")


def key(day: str) -> tuple[str, int]:
    r = get(HOST, params={"list-type": "2", "prefix": f"v1.0/eth/token_transfers/date={day}/"}).text
    ks = [x.split("</Key>")[0] for x in r.split("<Key>")[1:]]
    sz = [int(x.split("</Size>")[0]) for x in r.split("<Size>")[1:]]
    assert len(ks) == 1, (day, ks)
    return ks[0], sz[0]


class Ranges(io.RawIOBase):
    """A file on the bucket, read piece by piece; counts what it fetched."""

    def __init__(self, k, size):
        self.k, self.size, self.at, self.got = k, size, 0, 0

    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.at

    def seek(self, o, w=0):
        self.at = o if w == 0 else self.at + o if w == 1 else self.size + o
        return self.at

    def read(self, n=-1):
        n = self.size - self.at if n is None or n < 0 else min(n, self.size - self.at)
        if n <= 0:
            return b""
        b = get(HOST + self.k, headers={"Range": f"bytes={self.at}-{self.at + n - 1}"}).content
        assert len(b) == n
        self.at += n
        self.got += n
        return b


def contracts() -> pd.DataFrame:
    c = pd.read_csv(ROOT / "docs/research/center/departments/events_flow/notes/events_flow-r05_contracts.csv")
    c = c[c.contract.notna() & c.home.isin(["ethereum", "multi"])]
    return c.assign(contract=c.contract.str.lower().str.strip())


def reduce(day: str):
    t0 = time.time()
    k, size = key(day)
    f = Ranges(k, size)
    p = pq.ParquetFile(f, pre_buffer=False)
    keep = pa.array(sorted(set(contracts().contract)))
    parts, rows, span = [], 0, [None, None]
    for g in range(p.num_row_groups):
        t = p.read_row_group(g, columns=[c for c in WANT if c in p.schema_arrow.names])
        rows += t.num_rows
        m = pc.min_max(t["block_timestamp"]).as_py()
        span = [min(x for x in (span[0], m["min"]) if x is not None), max(x for x in (span[1], m["max"]) if x is not None)]
        parts.append(t.filter(pc.is_in(pc.utf8_lower(t["token_address"].cast(pa.string())), keep)).to_pandas())
    d = pd.concat(parts, ignore_index=True)
    return d, dict(day=day, size=size, fetched=f.got, rows=rows, kept=len(d), first=str(span[0]), last=str(span[1]), seconds=round(time.time() - t0, 1)), p


def tidy(d: pd.DataFrame) -> pa.Table:
    b = lambda s: pa.array([bytes.fromhex(x[-40:]) for x in s.str.lower()], pa.binary(20)).dictionary_encode()  # noqa: E731
    s = pd.to_datetime(d.block_timestamp, utc=True)
    return pa.table({"token": b(d.token_address), "from": b(d.from_address), "to": b(d.to_address), "value": pa.array(d.value.astype(float)), "second": pa.array((s.dt.hour * 3600 + s.dt.minute * 60 + s.dt.second).to_numpy(np.int32))})


def store(day: str) -> dict:
    o = OUT / "days" / f"{day}.parquet"
    if o.exists():
        return {}
    d, info, _ = reduce(day)
    o.parent.mkdir(parents=True, exist_ok=True)
    tmp = o.with_suffix(".part")
    pq.write_table(tidy(d), tmp, compression="zstd")
    tmp.rename(o)
    info["stored"] = o.stat().st_size
    with (OUT / "ledger.jsonl").open("a") as h:
        h.write(json.dumps(info) + "\n")
    return info


def trial() -> None:
    day = "2023-05-15"
    d, info, p = reduce(day)
    md = p.metadata
    size = {}
    for g in range(md.num_row_groups):
        for c in range(md.num_columns):
            x = md.row_group(g).column(c)
            size[x.path_in_schema] = size.get(x.path_in_schema, 0) + x.total_compressed_size
    print(p.schema_arrow)
    print("row groups", md.num_row_groups, "| megabytes by column", {k: round(v / 1e6, 1) for k, v in size.items()})
    print(info)
    print(d.head(3).to_string())
    c = contracts()
    n = d.groupby(d.token_address.str.lower()).value.agg(["size", "median", "max"])
    m = c.merge(n, left_on="contract", right_index=True, how="left")
    print("contracts asked", c.contract.nunique(), "| seen on the day", int(m["size"].notna().sum()))
    print(m.sort_values("size", ascending=False)[["symbol", "decimals", "size", "median", "max"]].head(12).to_string())
    info["stored"] = store(day).get("stored")
    print("stored bytes", info["stored"])
    for q in ("2021-01-20", "2021-06-10", "2021-11-05", "2022-03-08", "2022-08-19", "2022-12-28", "2023-09-02", "2024-02-14", "2024-07-07", "2024-12-20"):
        k, s = key(q)
        f = Ranges(k, s)
        x = pq.ParquetFile(f, pre_buffer=False)
        w = sum(x.metadata.row_group(g).column(j).total_compressed_size for g in range(x.metadata.num_row_groups) for j in range(x.metadata.num_columns) if x.metadata.row_group(g).column(j).path_in_schema in WANT)
        print(q, "MB", round(s / 1e6), "rows", x.metadata.num_rows, "wanted columns MB", round(w / 1e6), "row groups", x.metadata.num_row_groups, "same columns", x.schema_arrow.names == p.schema_arrow.names)


if __name__ == "__main__":
    if sys.argv[1] == "trial":
        trial()
    else:
        for a in sys.argv[2:]:
            print(store(a), flush=True)
