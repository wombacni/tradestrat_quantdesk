"""A made-up archive of raw files behind the parent's made-up store.

``write``: seven symbols, December 2024 with stamps in milliseconds, January and February 2025 as
the exchange writes them since, spot in microseconds.

    BTC     nothing special
    S02     goes to five times its price between two hours, without a pause
    S03     the same after a pause of three hours, on spot and on the perpetual: a new coin
    S04     a pause of three hours without a jump
    S05     died in 2022 and comes back in 2025: a new piece of its symbol
    NEW     first listed on 10 January 2025
    BTCDOM  no coin: stays out

``write_read``: the whole market of the parent's store goes on to the end of a read, with a hidden
score that is worth ``edge`` a day, an hour of silence of 25 perpetuals (a hole), and a perpetual
and its coin that stop for three hours and come back at five times the price.
"""

from __future__ import annotations

import csv
import gzip
import io
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import v2_raw as raw

HOUR = pd.Timedelta(hours=1)
JUMP = pd.Timestamp("2025-01-15 10:00")      # the first bar at the new price ends an hour later
TRADES = 60                                  # of a bar of five minutes


def price(symbol: str, times: pd.DatetimeIndex) -> np.ndarray:
    """Price at the start of the bars of five minutes that end at ``times``."""
    rng = np.random.default_rng(sum(map(ord, symbol)))
    p = 10 * np.exp(np.cumsum(rng.normal(0, 0.002, len(times))))
    if symbol in ("S02USDT", "S03USDT"):
        p = np.where(times > JUMP, p * 5, p)
    return p


def on(symbol: str, times: pd.DatetimeIndex) -> np.ndarray:
    out = np.ones(len(times), dtype=bool)
    if symbol in ("S03USDT", "S04USDT"):
        out &= ~((times > JUMP - 3 * HOUR) & (times <= JUMP))
    if symbol == "S05USDT":
        out &= times > pd.Timestamp("2025-01-05")
    if symbol == "NEWUSDT":
        out &= times > pd.Timestamp("2025-01-10")
    return out


def klines(symbol: str, minutes: int) -> pd.DataFrame:
    """Bars of 1 December 2024 to 28 February 2025, from bars of five minutes."""
    t = pd.date_range("2024-12-01 00:05", "2025-03-01", freq="5min")
    p, rng = price(symbol, t), np.random.default_rng(7)
    f = pd.DataFrame({"open": p, "close": p * (1 + rng.normal(0, 1e-3, len(t)))}, index=t)
    f["high"], f["low"] = f[["open", "close"]].max(axis=1) * 1.001, f[["open", "close"]].min(
        axis=1) * 0.999
    f["volume"], f["trades"] = rng.uniform(1e4, 2e4, len(t)), TRADES
    f["taker_buy_base"] = f["volume"] * rng.uniform(0.3, 0.7, len(t))
    # buyers pay 5 bp more than the close, sellers get 5 bp less: the half-spread is 5 bp
    f["taker_buy_quote"] = f["taker_buy_base"] * f["close"] * 1.0005
    f["quote_volume"] = f["taker_buy_quote"] + (f["volume"] - f["taker_buy_base"]) * f[
        "close"] * 0.9995
    f = f[on(symbol, t)]
    if minutes == 60:
        how = {"open": "first", "high": "max", "low": "min", "close": "last"}
        f = f.groupby(f.index.ceil("1h")).agg(how | {k: "sum" for k in f if k not in how})
    f.insert(0, "start", f.index - pd.Timedelta(minutes=minutes))
    return f


def text(f: pd.DataFrame, market: str, micro: bool) -> bytes:
    unit = 1000 if micro else 1
    start = (f["start"] - pd.Timestamp(0)) // pd.Timedelta(milliseconds=1) * unit
    out = pd.DataFrame({"open_time": start, "open": f["open"], "high": f["high"], "low": f["low"],
                        "close": f["close"], "volume": f["volume"], "close_time": start,
                        "quote_volume": f["quote_volume"], "count": f["trades"],
                        "taker_buy_volume": f["taker_buy_base"],
                        "taker_buy_quote_volume": f["taker_buy_quote"], "ignore": 0})
    return out.to_csv(index=False, header=market == "um").encode()


def put(folder: Path, key: str, body: bytes) -> None:
    path = folder / "raw" / key
    path.parent.mkdir(parents=True, exist_ok=True)
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("x.csv", body)
    path.write_bytes(b.getvalue())


