# ruff: noqa: E501, B905
"""crypto-r09: load the files of the request cr_funding_minutes, only after its status is `approved`.

    python -I r09_load.py premiumIndexKlines | klines | bookTicker  [files2.csv]

Target <store>/ext/cr_funding_minutes. Checksum for every file; bars stay as published zips, best prices are
cut to the windows around the drawn stamps and the zip is never written. One refusal ends it for good.
"""
import datetime as dt
import fcntl
import hashlib
import importlib.util
import os
import sys
import urllib.error
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("r06_load", HERE / "r06_load.py")
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
REQUEST = HERE.parents[3] / "docs/research/center/data_requests/cr_funding_minutes.yaml"
STORE = Path(os.environ["QUANTDESK_STORE"])
ROOT, LISTS = STORE / "ext/cr_funding_minutes", STORE / "nl_results/center/crypto/r09"
RPS, THREADS = 8.0, 6
STOP_AT = dt.datetime(2027, 1, 1, 11, 30, tzinfo=dt.UTC)  # the head's word
BEFORE, AFTER = pd.Timedelta("65min"), pd.Timedelta("60min")


def key_of(symbol: str, kind: str, day: pd.Timestamp) -> str:
    assert symbol.isalnum() and symbol.isupper() and day < pd.Timestamp("2025-01-01")
    if kind == "bookTicker":
        return f"data/futures/um/daily/{kind}/{symbol}/{symbol}-{kind}-{day:%Y-%m-%d}.zip"
    return f"data/futures/um/daily/{kind}/{symbol}/1m/{symbol}-1m-{day:%Y-%m-%d}.zip"


def cut(body: bytes, symbol: str, stamps: pd.DataFrame) -> pd.DataFrame:
    """The best prices within the windows of this contract's drawn stamps."""
    mine = stamps[stamps.plain == symbol].stamp
    out = []
    for c in old.chunks(body, "bookTicker"):
        at = pd.to_datetime(c.transaction_time, unit="ms")
        keep = pd.Series(False, index=c.index)
        for s in mine:
            keep |= at.between(s - BEFORE, s + AFTER)
        out.append(c[keep])
    return pd.concat(out, ignore_index=True)


def main() -> None:
    kind = sys.argv[1]
    assert kind in ("premiumIndexKlines", "klines", "bookTicker")
    if yaml.safe_load(REQUEST.read_text())["status"] not in ("approved", "loaded"):
        raise SystemExit("the head has not approved the request: nothing is loaded")
    ROOT.mkdir(parents=True, exist_ok=True)
    f = pd.read_csv(LISTS / (sys.argv[2] if len(sys.argv) > 2 else "files.csv"), parse_dates=["day"])
    f = f[f.kind == kind]
    stamps = pd.read_csv(LISTS / "quote_stamps.csv", parse_dates=["stamp"])
    http, counts, n = old.Http(RPS), {}, 0

    def one(x) -> str:
        if (ROOT / "refused.txt").exists() or dt.datetime.now(dt.UTC) >= STOP_AT:
            raise old.Stop("refused earlier, or past 1 January 11:30 UTC")
        key = key_of(x.symbol, kind, x.day)
        if ledger.seen.get(key, {}).get("state") in ("done", "missing"):
            return "kept"
        old.room(ROOT)
        try:
            want = http.get(f"{old.BASE}/{key}.CHECKSUM").decode().split()[0].lower()
            body = http.get(f"{old.BASE}/{key}")
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
            ledger.add({"key": key, "state": "missing"})
            return "missing"
        if hashlib.sha256(body).hexdigest() != want:
            return "bad_checksum"
        if kind == "bookTicker":
            to = ROOT / "quotes" / f"{x.symbol}-{x.day:%Y-%m-%d}.parquet"
            to.parent.mkdir(parents=True, exist_ok=True)
            cut(body, x.symbol, stamps).to_parquet(to, index=False)
        else:
            to = ROOT / "raw" / key
            to.parent.mkdir(parents=True, exist_ok=True)
            to.with_suffix(".part").write_bytes(body)
            to.with_suffix(".part").replace(to)
        ledger.add({"key": key, "state": "done", "sha256": want, "bytes": len(body)})
        return "new"

    with open(ROOT / f"lock_{kind}", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        ledger = old.ca.Ledger(ROOT)
        try:
            with ThreadPoolExecutor(2 if kind == "bookTicker" else THREADS) as pool:
                for state in pool.map(one, list(f.itertuples())):
                    counts[state], n = counts.get(state, 0) + 1, n + 1
                    if n % 1000 == 0 or n == len(f):
                        print(n, "of", len(f), counts, flush=True)
        except old.Stop as e:
            if "HTTP " in str(e) or "no checksum" in str(e):
                (ROOT / "refused.txt").write_text(str(e) + "\n")
            raise


if __name__ == "__main__":
    main()
