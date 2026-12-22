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
# settlement time of each future, New York
SETTLE_NY = {"BZ=F": "14:30", "CL=F": "14:30", "GC=F": "13:30", "SI=F": "13:25"}
ROLL_TOL = 0.003         # beyond this the two "previous closes" belong to different contracts


def _field(df: pd.DataFrame, sym: str, name: str) -> pd.Series:
    """Column ``name`` of one ticker in yfinance output (MultiIndex ticker-first or field-first,
    or a single-ticker frame)."""
    if isinstance(df.columns, pd.MultiIndex):
        lv0 = list(df.columns.get_level_values(0))
        if sym in lv0:
            return df[sym][name]
        return df[name][sym]
    return df[name]


def contract_prev(px: pd.Series, symbol: str, sdate) -> float | None:
    """Previous settlement of the contract that is trading now, from the 5-minute bars.

    Yahoo's daily series of a continuous future (BZ=F) switches contract overnight, so on that day
    its previous close belongs to the old one (22 Dec 2026: Brent 90.61 for February, the March
    contract had settled at 88.59). The 5-minute history is of one contract throughout: the last
    bar that ends by the settlement time of the latest earlier day is that contract's close."""
    if symbol not in SETTLE_NY:
        return None
    ix = px.index.tz_localize("UTC") if px.index.tz is None else px.index
    ny = px.set_axis(ix.tz_convert("America/New_York"))
    ny = ny[ny.index.date < pd.Timestamp(sdate).date()]
    end = pd.Timestamp(f"2000-01-01 {SETTLE_NY[symbol]}")
    ny = ny.between_time((end - pd.Timedelta(minutes=15)).time(), end.time(), inclusive="left")
    return float(ny.iloc[-1]) if len(ny) else None


def day_range(intra: pd.DataFrame, daily: pd.DataFrame, spec: Spec, sdate, tzname: str,
              price: float, tol: float = 0.003) -> dict | None:
    """Highest and lowest price of the session with the time of their 5-minute bar (UTC).

    Taken from the 5-minute bars and shown only when Yahoo's daily bar of the same date confirms
    both within ``tol``: a single bad print must not become "the high of the day". A futures
    session starts at 18:00 New York time on the evening before."""
    if spec.asset_class not in ("future", "index", "vol"):
        return None
    try:
        hi, lo = (_field(intra, spec.symbol, c).dropna() for c in ("High", "Low"))
        dh, dl = (_field(daily, spec.symbol, c).dropna() for c in ("High", "Low"))
    except KeyError:
        return None
    zone = "America/New_York" if spec.asset_class == "future" else tzname
    start = pd.Timestamp(sdate).tz_localize(zone)
    end = start + pd.Timedelta(days=1)
    if spec.asset_class == "future":
        start -= pd.Timedelta(hours=6)

    def window(s: pd.Series) -> pd.Series:
        ix = s.index.tz_localize("UTC") if s.index.tz is None else s.index.tz_convert("UTC")
        s = s.set_axis(ix)
        return s[(ix >= start) & (ix < end)]

    def on_day(s: pd.Series) -> float | None:
        ix = s.index if s.index.tz is None else s.index.tz_convert(tzname).tz_localize(None)
        s = s[ix.normalize() == pd.Timestamp(sdate)]
        return float(s.iloc[-1]) if len(s) else None

    hi, lo, h, low = window(hi), window(lo), on_day(dh), on_day(dl)
    if hi.empty or lo.empty or not h or not low:
        return None
    top, bottom = float(hi.max()), float(lo.min())
    if abs(top / h - 1) > tol or abs(bottom / low - 1) > tol or not bottom <= price <= top:
        return None
    stamp = "%Y-%m-%dT%H:%M:%SZ"
    return {"high": top, "high_at": hi.idxmax().strftime(stamp),
            "low": bottom, "low_at": lo.idxmin().strftime(stamp)}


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
        before = float(prev.iloc[-1]) if len(prev) else None
        same = contract_prev(px, s.symbol, sdate) if s.asset_class == "future" else None
        if before and same and abs(same / before - 1) > ROLL_TOL:
            before = same                       # the contract changed overnight
        out[s.id] = Quote(
            id=s.id, source="yahoo", source_symbol=s.symbol, price=float(px.iloc[-1]),
            asset_class=s.asset_class, prev_close=before, contract_prev=same,
            volume=vol, volume_scope="none", currency=s.currency, mic=s.mic, exchange_tz=tzname,
            ts_utc=ts.strftime("%Y-%m-%dT%H:%M:%SZ"), session_date=str(sdate), is_final=False,
            adjusted="raw", delay_min=15 if s.symbol in ("^FTSE", "^GDAXI", "^STOXX50E") else 0,
            fetched_utc=now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            day_range=day_range(intra, daily, s, sdate, tzname, float(px.iloc[-1])))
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
