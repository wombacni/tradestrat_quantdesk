"""The cutting of a day (day.one, the live path): spoil every raw bar, metric and premium after hour
h and compare the hourly rows up to h. Raw files of the store, read only."""

import random
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(
    0, "/Users/wombacni/Documents/tradestrat_quantdesk/.claude/worktrees/coin-rank-review"
)
from quantdesk.coin_demand import fetch as cd  # noqa: E402, I001
from quantdesk.coin_demand.tables import provisional  # noqa: E402
from quantdesk.coin_rank import day as dy  # noqa: E402
from quantdesk.coin_rank.frozen import ca  # noqa: E402

np.seterr(invalid="ignore", divide="ignore")
ST = Path("/Users/wombacni/Documents/tradestrat_quantdesk/data/store")
RAW = ST / "ext/crypto_archive/raw/data"
PREM = ST / "nl_results/center/coin_rank_depot/premium"
day = pd.Timestamp("2026-12-05")
rng = np.random.default_rng(5)


def body(m, sym, kind, every):
    folder = "spot" if m == "spot" else "futures/um"
    f = (
        RAW
        / folder
        / (
            f"daily/{kind}/{sym}/{every}/{sym}-{every}-{day:%Y-%m-%d}.zip"
            if every
            else f"daily/{kind}/{sym}/{sym}-{kind}-{day:%Y-%m-%d}.zip"
        )
    )
    return f.read_bytes() if f.exists() else None


def spoil(f, when, t):
    f = f.copy()
    late = when > t
    for c in f.columns:
        if c != "bar_end" and pd.api.types.is_numeric_dtype(f[c]) and "time" not in c:
            f[c] = f[c].astype(float)
            f.loc[late, c] = f.loc[late, c] * rng.uniform(0.2, 5, int(late.sum()))
    return f


grid = pd.date_range(day + pd.Timedelta("5min"), day + dy.DAY, freq="5min")
syms = [p.name for p in sorted((RAW / "futures/um/daily/klines").iterdir())]
random.seed(1)
random.shuffle(syms)
done = bad = withp = 0
for sym in ["BTCUSDT"] + syms:
    for m in ("spot", "um"):
        h1 = body(m, sym, "klines", "1h")
        h5 = body(m, sym, "klines", "5m")
        if not h1 or not h5:
            continue
        g = dy.Got(ca.read_klines(h1, "1h"), ca.read_klines(h5, "5m"))
        prem = None
        if m == "um":
            x = body(m, sym, "metrics", "")
            g.metrics = ca.read_zip_csv(x) if x else None
            z = PREM / f"{day:%Y-%m-%d}/{sym}.zip"
            if z.exists():
                prem = cd.bars(z.read_bytes(), 5, traded=False).reindex(grid)
                g.rates = provisional(prem, 4)
                withp += 1
        a, _ = dy.one(sym, m, day, g, {}, {}, 6)
        if not a:
            continue
        for h in (1, 4, 8, 13, 23):
            t = day + h * dy.H
            s = dy.Got(spoil(g.hour, g.hour["bar_end"], t), spoil(g.five, g.five["bar_end"], t))
            if g.metrics is not None:
                mt = g.metrics.copy()
                late = pd.to_datetime(mt["create_time"]) > t
                for c in mt.columns:
                    if c not in ("create_time", "symbol"):
                        mt[c] = pd.to_numeric(mt[c], errors="coerce")
                        mt.loc[late, c] = mt.loc[late, c] * 7.3
                s.metrics = mt
            if prem is not None:
                num = prem.select_dtypes("number").columns
                p2 = prem.astype({c: float for c in num})
                p2.loc[p2.index > t, num] = p2.loc[p2.index > t, num] * 9.1 + 0.001
                s.rates = provisional(p2, 4)
            b, _ = dy.one(sym, m, day, s, {}, {}, 6)
            done += 1
            diff = [
                (dy.FIELDS[m][i])
                for i in range(len(dy.FIELDS[m]))
                if not np.array_equal(a[0].x[i, :h], b[0].x[i, :h], equal_nan=True)
            ]
            if a[0].name != b[0].name or diff:
                bad += 1
                if bad < 6:
                    print("  ", sym, m, h, diff)
    if done > 600:
        break
print(
    "symbol-hours spoiled",
    done,
    "with a changed row up to h:",
    bad,
    "| perpetuals with premium",
    withp,
)
