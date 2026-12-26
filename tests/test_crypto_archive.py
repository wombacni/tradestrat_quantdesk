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


def daily(first: str, dollars: list[float]) -> dict[str, bytes]:
    """Monthly files of daily bars with these dollar volumes: {month: zip}."""
    days = pd.date_range(first, periods=len(dollars))
    rows: dict[str, list] = {}
    for d, v in zip(days, dollars, strict=True):
        t = stamp(str(d.date()))
        rows.setdefault(f"{d:%Y-%m}", []).append(f"{t},1,1,1,1,1,{t + 1},{v},9,1,1,0")
    return {m: zipped("\n".join(r) + "\n") for m, r in rows.items()}


def tier_c_archive(root: Path) -> dict[str, bytes]:
    n = 366 + 122                                      # September 2022 to December 2023
    volumes = {
        "BIGUSDT": [9e6] * n,
        "MIDUSDT": [6e6] * n,
        # below the floor by a hair, every day
        "TINYUSDT": [4.99e6] * n,
        # rises above it in 2023 only: never in the year-before ranking, but in the draw
        "LATEUSDT": [1e6] * 150 + [5e7] * (n - 150),
        # above it on 29 days, one too few
        "SPIKEUSDT": [1e6] * 200 + [9e7] * 14 + [1e6] * (n - 214),
        # the largest of October to December, gone in January: large, and in no later draw
        "GONEUSDT": [3e7] * 125,
    }
    files = {
        key_of(s, m): body for s, v in volumes.items() for m, body in daily("2022-09-01", v).items()
    }
    plan(root, files)
    run_pull(root, Server(files))
    return files


def planner(large: int, small: int) -> ca.Planner:
    tiers = {**CFG["tiers"], "C": {**CFG["tiers"]["C"], "years": [2023], "large": large,
                                   "small": small}}
    p = ca.Planner.__new__(ca.Planner)
    p.cfg = {**CFG, "tiers": tiers}
    return p


COINS = ["BIGUSDT", "MIDUSDT", "TINYUSDT", "LATEUSDT", "SPIKEUSDT", "GONEUSDT"]


def test_tier_c_is_drawn_above_the_floor_and_ranked_on_the_year_before(tmp_path):
    tier_c_archive(tmp_path)
    dollars = ca.daily_dollars(tmp_path, COINS, 2023)
    m = planner(2, 70).members(dollars)
    group = {g: list(x["symbol"]) for g, x in m.groupby("group")}
    assert group["large"] == ["GONEUSDT", "BIGUSDT"]
    assert group["small"] == ["LATEUSDT", "MIDUSDT"]
    assert set(m["rule"]) == {CFG["tiers"]["C"]["rule"]}
    # what happens in the year itself does not move the ranking of the large ones
    later = dollars.copy()
    later.loc["2023-01-01":, "TINYUSDT"] = 1e12
    again = planner(2, 70).members(later)
    assert list(again[again["group"] == "large"]["symbol"]) == group["large"]


def test_the_draw_of_tier_c_is_seeded(tmp_path):
    tier_c_archive(tmp_path)
    dollars = ca.daily_dollars(tmp_path, COINS, 2023)
    one, two = (planner(1, 1).members(dollars) for _ in range(2))
    assert one.equals(two) and len(one) == 2


def test_tier_c_needs_complete_daily_bars(tmp_path):
    files = tier_c_archive(tmp_path)
    (tmp_path / "raw" / next(k for k in files if "MIDUSDT-1d-2023-03" in k)).unlink()
    with pytest.raises(ca.Stop, match="1 of 85 spot files are not on disk"):
        ca.daily_dollars(tmp_path, COINS, 2023)


def test_a_tier_c_list_of_the_old_rule_is_not_pulled(tmp_path):
    (tmp_path / "plan").mkdir()
    members = tmp_path / "plan" / "tierC_members.csv"
    members.write_text("year,symbol,group\n2023,BIGUSDT,large\n")
    with pytest.raises(ca.Stop, match="plan --tier C"):
        ca.pull(tmp_path, "C", CFG, http=object(), say=lambda _: None)
    members.write_text(f"year,symbol,group,rule\n2023,A,large,{CFG['tiers']['C']['rule']}\n")
    ca.check_tier_c(tmp_path, CFG)


