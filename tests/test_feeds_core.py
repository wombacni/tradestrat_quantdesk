import json
import logging
from datetime import date

import pytest

from quantdesk.feeds import budget, calendar, http


# ------------------------------------------------------------------ redaction and http
KEY = "0123456789abcdef0123456789abcdef"


def test_redact_literal_encoded_and_params(monkeypatch):
    monkeypatch.setenv("TWELVEDATA_API_KEY", KEY)
    monkeypatch.setenv("FINNHUB_API_KEY", "fh+key/with=chars123")
    import urllib.parse
    s = (f"boom {KEY} and {urllib.parse.quote('fh+key/with=chars123')} and "
         f"https://x/y?apikey=abcdef&symbol=SPY&token=zzz9 Authorization: apikey {KEY}")
    out = http.redact(s)
    assert KEY not in out and "chars123" not in out and "abcdef&" not in out and "zzz9" not in out
    assert "symbol=SPY" in out


def test_log_filter_scrubs_records(monkeypatch, caplog):
    monkeypatch.setenv("TWELVEDATA_API_KEY", KEY)
    f = http.RedactFilter()
    rec = logging.LogRecord("x", logging.INFO, "", 0, "url %s", (f"?apikey={KEY}",), None)
    f.filter(rec)
    assert KEY not in rec.getMessage()


def _resp(*items):
    it = iter(items)

    def fake(url, headers, params, timeout):
        x = next(it)
        if isinstance(x, Exception):
            raise x
        return http.Response(x, "{}" if x < 400 else "err")
    return fake


def test_429_waits_then_retries_and_gives_up(monkeypatch):
    sleeps = []
    monkeypatch.setattr(http, "_sleep", sleeps.append)
    monkeypatch.setattr(http, "_request", _resp(429, 200))
    assert http.get("https://a.b/c", source="t").status == 200
    assert len(sleeps) == 1 and sleeps[0] > 2
    monkeypatch.setattr(http, "_request", _resp(429, 429, 429))
    with pytest.raises(http.HttpError) as e:
        http.get("https://a.b/c", source="t")
    assert e.value.status == 429


@pytest.mark.parametrize("code", [401, 403])
def test_auth_errors_do_not_retry(monkeypatch, code):
    sleeps = []
    monkeypatch.setattr(http, "_sleep", sleeps.append)
    monkeypatch.setattr(http, "_request", _resp(code, 200))
    with pytest.raises(http.HttpError) as e:
        http.get("https://a.b/c")
    assert e.value.status == code and not sleeps


def test_5xx_backoff_and_exception_message_redacted(monkeypatch):
    monkeypatch.setenv("TWELVEDATA_API_KEY", KEY)
    sleeps = []
    monkeypatch.setattr(http, "_sleep", sleeps.append)
    monkeypatch.setattr(http, "_request", _resp(500, 502, 503))
    with pytest.raises(http.HttpError):
        http.get("https://a.b/c")
    assert len(sleeps) == 2 and 2 <= sleeps[0] <= 4.1 and 4 <= sleeps[1] <= 6.1
    monkeypatch.setattr(http, "_request",
                        _resp(*[RuntimeError(f"conn failed https://a.b?apikey={KEY}")] * 3))
    with pytest.raises(http.HttpError) as e:
        http.get("https://a.b/c")
    assert KEY not in str(e.value)


def test_get_never_logs_query(monkeypatch, caplog):
    monkeypatch.setattr(http, "_request", _resp(200))
    with caplog.at_level(logging.INFO, logger="quantdesk.feeds.http"):
        http.get("https://api.example.com/quote", params={"apikey": KEY}, source="td")
    assert KEY not in caplog.text and "apikey" not in caplog.text


# ------------------------------------------------------------------ budget
def test_bucket_never_exceeds_per_minute():
    t = [0.0]
    b = budget.TokenBucket(6, clock=lambda: t[0], sleep=lambda s: t.__setitem__(0, t[0] + s))
    stamps = []
    for _ in range(40):
        b.acquire(1)
        stamps.append(t[0])
    for i, s in enumerate(stamps):
        assert sum(1 for x in stamps if s - 60 < x <= s) <= 6, i
    assert stamps[-1] > 5 * 60          # 40 credits at 6/min take about 6 minutes
    with pytest.raises(ValueError):
        b.acquire(7)


def test_ledger_persist_reset_and_reserve(tmp_path):
    p = tmp_path / "budget.json"
    L = budget.DailyLedger(p, 640, 40, today="2026-12-21")
    L.spend(600, note="x")
    L.save()
    L2 = budget.DailyLedger(p, 640, 40, today="2026-12-21")
    assert L2.used() == 600
    assert not L2.can_spend(10, priority=False)      # 610 > 640 - 40 reserve
    assert L2.can_spend(10, priority=True)
    assert not L2.can_spend(41, priority=True)
    assert budget.DailyLedger(p, 640, 40, today="2026-12-22").used() == 0   # 00:00 UTC rollover
    json.loads(p.read_text())


# ------------------------------------------------------------------ calendar
def utc(s):
    import pandas as pd
    return pd.Timestamp(s, tz="UTC")


def test_xnys_christmas_and_early_close():
    assert not calendar.is_open("XNYS", utc("2026-12-25 15:00"))
    assert calendar.is_open("XNYS", utc("2026-12-24 17:59"))        # 12:59 ET
    assert not calendar.is_open("XNYS", utc("2026-12-24 18:01"))    # after the 13:00 ET close
    assert calendar.is_open("XNYS", utc("2026-12-21 15:37"))
    assert not calendar.is_open("XNYS", utc("2026-12-19 15:00"))    # Saturday
    s = calendar.session("XNYS", date(2026, 11, 27))                # day after Thanksgiving
    assert s[1] == utc("2026-11-27 18:00")


def test_xetra_closed_24_dec_and_us_dst():
    assert not calendar.is_open("XETR", utc("2026-12-24 10:00"))
    assert calendar.is_open("XETR", utc("2026-12-21 10:00"))
    assert calendar.session("XNYS", date(2026, 7, 6))[0] == utc("2026-07-06 13:30")   # EDT
    assert calendar.session("XNYS", date(2026, 12, 21))[0] == utc("2026-12-21 14:30")  # EST


def test_fx_hours_and_last_session():
    assert calendar.is_open("FX", utc("2026-12-21 03:00"))
    assert not calendar.is_open("FX", utc("2026-12-19 12:00"))
    assert not calendar.is_open("FX", utc("2026-12-25 12:00"))
    assert calendar.last_session("XNYS", utc("2026-12-19 12:00")) == date(2026, 12, 18)
    assert calendar.session_closed("XNYS", utc("2026-12-21 21:10"))
    assert not calendar.session_closed("XNYS", utc("2026-12-21 15:00"))


def test_holiday_set_2026():
    h = calendar.holidays("XNYS", 2026)
    assert date(2026, 4, 3) in h and date(2026, 7, 3) in h and date(2026, 11, 26) in h
    assert date(2026, 12, 25) in h and date(2026, 1, 19) in h and date(2026, 5, 25) in h
