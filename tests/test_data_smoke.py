import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
import data_smoke  # noqa: E402

from quantdesk.feeds import http  # noqa: E402
from quantdesk.feeds.adapters.finnhub import Finnhub  # noqa: E402
from quantdesk.feeds.adapters.twelvedata import TwelveData  # noqa: E402
from quantdesk.feeds.schema import Quote  # noqa: E402

KEY = "0123456789abcdef0123456789abcdef"


class FakeTD(TwelveData):
    def __init__(self):
        super().__init__(env={"TWELVEDATA_API_KEY": KEY})
        self.last_headers = {"api-credits-used": "3", "x-other": "1"}

    def quotes(self, specs, now=None):
        s = specs[0]
        if s.symbol in ("GDAXI", "FTSE"):
            self.not_on_plan.add(s.symbol)
            return {}
        if s.symbol == "N225":
            raise http.HttpError(403, f"HTTP 403 apikey={KEY}")
        return {x.id: Quote(id=x.id, source="twelvedata", source_symbol=x.symbol, price=1.0,
                            ts_utc="2026-12-21T15:37:00Z", volume_scope="partial_venue")
                for x in specs}

    def _call(self, path, params, credits):
        return {"current_usage": 12, "plan_limit": 800, "plan_category": "basic"}


class FakeYahoo:
    def quotes(self, specs, now=None):
        return {s.id: Quote(id=s.id, source="yahoo", source_symbol=s.symbol, price=2.0,
                            ts_utc="2026-12-21T15:35:00Z") for s in specs}


class FakeOfficial:
    env = {}

    def fetch_fred(self, *a):
        return pd.Series(dtype=float)

    def fetch_treasury(self, *a):
        return pd.Series([4.4], index=pd.to_datetime(["2026-12-18"]))

    def fetch_ecb(self, *a, **k):
        raise http.HttpError(None, f"timeout ?apikey={KEY}")

    def fetch_bundesbank(self, *a):
        return pd.Series([2.3], index=pd.to_datetime(["2026-12-18"]))

    def fetch_nyfed(self):
        return {"date": "2026-12-18", "effr": 4.09}


def test_smoke_rows_status_and_no_key_in_output(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("TWELVEDATA_API_KEY", KEY)
    monkeypatch.setattr(data_smoke, "_cboe_vix", lambda: pd.Series(dtype=float))
    res = data_smoke.run({"TWELVEDATA_API_KEY": KEY}, td=FakeTD(), yahoo=FakeYahoo(),
                         finnhub=Finnhub(env={}), official=FakeOfficial(),
                         now=pd.Timestamp("2026-12-21 16:00", tz="UTC"))
    by = {(r["source"], r["symbol"]): r["status"] for r in res["rows"]}
    assert by[("twelvedata", "SPY")] == "ok"
    assert by[("twelvedata", "GDAXI")] == "not_on_plan"
    assert by[("twelvedata", "N225")] == "not_on_plan"            # HTTP 403 maps to not_on_plan
    assert by[("yahoo", "^VIX")] == "ok"
    assert by[("ecb", "EST")] == "error" and by[("cboe", "VIX_History.csv")] == "no_data"
    assert len([r for r in res["rows"] if r["source"] == "twelvedata" and not
                r["symbol"].startswith("multi")]) == 10          # one row per (source, symbol)
    assert res["twelvedata_credit_headers"] == {"api-credits-used": "3"}
    table = data_smoke.format_table(res)
    blob = table + json.dumps(res, default=str)
    assert KEY not in blob
