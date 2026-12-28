"""Where the tables come from: Binance's public archive (daily files of the day before, out between
about 08:00 and 11:40 UTC) and Coinbase's public candles. No key. Binance's live interface refuses
GitHub's servers; it is not used and not worked around. The archive says stop with 403, 418, 429
or 451, and then this stops. Nothing here prints a price; the log names counts only.
"""

from __future__ import annotations

import io
import json
import logging
import re
import threading
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote as q
from xml.etree import ElementTree

import pandas as pd
import requests

from .tables import DAY, pack, provisional, rows_of, spreads, unit, wide

log = logging.getLogger(__name__)
KLINES = ["open_time", "open", "high", "low", "close", "volume", "close_time", "quote_volume",
          "trades", "taker_buy_base", "taker_buy_quote", "ignore"]
NAN = float("nan")
NONE = pd.DataFrame(columns=KLINES, index=pd.DatetimeIndex([]), dtype=float)


class Stop(RuntimeError):
    """The server told us to stop. It is not worked around."""


class NotYet(RuntimeError):
    """A day is not complete in the archive. A later run takes it."""


class Web:
    """GET with a rate limit shared by all threads; ``None`` for what does not exist."""

    def __init__(self, per_second: float, stop=(403, 418, 429, 451), tries: int = 5):
        self.gap, self.stop, self.tries = 1 / per_second, stop, tries
        self.lock, self.next, self.local = threading.Lock(), 0.0, threading.local()
        self.stopped = False

    def get(self, url: str, **params) -> bytes | None:
        if not hasattr(self.local, "s"):
            self.local.s = requests.Session()
            self.local.s.headers["User-Agent"] = "research-script"
        for k in range(self.tries):
            if self.stopped:
                raise Stop("stopped")
            with self.lock:
                wait = max(0.0, self.next - time.monotonic())
                self.next = max(self.next, time.monotonic()) + self.gap
            time.sleep(wait)
            try:
                r = self.local.s.get(url, params=params or None, timeout=40)
            except requests.RequestException:
                time.sleep(2**k)
                continue
            if r.status_code == 200:
                return r.content
            if r.status_code == 404:
                return None
            if r.status_code in self.stop:
                self.stopped = True
                raise Stop(f"HTTP {r.status_code} from {r.url.split('/')[2]}")
            time.sleep(2**k)
        raise RuntimeError(f"no answer from {url.split('/')[2]}")


# ---------------------------------------------------------------- files of the archive
def frame(body: bytes) -> pd.DataFrame:
    """The one table in a zip, with or without a header line (the zip's own checksum is tested)."""
    with zipfile.ZipFile(io.BytesIO(body)) as z:
        data = z.read(z.namelist()[0])
    skip = 0 if data[:1].isdigit() else 1
    return pd.read_csv(io.BytesIO(data), header=None, names=KLINES, skiprows=skip)


def bars(body: bytes, minutes: int, traded: bool = True) -> pd.DataFrame:
    """Bars by the time they END; ``traded``: only those with trades."""
    f = frame(body)
    f.index = pd.to_datetime(f.open_time, unit="ms") + pd.Timedelta(minutes=minutes)
    f = f[~f.index.duplicated()].sort_index()
    f.index.name = None
    return f[f.trades > 0] if traded else f


def funding(body: bytes) -> tuple[int, pd.Series]:
    """(hours between payments, last seen; rate by time) of a monthly file."""
    with zipfile.ZipFile(io.BytesIO(body)) as z:
        f = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])))
    if f.empty:
        return 0, pd.Series(dtype=float)
    f.index = pd.to_datetime(f.calc_time, unit="ms").dt.round("1h")
    return int(f.funding_interval_hours.iloc[-1]), f.last_funding_rate.groupby(level=0).last()


