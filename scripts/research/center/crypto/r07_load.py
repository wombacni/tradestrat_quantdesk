"""crypto-r07: load the drawn files of USDC contracts, 2024 only, with the loader of round 6.

    python -I r07_load.py test      20 coin-days with best prices and trades
    python -I r07_load.py trades    the 913 trade files; refuses until --test-passed is given
    python -I r07_load.py funding   monthly funding rates of 2024, one table

Request: docs/research/center/data_requests/cr_usdc_trades.yaml. Target: <store>/ext/cr_usdc_trades.
Checksum, reduced table, read back, own zip deleted; one connection; a refusal ends it for good.
"""

import datetime as dt
import fcntl
import importlib.util
import io
import os
import sys
import urllib.error
import zipfile
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("r06_load", HERE / "r06_load.py")
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
NOTES = HERE.parents[3] / "docs/research/center/departments/crypto/notes"
ROOT = Path(os.environ["QUANTDESK_STORE"]) / "ext/cr_usdc_trades"


def guard() -> None:
    if (ROOT / "refused.txt").exists():
        raise old.Stop("the server refused an earlier run: not tried again")
    if dt.datetime.now(dt.UTC) >= old.PAUSE_FROM:
        raise old.Stop("paused from 1 January noon UTC")
    old.room(ROOT)


def files(part: pd.DataFrame, http, ledger) -> None:
    counts, bad = {}, 0
    for n, x in enumerate(part.itertuples(), 1):
        guard()
        assert str(x.day).startswith("2024-")
        key = old.key_of(x.symbol, x.kind, str(x.day))
        state = old.load_one(ROOT, key, str(x.day), x.kind, http, ledger)
        counts[state] = counts.get(state, 0) + 1
        bad = bad + 1 if state in ("failed", "bad_checksum") else 0
        if bad >= 3:
            raise old.Stop("three files in a row failed: look before going on")
        if n % 50 == 0 or n == len(part):
            print(n, "of", len(part), counts, flush=True)


def funding(http, ledger) -> None:
    out, missing = [], []
    for x in pd.read_csv(NOTES / "crypto-r07_usdc_contracts.csv").itertuples():
        first, last = max(x.first_month, "2024-01"), min(x.last_month, "2024-12")
        months = pd.period_range(first, last, freq="M")
        for m in months:
            guard()
            key = f"data/futures/um/monthly/fundingRate/{x.symbol}/{x.symbol}-fundingRate-{m}.zip"
            try:
                want = http.get(f"{old.BASE}/{key}.CHECKSUM").decode().split()[0].lower()
                body = http.get(f"{old.BASE}/{key}")
            except urllib.error.HTTPError as e:
                if e.code != 404:
                    raise
                missing.append(f"{x.symbol} {m}")
                continue
            if old.hashlib.sha256(body).hexdigest() != want:
                raise old.Stop(f"checksum of {key}")
            with zipfile.ZipFile(io.BytesIO(body)) as z:
                t = pd.read_csv(z.open(z.namelist()[0]))
            out.append(t.assign(symbol=x.symbol))
            ledger.add({"key": key, "sha256": want, "state": "done"})
    t = pd.concat(out)
    t.to_parquet(ROOT / "funding_2024.parquet", index=False)
    print(len(t), "rows", t.symbol.nunique(), "contracts", list(t.columns), "missing", missing)


def main() -> None:
    step = sys.argv[1]
    if step == "trades" and "--test-passed" not in sys.argv:
        raise SystemExit("the 913 files only after the test of the rebuilt price has passed")
    ROOT.mkdir(parents=True, exist_ok=True)
    guard()
    http = old.Http(old.RPS)
    draw = pd.read_csv(NOTES / "crypto-r07_draw.csv", dtype={"day": str})
    with open(ROOT / "lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        ledger = old.ca.Ledger(ROOT)
        try:
            if step == "funding":
                funding(http, ledger)
            else:
                files(draw[draw.use.eq("trades") == (step == "trades")], http, ledger)
        except old.Stop as e:
            if "HTTP " in str(e) or "no checksum" in str(e):
                (ROOT / "refused.txt").write_text(str(e) + "\n")
            raise


if __name__ == "__main__":
    main()
