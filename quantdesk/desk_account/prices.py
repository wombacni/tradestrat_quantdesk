"""Prices for the desk account: US stocks from Alpaca (else Yahoo), coins from Bitget.

Read only. Public market data of Bitget needs no key; Binance and Bybit refuse GitHub's servers.
Daily stock closes are adjusted for splits and dividends and scaled so that the last one is the
traded price; ``ledger.Book.rescale`` follows when a dividend or split restates older ones.
"""

from __future__ import annotations

import logging
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from .. import paper
from ..feeds import calendar

log = logging.getLogger(__name__)
ET = paper.ET
DAY = pd.Timedelta(days=1)


def utc(t) -> pd.Timestamp:
    t = pd.Timestamp(t)
    return t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")


class Stocks:
    """``daily``: closes of finished sessions; ``live``: the last trade and whether trading runs."""

    def __init__(self, cfg: dict | None = None, now=None):
        self.cfg = cfg or paper.load_config()
        self.now = utc(now or paper.now_utc())
        self.client = paper.Alpaca.from_env(self.cfg, read_only=True)
        self.source = "alpaca" if self.client else "yahoo"

    def daily(self, symbols: list[str], start: str) -> pd.DataFrame:
        symbols = sorted(set(symbols))
        if not symbols:
            return pd.DataFrame()
        if self.client:
            end = str(self.now.tz_convert(ET).date())
            got = self.client.daily_bars(symbols, start, end, self.cfg["alpaca"]["history_feed"])
            close = got["close"] if len(got) else pd.DataFrame()
        else:
            close = paper.load_yahoo(symbols, start)[0]["close"]
        close = paper.drop_incomplete({"close": close}, self.now)["close"]
        close.index = pd.DatetimeIndex(close.index).tz_localize(None).normalize()
        return close

    def is_open(self) -> bool:
        return calendar.is_open("XNYS", self.now)

    def live(self, symbols: list[str]) -> dict[str, float]:
        """Last trade of each symbol; without Alpaca nothing (the last close is used then)."""
        if not self.client or not symbols:
            return {}
        out = {}
        feed = self.cfg["alpaca"]["intraday_feed"]
        for s, x in self.client.snapshots(sorted(set(symbols)), feed).items():
            price = ((x or {}).get("latestTrade") or {}).get("p")
            if price:
                out[s] = float(price)
        return out


