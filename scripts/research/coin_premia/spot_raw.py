# ruff: noqa: E501
"""Daily closes and dollar volume of spot coins on Binance from the archive's files. ``python spot_raw.py OUT END``.

Days from 2025 on need the frozen plan `coin_premia` with an entered read.
"""

from __future__ import annotations

import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts/data")]
import crypto_archive as ca  # noqa: E402

ARCH = Path(os.environ["QUANTDESK_STORE"]) / "ext/crypto_archive"
PLAN = "coin_premia"


def guard(end: str) -> None:
    if pd.Timestamp(end) < pd.Timestamp("2025-01-02"):
        return
    base = ROOT / "docs/research/next-level"
    frozen = any(x.startswith(PLAN + ",") for x in (base / "prereg/frozen.csv").read_text().splitlines())
    read = any(f",{PLAN},locked," in x for x in (base / "locked_reads.csv").read_text().splitlines())
    if not (frozen and read):
        raise SystemExit("days from 2025 on are locked: freeze the plan and enter the read first")


def main() -> None:
    out, end = Path(sys.argv[1]), sys.argv[2]
    guard(end)
    f = pd.read_csv(ARCH / "plan/files_A.csv.gz", dtype=str)
    f = f[(f.market == "spot") & (f.kind == "klines") & (f.interval == "1d") & f.symbol.str.endswith("USDT")]
    m = f.date.str.len() == 7
    last = (pd.Timestamp(end) - pd.Timedelta(days=1)).strftime("%Y-%m-%d")       # files of days that end by `end`
    f = f[(f.date >= "2020-06") & ((m & (f.date <= last[:7])) | (~m & (f.date <= last)))]

    def one(job: tuple[str, list[str]]) -> tuple[str, pd.DataFrame | None]:
        raw = [(ARCH / "raw" / k).read_bytes() for k in job[1] if (ARCH / "raw" / k).exists()]
        if not raw:
            return job[0], None
        d = pd.concat([ca.read_klines(x, "1d") for x in raw], ignore_index=True).drop_duplicates("bar_end")
        d = d[(d.trades > 0) & (d.bar_end <= pd.Timestamp(end))].set_index("bar_end").sort_index()
        return job[0], d[["close", "quote_volume"]].astype(float)

    with ThreadPoolExecutor(4) as pool:
        got = {k: v for k, v in pool.map(one, f.sort_values("date").groupby("symbol")["key"].apply(list).items()) if v is not None and len(v)}
    days = pd.date_range("2020-06-02", end, freq="D")
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({k: v.close for k, v in got.items()}).reindex(days).to_parquet(out / "spot_close.parquet")
    pd.DataFrame({k: v.quote_volume for k, v in got.items()}).reindex(days).to_parquet(out / "spot_quote.parquet")
    print("spot coins", len(got), days[0].date(), days[-1].date(), "finite", int(np.isfinite(pd.DataFrame({k: v.close for k, v in got.items()})).sum().sum()))


if __name__ == "__main__":
    main()
