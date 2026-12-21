"""Yahoo via yfinance: indices, futures, VIX, DXY and consolidated volume. At most 4 HTTP batches
per run (live 5-minute bars, daily tail, intraday sector bars, actions). No key."""

from __future__ import annotations

import logging

import pandas as pd

from .. import calendar
from ..schema import Quote, Spec, daily_frame
from . import AdapterBase

log = logging.getLogger("quantdesk.feeds.yahoo")
YAHOO_TZ = {"^GSPC": "America/New_York", "^NDX": "America/New_York", "^VIX": "America/New_York",
            "^VIX3M": "America/New_York", "^STOXX50E": "Europe/Berlin", "^GDAXI": "Europe/Berlin",
            "^FTSE": "Europe/London", "^N225": "Asia/Tokyo"}


def _field(df: pd.DataFrame, sym: str, name: str) -> pd.Series:
    """Column ``name`` of one ticker in yfinance output (MultiIndex ticker-first or field-first,
    or a single-ticker frame)."""
    if isinstance(df.columns, pd.MultiIndex):
        lv0 = list(df.columns.get_level_values(0))
        if sym in lv0:
            return df[sym][name]
        return df[name][sym]
    return df[name]


def parse_quotes(intra: pd.DataFrame, daily: pd.DataFrame, specs: list[Spec],
                 now: pd.Timestamp | None = None) -> dict[str, Quote]:
    """Last 5-minute bar is the live price; the prev close is the last daily close of an earlier
    exchange-local date. Bar timestamps are used as stamped (UTC)."""
    now = now or pd.Timestamp.now(tz="UTC")
    out: dict[str, Quote] = {}
    for s in specs:
        try:
            px = _field(intra, s.symbol, "Close").dropna()
            dc = _field(daily, s.symbol, "Close").dropna()
        except KeyError:
            continue
        if px.empty:
            continue
        ts = px.index[-1]
        ts = ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")
        tzname = YAHOO_TZ.get(s.symbol) or calendar.tz_of(s.mic) or "UTC"
        sdate = calendar.fx_session_date(ts) if s.asset_class == "fx" \
            else ts.tz_convert(tzname).date()
        dcn = dc.copy()
        dcn.index = pd.to_datetime(dcn.index).tz_localize(None) if dcn.index.tz is None \
            else dcn.index.tz_convert(tzname).tz_localize(None)
        prev = dcn[dcn.index.normalize() < pd.Timestamp(sdate)]
        try:
            vol = float(_field(intra, s.symbol, "Volume").dropna().iloc[-5:].sum())
        except (KeyError, IndexError):
            vol = None
        out[s.id] = Quote(
            id=s.id, source="yahoo", source_symbol=s.symbol, price=float(px.iloc[-1]),
            asset_class=s.asset_class, prev_close=float(prev.iloc[-1]) if len(prev) else None,
            volume=vol, volume_scope="none", currency=s.currency, mic=s.mic, exchange_tz=tzname,
            ts_utc=ts.strftime("%Y-%m-%dT%H:%M:%SZ"), session_date=str(sdate), is_final=False,
            adjusted="raw", delay_min=15 if s.symbol in ("^FTSE", "^GDAXI", "^STOXX50E") else 0,
            fetched_utc=now.strftime("%Y-%m-%dT%H:%M:%SZ"))
    return out


def parse_daily(df: pd.DataFrame, sym: str, final_before: str | None = None) -> pd.DataFrame:
    """``yf.download(..., auto_adjust=False)`` frame for one ticker -> DailySeries layout."""
    cols = {n: _field(df, sym, n) for n in ("Open", "High", "Low", "Close", "Adj Close", "Volume")
            if (isinstance(df.columns, pd.MultiIndex) or n in df.columns)}
    out = pd.DataFrame({"open": cols.get("Open"), "high": cols.get("High"), "low": cols.get("Low"),
                        "close_raw": cols["Close"],
                        "close_adj": cols.get("Adj Close", cols["Close"]),
                        "volume": cols.get("Volume")}).dropna(subset=["close_raw"])
    out.index = pd.to_datetime(out.index).tz_localize(None).normalize()
    out["final"] = out.index < pd.Timestamp(final_before) if final_before else False
    return daily_frame(out)


class Yahoo(AdapterBase):
    name = "yahoo"

    def __init__(self, env=None, downloader=None):
        super().__init__(env)
        self._dl = downloader
        self.last_daily: pd.DataFrame | None = None     # the 10-day tail fetched by quotes()

    def _download(self, symbols, **kw) -> pd.DataFrame:
        if self._dl:
            return self._dl(symbols, **kw)
        import yfinance as yf
        return yf.download(list(symbols), progress=False, group_by="ticker", threads=True, **kw)

    def quotes(self, specs: list[Spec], now=None) -> dict[str, Quote]:
        syms = [s.symbol for s in specs]
        intra = self._download(syms, period="5d", interval="5m", auto_adjust=False, prepost=False)
        daily = self._download(syms, period="10d", interval="1d", auto_adjust=False)
        if intra is None or intra.empty or daily is None or daily.empty:
            return {}
        self.last_daily = daily
        return parse_quotes(intra, daily, specs, now)

    def daily_many(self, symbols: list[str], start: str | None = None,
                   period: str | None = None) -> dict[str, pd.DataFrame]:
        kw = {"start": start} if start else {"period": period or "10d"}
        df = self._download(symbols, interval="1d", auto_adjust=False, **kw)
        out = {}
        if df is None or df.empty:
            return out
        for s in symbols:
            try:
                f = parse_daily(df, s)
            except KeyError:
                continue
            if len(f):
                out[s] = f
        return out
