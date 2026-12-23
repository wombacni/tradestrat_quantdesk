"""Buy and download the Databento batch files behind ``quantdesk/minute_store.py``.

    export DATABENTO_KEY=...                                    # never in a file of this repository
    python scripts/data/databento_pull.py cost                  # price only, nothing is ordered
    python scripts/data/databento_pull.py submit --max-usd 100  # ORDERS and costs credit
    python scripts/data/databento_pull.py fetch                 # waits for the jobs, downloads

This is the pull of 23 Dec 2026 (98.07 USD of Databento credit): 1-minute bars and the
``statistics`` schema (auction prices) from 1 May 2018 to 22 Dec 2026, for SPY, QQQ, IWM and DIA
from NYSE Arca and for the Nasdaq-100 members since May 2018 plus seven old symbols from Nasdaq.
``submit`` writes the job ids to ``$QUANTDESK_STORE/ext/databento/raw/jobs.json``; it refuses to
order again while that file exists. ``fetch`` skips files that are already complete. The next step
is ``databento_prepare.py``. The licence is internal use: neither the raw nor the prepared files
may enter git."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from quantdesk import store as store_mod  # noqa: E402
from quantdesk.feeds.http import redact  # noqa: E402

API = "https://hist.databento.com/v0/"
START, END = "2018-05-01", "2026-12-23"  # END is exclusive
FUNDS = ["SPY", "QQQ", "IWM", "DIA"]
OLD_SYMBOLS = ["FB", "CTRP", "FI", "WLTW", "SYMC", "NLOK", "BHGE"]


def auth() -> tuple[str, str]:
    key = os.environ.get("DATABENTO_KEY", "")
    if not key:
        raise SystemExit("set the environment variable DATABENTO_KEY")
    return key, ""


def call(method: str, endpoint: str, **params):
    kw = {"data": params} if method == "POST" else {"params": params}
    r = requests.request(method, API + endpoint, auth=auth(), timeout=300, **kw)
    if r.status_code != 200:
        raise SystemExit(redact(f"{endpoint}: HTTP {r.status_code} {r.text[:400]}"))
    return r.json()


def jobs() -> list[tuple[str, str, list[str], str]]:
    m = pd.read_csv(store_mod.meta_dir() / "ndx100_membership.csv", keep_default_na=False)
    ndx = sorted(set(m.loc[(m["end"] == "") | (m["end"] >= START), "ticker"]) | set(OLD_SYMBOLS))
    return [
        ("ndx_1m", "XNAS.ITCH", ndx, "ohlcv-1m"),
        ("ndx_stat", "XNAS.ITCH", ndx, "statistics"),
        ("etf_1m", "ARCX.PILLAR", FUNDS, "ohlcv-1m"),
        ("etf_stat", "ARCX.PILLAR", FUNDS, "statistics"),
    ]


def query(dataset: str, symbols: list[str], schema: str) -> dict:
    return {
        "dataset": dataset,
        "symbols": ",".join(symbols),
        "schema": schema,
        "start": START,
        "end": END,
        "stype_in": "raw_symbol",
    }


def cost() -> float:
    total = 0.0
    for name, ds, sy, sc in jobs():
        usd = float(call("POST", "metadata.get_cost", **query(ds, sy, sc)))
        total += usd
        print(f"{name}: {len(sy)} symbols, {usd:.2f} USD")
    print(f"total {total:.2f} USD")
    return total


def submit(raw: Path, max_usd: float) -> None:
    f = raw / "jobs.json"
    if f.exists():
        raise SystemExit(f"{f} exists: already ordered")
    if cost() > max_usd:
        raise SystemExit("over the limit, nothing ordered")
    raw.mkdir(parents=True, exist_ok=True)
    out = {}
    for name, ds, sy, sc in jobs():
        j = call(
            "POST",
            "batch.submit_job",
            **query(ds, sy, sc),
            encoding="csv",
            compression="zstd",
            pretty_px="true",
            pretty_ts="true",
            map_symbols="true",
            split_symbols="true",
            split_duration="none",
            delivery="download",
        )
        out[name] = {
            k: j.get(k) for k in ("id", "state", "cost_usd", "record_count", "ts_received")
        }
        f.write_text(json.dumps(out, indent=1))  # after every job: an id must not get lost
        print(name, out[name])


def download(url: str, path: Path, size: int) -> None:
    if path.exists() and path.stat().st_size == size:
        return
    part = path.with_name(path.name + ".part")
    for attempt in range(5):
        try:
            with requests.get(url, auth=auth(), stream=True, timeout=300) as r:
                r.raise_for_status()
                with open(part, "wb") as o:
                    for chunk in r.iter_content(1 << 20):
                        o.write(chunk)
            os.replace(part, path)
            return
        except requests.RequestException as e:
            print(path.name, "retry", attempt + 1, type(e).__name__, flush=True)
            time.sleep(10)
    raise SystemExit(f"{path.name}: download failed five times")


def fetch(raw: Path, hours: float) -> None:
    todo = json.loads((raw / "jobs.json").read_text())
    until = time.time() + hours * 3600
    while todo:
        state = {
            j["id"]: j["state"]
            for j in call("GET", "batch.list_jobs", states="queued,processing,done,expired")
        }
        for name, meta in list(todo.items()):
            if state.get(meta["id"]) != "done":
                print(name, state.get(meta["id"], "not listed"), flush=True)
                continue
            d = raw / name
            d.mkdir(exist_ok=True)
            for f in call("GET", "batch.list_files", job_id=meta["id"]):
                download(f["urls"]["https"], d / f["filename"], f["size"])
            print(name, "DONE", flush=True)
            del todo[name]
        if todo:
            if time.time() > until:
                raise SystemExit(f"still waiting for {', '.join(todo)}")
            time.sleep(60)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("step", choices=["cost", "submit", "fetch"])
    ap.add_argument(
        "--max-usd", type=float, default=0.0, help="submit orders nothing above this price"
    )
    ap.add_argument("--hours", type=float, default=6.0, help="how long fetch waits")
    a = ap.parse_args()
    raw = store_mod.root() / "ext" / "databento" / "raw"
    if a.step == "cost":
        cost()
    elif a.step == "submit":
        submit(raw, a.max_usd)
    else:
        fetch(raw, a.hours)


if __name__ == "__main__":
    main()