class Archive:
    def __init__(self, cfg: dict, web: Web | None = None):
        self.cfg, self.web = cfg, web or Web(cfg["archive_per_second"])
        self.lists = web or Web(cfg["archive_per_second"])     # another server: it may refuse alone
        self.um = f"{cfg['archive']}/futures/um"

    def daily(self, kind: str, symbol: str, every: str, day: pd.Timestamp) -> bytes | None:
        s = q(symbol)
        return self.web.get(f"{self.um}/daily/{kind}/{s}/{every}/{s}-{every}-{day:%Y-%m-%d}.zip")

    def monthly_funding(self, symbol: str, month: str) -> bytes | None:
        s = q(symbol)
        return self.web.get(f"{self.um}/monthly/fundingRate/{s}/{s}-fundingRate-{month}.zip")

    def folders(self, prefix: str) -> list[str]:
        out, marker = [], ""
        while marker is not None:
            body = self.lists.get(self.cfg["listing"], delimiter="/", prefix=prefix, marker=marker)
            top = ElementTree.fromstring(body or b"<x/>")
            ns = top.tag.split("}")[0] + "}" if top.tag.startswith("{") else ""
            got = [p.findtext(f"{ns}Prefix") for p in top.findall(f"{ns}CommonPrefixes")]
            out += got
            more = got and top.findtext(f"{ns}IsTruncated") == "true"
            marker = (top.findtext(f"{ns}NextMarker") or got[-1]) if more else None
        return [f.rstrip("/").rsplit("/", 1)[1] for f in out]

    def symbols(self) -> list[str]:
        """Every perpetual against tether that ever was. A contract's copy after its end
        (``...SETTLED``) and dated futures are left out."""
        names = self.folders("data/futures/um/daily/klines/")
        return [s for s in names if re.fullmatch(r"[^_]+USDT", s)]

    def has_spot(self, symbol: str) -> bool:
        coin = unit(symbol)[0]
        names = {symbol, f"{coin}USDT"}
        return any(n in self.folders(f"data/spot/daily/klines/{n}") for n in names)


class Coinbase:
    def __init__(self, cfg: dict, web: Web | None = None):
        self.url, self.web = cfg["coinbase"], web or Web(cfg["coinbase_per_second"], (403, 451))
        self._coins: set[str] | None = None

    def json(self, path: str, **params):
        body = self.web.get(f"{self.url}/{path}", **params)
        return [] if body is None else json.loads(body)

    @property
    def coins(self) -> set[str]:
        if self._coins is None:
            self._coins = {p["base_currency"] for p in self.json("products")
                           if p.get("quote_currency") == "USD"}
        return self._coins

    def candles(self, coin: str, first: pd.Timestamp, last: pd.Timestamp) -> pd.DataFrame:
        """Close and dollars (close x volume) of the days from ``first`` to ``last``, by the day."""
        got = self.json(f"products/{q(coin)}-USD/candles", granularity=86400,
                        start=f"{first:%Y-%m-%d}T00:00:00Z", end=f"{last:%Y-%m-%d}T00:00:00Z")
        rows = {pd.Timestamp(x[0], unit="s"): (x[4], x[4] * x[5]) for x in got}
        f = pd.DataFrame(list(rows.values()), pd.DatetimeIndex(list(rows)), ["close", "usd"], float)
        return f.sort_index().loc[first:last]


# ---------------------------------------------------------------- which coins
def judge(symbol: str, archive: Archive, cfg: dict, rules: dict) -> str | None:
    """Why a perpetual seen for the first time is left out, or None. The rules of the tested set
    (config/crypto_archive.yaml): no metals, shares, stable or wrapped coins; a new perpetual
    counts only if the coin also has a spot pair, because most new ones are shares."""
    u = rules["universe"]
    coin = unit(symbol)[0]
    for name in ("stable_and_fiat", "wrapped_and_commodity", "not_crypto_um"):
        if coin in u[name]:
            return name
    if coin in cfg["tables"]["not_coins"]:
        return "not_coins"
    if coin in u["um_coins_without_spot"] or archive.has_spot(symbol):
        return None
    return "no_spot_pair"


def new_symbols(archive: Archive, state: dict, cfg: dict, rules: dict) -> int:
    known, n = state["symbols"], 0
    for s in archive.symbols():
        if s not in known:
            why = judge(s, archive, cfg, rules)
            known[s] = {"left_out": why} if why else {}
            n += why is None
    return n


