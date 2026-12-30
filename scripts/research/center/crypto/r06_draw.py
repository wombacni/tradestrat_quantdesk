# ruff: noqa: E501
"""crypto-r06: draw days and contracts by lot for the measurement of resting orders, count them, and read the FILE SIZES from the
archive's public listing. No file is loaded, no price, forecast value or return is read (of the ranking only: which coins it could rank).

    python r06_draw.py draw     notes/crypto-r06_draw.csv
    python r06_draw.py sizes    adds the sizes of the two kinds of file (listing only)
"""
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

S = Path(os.environ["QUANTDESK_STORE"]) / "nl_results"
OUT = Path(__file__).parents[4] / "docs/research/center/departments/crypto/notes/crypto-r06_draw.csv"
SEED, DAYS_A_MONTH, A_THIRD, QUOTES_A_THIRD = 20261230, 2, 6, 2
HOLES = [("2022-02-25", "2022-03-02"), ("2022-03-31", "2022-04-04")]
QUOTES = ("2023-05-17", "2024-03-29")                      # whole days for which the listing shows bookTicker (looked at for ADAUSDT)
LIST = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?max-keys=5&prefix="


def draw():
    rng = np.random.default_rng(SEED)
    t = np.load(S / "center/ml_coin_rank_ls/tables.npz", allow_pickle=True)
    um = pd.read_csv(S / "crypto_base/dev/coins.csv", dtype=str, keep_default_na=False)
    um = um[um.market == "um"].reset_index(drop=True)
    days, have, volu, pick = pd.DatetimeIndex(t["days"]), t["have"], t["volu"], t["pick"]
    ok = np.ones(len(days), bool)
    for a, b in HOLES:
        ok &= ~((days >= a) & (days <= b))
    deck, rows = [], []
    for mon in pd.period_range("2022-01", "2024-12", freq="M"):
        got = []
        while len(got) < DAYS_A_MONTH:
            if not deck:
                deck = list(rng.permutation(7))            # every weekday once before any comes twice
            wd = deck.pop()
            k = np.flatnonzero(ok & (days.to_period("M") == mon) & (days.day_of_week == wd) & (days <= "2024-12-30"))
            k = [q for q in k if q not in got]
            got.append(int(rng.choice(k)))
        for d in sorted(got):
            j = np.flatnonzero(have[d] & np.isfinite(volu[d]))
            _, first = np.unique(pick[d, j], return_index=True)     # one contract once
            j = j[np.sort(first)]
            j = j[np.argsort(-volu[d, j], kind="stable")]
            for third, part in enumerate(np.array_split(j, 3)):
                c = rng.choice(part, min(A_THIRD, len(part)), replace=False)
                q = QUOTES[0] <= str(days[d].date()) <= QUOTES[1]
                for n, x in enumerate(c):
                    rows.append({"day": days[d].date(), "weekday": days[d].day_of_week(), "third": ("large", "middle", "small")[third],
                                 "symbol": um.symbol[pick[d, x]] if "symbol" in um else um.coin[pick[d, x]].split("/")[0],
                                 "coins_that_day": len(j), "quotes": bool(q and n < QUOTES_A_THIRD)})
    x = pd.DataFrame(rows)
    x.to_csv(OUT, index=False)
    print(len(x), "coin-days", x.day.nunique(), "days", x.symbol.nunique(), "contracts; quotes wanted", x.quotes.sum())
    print(x.drop_duplicates("day").weekday.value_counts().sort_index().to_dict())
    print(x.groupby(pd.to_datetime(x.day).dt.year).coins_that_day.mean().round(0).to_dict())


def size(kind, sym, day):
    f = f"data/futures/um/daily/{kind}/{sym}/{sym}-{kind}-{day}.zip"
    with urllib.request.urlopen(LIST + f, timeout=30) as r:         # an error ends the run; nothing is tried another way
        s = r.read().decode()
    time.sleep(.15)
    m = re.search(re.escape(f) + r"</Key>.*?<Size>(\d+)", s, re.S)
    return int(m.group(1)) if m else 0


def sizes():
    x = pd.read_csv(OUT)
    x["trades_mb"] = [size("aggTrades", a, b) / 1e6 for a, b in zip(x.symbol, x.day, strict=True)]
    x["quotes_mb"] = [size("bookTicker", a, b) / 1e6 if q else np.nan for a, b, q in zip(x.symbol, x.day, x.quotes, strict=True)]
    x.round(3).to_csv(OUT, index=False)
    print("missing trades", (x.trades_mb == 0).sum(), "missing quotes", (x.quotes_mb == 0).sum())
    print(x.groupby("third")[["trades_mb", "quotes_mb"]].agg(["sum", "median", "max"]).round(1).to_string())
    print("GB", (x[["trades_mb", "quotes_mb"]].sum() / 1e3).round(2).to_dict())


{"draw": draw, "sizes": sizes}[sys.argv[1]]()
