"""Twelve Data (primary for US ETFs and FX). Key in the Authorization header only.

Credits: 1 per symbol for /quote and /time_series. Errors: 401 key rejected, 403 not on plan,
429 limit. Real-time volume on Basic is partial (``partial_venue``), never displayed.
"""

from __future__ import annotations

import pandas as pd

from .. import calendar, http
from ..schema import Quote, Spec, daily_frame
from . import AdapterBase

BASE = "https://api.twelvedata.com"


def _f(x) -> float | None:
    try:
        v = float(x)
        return v if v == v else None
    except (TypeError, ValueError):
        return None


def _is_error(d) -> bool:
    return isinstance(d, dict) and (d.get("status") == "error" or "code" in d and "values" not in d
                                    and "close" not in d)


class TwelveData(AdapterBase):
    name = "twelvedata"
    requires_env = ("TWELVEDATA_API_KEY",)

    def __init__(self, env=None, bucket=None, getter=None):
        super().__init__(env)
        self.bucket = bucket
        self._get = getter or http.get
        self.last_headers: dict = {}

    def cost(self, op: str, n: int = 1) -> int:
        return n          # 1 credit per symbol for quote / time_series / price / eod

    def _call(self, path: str, params: dict, credits: int) -> dict:
        if self.bucket:
            self.bucket.acquire(credits)
        headers = {"Authorization": f"apikey {self.env['TWELVEDATA_API_KEY']}"}
        try:
            r = self._get(BASE + path, headers=headers, params=params, source=self.name)
        except http.HttpError as e:
            if e.status == 401:
                self.key_rejected = True
            raise
        self.last_headers = dict(getattr(r, "headers", {}) or {})
        return r.json()

    def _mark_error(self, sym: str, d: dict) -> None:
        code = d.get("code")
        if code == 401:
            self.key_rejected = True
        elif code in (403, 404):
            self.not_on_plan.add(sym)

    # ------------------------------------------------------------------ quotes
    def quotes(self, specs: list[Spec], now: pd.Timestamp | None = None) -> dict[str, Quote]:
        """One /quote call per group of specs sharing a mic_code. Returns {id: Quote}."""
        out: dict[str, Quote] = {}
        if not self.available:
            return out
        by_mic: dict[str, list[Spec]] = {}
        for s in specs:
            by_mic.setdefault(s.mic, []).append(s)
        for mic, group in by_mic.items():
            for i in range(0, len(group), 6):          # <= 6 symbols per call (per-minute cap)
                chunk = group[i:i + 6]
                params = {"symbol": ",".join(s.symbol for s in chunk)}
                if mic:
                    params["mic_code"] = mic
                data = self._call("/quote", params, self.cost("quote", len(chunk)))
                out.update(self.parse_quotes(data, chunk, now))
        return out

    def parse_quotes(self, data: dict, specs: list[Spec], now=None) -> dict[str, Quote]:
        out: dict[str, Quote] = {}
        single = len(specs) == 1 and "symbol" in data or (len(specs) == 1 and _is_error(data))
        for s in specs:
            d = data if single else data.get(s.symbol)
            if not isinstance(d, dict):
                continue
            if _is_error(d):
                self._mark_error(s.symbol, d)
                continue
            price = _f(d.get("close"))
            if price is None or price <= 0:
                continue
            ts = _f(d.get("last_quote_at")) or _f(d.get("timestamp"))
            ts_utc = ""
            if ts:
                ts_utc = pd.Timestamp(ts, unit="s", tz="UTC").strftime("%Y-%m-%dT%H:%M:%SZ")
            session = str(d.get("datetime", ""))[:10]
            if s.asset_class == "fx" and ts_utc:
                session = str(calendar.fx_session_date(ts_utc))
            out[s.id] = Quote(
                id=s.id, source=self.name, source_symbol=s.symbol, price=price,
                asset_class=s.asset_class, prev_close=_f(d.get("previous_close")),
                volume=_f(d.get("volume")),
                volume_scope="none" if s.asset_class == "fx" else "partial_venue",
                currency=d.get("currency") or s.currency, mic=d.get("mic_code") or s.mic,
                exchange_tz="America/New_York" if s.mic in ("ARCX", "XNMS") else "UTC",
                ts_utc=ts_utc, session_date=session, is_final=False,
                adjusted="raw", delay_min=0,
                fetched_utc=(now or pd.Timestamp.now(tz="UTC")).strftime("%Y-%m-%dT%H:%M:%SZ"))
        return out

    # ------------------------------------------------------------------ history
    def time_series(self, specs: list[Spec], outputsize: int,
                    adjust: str) -> dict[str, pd.DataFrame]:
        """Daily bars; ``adjust`` is none | splits | all. Returns {id: OHLCV frame}."""
        out: dict[str, pd.DataFrame] = {}
        if not self.available:
            return out
        by_mic: dict[str, list[Spec]] = {}
        for s in specs:
            by_mic.setdefault(s.mic, []).append(s)
        for mic, group in by_mic.items():
            for i in range(0, len(group), 6):
                chunk = group[i:i + 6]
                params = {"symbol": ",".join(s.symbol for s in chunk), "interval": "1day",
                          "outputsize": outputsize, "adjust": adjust, "order": "ASC"}
                if mic:
                    params["mic_code"] = mic
                data = self._call("/time_series", params, self.cost("time_series", len(chunk)))
                out.update(self.parse_series(data, chunk))
        return out

    def parse_series(self, data: dict, specs: list[Spec]) -> dict[str, pd.DataFrame]:
        out: dict[str, pd.DataFrame] = {}
        single = len(specs) == 1 and ("values" in data or _is_error(data))
        for s in specs:
            d = data if single else data.get(s.symbol)
            if not isinstance(d, dict):
                continue
            if _is_error(d):
                self._mark_error(s.symbol, d)
                continue
            rows = d.get("values") or []
            if not rows:
                continue
            df = pd.DataFrame(rows)
            df.index = pd.to_datetime(df["datetime"].str[:10])
            for c in ("open", "high", "low", "close", "volume"):
                df[c] = pd.to_numeric(df.get(c), errors="coerce")
            df = df[["open", "high", "low", "close", "volume"]].sort_index(kind="stable")
            out[s.id] = df[~df.index.duplicated(keep="last")]       # some dates come twice
        return out

    def daily(self, spec: Spec, outputsize: int = 5,
              final_before: str | None = None) -> pd.DataFrame:
        """Raw and adjusted history as one DailySeries frame (2 credits). ``final`` marks bars
        before ``final_before`` (a date) as official consolidated closes."""
        raw = self.time_series([spec], outputsize, "none").get(spec.id)
        adj = self.time_series([spec], outputsize, "all").get(spec.id)
        return merge_daily(raw, adj, final_before)


def merge_daily(raw: pd.DataFrame | None, adj: pd.DataFrame | None,
                final_before: str | None = None) -> pd.DataFrame:
    base = raw if raw is not None else adj
    if base is None:
        return daily_frame(pd.DataFrame())
    df = pd.DataFrame({"open": base["open"], "high": base["high"], "low": base["low"],
                       "close_raw": (raw["close"] if raw is not None else base["close"]),
                       "close_adj": (adj["close"] if adj is not None else base["close"]),
                       "volume": base["volume"]})
    df["final"] = df.index < pd.Timestamp(final_before) if final_before else False
    return daily_frame(df)
