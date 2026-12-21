"""Finnhub free /quote: an independent third live price for US ETFs. Optional (FINNHUB_API_KEY)."""

from __future__ import annotations

import pandas as pd

from .. import http
from ..schema import Quote, Spec
from . import AdapterBase

BASE = "https://finnhub.io/api/v1"


class Finnhub(AdapterBase):
    name = "finnhub"
    requires_env = ("FINNHUB_API_KEY",)

    def __init__(self, env=None, bucket=None, getter=None):
        super().__init__(env)
        self.bucket, self._get = bucket, getter or http.get

    def cost(self, op: str, n: int = 1) -> int:
        return n

    def parse_quote(self, d: dict, spec: Spec, now=None) -> Quote | None:
        if not d or not d.get("c") or not d.get("t"):
            return None
        ts = pd.Timestamp(d["t"], unit="s", tz="UTC")
        return Quote(
            id=spec.id, source=self.name, source_symbol=spec.symbol, price=float(d["c"]),
            asset_class=spec.asset_class, prev_close=float(d["pc"]) if d.get("pc") else None,
            volume_scope="none", currency=spec.currency, mic=spec.mic,
            exchange_tz="America/New_York", ts_utc=ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
            session_date=str(ts.tz_convert("America/New_York").date()), adjusted="raw",
            fetched_utc=(now or pd.Timestamp.now(tz="UTC")).strftime("%Y-%m-%dT%H:%M:%SZ"))

    def quotes(self, specs: list[Spec], now=None) -> dict[str, Quote]:
        out: dict[str, Quote] = {}
        if not self.available:
            return out
        for s in specs:
            if self.bucket:
                self.bucket.acquire(1)
            try:
                hdr = {"X-Finnhub-Token": self.env["FINNHUB_API_KEY"]}
                r = self._get(f"{BASE}/quote", headers=hdr, params={"symbol": s.symbol},
                              source=self.name)
            except http.HttpError as e:
                if e.status in (401, 403):
                    self.key_rejected = e.status == 401
                    break
                continue
            q = self.parse_quote(r.json(), s, now)
            if q:
                out[s.id] = q
        return out
