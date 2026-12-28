# ruff: noqa: E501
"""Reduce the 13F position table to small files per reporting quarter in the scratch folder (never the repository).

    <python> scripts/research/search/holdings/build_13f.py

Reads one row group at a time, knowledge years 2013 to 2021 only. Kept: long shares (no puts, calls), manager, CUSIP,
shares, value, the New York day on which the filing was public, revision and operation. No price, no return."""
from __future__ import annotations

import os
import shutil
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "2")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pyarrow as pa  # noqa: E402
import pyarrow.compute as pc  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402

pa.set_cpu_count(2)
SRC = Path(os.environ["QUANTDESK_STORE"]) / "ext/sec_13f/raw/data/positions/fund_portfolios.delta"
OUT = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/holdings")
COLS = ["operation", "event_date", "knowledge_date", "manager_cik", "cusip", "ticker", "issuer_cik", "shares", "value_usd",
        "put_call", "value_flagged", "revision", "amendment_status"]


def main() -> None:
    q = OUT / "q13"
    shutil.rmtree(q, ignore_errors=True)
    q.mkdir(parents=True)
    ids: dict[str, int] = {}
    sec: list[pd.DataFrame] = []
    status: dict[str, int] = {}
    for y in range(2013, 2022):
        for p in sorted((SRC / f"knowledge_year={y}").glob("*.parquet")):
            f = pq.ParquetFile(p)
            for g in range(f.num_row_groups):
                t = f.read_row_group(g, columns=COLS)
                n0 = t.num_rows
                t = t.filter(pc.is_null(t["put_call"]))
                for k, v in zip(*[x.to_pylist() for x in pc.value_counts(t["amendment_status"].combine_chunks()).flatten()], strict=True):
                    status[k] = status.get(k, 0) + v
                t = t.filter(pc.not_equal(pc.fill_null(t["amendment_status"], ""), "unresolved"))
                c = pc.dictionary_encode(t["cusip"].combine_chunks())
                names = c.dictionary.to_pylist()
                for x in names:
                    ids.setdefault(x, len(ids))
                code = np.array([ids[x] for x in names], np.int32)[c.indices.to_numpy(zero_copy_only=False)]
                ny = pd.DatetimeIndex(t["knowledge_date"].to_pandas()).tz_convert("America/New_York").tz_localize(None).normalize()
                d = pd.DataFrame({"mgr": pc.cast(t["manager_cik"], pa.int64()).to_numpy().astype(np.int32), "sec": code,
                                  "shares": t["shares"].to_numpy(), "value": t["value_usd"].to_numpy().astype(np.float32),
                                  "day": ny.to_numpy().astype("datetime64[D]").astype(np.int32), "rev": t["revision"].to_numpy().astype(np.int16),
                                  "up": pc.equal(t["operation"], "UPSERT").to_numpy(zero_copy_only=False),
                                  "flag": pc.fill_null(t["value_flagged"], False).to_numpy(zero_copy_only=False),
                                  "per": pd.to_datetime(t["event_date"].to_pandas()).to_numpy()})
                s = pd.DataFrame({"sec": code, "ticker": t["ticker"].to_pandas().astype("category"), "cik": t["issuer_cik"].to_pandas().astype("category"),
                                  "per": d["per"]})
                sec.append(s.groupby(["sec", "ticker", "cik"], observed=True)["per"].agg(["min", "max", "size"]).reset_index()
                           .astype({"ticker": str, "cik": str}))
                for per, x in d.groupby("per"):
                    if per < pd.Timestamp("2013-06-30") or per > pd.Timestamp("2021-12-31") or per != per + pd.offsets.QuarterEnd(0):
                        continue
                    (q / f"{per:%Y%m%d}").mkdir(exist_ok=True)
                    x.drop(columns="per").to_parquet(q / f"{per:%Y%m%d}" / f"{y}_{g}.parquet", index=False)
                print(y, g, n0, len(d), len(ids), flush=True)
                del t, d, s
    pd.Series(ids, name="sec").rename_axis("cusip").reset_index().to_parquet(OUT / "cusips.parquet")
    a = pd.concat(sec).groupby(["sec", "ticker", "cik"]).agg({"min": "min", "max": "max", "size": "sum"}).reset_index()
    a.to_parquet(OUT / "sec_map.parquet")
    print("amendment status of long rows", status)


if __name__ == "__main__":
    main()
