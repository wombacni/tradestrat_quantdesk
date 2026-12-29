"""Part A of the request `ca_nonstock_perps`: two-hour bars of the operator xyz on Hyperliquid.

    python r03_bars.py load [--only NAME] [--missing]
    python r03_bars.py check

The bars lie in the locked years. Nothing here prints, plots or summarises a price: the output is
names, times, numbers of trades, dollar volume and counts of price faults. A second `load` only adds
later bars; an older bar that comes back different is named by time, and the stored one stays.
"""

import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
STORE = Path(os.environ["QUANTDESK_STORE"]) / "ext" / "ca_nonstock_perps"
BARS = STORE / "bars_2h"
MARKETS = ROOT / "docs/research/center/departments/cross_asset/notes/cross_asset-r03_markets.csv"
URL = "https://api.hyperliquid.xyz/info"
STEP = pd.Timedelta(hours=2)
FROM = int(datetime(2025, 10, 13, tzinfo=UTC).timestamp() * 1000)
# One request weighs 20 plus 1 per 60 bars, at most about 104 of 1,200 a minute.
PAUSE = 8.0  # seconds, so at most about 780 a minute
PRICES = ["open", "high", "low", "close"]


def markets():
    with MARKETS.open() as f:
        return {r["market"]: r for r in csv.DictReader(f) if r["venue"] == "hl:xyz"}


def path_of(name):
    return BARS / (name.replace(":", "_") + ".parquet")


class Refused(Exception):
    pass


def ask(name):
    """One request. A 403, or a 429 twice, ends the run."""
    body = {"type": "candleSnapshot", "req": {"coin": name, "interval": "2h", "startTime": FROM,
                                             "endTime": int(time.time() * 1000)}}
    headers = {"Content-Type": "application/json", "User-Agent": "research-script/1.0"}
    limited = 0
    while True:
        request = urllib.request.Request(URL, json.dumps(body).encode(), headers)
        try:
            with urllib.request.urlopen(request, timeout=120) as a:
                return a.read()
        except urllib.error.HTTPError as e:
            if e.code == 403:
                raise Refused("403") from None
            if e.code != 429:
                raise
            limited += 1
            if limited == 2:
                raise Refused("429 twice") from None
            print("429, waiting 90 s", flush=True)
            time.sleep(90)


def table(raw, asked):
    rows = json.loads(raw)
    if not isinstance(rows, list):
        raise ValueError("answer is not a list")
    d = pd.DataFrame(rows, columns=["t", "T", "o", "h", "l", "c", "v", "n"])
    d = d[d["T"] < asked.timestamp() * 1000]  # the unfinished bar is dropped
    out = pd.DataFrame({
        "start": pd.to_datetime(d.t.astype("int64"), unit="ms", utc=True),
        "end": pd.to_datetime(d["T"].astype("int64"), unit="ms", utc=True),
    })
    for new, old in zip(PRICES + ["volume"], ["o", "h", "l", "c", "v"], strict=True):
        out[new] = d[old].astype(float)
    out["trades"] = d.n.astype("int64")
    return out.sort_values("start").reset_index(drop=True)


def merge(old, new, name):
    """Old rows stay as they are; later bars are added; differences are named by time."""
    both = old.merge(new, on="start", suffixes=("", "_new"))
    cols = ["end", *PRICES, "volume", "trades"]
    differs = pd.Series(False, index=both.index)
    for c in cols:
        differs |= both[c] != both[c + "_new"]
    for t in both.start[differs]:
        print("CHANGED", name, t, flush=True)
    earlier = new[(new.start <= old.start.max()) & ~new.start.isin(old.start)]
    for t in earlier.start:
        print("NEW OLDER BAR, not added", name, t, flush=True)
    later = new[new.start > old.start.max()]
    return pd.concat([old, later], ignore_index=True), int(differs.sum()), len(earlier)


def note(line):
    with (STORE / "provenance.jsonl").open("a") as f:
        f.write(json.dumps(line) + "\n")


def beat(what):
    a = subprocess.run([sys.executable, str(ROOT / "scripts/research_center.py"), "beat",
                        "cross_asset/data", what], capture_output=True, text=True, cwd=ROOT)
    return "SAVE" in a.stdout


