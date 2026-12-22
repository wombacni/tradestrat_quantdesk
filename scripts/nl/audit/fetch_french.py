# ruff: noqa: E501
"""Download Ken French daily factors (public, no login) into <store>/ext/french/. Run with `python -I`.

usage: python -I scripts/nl/audit/fetch_french.py <store>
Raw zips go to ext/french/raw/ (never committed); the clean table is ext/french/daily.parquet
(decimal returns: mkt_rf, smb, hml, rmw, cma, rf, mom, strev).
"""
import io
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

BASE = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
FILES = {
    "F-F_Research_Data_5_Factors_2x3_daily_CSV.zip": ["mkt_rf", "smb", "hml", "rmw", "cma", "rf"],
    "F-F_Momentum_Factor_daily_CSV.zip": ["mom"],
    "F-F_ST_Reversal_Factor_daily_CSV.zip": ["strev"],
}


def parse(raw: bytes, cols: list[str]) -> pd.DataFrame:
    z = zipfile.ZipFile(io.BytesIO(raw))
    text = z.read(z.namelist()[0]).decode("latin-1")
    rows = []
    for line in text.splitlines():
        p = [x.strip() for x in line.split(",")]
        if len(p) == len(cols) + 1 and len(p[0]) == 8 and p[0].isdigit():
            rows.append([p[0]] + [float(x) for x in p[1:]])
    d = pd.DataFrame(rows, columns=["date"] + cols)
    d["date"] = pd.to_datetime(d["date"])
    d = d.set_index("date")
    return d.where(d > -99) / 100


def main(store: str) -> None:
    root = Path(store) / "ext" / "french"
    (root / "raw").mkdir(parents=True, exist_ok=True)
    out = []
    for name, cols in FILES.items():
        f = root / "raw" / name
        if not f.exists():
            req = urllib.request.Request(BASE + name, headers={"User-Agent": "research-client"})
            f.write_bytes(urllib.request.urlopen(req, timeout=60).read())
            time.sleep(2)
        d = parse(f.read_bytes(), cols)
        print(name, len(d), d.index.min().date(), d.index.max().date(), int(d.isna().sum().sum()), "NaN")
        out.append(d)
    t = out[0].join(out[1:], how="left")
    t.to_parquet(root / "daily.parquet")
    print(t.tail(3))
    print("annualised mean since 1963:", (t.mean() * 252).round(4).to_dict())


if __name__ == "__main__":
    main(sys.argv[1])
