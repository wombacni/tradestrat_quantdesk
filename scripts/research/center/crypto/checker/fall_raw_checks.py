# ruff: noqa: E501, E731, B905, I001, F401
"""Checker, crypto-r01: a few values against the archive's own zips (files to 2024 only)."""

from __future__ import annotations

import io
import os
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

STORE = Path(os.environ["QUANTDESK_STORE"])
DEV = STORE / "nl_results/crypto_base/dev"
RAW = STORE / "ext/crypto_archive/raw/data/futures/um"


def klines(sym, interval, stamp):
    """The raw files that cover one month, or one day, up to 2024."""
    assert stamp < "2025"
    out = []
    for f in sorted(RAW.glob(f"*/klines/{sym}/{interval}/{sym}-{interval}-{stamp}*.zip")):
        with zipfile.ZipFile(f) as z:
            body = z.read(z.namelist()[0])
        t = pd.read_csv(io.BytesIO(body), header=None, skiprows=0 if body[:1].isdigit() else 1)
        t = t.iloc[:, :9]
        t.columns = ["open_time", "open", "high", "low", "close", "volume", "ct", "quote", "trades"]
        out.append(t)
    f = pd.concat(out).drop_duplicates("open_time").sort_values("open_time")
    f["bar_end"] = pd.to_datetime(f.open_time, unit="ms") + pd.Timedelta(interval.replace("m", "min"))
    return f.set_index("bar_end")


def main():
    coins = pd.read_csv(DEV / "coins.csv", dtype=str)
    um = coins[coins.market == "um"].reset_index(drop=True)
    col = {n: i for i, n in enumerate(um.coin)}
    times = pd.date_range("2020-01-01 01:00", "2025-01-01 00:00", freq="1h")
    close = np.load(DEV / "um_60/close.npy", mmap_mode="r")
    trades = np.load(DEV / "um_60/trades.npy", mmap_mode="r")

    print("raw hourly bars around 2024-10-28 21:00")
    for sym in ("BTCUSDT", "ETHUSDT", "DOGEUSDT"):
        r = klines(sym, "1h", "2024-10")
        print(" ", sym, r.loc["2024-10-28 19:00":"2024-10-28 23:00", ["close", "trades"]]
              .reset_index().astype(str).values.tolist())
    r = klines("BTCUSDT", "5m", "2024-10")
    w = r.loc["2024-10-28 20:00":"2024-10-28 21:05"]
    print("  BTCUSDT 5-minute bars 20:00 to 21:05 present:", len(w), "of 14, with trades:",
          int((w.trades > 0).sum()))

    fine = list(pd.read_json(DEV / "um_5/done.json", typ="series")["names"])
    c5 = np.load(DEV / "um_5/close.npy", mmap_mode="r")
    at01 = np.flatnonzero(times.hour == 1)
    print("fill hour where hourly and 5-minute close differ by more than 0.1%:")
    for k, name in enumerate(fine):
        a = np.asarray(close[col[name]], float)[at01]
        b = np.asarray(c5[k], float)[11::12][at01]
        for j in np.flatnonzero(np.abs(b / a - 1) > 1e-3):
            t = times[at01[j]]
            sym = um.symbol[col[name]]
            stamp = str((t - pd.Timedelta(hours=1)).date())[:7]
            h1, h5 = klines(sym, "1h", stamp), klines(sym, "5m", stamp)
            print(f"  {name} {t}: tables hourly {a[j]:.6g} 5-min {b[j]:.6g} | raw hourly "
                  f"{h1.close.get(t)} 5-min {h5.close.get(t)}")

    print("raw against tables, close at 00:00 of 200 drawn coin-days")
    rng = np.random.default_rng(1)
    bad = n = 0
    live = np.argwhere(np.asarray(trades)[:, 23::24] > 0)
    for i, d in live[rng.choice(len(live), 200, replace=False)]:
        r_ = d * 24 + 23
        t = times[r_]
        stamp = str((t - pd.Timedelta(hours=1)).date())[:7]
        v = klines(um.symbol[i], "1h", stamp).close.get(t)
        n += 1
        bad += v is None or abs(float(v) / float(close[i, r_]) - 1) > 1e-6
    print(f"  {n} values, {int(bad)} differ")


if __name__ == "__main__":
    main()
