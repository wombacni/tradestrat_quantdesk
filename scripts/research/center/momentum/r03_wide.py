# ruff: noqa: E501
"""The checked panel as matrices (session x line), for the counts of momentum-r03. Daily values stay in memory; nothing daily is printed or written."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "scripts/research/sharadar")]
import panel  # noqa: E402

JUMP, SPIKE, HUGE, NOVOL, OTC = 1, 2, 4, 8, 16
EXCH = ["NYSE", "NASDAQ", "NYSEMKT"]                                 # 0, 1, 2; everything else 3


def stamp() -> str:
    """Short hash of the panel's description, so that a count can be tied to the panel it was made on."""
    f = panel.store() / "panel/meta.json"
    m = json.loads(f.read_text())
    return f"meta.json {hashlib.sha256(f.read_bytes()).hexdigest()[:12]}, code {m['code'][:12]}"


def lines() -> pd.DataFrame:
    """Lines with the flag `unit`: the panel's own once it exists, else the symbol ending in U of a second class."""
    x = pd.read_parquet(panel.store() / "panel/lines.parquet")
    if "unit" not in x:
        t = pd.read_parquet(panel.store() / "clean/tickers.parquet", columns=["table", "permaticker", "category"])
        t = t[t.table == "stocks"].drop_duplicates("permaticker").set_index("permaticker").category
        x["unit"] = x.symbol.str.endswith("U") & x.sec.map(t).fillna("").str.contains("Secondary Class")
        x.attrs["unit"] = "own rule"
    else:
        x.attrs["unit"] = "flag of the panel"
    return x


class Wide:
    """ret, price, usd, mark, member, primary, exch by session and line; `row` = the line has a row that day."""

    def __init__(self, secs: np.ndarray, first: str = "1997-12-31", last: str = "2021-12-31", need=("ret", "price", "usd", "mark", "member", "primary", "exch")):
        self.secs = np.sort(np.asarray(secs))
        blocks, days = [], []
        for y in range(int(first[:4]), int(last[:4]) + 1):
            x = panel.load([*need], start=max(first, f"{y}-01-01"), end=min(last, f"{y}-12-31"))
            d = np.unique(x.date.to_numpy())
            x = x[np.isin(x.sec.to_numpy(), self.secs)]
            i, k = np.searchsorted(d, x.date.to_numpy()), np.searchsorted(self.secs, x.sec.to_numpy())
            b = {"row": np.zeros((len(d), len(self.secs)), bool)}
            b["row"][i, k] = True
            for c in need:
                if c == "exch":
                    m = np.full(b["row"].shape, 3, np.int8)
                    m[i, k] = pd.Categorical(x.exch, categories=EXCH).codes % 4                      # -1 (another exchange) becomes 3
                elif c in ("member", "primary"):
                    m = np.zeros(b["row"].shape, bool)
                    m[i, k] = x[c].to_numpy()
                elif c == "mark":
                    m = np.zeros(b["row"].shape, np.uint8)
                    m[i, k] = x[c].to_numpy()
                else:
                    m = np.full(b["row"].shape, np.nan, np.float32)
                    m[i, k] = x[c].to_numpy()
                b[c] = m
            blocks.append(b)
            days.append(d)
        self.days = pd.DatetimeIndex(np.concatenate(days))
        assert self.days[-1] <= pd.Timestamp("2021-12-31")
        for c in ("row", *need):
            setattr(self, c, np.concatenate([b.pop(c) for b in blocks]))
        m = pd.Series(np.arange(len(self.days)), self.days)
        self.ends = m.groupby([self.days.year, self.days.month]).last().to_numpy()                 # last session of every month; [0] is 1997-12-31

    def past(self, t: int, s: int) -> np.ndarray:
        """Total return from the close of s to the close of t; nan unless the line has a row on both."""
        r = np.nan_to_num(self.ret[s + 1 : t + 1].astype(np.float64))
        x = np.prod(1 + r, axis=0) - 1
        x[~(self.row[s] & self.row[t])] = np.nan
        return x
