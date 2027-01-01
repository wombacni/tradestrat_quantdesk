"""momentum-r12: one-minute bars of currencies, metals, oil and indices (request mo_minutes_ground).

HistData.com, one connection, years to 2021 only, instruments in an order drawn by lot. Goes on
where it stopped. The first 100 files came at ten seconds between requests; then one file came back
empty, and by the head's ruling the rest is asked for at twenty seconds, after an hour's rest. Any
refusal, empty or broken answer now ends the load for good: a mark is left, and the program does
not start again.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import random
import sys
import time
import zipfile
from datetime import UTC, datetime
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "events_flow"))
from r11_load import BASE, PAGE, STOP_CODES, form_fields

LAST_YEAR = 2021
PAUSE = 20.0
LIMIT_BYTES = 4_000_000_000
SEED = 20270101
MISSING = {("XAUGBP", y) for y in (2019, 2020, 2021)}  # 2019 came back empty, the rest not asked
# first year by the site's own list, read on 1 January 2027
FIRST = {
    2000: "USDCAD USDCHF AUDUSD",
    2002: "EURCHF EURGBP EURJPY EURAUD GBPCHF GBPJPY AUDJPY CHFJPY",
    2005: "NZDUSD",
    2006: "NZDJPY",
    2007: "EURCAD AUDCAD CADJPY GBPAUD AUDNZD GBPCAD",
    2008: "EURNZD NZDCAD SGDJPY USDHKD USDNOK AUDCHF NZDCHF EURSEK GBPNZD USDSEK CADCHF EURDKK "
    "EURNOK USDDKK USDSGD",
    2009: "XAUUSD XAUAUD XAUCHF XAUEUR XAGUSD XAUGBP",
    2010: "USDMXN GRXEUR USDTRY AUXAUD EURHUF EURPLN FRXEUR HKXHKD SPXUSD USDHUF USDPLN USDZAR "
    "ZARJPY BCOUSD ETXEUR EURCZK JPXJPY UDXUSD USDCZK WTIUSD EURTRY NSXUSD UKXGBP",
}
START = {name: year for year, names in FIRST.items() for name in names.split()}


def order() -> list[str]:
    names = sorted(START)
    random.Random(SEED).shuffle(names)
    return names


def check_year(year: int) -> None:
    if not 2000 <= year <= LAST_YEAR:
        raise SystemExit(f"year {year} is not open to this round")


def main() -> None:
    raw = Path(os.environ["QUANTDESK_STORE"]) / "ext" / "mo_minutes_ground" / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    log = raw.parent / "provenance.jsonl"
    ended = raw.parent / "ENDED.txt"
    if ended.exists():
        sys.exit(f"ended for good: {ended.read_text()}")
    session = requests.Session()
    last = 0.0

    def end(why: str) -> None:
        ended.write_text(f"{datetime.now(UTC).isoformat(timespec='seconds')} {why}\n")
        sys.exit(f"END: {why}")

    def ask(method: str, url: str, **kw) -> requests.Response:
        nonlocal last
        time.sleep(max(0.0, last + PAUSE - time.time()))
        answer = session.request(method, url, timeout=180, **kw)
        last = time.time()
        if answer.status_code in STOP_CODES or answer.status_code >= 400:
            end(f"{answer.status_code} at {url}")
        return answer

    for name in order():
        for year in range(START[name], LAST_YEAR + 1):
            check_year(year)
            target = raw / f"{name}_M1_{year}.zip"
            if target.exists() or (name, year) in MISSING:
                continue
            if sum(f.stat().st_size for f in raw.glob("*.zip")) > LIMIT_BYTES:
                sys.exit("END: 4 GB reached")
            url = f"{BASE}{PAGE}/{name.lower()}/{year}"
            fields = form_fields(ask("GET", url).text)
            if fields.get("fxpair") != name or fields.get("date") != str(year):
                end(f"no form, or the form of another file: {name} {year} {fields}")
            answer = ask("POST", f"{BASE}/get.php", data=fields, headers={"Referer": url})
            if not zipfile.is_zipfile(io.BytesIO(answer.content)):
                end(f"no zip for {name} {year}: {answer.content[:80]!r}")
            part = target.with_suffix(".part")
            part.write_bytes(answer.content)
            part.rename(target)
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
    print("complete")


if __name__ == "__main__":
    main()