class Archive:
    """Puts files into the archive of the store that ``QUANTDESK_STORE`` names and lists them."""

    def __init__(self):
        self.folder, self.plan = raw.tables.archive(), {"A": [], "B": []}

    def add(self, tier, market, kind, interval, symbol, date, body):
        key = f"data/{market}/{kind}/{symbol}/{interval}/{symbol}-{interval or kind}-{date}.zip"
        put(self.folder, key, body)
        self.plan[tier].append({"tier": tier, "market": market, "kind": kind, "interval": interval,
                                "symbol": symbol, "date": date, "key": key, "size": len(body)})

    def bars(self, market: str, symbol: str, minutes: int, f: pd.DataFrame) -> None:
        for month, g in f.groupby(f["start"].dt.strftime("%Y-%m")):
            late = market == "spot" and month >= "2025"
            self.add("A" if minutes == 60 else "B", market, "klines", "1h" if minutes == 60 else
                     "5m", symbol, month, text(g, market, late))

    def funding(self, symbol: str, rate: pd.Series) -> None:
        f = pd.DataFrame({"calc_time": (rate.index - pd.Timestamp(0)) // pd.Timedelta(
            milliseconds=1) + 3, "funding_interval_hours": 8, "last_funding_rate": rate.to_numpy()},
            index=rate.index)
        for month, g in f.groupby(f.index.strftime("%Y-%m")):
            self.add("A", "um", "fundingRate", "", symbol, month, g.to_csv(index=False).encode())

    def positions(self, symbol: str, first, last) -> None:
        for day in pd.date_range(first, last):
            t = pd.date_range(day, periods=288, freq="5min")
            m = pd.DataFrame({"create_time": t.strftime("%Y-%m-%d %H:%M:%S"),
                              "sum_open_interest": np.arange(288) + 1e3 * day.day,
                              "count_long_short_ratio": 1.5,
                              "count_toptrader_long_short_ratio": 1.2})
            self.add("A", "um", "metrics", "", symbol, day.strftime("%Y-%m-%d"),
                     m.to_csv(index=False).encode())

    def close(self) -> None:
        (self.folder / "plan").mkdir(parents=True, exist_ok=True)
        for tier, rows in self.plan.items():
            with gzip.open(self.folder / "plan" / f"files_{tier}.csv.gz", "wt", newline="") as f:
                w = csv.DictWriter(f, rows[0])
                w.writeheader()
                w.writerows(rows)


def write() -> None:
    """The small archive of the tests of the loader."""
    a = Archive()
    for s in ("BTCUSDT", "S02USDT", "S03USDT", "S04USDT", "S05USDT", "NEWUSDT", "BTCDOMUSDT"):
        for market in ("spot", "um"):
            for minutes in (60, 5):
                a.bars(market, s, minutes, klines(s, minutes))
        a.funding(s, pd.Series(1e-4, pd.date_range("2024-12-01", "2025-02-28 16:00", freq="8h")))
        a.positions(s, "2024-12-28", "2025-02-02")
    a.close()


HOLE = pd.Timestamp("2025-03-10 05:00")      # the bar that ends here is missing in 25 contracts
FIVE = ("BTC", "ETH", "S10")                 # coins with bars of five minutes
STOPS = "S10"                                # the coin that stops and comes back


