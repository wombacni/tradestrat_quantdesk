# ruff: noqa: E501
"""events_flow-r06: cost, swing and chances for the turn after the option expiry at 08:00 UTC. No price after 08:00 UTC is used.

    python r06_power.py        -> docs/research/center/departments/events_flow/notes/events_flow-r06_power.txt

Bars: Binance perpetuals, 5 minutes, 2021 to 2024. The rows from 08:00 on give their traded volume only; their prices are thrown away on reading.
"""
import io
import os
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

STORE = Path(os.environ["QUANTDESK_STORE"])
OUT = Path(__file__).resolve().parents[4] / "docs/research/center/departments/events_flow/notes/events_flow-r06_power.txt"
lines = []


def say(x=""):
    print(x)
    lines.append(str(x))


def bars(coin):
    d = STORE / f"ext/crypto_archive/raw/data/futures/um/monthly/klines/{coin}/5m"
    out = []
    for m in pd.period_range("2021-01", "2024-12", freq="M"):
        with zipfile.ZipFile(d / f"{coin}-5m-{m}.zip") as z:
            raw = z.read(z.namelist()[0])
        t = pd.read_csv(io.BytesIO(raw), header=0 if raw[:4] == b"open" else None, usecols=[0, 1, 4, 7])
        t.columns = ["t", "open", "close", "usd"]
        out.append(t)
    t = pd.concat(out)
    t["t"] = pd.to_datetime(t["t"], unit="ms")
    assert t["t"].max() < pd.Timestamp("2025-01-01")
    t = t.drop_duplicates("t").set_index("t")
    t.loc[t.index.hour >= 8, ["open", "close"]] = np.nan          # nothing after an expiry of the same day
    return t


def at(t, clock, col):
    s = t.loc[t.index.strftime("%H:%M") == clock, col]
    s.index = s.index.normalize()
    return s


def usd(t, a, b):
    m = t.index.hour * 60 + t.index.minute
    x = t.loc[(m >= a) & (m < b), "usd"]
    return x.groupby(x.index.normalize()).sum()


def main():
    T = np.load(STORE / "nl_results/center/ml_coin_rank_ls/tables.npz", allow_pickle=True)
    say("arrays of the spread table: " + ", ".join(f"{k}{T[k].shape}" for k in T.files))
    windows = {}
    for coin in ("BTCUSDT", "ETHUSDT"):
        t = bars(coin)
        w = {f"{a} to {b}": 1e4 * (at(t, b, "open") / at(t, a, "open") - 1) for a, b in (("01:05", "02:30"), ("02:35", "04:00"), ("04:05", "05:30"), ("05:35", "07:00"))}
        w["07:00 to 08:00"] = 1e4 * (at(t, "07:55", "close") / at(t, "07:00", "open") - 1)
        w = pd.DataFrame(w)
        windows[coin] = w
        say(f"\n{coin}, swing (standard deviation) in basis points by window that ends by 08:00, and by year")
        say(w.groupby(w.index.year).std().round(1).to_string())
        say("all years " + w.std().round(1).to_dict().__str__())
        say("middle of the absolute move, 07:00 to 08:00, by year: " + str(w["07:00 to 08:00"].abs().groupby(w.index.year).median().round(1).to_dict()))
        f = w[w.index.day_of_week == 4]
        say("Fridays only, swing: " + str(f.std().round(1).to_dict()))
        say("Fridays only, 2021 to 2023: " + str(f[:"2023"].std().round(1).to_dict()))
        ratio = usd(t, 485, 570) / usd(t, 335, 420)
        say("trade 08:05 to 09:30 over 05:35 to 07:00, middle by year: " + str(ratio.groupby(ratio.index.year).median().round(2).to_dict()) + f"; root of the middle {np.sqrt(ratio.median()):.2f}")
    k = "05:35 to 07:00"
    say(f"\nBitcoin and Ether together, correlation {k}: {windows['BTCUSDT'][k].corr(windows['ETHUSDT'][k]):.2f}")
    OUT.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
