"""Bloomberg adapter via ``xbbg`` (on top of ``blpapi``).  ** UNTESTED: no terminal available. **

Written against the xbbg 1.x API (``blp.bdh`` / ``blp.bdib``, long-format results) with a
fallback for the older wide (ticker, field) column layout. Expect to adjust details on the first
run with a terminal; the canonical conversion functions below are unit-tested with fakes.

- Daily: BDH of ``PX_OPEN, PX_HIGH, PX_LOW, PX_LAST, PX_VOLUME`` with split + normal + abnormal
  cash adjustments (``adjustmentSplit/Normal/Abnormal = true``, ``adjustmentFollowDPDF = false``),
  plus a second, unadjusted BDH of ``PX_LAST`` for ``close_raw``.
- Intraday: BDIB 1-minute TRADE bars. **Bloomberg keeps only about 140 days of intraday bar
  history**, so this tops up a store that was seeded from another source; it cannot rebuild
  years of minute bars.
- Tickers: ``AAPL`` -> ``AAPL US Equity``, ``BRK-B`` -> ``BRK/B US Equity``, ``^GDAXI`` ->
  ``DAX Index`` etc. (``INDEX_MAP``); override any of them with a CSV mapping file
  ``ticker,bbg_ticker`` (``mapping_file=`` or env ``QUANTDESK_BBG_MAP``).

Install: ``pip install xbbg`` (and the Bloomberg C++ runtime / ``blpapi`` that a terminal
installation provides). The import is lazy, so the rest of QuantDesk works without it.
"""

from __future__ import annotations

import logging
import os
from collections.abc import Iterator
from pathlib import Path

import pandas as pd

from . import DAILY, INTRADAY_EU, INTRADAY_US, month_chunks

log = logging.getLogger(__name__)

INDEX_MAP = {
    "^GSPC": "SPX Index", "^NDX": "NDX Index", "^RUT": "RTY Index", "^DJI": "INDU Index",
    "^VIX": "VIX Index", "^VIX3M": "VIX3M Index", "^GDAXI": "DAX Index",
    "^STOXX50E": "SX5E Index", "^FTSE": "UKX Index", "^N225": "NKY Index",
}
FIELDS = {"PX_OPEN": "open", "PX_HIGH": "high", "PX_LOW": "low", "PX_LAST": "close",
          "PX_VOLUME": "volume"}
ADJUSTED = {"adjustmentSplit": True, "adjustmentNormal": True, "adjustmentAbnormal": True,
            "adjustmentFollowDPDF": False}
UNADJUSTED = {"adjustmentSplit": False, "adjustmentNormal": False, "adjustmentAbnormal": False,
              "adjustmentFollowDPDF": False}
TZ = {"US": "America/New_York", "EU": "Europe/Berlin"}


def to_bbg(ticker: str, overrides: dict[str, str] | None = None) -> str:
    if overrides and ticker in overrides:
        return overrides[ticker]
    if ticker in INDEX_MAP:
        return INDEX_MAP[ticker]
    return f"{ticker.replace('-', '/')} US Equity"