class Coins:
    """Perpetuals on coins at Bitget: six-hour and hourly bars, last prices, funding."""

    URL = "https://api.bitget.com/api/v2/mix/market/"
    KIND = "productType=USDT-FUTURES"

    def __init__(self, cache: Path | None = None, now=None, http=None):
        import requests

        self.now = utc(now or paper.now_utc())
        self.cache = cache
        self.http = http or requests.Session()
        self.dead = False                       # no answer once: the rest of the run does not wait
        self._tickers: dict[str, dict] | None = None
        self._hours: dict[str, pd.Series] = {}
        self._six: dict[str, pd.DataFrame] = {}
        self._funding: dict[str, pd.Series] = {}

    def get(self, path: str):
        for k in range(4):
            if self.dead:
                break
            try:
                r = self.http.get(self.URL + path, timeout=15, headers={"User-Agent": "quantdesk"})
                if r.status_code == 200 and str(r.json().get("code")) == "00000":
                    return r.json()["data"]
                if r.status_code == 400:
                    return []
            except (OSError, ValueError):
                pass
            time.sleep(1.5 * (k + 1))
        self.dead = True
        raise ConnectionError(f"bitget did not answer: {path.split('?')[0]}")

    def tickers(self) -> dict[str, dict]:
        """``{symbol: {last, bid, ask, usd}}`` of the coins; shares and metals are left out."""
        if self._tickers is None:
            coins = {c["symbol"] for c in self.get(f"contracts?{self.KIND}")
                     if c.get("isRwa") != "YES" and c.get("symbolStatus") == "normal"
                     and c.get("symbolType") == "perpetual"}
            out = {}
            for x in self.get(f"tickers?{self.KIND}"):
                if x["symbol"] in coins and float(x["lastPr"] or 0) > 0:
                    last = float(x["lastPr"])
                    out[x["symbol"]] = {"last": last, "bid": float(x["bidPr"] or last),
                                        "ask": float(x["askPr"] or last),
                                        "usd": float(x["usdtVolume"] or 0)}
            self._tickers = out
        return self._tickers

    def _bars(self, symbol: str, bar: str, step: pd.Timedelta, start: pd.Timestamp
              ) -> pd.DataFrame:
        """Finished bars that end after ``start``: close and dollar volume by the bar's end."""
        rows, a = [], start
        while a < self.now:
            b = min(a + 89 * DAY, a + 900 * step, self.now)
            ms = [int(t.timestamp() * 1000) for t in (a, b)]
            rows += self.get(f"candles?symbol={symbol}&{self.KIND}&granularity={bar}"
                             f"&startTime={ms[0]}&endTime={ms[1]}&limit=1000")
            a = b
        if not rows:
            return pd.DataFrame(columns=["close", "usd"], dtype=float)
        d = pd.DataFrame([(int(r[0]), float(r[4]), float(r[6])) for r in rows],
                         columns=["ms", "close", "usd"]).drop_duplicates("ms")
        d.index = pd.to_datetime(d.pop("ms"), unit="ms", utc=True) + step
        d = d.sort_index()
        return d[(d.index > start) & (d.index <= self.now)]

    def six_hours(self, symbols: list[str], start: pd.Timestamp
                  ) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Closes and dollar volumes of six-hour bars; finished bars are kept on disk."""
        step = pd.Timedelta(hours=6)

        def one(s: str) -> pd.DataFrame:
            f = self.cache / f"{s}.parquet" if self.cache else None
            old = self._six.get(s)
            if old is None and f is not None and f.exists():
                old = pd.read_parquet(f)
            if old is not None and len(old) and old.index[0] <= start + 2 * DAY:
                if old.index[-1] + step > self.now:             # nothing new can have ended
                    self._six[s] = old
                    return old
                d = pd.concat([old, self._bars(s, "6Hutc", step, old.index[-1])])
            else:
                d = self._bars(s, "6Hutc", step, start)
            d = d[~d.index.duplicated(keep="last")].sort_index()
            if f is not None and len(d):
                f.parent.mkdir(parents=True, exist_ok=True)
                d.to_parquet(f)
            self._six[s] = d
            return d

        with ThreadPoolExecutor(6) as pool:
            got = dict(zip(symbols, pool.map(one, symbols), strict=True))
        got = {s: d for s, d in got.items() if len(d)}
        return (pd.DataFrame({s: d.close for s, d in got.items()}).sort_index(),
                pd.DataFrame({s: d.usd for s, d in got.items()}).sort_index())

    def hours(self, symbol: str, start: pd.Timestamp) -> pd.Series:
        """Hourly closes by the hour's end, loaded once a run. Bitget keeps about 60 days."""
        if symbol not in self._hours:
            self._hours[symbol] = self._bars(symbol, "1H", pd.Timedelta(hours=1),
                                             start - 2 * DAY).close
        return self._hours[symbol]

    def price_at(self, symbol: str, at: pd.Timestamp, start: pd.Timestamp) -> float | None:
        """Close of the hour that ends at ``at``; the last one before if the coin did not trade."""
        h = self.hours(symbol, start).loc[:at]
        return float(h.iloc[-1]) if len(h) else None

    def funding(self, symbol: str, since: pd.Timestamp) -> pd.Series:
        """Funding rates by the time they are paid, back to ``since`` (hundred a page)."""
        if symbol not in self._funding:
            rates: dict[pd.Timestamp, float] = {}
            for page in range(1, 41):
                rows = self.get(f"history-fund-rate?symbol={symbol}&{self.KIND}&pageSize=100"
                                f"&pageNo={page}")
                for x in rows:
                    t = pd.Timestamp(int(x["fundingTime"]), unit="ms", tz="UTC").round("s")
                    rates[t] = float(x["fundingRate"])
                if len(rows) < 100 or min(rates) <= since:
                    break
            self._funding[symbol] = pd.Series(rates, dtype=float).sort_index()
        return self._funding[symbol]
