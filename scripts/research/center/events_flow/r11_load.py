"""events_flow-r11: one-minute currency bars from HistData.com (request ef_fx_minutes).

One connection, ten seconds between requests, years 2000 to 2021 only. Goes on where it stopped.
Any refusal, or a page without the download form, ends the run.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import requests

BASE = "https://www.histdata.com"
PAGE = "/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes"
LAST_YEAR = 2021
PAUSE = 10.0
LIMIT_BYTES = 3_000_000_000
STOP_CODES = {401, 403, 429, 451}


def check_year(year: int) -> None:
    if not 2000 <= year <= LAST_YEAR:
        raise SystemExit(f"year {year} is not open to this round")


def form_fields(page: str) -> dict[str, str]:
    """Hidden fields of the download form (token, date, month, platform, timeframe, pair)."""
    form = re.search(r'(?is)<form[^>]*id="file_down".*?</form>', page)
    if not form:
        return {}
    tags = re.findall(r"(?is)<input[^>]*>", form.group(0))
    out = {}
    for tag in tags:
        name = re.search(r'name="([^"]*)"', tag)
        value = re.search(r'value="([^"]*)"', tag)
        if name and value:
            out[name.group(1)] = value.group(1)
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("pairs", nargs="+")
    parser.add_argument("--first", type=int, default=2000)
    parser.add_argument("--last", type=int, default=LAST_YEAR)
    args = parser.parse_args()
    check_year(args.first)
    check_year(args.last)
    raw = Path(os.environ["QUANTDESK_STORE"]) / "ext" / "ef_fx_minutes" / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    log = raw.parent / "provenance.jsonl"
    session = requests.Session()
    last = 0.0

    def ask(method: str, url: str, **kw) -> requests.Response:
        nonlocal last
        time.sleep(max(0.0, last + PAUSE - time.time()))
        answer = session.request(method, url, timeout=180, **kw)
        last = time.time()
        if answer.status_code in STOP_CODES or answer.status_code >= 400:
            sys.exit(f"END: {answer.status_code} at {url}")
        return answer

    for pair in args.pairs:
        for year in range(args.first, args.last + 1):
            target = raw / f"{pair}_M1_{year}.zip"
            if target.exists():
                continue
            if sum(f.stat().st_size for f in raw.glob("*.zip")) > LIMIT_BYTES:
                sys.exit("END: 3 GB reached")
            url = f"{BASE}{PAGE}/{pair.lower()}/{year}"
            fields = form_fields(ask("GET", url).text)
            if fields.get("fxpair") != pair or fields.get("date") != str(year):
                print(f"no form for {pair} {year}: {sorted(fields)}", flush=True)
                if fields:
                    sys.exit("END: the form names another file")
                sys.exit("END: page without form")
            answer = ask("POST", f"{BASE}/get.php", data=fields, headers={"Referer": url})
            if answer.content[:2] != b"PK":
                sys.exit(f"END: no zip for {pair} {year}: {answer.content[:80]!r}")
            target.write_bytes(answer.content)
            row = {
                "file": target.name,
                "url": url,
                "bytes": len(answer.content),
                "sha256": hashlib.sha256(answer.content).hexdigest(),
                "fetched": datetime.now(UTC).isoformat(timespec="seconds"),
            }
            with log.open("a") as out:
                out.write(json.dumps(row) + "\n")
            print(row["fetched"], target.name, row["bytes"], flush=True)


if __name__ == "__main__":
    main()