def trades_zip(day: str, n: int) -> bytes:
    t = stamp(day)
    return zipped("".join(f"{i},10,2,1,1,{t + i * 7000},{i % 2 == 0},true\n" for i in range(n)))


def depth_zip(day: str, header: bool = True) -> bytes:
    rows = ["timestamp,percentage,depth,notional"] if header else []
    for sec in ("00:00:05", "00:00:35", "00:01:05"):
        rows += [f"{day} {sec},{p},1,100" for p in (-1, 1)]
    return zipped("\n".join(rows))  # no line end after the last row


def tier_c_files() -> dict[str, bytes]:
    spot = "data/spot/monthly/aggTrades/{0}/{0}-aggTrades-2023-0{1}.zip"
    out = {spot.format(s, m): trades_zip(f"2023-0{m}-01", 40 + m)
           for s in ("AAAUSDT", "BBBUSDT") for m in (1, 2, 3)}
    day = "2023-02-01"
    out[f"data/futures/um/daily/bookDepth/AAAUSDT/AAAUSDT-bookDepth-{day}.zip"] = depth_zip(day)
    return out


def plan_c(root: Path, files: dict[str, bytes]) -> dict:
    (root / "plan").mkdir(parents=True, exist_ok=True)
    ca.write_tier(root / "plan", "C", [
        {"tier": "C", "market": "spot" if "spot" in k else "um", "kind": k.split("/")[-3],
         "interval": "", "symbol": k.split("/")[-2], "date": ca.file_date(k), "key": k,
         "size": len(v)} for k, v in files.items()])
    rule = CFG["tiers"]["C"]["rule"]
    (root / "plan" / "tierC_members.csv").write_text(f"year,symbol,group,rule\n2023,A,x,{rule}\n")
    size = max(len(v) for v in files.values())
    tiers = {**CFG["tiers"], "C": {**CFG["tiers"]["C"], "batch_gb": 2.5 * size / 1e9}}
    return {**CFG, "tiers": tiers, "polite": {**CFG["polite"], "min_free_gb": 0, "workers": 1}}


def pull_c(root: Path, server: Server, cfg: dict, said: list | None = None) -> dict:
    http = ca.Http(10_000)
    http.get = server.get
    return ca.pull(root, "C", cfg, http=http, say=(said if said is not None else []).append)


def zips(root: Path) -> list[Path]:
    return sorted((root / "raw").rglob("*.zip"))


def test_batches_stay_below_their_size():
    files = [{"size": s * 1e9} for s in (30, 5, 5, 1, 39, 50, 2)]
    got = [[f["size"] / 1e9 for f in b] for b in ca.batches(files, 40)]
    assert got == [[30, 5, 5], [1, 39], [50], [2]]
    assert ca.batches([], 40) == []


def test_tier_c_runs_in_batches_and_keeps_no_zip(tmp_path, monkeypatch):
    files, held, said = tier_c_files(), [], []
    cfg, whole = plan_c(tmp_path, files), ca.write_reduced

    def watched(*a):
        held.append(sum(p.stat().st_size for p in zips(tmp_path)))
        return whole(*a)
    monkeypatch.setattr(ca, "write_reduced", watched)
    got = pull_c(tmp_path, Server(files), cfg, said)
    assert got["new"] == len(files) and got["failed"] == 0 and zips(tmp_path) == []
    assert len([x for x in said if "batch" in x]) > 1
    assert max(held) <= cfg["tiers"]["C"]["batch_gb"] * 1e9
    for k in files:
        assert ca.reduced_path(tmp_path, k).exists()
    rows = {k: r["rows"] for k, r in ca.Ledger(tmp_path).seen.items()}
    assert sorted(rows.values()) == [6, 41, 41, 42, 42, 43, 43]
    again = Server(files)
    assert pull_c(tmp_path, again, cfg)["new"] == 0 and again.calls == []