def write_read(limit: pd.Timestamp, edge: float, seed: int = 5) -> dict:
    """The market from 2025 to ``limit``. Gives the hidden score of each spot coin by hour and the
    sister's panel as it should be: closes at midnight and the funding of the day, by symbol."""
    folder, rng, a = raw.wi.folder(), np.random.default_rng(seed), Archive()
    names = {m: raw.wi.coins(m) for m in ("spot", "um")}
    # what the parent's store leaves out: the bars of five minutes of its spot coins
    (folder / "spot_5" / "done.json").write_text(json.dumps({
        "names": list(names["spot"]["coin"])}))
    n5 = 12 * len(raw.tables.grid("spot", 60))
    for k in ("buy", "quote"):
        np.save(folder / "spot_5" / f"{k}.npy", np.zeros((len(names["spot"]), n5), np.int8))
    t = pd.date_range("2025-01-01 01:00", limit, freq="h")
    on = np.asarray(raw.wi.table("spot", "trades")[:, -1]) > 0
    n = len(names["spot"])
    score = np.repeat(rng.normal(size=(len(t) // (28 * 24) + 1, n)).clip(-2, 2), 28 * 24,
                      axis=0)[: len(t)]
    own, z = rng.uniform(0.02, 0.05, n) / 24**0.5, rng.normal(size=(len(t), n))
    market = rng.normal(0, 0.02 / 24**0.5, len(t))[:, None]
    r = z * own + market - own**2 / 2 - 0.02**2 / 48 + edge * score / 24
    last = np.nan_to_num(np.asarray(raw.wi.table("spot", "close")[:, -1]), nan=10.0)
    close = last * np.exp(np.cumsum(r, axis=0))
    base = rng.uniform(4e7, 2e8, n) / 24
    panel = {"close": {}, "funding_day": {}}
    jump = t.get_loc(JUMP + HOUR)
    for m, table in names.items():
        scale = np.ones(len(table))
        if m == "um":
            pairs = [names["spot"].index[names["spot"]["asset"] == x][0] for x in table["asset"]]
            scale = np.where(np.arange(len(table)) % 9 == 4, 1000.0, 1.0)
        for i, row in table.iterrows():
            k = pairs[i] if m == "um" else i
            if not on[k] or (m == "um" and row["coin"].endswith("/1")):
                continue
            c = close[:, k] * scale[i]
            o = np.r_[c[0] / np.exp(r[0, k]), c[:-1]]
            live = np.ones(len(t), dtype=bool)
            if row["asset"] == STOPS:
                live[jump - 3:jump] = False
                c, o = (np.where(np.arange(len(t)) >= jump, x * 5, x) for x in (c, o))
            if m == "um" and i < 25:
                live[t.get_loc(HOLE)] = False
            wide = 1 + 0.5 * own[k] * np.abs(rng.normal(size=(2, len(t))))
            q = base[k] * (1 + np.abs(z[:, k]) ** 1.5) / 1.9
            f = pd.DataFrame({"open": o, "high": np.maximum(o, c) * wide[0], "low": np.minimum(
                o, c) / wide[1], "close": c, "volume": q / c, "quote_volume": q, "trades": np.ceil(
                q / 300).astype(int), "taker_buy_base": 0.5 * q / c, "taker_buy_quote": 0.5 * q},
                index=t)
            f.insert(0, "start", t - HOUR)
            a.bars(m, row["symbol"], 60, f[live])
            if row["asset"] in FIVE:
                a.bars(m, row["symbol"], 5, five(f[live]))
            if m == "um":
                stamps = t[t.hour % 8 == 0][:-1]
                rate = pd.Series(1e-4 * rng.normal(1, 1, len(stamps)), stamps)
                a.funding(row["symbol"], rate)
                if row["asset"] in FIVE:
                    a.positions(row["symbol"], "2025-01-01", limit - pd.Timedelta(days=1))
                panel["close"][row["symbol"]] = pd.Series(np.where(live, c, np.nan), t)
                paid = rate.reindex(t).fillna(0.0)
                if row["asset"] == STOPS:                     # a new piece starts at its bar
                    paid[(t > JUMP.normalize()) & (t <= JUMP)] = 0.0
                panel["funding_day"][row["symbol"]] = paid
    a.close()
    p = {"close": pd.DataFrame(panel["close"]).ffill(limit=24).iloc[23::24],
         "funding_day": pd.DataFrame(panel["funding_day"]).rolling(24).sum().iloc[23::24]}
    return {"score": pd.DataFrame(score, t, names["spot"]["coin"]), "panel": p}


def five(f: pd.DataFrame) -> pd.DataFrame:
    """Twelve bars for each hour: open to close in even steps, a half-spread of 5 bp."""
    out = pd.concat([f] * 12, keys=range(12))
    part = out.index.get_level_values(0).to_numpy()
    hour = out.index.get_level_values(1)
    a, z = out["open"].to_numpy(), out["close"].to_numpy()
    out["open"], out["close"] = a + (z - a) * part / 12, a + (z - a) * (part + 1) / 12
    for k in ("volume", "quote_volume", "taker_buy_base", "taker_buy_quote"):
        out[k] = out[k] / 12
    out["trades"] = np.maximum(out["trades"] // 12, 1)
    out["taker_buy_quote"] = out["taker_buy_base"] * out["close"] * 1.0005
    out["quote_volume"] = out["taker_buy_quote"] + (out["volume"] - out["taker_buy_base"]) * out[
        "close"] * 0.9995
    out["start"] = hour - HOUR + pd.to_timedelta(5 * part, "min")
    return out.set_index(out["start"] + pd.Timedelta(minutes=5)).sort_index()
