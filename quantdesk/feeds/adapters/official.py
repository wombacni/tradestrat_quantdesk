"""Official, keyless (FRED with a key) daily series: US Treasury, FRED, ECB, Bundesbank, NY Fed.

Each ``fetch_*`` returns a ``pandas.Series`` (date -> value, in %); ``parse_*`` are pure."""

from __future__ import annotations

import io

import pandas as pd

from ...world import parse_bundesbank, parse_treasury
from .. import http
from . import AdapterBase

TSY_URL = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
           "daily-treasury-rates.csv/{year}/all?type={kind}&field_tdr_date_value={year}&page&_format=csv")
BBK_URL = "https://api.statistiken.bundesbank.de/rest/data/BBSIS/{key}?format=csv&lang=en"
ECB_SDMX = "https://data-api.ecb.europa.eu/service/data/{flow}/{key}"
FRED_URL = "https://api.stlouisfed.org/fred/series/observations"
NYFED_URL = "https://markets.newyorkfed.org/api/rates/unsecured/effr/last/1.json"


def parse_fred(data: dict) -> pd.Series:
    obs = [(o["date"], o["value"]) for o in data.get("observations", []) if o.get("value") != "."]
    if not obs:
        return pd.Series(dtype=float)
    d, v = zip(*obs, strict=True)
    return pd.Series(pd.to_numeric(list(v)), index=pd.to_datetime(list(d))).sort_index()


def parse_ecb(text: str) -> pd.Series:
    df = pd.read_csv(io.StringIO(text))
    if "TIME_PERIOD" not in df or "OBS_VALUE" not in df:
        return pd.Series(dtype=float)
    s = pd.to_numeric(df["OBS_VALUE"], errors="coerce")
    return pd.Series(s.values, index=pd.to_datetime(df["TIME_PERIOD"])).dropna().sort_index()


def parse_nyfed(data: dict) -> dict:
    r = (data.get("refRates") or [{}])[0]
    return {"date": r.get("effectiveDate"), "effr": r.get("percentRate"),
            "target_from": r.get("targetRateFrom"), "target_to": r.get("targetRateTo")}


class Official(AdapterBase):
    """Bundle of the keyless official feeds; ``fred`` needs FRED_API_KEY."""
    name = "official"

    def __init__(self, env=None, getter=None):
        super().__init__(env)
        self._get = getter or http.get
        self._memo: dict[str, str] = {}      # one fetch per URL and run (Treasury CSV per year)

    @property
    def has_fred(self) -> bool:
        return bool(self.env.get("FRED_API_KEY"))

    def _text(self, url, **kw) -> str:
        key = url + repr(sorted(kw.get("params", {}).items()))
        if key not in self._memo:
            self._memo[key] = self._get(url, source="official", **kw).text
        return self._memo[key]

    def fetch_treasury(self, column: str, start: str, kind: str = "daily_treasury_yield_curve"):
        this = pd.Timestamp.today().year
        years = range(max(pd.Timestamp(start).year, this - 2), this + 1)
        parts = [parse_treasury(self._text(TSY_URL.format(year=y, kind=kind)), column)
                 for y in years]
        parts = [p for p in parts if len(p)]
        return pd.concat(parts).sort_index() if parts else pd.Series(dtype=float)

    def fetch_bundesbank(self, key: str) -> pd.Series:
        return parse_bundesbank(self._text(BBK_URL.format(key=key)))

    def fetch_fred(self, series: str, start: str) -> pd.Series:
        if not self.env.get("FRED_API_KEY"):
            return pd.Series(dtype=float)          # no key: skipped, not failed
        params = {"series_id": series, "api_key": self.env["FRED_API_KEY"], "file_type": "json",
                  "observation_start": start}
        return parse_fred(self._get(FRED_URL, params=params, source="fred").json())

    def fetch_ecb(self, flow: str, key: str, last_n: int = 30) -> pd.Series:
        text = self._text(ECB_SDMX.format(flow=flow, key=key),
                          params={"format": "csvdata", "lastNObservations": last_n})
        return parse_ecb(text)

    def fetch_nyfed(self) -> dict:
        return parse_nyfed(self._get(NYFED_URL, source="nyfed").json())
