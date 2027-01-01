# ruff: noqa: E501
"""crypto-r11: load the one-minute bars of the request cr_weekend_twins. One connection, one refusal ends it for good.

    python -I r11_load.py            can be stopped and started again at any point
"""
import datetime as dt
import fcntl
import hashlib
import importlib.util
import os
import re
import urllib.error
from pathlib import Path

import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("r06_load", HERE / "r06_load.py")
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
REQUEST = HERE.parents[3] / "docs/research/center/data_requests/cr_weekend_twins.yaml"
ROOT = Path(os.environ["QUANTDESK_STORE"]) / "ext/cr_weekend_twins"
STOP_AT = dt.datetime(2027, 1, 1, 11, 30, tzinfo=dt.UTC)  # the head's word
MOST_BYTES = 2_000_000_000
# first and last month of the public listing (1 January 2027), cut at 2024-12; the bill's own pairs come first
PAIRS = {
    "PAXGUSDT": ("2020-08", "2024-12"), "EURUSDT": ("2020-01", "2024-12"), "GBPUSDT": ("2020-07", "2023-12"),
    "AUDUSDT": ("2020-08", "2023-06"), "USDTTRY": ("2020-01", "2024-12"), "USDTBRL": ("2020-10", "2024-12"),
    "USDTZAR": ("2020-03", "2024-12"), "USDTPLN": ("2023-04", "2024-12"), "USDTRON": ("2023-04", "2024-12"),
    "USDTMXN": ("2024-04", "2024-12"), "USDTCZK": ("2024-04", "2024-12"), "USDTCOP": ("2024-06", "2024-12"),
    "USDCUSDT": ("2020-01", "2024-12"), "BUSDUSDT": ("2020-01", "2023-12"), "USDTDAI": ("2020-08", "2024-12"),
    "USDTARS": ("2023-04", "2024-12"), "USDTUAH": ("2020-06", "2024-12"), "USDTRUB": ("2020-01", "2024-01"),
    "USDTNGN": ("2020-09", "2024-03"), "USDTIDRT": ("2020-04", "2024-11"), "USDTBIDR": ("2020-06", "2024-05"),
    "USDTBKRW": ("2020-08", "2021-02"), "USDTBVND": ("2020-12", "2021-11"),
    "EURBUSD": ("2020-01", "2023-12"), "GBPBUSD": ("2020-06", "2023-11"), "AUDBUSD": ("2020-07", "2023-06"),
    "BUSDTRY": ("2020-01", "2023-12"), "BUSDBRL": ("2020-11", "2023-12"), "BUSDZAR": ("2020-03", "2023-11"),
    "PAXGBUSD": ("2020-08", "2023-11"),
}


def keys():
    for pair, (a, b) in PAIRS.items():
        for m in pd.period_range(a, b, freq="M"):
            assert re.fullmatch(r"[A-Z]+", pair) and m < pd.Period("2025-01")
            yield f"data/spot/monthly/klines/{pair}/1m/{pair}-1m-{m}.zip"


def main() -> None:
    if yaml.safe_load(REQUEST.read_text())["status"] not in ("approved", "loaded"):
        raise SystemExit("the head has not approved the request: nothing is loaded")
    ROOT.mkdir(parents=True, exist_ok=True)
    http, counts, todo = old.Http(old.RPS), {}, list(keys())
    with open(ROOT / "lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        ledger = old.ca.Ledger(ROOT)
        got = sum(r.get("bytes", 0) for r in ledger.seen.values())
        try:
            for n, key in enumerate(todo, 1):
                if (ROOT / "refused.txt").exists() or dt.datetime.now(dt.UTC) >= STOP_AT or got > MOST_BYTES:
                    raise old.Stop("refused earlier, past 1 January 11:30 UTC, or over 2 GB")
                state = "kept"
                if ledger.seen.get(key, {}).get("state") not in ("done", "missing"):
                    old.room(ROOT)
                    try:
                        want = http.get(f"{old.BASE}/{key}.CHECKSUM").decode().split()[0].lower()
                        body = http.get(f"{old.BASE}/{key}")
                        if hashlib.sha256(body).hexdigest() != want:
                            state = "bad_checksum"
                        else:
                            to = ROOT / "raw" / key
                            to.parent.mkdir(parents=True, exist_ok=True)
                            to.with_suffix(".part").write_bytes(body)
                            to.with_suffix(".part").replace(to)
                            ledger.add({"key": key, "state": "done", "sha256": want, "bytes": len(body)})
                            got, state = got + len(body), "new"
                    except urllib.error.HTTPError as e:
                        if e.code != 404:
                            raise
                        ledger.add({"key": key, "state": "missing"})
                        state = "missing"
                counts[state] = counts.get(state, 0) + 1
                if n % 100 == 0 or n == len(todo):
                    print(f"{dt.datetime.now(dt.UTC):%H:%M:%S}", n, "of", len(todo), counts, f"{got / 1e9:.2f} GB", key[-26:], flush=True)
        except old.Stop as e:
            if "HTTP " in str(e) or "no checksum" in str(e):
                (ROOT / "refused.txt").write_text(str(e) + "\n")
            raise


if __name__ == "__main__":
    main()
