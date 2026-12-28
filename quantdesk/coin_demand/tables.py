"""Daily tables of the coins: what a day of trading becomes, how it is written and read again.

One text file a day (``days/<date>.csv``), never changed once written, one row a coin: ``close`` is
the price at 24:00 UTC, ``usd`` the dollars traded that day. Coins of some size (``wide_usd_day``)
also have ``fill``, the price at 01:00, the half-spread of the day and of its last hour (``spread``,
``spread_last``) and the funding payments of the day, provisional, as ``hour:rate``. ``us_close
us_usd`` is the day at Coinbase. True funding follows by the month (``funding/<month>.csv``).

Same rules as scripts/research/neutral/crypto_raw.py: a price counts for 24 hours, a hole of more
than five days or a jump beyond threefold after a pause starts a new coin. These files hold prices
of Binance and Coinbase: they belong in the owner's private repository and nowhere else.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

import numpy as np
import pandas as pd

H = pd.Timedelta(hours=1)
DAY = pd.Timedelta(days=1)
FILL = 1                                      # o'clock UTC: decided at 00:00, filled at 01:00
FIELDS = ["coin", "close", "usd", "fill", "spread", "spread_last", "funding", "us_close", "us_usd"]
NUMBERS = [f for f in FIELDS if f not in ("coin", "funding")]


# ---------------------------------------------------------------- a day of one coin
def split(bars: pd.DataFrame, known: dict, cfg: dict) -> list[tuple[int, pd.DataFrame]]:
    """Hourly bars (index: end of the bar, only bars with trades) in pieces, each one coin.
    ``known``: what the days before left: ``seg`` number, ``end`` and ``last`` price."""
    seg, end, last = known.get("seg", 1), known.get("end"), known.get("last")
    if bars.empty:
        return []
    t = bars.index.to_series()
    gap = t.diff()
    ratio = bars.close / bars.close.shift(1)
    if end is not None:
        gap.iloc[0], ratio.iloc[0] = t.iloc[0] - pd.Timestamp(end), bars.close.iloc[0] / last
    jump = np.log(ratio).abs() > np.log(cfg["jump"])
    new = (gap > pd.Timedelta(days=cfg["hole_days"])) | (jump & (gap > H))
    return [(seg + int(k), g) for k, g in bars.groupby(new.cumsum())]


def rows_of(symbol: str, bars: pd.DataFrame, known: dict, days: pd.DatetimeIndex, cfg: dict
            ) -> tuple[list[tuple[pd.Timestamp, dict]], dict]:
    """(rows by day, what the next day has to know) of one symbol. Several days at once or one after
    the other give the same."""
    out = []
    pieces = split(bars, known, cfg)
    first = known.get("seg", 1)
    if known.get("end") is not None and (not pieces or pieces[0][0] != first):
        pieces.insert(0, (first, bars.iloc[:0]))         # its last price still counts for a day
    for seg, g in pieces:
        t, p = g.index.to_numpy("datetime64[ns]"), g.close.to_numpy(float)
        if seg == first and known.get("end") is not None:
            t = np.r_[np.datetime64(known["end"], "ns"), t]
            p = np.r_[float(known["last"]), p]
        usd = g.quote_volume.groupby((g.index - H).floor("D")).sum()
        for d in days:
            def price(hour, d=d, t=t, p=p):
                at = np.datetime64(d + hour * H, "ns")
                i = np.searchsorted(t, at, side="right") - 1
                return (p[i], at - t[i]) if i >= 0 else (np.nan, None)
            close, age = price(24)
            if age is None or age > np.timedelta64(24, "h"):
                continue
            out.append((d, {"coin": symbol if seg == 1 else f"{symbol}#{seg}", "close": close,
                            "usd": float(usd.get(d, 0.0)), "fill": price(FILL)[0]}))
    if not bars.empty:
        known = {**known, "seg": pieces[-1][0], "end": bars.index[-1].isoformat(),
                 "last": float(bars.close.iloc[-1])}
    return out, known


def spreads(five: pd.DataFrame, floor_bp: float) -> dict[str, float]:
    """The day's half-spread (median gap of the 5-minute bars, at least half a price step and the
    floor) and the median of its last hour. ``five``: 288 rows from 00:00."""
    f = five
    with np.errstate(invalid="ignore", divide="ignore"):
        bought = f.taker_buy_quote / f.taker_buy_base
        sold = (f.quote_volume - f.taker_buy_quote) / (f.volume - f.taker_buy_base)
        gap = (bought - sold) / 2 / f.close
    both = (f.taker_buy_base > 0) & (
        f.volume - f.taker_buy_base > 1e-9 * np.maximum(f.volume, 1e-30))
    gap = gap.where(both & np.isfinite(gap)).astype("float32")
    px = f[["open", "high", "low", "close"]].astype("float32").to_numpy()
    seen = np.unique(px[np.isfinite(px)])
    if not len(seen):
        return {}
    d = np.diff(seen)
    d = d[d > 1e-7 * seen[-1]]
    step = float(d.min()) / 2 / f.close.dropna().iloc[-1] if len(d) else 0.0
    mid = float(gap.median()) if gap.notna().any() else 0.0
    return {"spread": max(mid, step, floor_bp * 1e-4), "spread_last": float(gap.tail(12).median())}


def provisional(premium: pd.DataFrame, every: int) -> dict[int, float]:
    """{hour: rate} of a day from the premium index (5-minute bars from 00:00) by the exchange's own
    formula. On 537 payments of 35 coins in November 2026 the mean error was 0.2 to 0.6 bp."""
    p = ((premium.open + premium.close) / 2).to_numpy(float)
    out, n = {}, every * 12
    for h in range(every, 25, every):
        x = p[h * 12 - n:h * 12]
        ok = np.isfinite(x)
        if ok.sum() < n / 2:
            continue
        w = np.arange(1, n + 1) if every > 1 else np.ones(n)   # later minutes count more
        m = float(np.average(x[ok], weights=w[ok]))
        out[h] = (m + min(max(1e-4 - m, -5e-4), 5e-4)) * every / 8
    return out


def wide(quote: pd.DataFrame, cfg: dict) -> pd.Series:
    """Which coins get the longer row on the last day of ``quote`` (day x coin, dollars a day)."""
    m = quote.fillna(0).rolling(30, min_periods=1).median().tail(cfg["wide_keeps_days"] + 1)
    return (m >= cfg["wide_usd_day"]).any() | (quote.iloc[-1] >= cfg["wide_usd_day"])


# ---------------------------------------------------------------- files
def pack(rates: dict[int, float]) -> str:
    return " ".join(f"{h}:{r:.5g}" for h, r in sorted(rates.items()))


def unpack(text: str) -> dict[int, float]:
    return {int(h): float(r) for h, r in (x.split(":") for x in str(text or "").split())}


def number(x, digits: int) -> str:
    return "" if x is None or not np.isfinite(x) else f"{x:.{digits}g}"


def write_day(folder: Path, day: pd.Timestamp, rows: list[dict]) -> Path:
    """Written once: a day that is there is never replaced."""
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / f"{day:%Y-%m-%d}.csv"
    if out.exists():
        raise FileExistsError(out.name)
    digits = {"spread": 4, "spread_last": 4, "usd": 6, "us_usd": 6}
    part = out.with_suffix(".part")
    with open(part, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(FIELDS)
        for r in sorted(rows, key=lambda r: r["coin"]):
            w.writerow([r.get(k, "") if k in ("coin", "funding")
                        else number(r.get(k), digits.get(k, 7)) for k in FIELDS])
    part.rename(out)
    return out


def days_there(folder: Path) -> list[pd.Timestamp]:
    return sorted(pd.Timestamp(f.stem) for f in folder.glob("????-??-??.csv"))


def read_days(folder: Path, last: int | None = None) -> pd.DataFrame:
    """All rows (or those of the last days), with the day as a column."""
    days = days_there(folder)
    if last:
        days = days[-last:]
    if days and (days[-1] - days[0]).days != len(days) - 1:
        raise ValueError("a day is missing between the tables")
    kinds = {"coin": str, "funding": str, **dict.fromkeys(NUMBERS, float)}
    parts = [pd.read_csv(folder / f"{d:%Y-%m-%d}.csv", dtype=kinds, encoding="utf-8",
                         keep_default_na=False, na_values=[""]).assign(day=d) for d in days]
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=[*FIELDS, "day"])


def plain(coin: str) -> str:
    return coin.split("#")[0]


def unit(coin: str) -> tuple[str, float]:
    """("PEPE", 1000) for 1000PEPEUSDT."""
    u = re.match(r"^(1M|10+)?", coin).group(0)
    size = {"": 1.0, "1M": 1e6}.get(u) or float(u)
    return re.sub(r"USDT.*$", "", coin)[len(u):], size


class Tables:
    """The day files as tables, coin by coin. ``close usd spread us_close us_usd`` have the time of
    the decision as index (00:00 after the day), ``prices`` every known price in the order of time
    (01:00 and 24:00 of each day), a coin that has died kept at its last one."""

    def __init__(self, rows: pd.DataFrame, cfg: dict):
        self.days = pd.date_range(rows.day.min(), rows.day.max(), freq="D")
        self.coins = coins = sorted(rows.coin.unique())
        got = rows.set_index(["day", "coin"])[NUMBERS].unstack("coin")
        v = {k: got[k].reindex(index=self.days, columns=coins) for k in NUMBERS}
        self.funding = {(d, c): unpack(f) for d, c, f in
                        rows.loc[rows.funding.notna(), ["day", "coin", "funding"]].itertuples(
                            index=False)}
        when = self.days + DAY
        self.prices = pd.concat([v["fill"].set_axis(self.days + FILL * H, axis=0),
                                 v["close"].set_axis(when, axis=0)]).sort_index().ffill()
        self.close, self.usd = v["close"].set_axis(when, axis=0), v["usd"].set_axis(when, axis=0)
        self.usd = self.usd.fillna(0)
        # the larger of the month's median and the last hour; one symbol, one spread
        day = v["spread"].T.groupby(plain).max().T
        mid = day.rolling(cfg["spread_days"], min_periods=1).median()
        mid = mid.reindex(columns=[plain(c) for c in coins]).set_axis(coins, axis=1)
        spread = np.fmax(mid, v["spread_last"]).clip(lower=cfg["spread_floor_bp"] * 1e-4)
        self.spread = spread.set_axis(when, axis=0).where(self.close.notna())
        size = pd.Series({c: unit(c)[1] for c in coins})       # Coinbase in the perpetual's unit
        self.us_close = (v["us_close"] * size).set_axis(when, axis=0)
        self.us_usd = v["us_usd"].set_axis(when, axis=0)

    @property
    def fill(self) -> pd.DataFrame:
        """Prices an hour after each decision; the last one is not known yet."""
        return self.prices.reindex(self.close.index + FILL * H).set_axis(self.close.index, axis=0)