# ---------------------------------------------------------------- one day
def day_rows(day: pd.Timestamp, state: dict, before: pd.DataFrame, archive: Archive,
             coinbase: Coinbase, cfg: dict, now: pd.Timestamp) -> tuple[list[dict], dict]:
    """(rows of ``day``, what is known of each symbol after it). ``before``: day x coin, dollars
    traded on the days before. Raises NotYet while something that must come is missing."""
    T, F = cfg["tables"], cfg["fetch"]
    late = now >= day + DAY + pd.Timedelta(hours=F["wait_hours"])
    known = {s: k for s, k in state["symbols"].items() if not k.get("left_out")}
    only = pd.DatetimeIndex([day])
    with ThreadPoolExecutor(F["workers"]) as pool:
        if archive.daily("klines", "BTCUSDT", "1h", day) is None:
            raise NotYet(f"{day:%Y-%m-%d} is not in the archive yet")
        got = dict(zip(known, pool.map(lambda s: archive.daily("klines", s, "1h", day), known),
                       strict=True))
        # who traded to the end of the day before should have a file; without one it may be late
        due = [s for s, b in got.items() if b is None and known[s].get("end")
               and pd.Timestamp(known[s]["end"]) == day]
        if due and not late:
            raise NotYet(f"{day:%Y-%m-%d}: {len(due)} coins are still missing")
        rows, after = [], {}
        for s, body in got.items():
            b = NONE if body is None else bars(body, 60)
            made, after[s] = rows_of(s, b, known[s], only, T)
            rows += [r for _, r in made]
        dollars = pd.Series({r["coin"]: r["usd"] for r in rows})
        large = wide(pd.concat([before.tail(T["spread_days"] + T["wide_keeps_days"]),
                                dollars.to_frame(day).T]), T)
        large = {c.split("#")[0] for c in large.index[large]} & {s for s, b in got.items() if b}
        large = sorted(large)
        five = dict(zip(large, pool.map(lambda s: archive.daily("klines", s, "5m", day), large),
                        strict=True))
        prem = dict(zip(large, pool.map(
            lambda s: archive.daily("premiumIndexKlines", s, "5m", day), large), strict=True))
        gone = sum(x is None for x in (*five.values(), *prem.values()))
        if gone and not late:
            raise NotYet(f"{day:%Y-%m-%d}: {gone} files of large coins are still missing")
        names = sorted({unit(r["coin"])[0] for r in rows} & coinbase.coins)
        us = dict(zip(names, pool.map(lambda c: coinbase.candles(c, day, day), names),
                      strict=True))
    grid = pd.date_range(day + pd.Timedelta(minutes=5), day + DAY, freq="5min")
    extra = {}
    for s in large:
        extra[s] = {}
        if five[s]:
            extra[s] |= spreads(bars(five[s], 5).reindex(grid), T["spread_floor_bp"])
        if prem[s]:
            every = known[s].get("every") or T["new_every_hours"]
            extra[s]["rates"] = provisional(bars(prem[s], 5, traded=False).reindex(grid), every)
    return finish(rows, extra, {c: f.iloc[-1] for c, f in us.items() if len(f)}), after


def finish(rows: list[dict], extra: dict, us: dict) -> list[dict]:
    """The rows as they are written: the longer part only for the coins in ``extra``."""
    for r in rows:
        s = r["coin"].split("#")[0]
        if s in extra:
            r |= {k: v for k, v in extra[s].items() if k != "rates"}
            r["funding"] = pack(extra[s].get("rates", {}))
        else:
            r["fill"] = NAN
        x = us.get(unit(r["coin"])[0])
        if x is not None:
            r |= {"us_close": x["close"], "us_usd": x["usd"]}
    return rows


# ---------------------------------------------------------------- the true funding of a month
def true_funding(month: str, symbols: list[str], archive: Archive, late: bool
                 ) -> dict[str, tuple[int, pd.Series]] | None:
    """{symbol: (hours, rates)}, or None while the month's files are not out."""
    if archive.monthly_funding("BTCUSDT", month) is None:
        return None
    with ThreadPoolExecutor(archive.cfg["workers"]) as pool:
        got = dict(zip(symbols, pool.map(lambda s: archive.monthly_funding(s, month), symbols),
                       strict=True))
    there = {s: funding(b) for s, b in got.items() if b}
    return there if late or len(there) >= 0.95 * len(symbols) else None