def test_a_crash_before_the_table_is_booked_is_repeated_without_a_new_download(
        tmp_path, monkeypatch):
    files = tier_c_files()
    cfg, add = plan_c(tmp_path, files), ca.Ledger.add

    def crash(self, rec):
        if len(self.seen) == 2:
            raise KeyboardInterrupt
        add(self, rec)
    monkeypatch.setattr(ca.Ledger, "add", crash)
    with pytest.raises(KeyboardInterrupt):
        pull_c(tmp_path, Server(files), cfg)
    left, booked = {p.name for p in zips(tmp_path)}, len(ca.Ledger(tmp_path).seen)
    assert left and booked == 2  # tables written, not booked: the zips are still there
    monkeypatch.setattr(ca.Ledger, "add", add)
    server = Server(files)
    got = pull_c(tmp_path, server, cfg)
    assert got["new"] == len(files) - booked and zips(tmp_path) == []
    assert not [c for c in server.calls if c.rsplit("/", 1)[1] in left]  # taken from the disk


def test_a_crash_between_table_written_and_zip_deleted_is_swept(tmp_path, monkeypatch):
    files = tier_c_files()
    cfg, unlink = plan_c(tmp_path, files), Path.unlink

    def crash(self, *a, **k):
        if self.suffix == ".zip" and len(ca.Ledger(tmp_path).seen) == 3:
            raise KeyboardInterrupt
        unlink(self, *a, **k)
    monkeypatch.setattr(Path, "unlink", crash)
    with pytest.raises(KeyboardInterrupt):
        pull_c(tmp_path, Server(files), cfg)
    monkeypatch.setattr(Path, "unlink", unlink)
    assert len(zips(tmp_path)) == 1
    booked = len(ca.Ledger(tmp_path).seen)
    assert booked >= 3
    name, server, said = zips(tmp_path)[0].name, Server(files), []
    assert pull_c(tmp_path, server, cfg, said)["new"] == len(files) - booked
    assert zips(tmp_path) == [] and any("1 zips of finished tables deleted" in x for x in said)
    assert not [c for c in server.calls if name in c]  # neither asked for nor loaded again


def test_a_table_that_misses_rows_is_refused_and_its_zip_kept(tmp_path, monkeypatch):
    files = tier_c_files()
    cfg, reduce_file = plan_c(tmp_path, files), ca.reduce_file

    def short(kind, body, tc):
        t = reduce_file(kind, body, tc)
        return t.iloc[:-1] if kind == "aggTrades" else t
    monkeypatch.setattr(ca, "reduce_file", short)
    # what fails stays on the disk, and the next batch is refused once it no longer fits
    with pytest.raises(ca.Stop, match="that failed"):
        pull_c(tmp_path, Server(files), cfg)
    assert zips(tmp_path) and ca.Ledger(tmp_path).seen == {}
    assert not list((tmp_path / "reduced").rglob("*.parquet"))
    monkeypatch.setattr(ca, "reduce_file", reduce_file)
    got = pull_c(tmp_path, Server(files), {**cfg, "tiers": {**cfg["tiers"], "C": {
        **cfg["tiers"]["C"], "batch_gb": 1}}})
    assert got["failed"] == 0 and zips(tmp_path) == []


def test_rows_are_counted_from_the_zip():
    assert ca.count_rows(zipped("1,2\n3,4\n")) == 2
    assert ca.count_rows(zipped("a,b\n1,2\n3,4")) == 2
    assert ca.count_rows(zipped("")) == 0


def test_no_locked_year_is_drawn():
    assert max(CFG["tiers"]["C"]["years"]) == 2024


def test_never_writes_the_old_folder(tmp_path):
    with pytest.raises(ca.Stop):
        ca.check_root(tmp_path / "ext" / "crypto" / "raw")
    assert ca.check_root(tmp_path / "ext" / "crypto_archive")
