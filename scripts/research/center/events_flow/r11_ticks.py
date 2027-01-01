"""events_flow-r11: the spread of USDJPY at 3:00 and 9:55 Tokyo time from twelve months of ticks.

    python r11_ticks.py load      only when the request ef_fx_ticks_spread is approved
    python r11_ticks.py spread    ask less bid, no move and no return

Same site, same manners as r11_load.py: one connection, ten seconds between requests, any refusal
ends the run.
"""

from __future__ import annotations

import hashlib
import io
import json
import re
import sys
import time
import zipfile
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import yaml

sys.path.insert(0, str(Path(__file__).parent))
from r11_bars import FOLDER, bars, price_at
from r11_calendar import calendar
from r11_load import BASE, PAUSE, form_fields

ROOT = Path(__file__).resolve().parents[4]
REQUEST = ROOT / "docs/research/center/data_requests/ef_fx_ticks_spread.yaml"
RAW = FOLDER.parent / "ef_fx_ticks_spread" / "raw"
PAGE = "/download-free-forex-historical-data/?/ascii/tick-data-quotes/usdjpy"
LIMIT = 450_000_000  # the head allows 0.5 GB


def months() -> list[str]:
    return re.findall(r"\b20[12]\d-[01]\d\b", yaml.safe_load(REQUEST.read_text())["steps"])


def load() -> None:
    if yaml.safe_load(REQUEST.read_text())["status"] not in ("approved", "loaded"):
        sys.exit("the request is not approved: nothing is asked for")
    RAW.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    for month in months():
        target = RAW / f"USDJPY_T_{month}.zip"
        if target.exists():
            continue
        if sum(f.stat().st_size for f in RAW.glob("*.zip")) > LIMIT:
            sys.exit("END: 0.45 GB reached")
        year, number = month.split("-")
        url = f"{BASE}{PAGE}/{year}/{int(number)}"
        time.sleep(PAUSE)
        page = session.get(url, timeout=180)
        fields = form_fields(page.text)
        if page.status_code >= 400 or fields.get("datemonth") != year + number:
            sys.exit(f"END: {page.status_code}, no form for {month}")
        time.sleep(PAUSE)
        got = session.post(f"{BASE}/get.php", data=fields, headers={"Referer": url}, timeout=600)
        if got.status_code >= 400 or got.content[:2] != b"PK":
            sys.exit(f"END: {got.status_code}, no zip for {month}")
        target.write_bytes(got.content)
        row = {
            "file": target.name,
            "url": url,
            "bytes": len(got.content),
            "sha256": hashlib.sha256(got.content).hexdigest(),
            "fetched": datetime.now(UTC).isoformat(timespec="seconds"),
        }
        with (RAW.parent / "provenance.jsonl").open("a") as out:
            out.write(json.dumps(row) + "\n")
        print(row["fetched"], target.name, row["bytes"], flush=True)


def ticks(month: str) -> pd.DataFrame:
    """Bid and ask by Tokyo time; same clock as the minute bars, which `clock_gap` checks."""
    with zipfile.ZipFile(RAW / f"USDJPY_T_{month}.zip") as z:
        data = z.read(next(n for n in z.namelist() if n.lower().endswith(".csv")))
    return parse(data)


def parse(data: bytes) -> pd.DataFrame:
    table = pd.read_csv(
        io.BytesIO(data), header=None, names=["t", "bid", "ask", "v"], dtype={0: str}
    )
    stamp = pd.DatetimeIndex(pd.to_datetime(table.t, format="%Y%m%d %H%M%S%f"))
    late = stamp.year >= 2019
    ny = stamp.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT")
    london = (stamp + pd.Timedelta("5h")).tz_localize(
        "Europe/London", ambiguous="NaT", nonexistent="NaT"
    )
    utc = ny.tz_convert("UTC").tz_localize(None)
    utc = utc.where(~late, london.tz_convert("UTC").tz_localize(None))
    table.index = utc + pd.Timedelta("9h")
    return table.loc[table.index.notna(), ["bid", "ask"]].sort_index()


def clock_gap(table: pd.DataFrame, closes: pd.Series) -> float:
    """Middle gap between the last bid of a minute and the minute bar, in bp."""
    minutes = closes[table.index[0] : table.index[-1]].index[::97]
    mine = price_at(table.bid, minutes, "1min")
    return float(np.nanmedian(np.abs(1e4 * np.log(mine / price_at(closes, minutes, "1min")))))


def spreads(table: pd.DataFrame, cal: pd.DataFrame) -> pd.DataFrame:
    """Middle spread (bp) of the quotes in the minute before 3:00 and before 9:55, day by day."""
    rows = []
    for day in cal.index[cal.index.day_of_week > 0]:
        row = {"day": day, "pay": bool(cal.pay[day])}
        for name, end in (("3:00", "3h"), ("9:55", "9h55min")):
            stop = day + pd.Timedelta(end)
            part = table[stop - pd.Timedelta("1min") : stop]
            row[name] = float((1e4 * np.log(part.ask / part.bid)).median()) if len(part) else np.nan
        rows.append(row)
    return pd.DataFrame(rows).set_index("day")


def table_of(whole: pd.DataFrame, by: list) -> pd.DataFrame:
    """Days, middle and 90 of 100 of the spread at both minutes."""
    group = whole.groupby(by)
    out = {"days": group.size()}
    for name in ("3:00", "9:55"):
        out[f"{name} middle"] = group[name].median()
        out[f"{name} 90 of 100"] = group[name].quantile(0.9)
        out[f"{name} largest"] = group[name].max()
    return pd.DataFrame(out).round(2)


def spread() -> None:
    parts = []
    for month in months():
        start = pd.Timestamp(month + "-01")
        cal = calendar(start.year, start.year)
        cal = cal[cal.index.month == start.month]
        table = ticks(month)
        gap = clock_gap(table, bars("USDJPY", start.year, start.year))
        one = spreads(table, cal)
        bad = float((table.ask <= table.bid).mean())
        print(f"{month}: gap to the minute bars {gap:.2f}, ask not above bid {100 * bad:.2f}%")
        parts.append(one)
    whole = pd.concat(parts)
    whole["kind"] = np.where(whole.pay, "payment", "other")
    print("\nask less bid, bp, the day's middle quote of the minute before; Tuesday to Friday")
    print(table_of(whole, ["kind"]).to_string())
    print(table_of(whole, [whole.index.year, "kind"]).to_string())
    span = pd.Series(
        np.where(whole.index.year >= 2014, "2014 to 2021", "2010 to 2013"), whole.index
    )
    print(table_of(whole, [span, "kind"]).to_string())
    print("days without a quote:", whole[["3:00", "9:55"]].isna().sum().to_dict())


if __name__ == "__main__":
    {"load": load, "spread": spread}[sys.argv[1]]()