def load(only, missing):
    BARS.mkdir(parents=True, exist_ok=True)
    names = [only] if only else list(markets())
    if missing:
        names = [n for n in names if not path_of(n).exists()]
    through = 0
    for i, name in enumerate(names):
        asked = datetime.now(UTC)
        stamp = asked.isoformat(timespec="seconds")
        try:
            raw = ask(name)
            through += len(raw)
            new = table(raw, asked)
        except Refused as e:
            note({"name": name, "asked": stamp, "error": str(e)})
            print("REFUSED", e, "at", name, "- stopped")
            sys.exit(2)
        except (urllib.error.URLError, ConnectionError, TimeoutError, ValueError) as e:
            code = getattr(e, "code", type(e).__name__)
            note({"name": name, "asked": stamp, "error": str(code)})
            print("NO ANSWER", name, code, flush=True)
            time.sleep(PAUSE)
            continue
        path = path_of(name)
        changed = older = 0
        if not len(new):
            note({"name": name, "asked": stamp, "rows": 0, "answered": 0})
            print(i + 1, len(names), name, "no bars", flush=True)
        else:
            if path.exists():
                out, changed, older = merge(pd.read_parquet(path), new, name)
            else:
                out = new
            tmp = path.with_suffix(".tmp")
            out.to_parquet(tmp, index=False)
            tmp.replace(path)
            note({"name": name, "asked": stamp, "rows": len(out), "answered": len(new),
                  "changed": changed, "older_not_added": older,
                  "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
            print(i + 1, len(names), name, len(out), "oldest", out.start.min(), "newest",
                  out.start.max(), "trades", int(out.trades.sum()), flush=True)
        if not only:
            if (i + 1) % 20 == 0 and beat(f"bars A {i + 1}/{len(names)}"):
                print("SAVE: stopped after", name)
                break
            time.sleep(PAUSE)
    print("MB through", round(through / 1e6, 1))


def check():
    info = markets()
    have = {n: pd.read_parquet(path_of(n)) for n in info if path_of(n).exists()}
    ended = {n for n, r in info.items() if r["delisted_today"] == "True"}
    print("names listed", len(info), "of them ended", len(ended))
    print("names with bars", len(have), "ended with bars", len(ended & set(have)))
    print("without bars", sorted(set(info) - set(have)))
    every = pd.concat([d.assign(name=n) for n, d in have.items()], ignore_index=True)
    print("bars", len(every), "duplicates", int(every.duplicated(["name", "start"]).sum()))
    print("oldest", every.start.min(), "newest", every.start.max())
    off = (every.start != every.start.dt.floor("2h")).sum()
    length = (every.end - every.start != STEP - pd.Timedelta(milliseconds=1)).sum()
    print("off the two-hour grid", int(off), "wrong length", int(length))
    quiet = every.trades == 0
    print("bars with zero trades", int(quiet.sum()), "in names", every.name[quiet].nunique(),
          "; of them with volume", int((quiet & (every.volume > 0)).sum()),
          "; trades but no volume", int(((every.trades > 0) & (every.volume <= 0)).sum()))
    p = every[PRICES]
    counts = {
        "high below low": every.high < every.low,
        "zero or negative price": (p <= 0).any(axis=1),
        "missing price": p.isna().any(axis=1),
        "close outside high-low": (every.close > every.high) | (every.close < every.low),
        "open outside high-low": (every.open > every.high) | (every.open < every.low),
        "high over 3x low within a bar": every.high > 3 * every.low,
        "quiet bar with high above low": quiet & (every.high > every.low),
        "negative volume or trades": (every.volume < 0) | (every.trades < 0),
    }
    for what, mask in counts.items():
        print(what, int(mask.sum()), "names", every.name[mask].nunique())
    before = every.groupby("name").close.shift()
    jump = (every.close > 3 * before) | (every.close < before / 3)
    print("close to close beyond threefold", int(jump.sum()), "names", every.name[jump].nunique())

    holes, inner, stale = [], 0, 0
    print("-- name | ended | bars | first bar | last bar | last bar with a trade | first midnight")
    for n, d in sorted(have.items()):
        traded = d.start[d.trades > 0]
        print(n, "ended" if n in ended else "live", len(d), d.start.min(), d.start.max(),
              traded.max() if len(traded) else "never", info[n]["first_midnight"] or "-")
        gap = d.start.diff()
        inner += int((gap[gap > STEP] / STEP - 1).sum())
        for i in gap.index[gap - STEP > pd.Timedelta(hours=12)]:
            holes.append((n, "no bars", d.start[i - 1] + STEP, d.start[i]))
        # runs of bars without a trade longer than 12 hours, which also stand for a stop
        q = d.trades == 0
        for _, run in d[q].groupby((~q).cumsum()[q]):
            if len(run) * STEP > pd.Timedelta(hours=12):
                stale += 1
                holes.append((n, "no trades", run.start.iloc[0], run.end.iloc[-1].ceil("s")))
    print("bars missing inside spans", inner, "; quiet runs over 12 h", stale)
    print("-- stops over 12 hours: name, kind, from, to")
    for h in holes:
        print(*h, sep=" | ")

    midnight = {n: info[n]["first_midnight"] for n in have if info[n]["first_midnight"]}
    cap = every.start.min().normalize() + pd.Timedelta(days=1)
    late = [(n, m, str(have[n].start.min())) for n, m in midnight.items()
            if have[n].start.min() > pd.Timestamp(m, tz="UTC")]
    print("first bar later than first midnight held:", len(late), "cut by the 5,000 limit:",
          sum(pd.Timestamp(m, tz="UTC") <= cap for _, m, _ in late))
    for row in late:
        if pd.Timestamp(row[1], tz="UTC") > cap:
            print("  late", *row)
    print("never held at a midnight, with bars:", sum(not info[n]["first_midnight"] for n in have))
    print("-- ended names: last midnight held, last traded bar, bars after that midnight + 1 day")
    for n in sorted(ended & set(have)):
        d, last = have[n], info[n]["last_midnight"]
        if not last:
            print(n, "never held", len(d), "bars", int((d.trades > 0).sum()), "with trades")
            continue
        after = d[d.start >= pd.Timestamp(last, tz="UTC") + pd.Timedelta(days=1)]
        print(n, last, d.start[d.trades > 0].max(), "after:", len(after), "of them traded:",
              int((after.trades > 0).sum()))
    size = sum(f.stat().st_size for f in BARS.glob("*.parquet"))
    dollars = (every.volume * every[PRICES].mean(axis=1)).sum()
    print("files", len(have), "MB", round(size / 1e6, 1), "trades", int(every.trades.sum()),
          "dollar volume (bn, approximate)", round(dollars / 1e9, 1))


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("what", choices=["load", "check"])
    a.add_argument("--only")
    a.add_argument("--missing", action="store_true")
    args = a.parse_args()
    if args.what == "load":
        load(args.only, args.missing)
    else:
        check()
