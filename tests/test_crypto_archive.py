"""scripts/data/crypto_archive.py on made-up files: checksum, resume, dating, renames, the dead."""

from __future__ import annotations

import csv
import gzip
import hashlib
import importlib.util
import io
import urllib.parse
import zipfile
from pathlib import Path

import pandas as pd
import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "data" / "crypto_archive.py"
SPEC = importlib.util.spec_from_file_location("crypto_archive", SCRIPT)
ca = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ca)
CFG = ca.load_config()
BASE = CFG["base_url"]
HEADER = "open_time,open,high,low,close,volume,close_time,quote_volume,count,tbv,tbqv,ignore"


def stamp(day: str, unit: int = 1000) -> int:
    return int(pd.Timestamp(day).timestamp()) * unit


def zipped(text: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("x.csv", text)
    return buf.getvalue()


def klines(days, unit: int = 1000, header: bool = False, trades=None) -> bytes:
    rows = [HEADER] if header else []
    for i, d in enumerate(days):
        n = 5 if trades is None else trades[i]
        rows.append(f"{stamp(d, unit)},1,2,0.5,1.5,10,{stamp(d, unit) + 1},15,{n},4,6,0")
    return zipped("\n".join(rows) + "\n")


class Server:
    def __init__(self, files: dict[str, bytes]):
        self.files, self.calls = files, []
        self.sums = {k: hashlib.sha256(v).hexdigest() for k, v in files.items()}

    def get(self, url: str) -> bytes:
        self.calls.append(url)
        key = urllib.parse.unquote(url.removeprefix(BASE + "/"))
        if key.endswith(".CHECKSUM"):
            return f"{self.sums[key[:-9]]}  {Path(key[:-9]).name}\n".encode()
        return self.files[key]


def key_of(symbol: str, month: str) -> str:
    return f"data/spot/monthly/klines/{symbol}/1d/{symbol}-1d-{month}.zip"


def plan(root: Path, files: dict[str, bytes]) -> None:
    (root / "plan").mkdir(parents=True, exist_ok=True)
    fields = ["tier", "market", "kind", "interval", "symbol", "date", "key", "size"]
    with gzip.open(root / "plan" / "files_A.csv.gz", "wt", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(fields)
        for k, v in files.items():
            symbol = k.split("/")[4]
            w.writerow(["A", "spot", "klines", "1d", symbol, ca.file_date(k), k, len(v)])


def run_pull(root: Path, server: Server) -> dict:
    cfg = {**CFG, "polite": {**CFG["polite"], "min_free_gb": 0, "workers": 2}}
    http = ca.Http(10_000)
    http.get = server.get
    return ca.pull(root, "A", cfg, http=http, say=lambda _: None)


def test_bad_checksum_is_not_kept(tmp_path):
    files = {key_of("AAAUSDT", "2024-01"): klines(["2024-01-01"])}
    plan(tmp_path, files)
    server = Server(files)
    server.sums = {k: "0" * 64 for k in files}
    counts = run_pull(tmp_path, server)
    assert counts["bad_checksum"] == 1 and counts["new"] == 0
    assert not list((tmp_path / "raw").rglob("*.zip"))
    assert not (tmp_path / "ledger.jsonl").exists()


def test_pull_resumes(tmp_path):
    files = {
        key_of("AAAUSDT", "2024-01"): klines(["2024-01-01"]),
        key_of("AAAUSDT", "2024-02"): klines(["2024-02-01"]),
    }
    plan(tmp_path, files)
    assert run_pull(tmp_path, Server(files))["new"] == 2
    again = Server(files)
    assert run_pull(tmp_path, again)["new"] == 0 and again.calls == []
    (tmp_path / "raw" / key_of("AAAUSDT", "2024-02")).unlink()
    third = Server(files)
    assert run_pull(tmp_path, third)["new"] == 1 and len(third.calls) == 2


def test_bars_carry_their_end_in_ms_and_us():
    for unit, header in ((1000, True), (1_000_000, False)):
        day = ca.read_klines(klines(["2025-01-01"], unit, header), "1d")
        assert list(day["bar_end"]) == [pd.Timestamp("2025-01-02")]
        assert day["taker_buy_quote"].iloc[0] == 6 and day["trades"].iloc[0] == 5
    hour = ca.read_klines(klines(["2024-03-01 23:00"]), "1h")
    assert hour["bar_end"].iloc[0] == pd.Timestamp("2024-03-02 00:00")


def test_renamed_and_reused_symbols_and_dead_ones_kept(tmp_path):
    files = {
        key_of("LUNAUSDT", "2022-05"): klines(["2022-05-11", "2022-05-12", "2022-05-31"]),
        key_of("LUNCUSDT", "2022-09"): klines(["2022-09-09"]),
        key_of("DEADUSDT", "2019-03"): klines(
            ["2019-03-01", "2019-03-02", "2019-03-03"], trades=[3, 2, 0]
        ),
        key_of("TWICEUSDT", "2020-01"): klines(["2020-01-01", "2020-01-20"]),
    }
    plan(tmp_path, files)
    run_pull(tmp_path, Server(files))
    m = ca.prepare(tmp_path, "A", CFG, say=lambda _: None)
    luna = pd.read_parquet(tmp_path / "prepared" / "spot" / "klines_1d" / "LUNAUSDT.parquet")
    assert list(luna["asset"]) == ["LUNA_CLASSIC", "LUNA_CLASSIC", "LUNA2"]
    assert set(m[m["symbol"] == "LUNCUSDT"]["asset"]) == {"LUNA_CLASSIC"}
    dead = m[m["symbol"] == "DEADUSDT"]
    assert dead["bars"].sum() == 2
    assert dead["last_bar_end"].iloc[0] == pd.Timestamp("2019-03-03")
    assert set(m[m["symbol"] == "TWICEUSDT"]["asset"]) == {"TWICE", "TWICE#2"}
    assert (tmp_path / "prepared" / "QUALITY_A.md").exists()


def test_universe_rules():
    u = CFG["universe"]
    bases = {"BTC", "BTCUP", "JUP", "SYRUP", "BEAR"}
    assert ca.excluded("BTCUP", "spot", u, bases) == "leveraged_token"
    assert ca.excluded("JUP", "spot", u, bases) is None
    assert ca.excluded("SYRUP", "spot", u, bases) is None
    assert ca.excluded("USDC", "spot", u, bases) == "stable_or_fiat"
    assert ca.split_symbol("BNXUSDTSETTLED", "USDT") == ("BNX", 1)
    assert ca.split_symbol("BTCUSDT_210326", "USDT") is None
    assert ca.split_symbol("ETHBTC", "USDT") is None
    day = pd.Timestamp("2024-01-01").date()
    assert ca.identity("1000SHIBUSDT", "um", day, CFG) == ("SHIB", 1000.0)
    assert ca.identity("1INCHUSDT", "spot", day, CFG) == ("1INCH", 1.0)


def test_one_minute_signed_flow():
    first, last = stamp("2024-01-01 00:00:05"), stamp("2024-01-01 00:00:59")
    rows = f"1,10,2,1,1,{first},true,true\n2,10,3000,2,2,{last},false,true\n"
    f = ca.reduce_file("aggTrades", zipped(rows), CFG["tiers"]["C"])
    assert list(f["bar_end"]) == [pd.Timestamp("2024-01-01 00:01")]
    row = f.iloc[0]
    assert (row["sell_quote"], row["buy_quote"], row["buy_quote_ge_10000"]) == (20, 30000, 30000)


def test_tier_c_reduces_and_drops_the_zip(tmp_path):
    key = "data/spot/monthly/aggTrades/AAAUSDT/AAAUSDT-aggTrades-2024-01.zip"
    body = zipped(f"1,10,2,1,1,{stamp('2024-01-01')},true,true\n")
    http = ca.Http(10_000)
    http.get = Server({key: body}).get
    ledger = ca.Ledger(tmp_path)
    item = {"key": key, "size": len(body), "kind": "aggTrades"}
    assert ca.fetch_one(tmp_path, BASE, item, http, ledger, CFG) == "new"
    assert ca.reduced_path(tmp_path, key).exists()
    assert not (tmp_path / "raw" / key).exists()
    assert ca.have(tmp_path, item, ledger)


def test_never_writes_the_old_folder(tmp_path):
    with pytest.raises(ca.Stop):
        ca.check_root(tmp_path / "ext" / "crypto" / "raw")
    assert ca.check_root(tmp_path / "ext" / "crypto_archive")
