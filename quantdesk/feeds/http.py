"""HTTP with retries, back-off and key redaction.

Never logs a URL with parameters (host, path and status only) and scrubs every exception message,
so a key cannot reach a log, ``state.json``, ``market.json`` or a deviations file.
"""

from __future__ import annotations

import logging
import os
import random
import re
import time
import urllib.parse
from dataclasses import dataclass, field

log = logging.getLogger("quantdesk.feeds.http")

KEY_ENV = ("TWELVEDATA_API_KEY", "FINNHUB_API_KEY", "FRED_API_KEY", "STOOQ_API_KEY",
           "DATABENTO_KEY")
UA = {"User-Agent": "quantdesk-market-dashboard/1.0"}
_PARAM = re.compile(r"(?i)\b(apikey|api_key|token)=[^&\s\"']+")
_HEADER = re.compile(r"(?i)(authorization['\"]?\s*[:=]\s*['\"]?)(apikey\s+)?[^\s'\",]+")
_KEYISH = re.compile(r"(?i)(apikey|api_key|token)\W{0,6}[0-9a-f]{32}")

_sleep = time.sleep           # monkeypatched in tests
_jitter = lambda: random.uniform(0, 2)  # noqa: E731


def _secrets() -> list[str]:
    vals = [os.environ.get(k, "") for k in KEY_ENV]
    return [v for v in vals if len(v) >= 8]


def redact(text: object) -> str:
    """Replace key values (literal and URL-encoded) and ``apikey=...`` style parameters."""
    s = str(text)
    for v in _secrets():
        for form in {v, urllib.parse.quote(v), urllib.parse.quote_plus(v)}:
            s = s.replace(form, "***")
    s = _PARAM.sub(lambda m: f"{m.group(1)}=***", s)
    s = _HEADER.sub(lambda m: f"{m.group(1)}{m.group(2) or ''}***", s)
    return s


class RedactFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        try:
            record.msg = redact(record.getMessage())
            record.args = None
        except Exception:  # never break logging
            pass
        return True


def install_log_redaction() -> None:
    root = logging.getLogger()
    if not any(isinstance(f, RedactFilter) for f in root.filters):
        root.addFilter(RedactFilter())
    for h in root.handlers:
        if not any(isinstance(f, RedactFilter) for f in h.filters):
            h.addFilter(RedactFilter())


class HttpError(Exception):
    def __init__(self, status: int | None, message: str):
        super().__init__(redact(message))
        self.status = status


@dataclass
class Response:
    status: int
    text: str
    headers: dict = field(default_factory=dict)

    def json(self):
        import json
        return json.loads(self.text)


def _request(url: str, headers: dict, params: dict | None, timeout: float) -> Response:
    import requests

    r = requests.get(url, headers=headers, params=params, timeout=timeout)
    return Response(r.status_code, r.text, dict(r.headers))


def get(url: str, headers: dict | None = None, params: dict | None = None, timeout: float = 20,
        source: str = "") -> Response:
    """GET with retries. 429: wait for the next minute window (max 2 retries); 5xx and timeouts:
    2/4/8 s with jitter (max 3 tries); 401/403: raise at once."""
    hdrs = {**UA, **(headers or {})}
    parts = urllib.parse.urlsplit(url)
    where = f"{source} {parts.netloc}{parts.path}"
    tries5, tries429 = 0, 0
    while True:
        try:
            resp = _request(url, hdrs, params, timeout)
        except Exception as exc:  # timeout, connection error
            tries5 += 1
            log.warning("%s error %s", where, type(exc).__name__)
            if tries5 >= 3:
                raise HttpError(None, f"{where}: {type(exc).__name__}: {exc}") from None
            _sleep(2 ** tries5 + _jitter())
            continue
        log.info("%s %s", where, resp.status)
        if resp.status < 400:
            return resp
        if resp.status in (401, 403):
            raise HttpError(resp.status, f"{where}: HTTP {resp.status}")
        if resp.status == 429:
            tries429 += 1
            if tries429 > 2:
                raise HttpError(429, f"{where}: rate limited")
            _sleep(60 - (time.time() % 60) + 2 + _jitter())
            continue
        if resp.status >= 500:
            tries5 += 1
            if tries5 >= 3:
                raise HttpError(resp.status, f"{where}: HTTP {resp.status}")
            _sleep(2 ** tries5 + _jitter())
            continue
        raise HttpError(resp.status, f"{where}: HTTP {resp.status}")