def bdh_to_wide(res: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """BDH result -> {bbg_ticker: DataFrame(date x field)}; handles long and wide layouts."""
    if res is None or len(res) == 0:
        return {}
    if not isinstance(res, pd.DataFrame):       # narwhals / polars / arrow -> pandas
        res = res.to_pandas() if hasattr(res, "to_pandas") else pd.DataFrame(res)
    cols = {str(c).lower(): c for c in res.columns}
    if {"date", "field"} <= set(cols) and ({"ticker"} & set(cols) or {"security"} & set(cols)):
        tcol = cols.get("ticker", cols.get("security"))
        vcol = cols.get("value", cols.get("value_f64"))
        long = res.rename(columns={tcol: "ticker", cols["date"]: "date", cols["field"]: "field",
                                   vcol: "value"})
        long["value"] = pd.to_numeric(long["value"], errors="coerce")
        out = {}
        for t, g in long.groupby("ticker"):
            w = g.pivot_table(index="date", columns="field", values="value", aggfunc="last")
            w.index = pd.to_datetime(w.index)
            out[str(t)] = w
        return out
    if isinstance(res.columns, pd.MultiIndex):    # xbbg 0.x: columns (ticker, field)
        res.index = pd.to_datetime(res.index)
        return {str(t): res[t] for t in res.columns.get_level_values(0).unique()}
    return {}


def bdh_to_canonical(adj: pd.DataFrame, raw: pd.DataFrame | None) -> pd.DataFrame:
    adj = adj.rename(columns={k: v for k, v in FIELDS.items()})
    if "close" not in adj.columns:
        return pd.DataFrame()
    out = pd.DataFrame(index=pd.DatetimeIndex(adj.index))
    for c in ("open", "high", "low"):
        out[c] = adj[c] if c in adj.columns else adj["close"]
    out["close"] = adj["close"]
    out["volume"] = adj["volume"] if "volume" in adj.columns else float("nan")
    raw_close = raw["PX_LAST"] if raw is not None and "PX_LAST" in raw.columns else None
    out["close_raw"] = raw_close.reindex(out.index) if raw_close is not None else out["close"]
    return out.dropna(subset=["close"])


def bdib_to_frame(res, market: str) -> pd.DataFrame:
    """BDIB result -> OHLCV with tz-aware index (bars labelled by start, as Bloomberg does)."""
    if res is None or len(res) == 0:
        return pd.DataFrame(columns=["open", "high", "low", "close", "volume"])
    if not isinstance(res, pd.DataFrame):
        res = res.to_pandas() if hasattr(res, "to_pandas") else pd.DataFrame(res)
    if isinstance(res.columns, pd.MultiIndex):    # xbbg 0.x: (ticker, field)
        res = res.droplevel(0, axis=1)
    cols = {str(c).lower(): c for c in res.columns}
    tcol = cols.get("time") or cols.get("datetime") or cols.get("timestamp")
    df = res.set_index(tcol) if tcol is not None else res
    df = df.rename(columns={c: str(c).lower() for c in df.columns})
    df = df[[c for c in ("open", "high", "low", "close", "volume") if c in df.columns]]
    idx = pd.DatetimeIndex(pd.to_datetime(df.index))
    df.index = idx.tz_localize("UTC") if idx.tz is None else idx
    return df.astype(float).sort_index()


class BloombergProvider:
    """UNTESTED against a live terminal. Same interface as the other providers."""

    name = "bloomberg"
    supports = frozenset({DAILY, INTRADAY_US, INTRADAY_EU})

    def __init__(self, mapping_file: str | None = None, batch_size: int = 50, **_):
        self.batch_size = batch_size
        self.overrides: dict[str, str] = {}
        mapping_file = mapping_file or os.environ.get("QUANTDESK_BBG_MAP")
        if mapping_file:
            m = pd.read_csv(mapping_file, dtype=str)
            self.overrides = dict(zip(m.iloc[:, 0], m.iloc[:, 1], strict=True))
        self.errors: dict[str, str] = {}
        self.notes = {DAILY: "Bloomberg BDH, split + normal + abnormal cash adjusted; "
                             "close_raw from unadjusted PX_LAST",
                      INTRADAY_US: "Bloomberg BDIB 1-minute TRADE bars",
                      INTRADAY_EU: "Bloomberg BDIB 1-minute TRADE bars"}

    # ------------------------------------------------------------- terminal (only here)
    @staticmethod
    def _blp():
        try:
            from xbbg import blp
        except Exception as exc:  # ImportError, or the native runtime is missing
            raise RuntimeError(
                "Bloomberg provider needs xbbg and the Bloomberg runtime: `pip install xbbg` on a "
                "machine with a running Terminal (or `pip install blpapi --index-url "
                "https://blpapi.bloomberg.com/repository/releases/python/simple/`). "
                f"Import error: {exc}") from exc
        return blp

    def _bdh(self, tickers: list[str], fields: list[str], start, end, opts: dict):
        return self._blp().bdh(tickers, fields, start, end or "today", backend="pandas", **opts)

    def _bdib(self, ticker: str, start: pd.Timestamp, end: pd.Timestamp):
        return self._blp().bdib(ticker, start_datetime=start.tz_convert("UTC").tz_localize(None),
                                end_datetime=end.tz_convert("UTC").tz_localize(None),
                                interval=1, typ="TRADE", request_tz="UTC", backend="pandas")

    # --------------------------------------------------------------------------- logic
    def daily(self, tickers: list[str], start: str,
              end: str | None = None) -> Iterator[tuple[str, pd.DataFrame]]:
        tickers = list(dict.fromkeys(tickers))
        for i in range(0, len(tickers), self.batch_size):
            batch = tickers[i:i + self.batch_size]
            bbg = {t: to_bbg(t, self.overrides) for t in batch}
            try:
                adj = bdh_to_wide(self._bdh(list(bbg.values()), list(FIELDS), start, end,
                                            ADJUSTED))
                raw = bdh_to_wide(self._bdh(list(bbg.values()), ["PX_LAST"], start, end,
                                            UNADJUSTED))
            except Exception as exc:
                for t in batch:
                    self.errors[t] = f"bloomberg bdh failed: {exc}"
                continue
            for t in batch:
                a = adj.get(bbg[t])
                if a is None or a.empty:
                    self.errors[t] = "no data from bloomberg"
                    continue
                df = bdh_to_canonical(a, raw.get(bbg[t]))
                if len(df):
                    yield t, df

    def intraday(self, symbol: str, start, end, market: str = "US") -> Iterator[pd.DataFrame]:
        tz = TZ[market]
        s = pd.Timestamp(start)
        s = s.tz_localize(tz) if s.tz is None else s
        e = pd.Timestamp(end) if end is not None else pd.Timestamp.now(tz=tz)
        e = e.tz_localize(tz) if e.tz is None else e
        earliest = pd.Timestamp.now(tz=tz) - pd.Timedelta(days=140)
        if s < earliest:
            log.warning("Bloomberg keeps ~140 days of intraday bars; starting at %s", earliest)
            s = earliest
        for cs, ce in month_chunks(s, e):
            df = bdib_to_frame(self._bdib(to_bbg(symbol, self.overrides), cs, ce), market)
            if len(df):
                yield df


def mapping_template(tickers: list[str], path: str | Path) -> None:
    """Write ``ticker,bbg_ticker`` with the default guesses, to edit by hand."""
    pd.DataFrame({"ticker": tickers, "bbg_ticker": [to_bbg(t) for t in tickers]}).to_csv(
        path, index=False)
