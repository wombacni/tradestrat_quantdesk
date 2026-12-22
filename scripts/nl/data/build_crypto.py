"""Crypto spot bars and perpetual funding rates (dataset ``ext/crypto``).

usage (from the repo root): .venv/bin/python -I scripts/nl/data/build_crypto.py <step> [...]

download steps (public endpoints and files, no key, at most one request a second per host):
  bitstamp         daily and hourly OHLC of the USD pairs in ``BITSTAMP_PAIRS``
  kraken-archive   Kraken's official OHLCVT archive (full history plus later quarters)
  kraken-api       Kraken public API for the days after the last archive quarter
  binance          data.binance.vision monthly files (resumable, takes many hours). CANCELLED
                   on 2026-12-22, unfinished; do not restart without a decision

build steps (raw -> clean parquet): build-bitstamp, build-kraken, build-listing, and for
Binance (not run, see above) build-binance, build-funding, finish, check-binance
checks: checks (clean/checks.json), count-kraken

Every bar is stamped by its source with the OPENING time in UTC. The clean tables carry
``date`` (the UTC day covered), ``bar_end`` (00:00 UTC of the next day) and ``available``
(= ``bar_end``). Nothing here computes strategy performance.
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

sys.path.insert(0, str(Path(__file__).resolve().parent))  # -I drops the script directory

from common import GENERIC_UA, dataset_dir, read_clean, save_clean  # noqa: E402

DS = "crypto"
HOUR, DAY = 3600, 86400

BITSTAMP = "https://www.bitstamp.net/api/v2"
BITSTAMP_PAIRS = ["btcusd", "ethusd", "ltcusd", "xrpusd", "bchusd", "xmrusd", "etcusd",
                  "dashusd", "zecusd", "eosusd"]
# first hour to ask for; the server answers an empty page for windows before the listing
BITSTAMP_FROM = "2011-08-01"

KRAKEN_ASSETS = "https://assets.kraken.com/marketing/institutions"
KRAKEN_PARTS = [f"Kraken_OHLCVT_Full.zip.part{i:02d}" for i in range(5)]
KRAKEN_SUMS = "OHLCVT_Full_PARTS_SHA256SUMS.txt"
KRAKEN_FULL_SHA256 = "bc273e9027470b07d790a7fa4df9bb43f0dfc527c20c6ecae48402e123e7b1c7"
KRAKEN_QUARTERS = ["Kraken_OHLCVT_2026Q3.zip"]  # the full archive ends 2026-06-30
KRAKEN_API = "https://api.kraken.com/0/public"

BN_FILES = "https://data.binance.vision"
BN_LIST = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
# base assets downloaded first (the coins of the pre-registration)
BN_PRIORITY = ["BTC", "ETH", "LTC", "XRP", "XMR", "BCH", "ETC", "DASH", "ZEC", "EOS"]


# ------------------------------------------------------------------------------- download helpers
class Http:
    """One connection per host, at most one request start per ``interval`` seconds per host."""

    def __init__(self, interval: float = 1.05):
        self.s = requests.Session()
        self.s.headers["User-Agent"] = GENERIC_UA
        self.interval = interval
        self.last: dict[str, float] = {}

    def get(self, url: str, *, retries: int = 6, stream: bool = False, **kw) -> requests.Response:
        host = url.split("/")[2]
        for attempt in range(retries):
            wait = self.last.get(host, 0.0) + self.interval - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            self.last[host] = time.monotonic()
            try:
                r = self.s.get(url, timeout=300, stream=stream, **kw)
            except requests.RequestException:
                if attempt == retries - 1:
                    raise
                time.sleep(min(300, 10 * 2**attempt))
                continue
            if r.status_code == 429 or r.status_code >= 500:
                if attempt == retries - 1:
                    r.raise_for_status()
                time.sleep(min(600, 30 * 2**attempt))
                continue
            r.raise_for_status()  # other 4xx: a refusal is reported, never worked around
            return r
        raise RuntimeError(f"no answer from {url}")


def now_utc() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def log_provenance(url: str, path: Path, size: int, sha256: str, **extra) -> None:
    rec = {"url": url, "file": str(path.relative_to(dataset_dir(DS))), "bytes": size,
           "sha256": sha256, "retrieved_utc": now_utc(), **extra}
    with open(dataset_dir(DS) / "provenance.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec) + "\n")


def write_raw(path: Path, content: bytes, url: str, **extra) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    tmp.write_bytes(content)
    tmp.replace(path)
    log_provenance(url, path, len(content), hashlib.sha256(content).hexdigest(), **extra)
    return path


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while chunk := fh.read(1 << 22):
            h.update(chunk)
    return h.hexdigest()


def stream_to(http: Http, url: str, path: Path) -> Path:
    """Stream a large file to ``path``, resuming a partial download with a Range request."""
    if path.exists():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".dl")
    for _ in range(20):
        have = tmp.stat().st_size if tmp.exists() else 0
        headers = {"Range": f"bytes={have}-"} if have else {}
        try:
            r = http.get(url, stream=True, headers=headers)
            total = int(r.headers["Content-Length"]) + (have if r.status_code == 206 else 0)
            with open(tmp, "ab" if r.status_code == 206 else "wb") as fh:
                for chunk in r.iter_content(1 << 20):
                    fh.write(chunk)
        except requests.RequestException as exc:
            print("retry", url, type(exc).__name__, flush=True)
            time.sleep(30)
            continue
        if tmp.stat().st_size == total:
            tmp.replace(path)
            log_provenance(url, path, total, sha256_file(path),
                           last_modified=r.headers.get("Last-Modified"))
            return path
    raise RuntimeError(f"incomplete download of {url}")


# --------------------------------------------------------------------------------------- Bitstamp
def _day_ts(day: str) -> int:
    return int(pd.Timestamp(day, tz="UTC").timestamp())


def bitstamp(pairs: list[str] | None = None) -> None:
    http = Http()
    root = dataset_dir(DS) / "raw" / "bitstamp"
    url = f"{BITSTAMP}/trading-pairs-info/"
    write_raw(root / "trading-pairs-info.json", http.get(url).content, url)
    info = json.loads((root / "trading-pairs-info.json").read_text())
    known = {p["url_symbol"]: p for p in info}
    for pair in pairs or BITSTAMP_PAIRS:
        if pair not in known:
            print("not listed on Bitstamp:", pair, flush=True)
        for step in (DAY, HOUR):
            _bitstamp_pair(http, root / pair / str(step), pair, step)


def _bitstamp_pair(http: Http, folder: Path, pair: str, step: int) -> None:
    """All bars of one pair, in pages of 1000. Full past pages are kept; the tail is re-read."""
    now = int(time.time())
    span = 1000 * step
    start = _day_ts(BITSTAMP_FROM)
    while start < now:
        out = folder / f"{start}.json"
        done = out.exists() and start + span < now - 2 * DAY
        if not done:
            url = f"{BITSTAMP}/ohlc/{pair}/?step={step}&limit=1000&start={start}"
            try:
                r = http.get(url)
            except requests.HTTPError as exc:
                print("FAILED", exc.response.status_code, url, flush=True)
                return
            write_raw(out, r.content, url)
        start += span
    print("bitstamp", pair, step, "done", flush=True)


def parse_bitstamp(text: str) -> pd.DataFrame:
    """One API page to rows with ``bar_start`` (UTC, the candle's opening time)."""
    rows = json.loads(text)["data"]["ohlc"]
    cols = ["timestamp", "open", "high", "low", "close", "volume"]
    d = pd.DataFrame(rows, columns=cols)
    out = d[cols[1:]].astype("float64")
    out.insert(0, "bar_start", pd.to_datetime(d["timestamp"].astype("int64"), unit="s", utc=True))
    return out


# --------------------------------------------------------------------------------- Kraken archive
def kraken_archive() -> None:
    http = Http()
    full = dataset_dir(DS) / "raw" / "kraken_full"
    sums = full / KRAKEN_SUMS
    if not sums.exists():
        url = f"{KRAKEN_ASSETS}/{KRAKEN_SUMS}"
        write_raw(sums, http.get(url).content, url)
    want = {n: h for h, n in (line.split() for line in sums.read_text().split("\n") if line)}
    for name in KRAKEN_PARTS:
        p = stream_to(http, f"{KRAKEN_ASSETS}/{name}", full / name)
        got = sha256_file(p)
        if got != want[name]:
            raise RuntimeError(f"checksum mismatch in {name}: {got} != {want[name]}")
        print(name, "sha256 ok", flush=True)
    whole = hashlib.sha256()
    for name in KRAKEN_PARTS:
        with open(full / name, "rb") as fh:
            while chunk := fh.read(1 << 22):
                whole.update(chunk)
    ok = whole.hexdigest() == KRAKEN_FULL_SHA256
    print("merged sha256", whole.hexdigest(), "matches the support page" if ok else
          "DOES NOT MATCH the support page", flush=True)
    (full / "merged_sha256.json").write_text(json.dumps(
        {"sha256": whole.hexdigest(), "published": KRAKEN_FULL_SHA256, "match": ok}))
    for name in KRAKEN_QUARTERS:
        sub = dataset_dir(DS) / "raw" / name.removesuffix(".zip").lower()
        stream_to(http, f"{KRAKEN_ASSETS}/{name}", sub / name)
        print(name, "done", flush=True)


class Concat(io.RawIOBase):
    """Read-only seekable view of several files as one (the split zip, without a merged copy)."""

    def __init__(self, paths: list[Path]):
        self.files = [open(p, "rb") for p in paths]  # noqa: SIM115
        self.sizes = [Path(p).stat().st_size for p in paths]
        self.pos = 0

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True

    def tell(self) -> int:
        return self.pos

    def seek(self, offset: int, whence: int = 0) -> int:
        base = {0: 0, 1: self.pos, 2: sum(self.sizes)}[whence]
        self.pos = base + offset
        return self.pos

    def readinto(self, b) -> int:
        """Fill ``b`` across part boundaries: zipfile does not accept short reads."""
        view, done, start = memoryview(b).cast("B"), 0, 0
        for fh, size in zip(self.files, self.sizes, strict=True):
            while done < len(view) and start <= self.pos < start + size:
                fh.seek(self.pos - start)
                n = fh.readinto(view[done: done + start + size - self.pos])
                done += n
                self.pos += n
            start += size
        return done

    def close(self) -> None:
        for fh in self.files:
            fh.close()
        super().close()


# ------------------------------------------------------------------------------------- Kraken API
def kraken_api() -> None:
    """Daily bars of every listed USD pair and hourly bars of the main coins (last 720 only)."""
    http = Http(interval=1.2)
    root = dataset_dir(DS) / "raw" / "kraken_api"
    url = f"{KRAKEN_API}/AssetPairs"
    write_raw(root / "AssetPairs.json", http.get(url).content, url)
    res = json.loads((root / "AssetPairs.json").read_text())["result"]
    usd = sorted(v["altname"] for v in res.values() if v.get("wsname", "").endswith("/USD"))
    major = {"XBTUSD", "ETHUSD", "LTCUSD", "XRPUSD", "XMRUSD", "BCHUSD", "ETCUSD",
             "DASHUSD", "ZECUSD", "EOSUSD"}
    print("USD pairs listed now:", len(usd), flush=True)
    for i, pair in enumerate(usd):
        for interval in (1440, 60):
            if interval == 60 and pair not in major:
                continue
            url = f"{KRAKEN_API}/OHLC?pair={pair}&interval={interval}"
            for attempt in range(4):
                body = http.get(url).content
                err = json.loads(body).get("error")
                if not err:
                    write_raw(root / str(interval) / f"{pair}.json", body, url)
                    break
                print("API error", pair, err, flush=True)
                if not any("Rate limit" in e or "Too many" in e for e in err):
                    break
                time.sleep(30 * (attempt + 1))
        if i % 100 == 0:
            print("kraken api", i, len(usd), flush=True)
    print("kraken api done", flush=True)


def parse_kraken_api(text: str, step: int, retrieved: float) -> pd.DataFrame:
    """OHLC answer to rows; the uncommitted bar (not over at ``retrieved``) is dropped."""
    res = json.loads(text)["result"]
    rows = next(v for k, v in res.items() if k != "last")
    d = pd.DataFrame(rows, columns=["time", "open", "high", "low", "close", "vwap", "volume",
                                    "trades"])
    d = d[d["time"].astype("int64") + step <= retrieved]
    out = d[["open", "high", "low", "close", "volume", "vwap", "trades"]].astype("float64")
    # an interval without trades repeats the previous close with count 0: drop it, as the
    # archive does
    out.insert(0, "bar_start", pd.to_datetime(d["time"].astype("int64"), unit="s", utc=True))
    return out[out["trades"] > 0]


def parse_kraken_csv(raw: bytes) -> pd.DataFrame:
    """Archive CSV (no header): time, open, high, low, close, volume, trades."""
    cols = ["time", "open", "high", "low", "close", "volume", "trades"]
    d = pd.read_csv(io.BytesIO(raw), header=None, names=cols)
    out = d[cols[1:]].astype("float64")
    out.insert(0, "bar_start", pd.to_datetime(d["time"].astype("int64"), unit="s", utc=True))
    return out


# ---------------------------------------------------------------------------------------- Binance
class Refused(RuntimeError):
    """The host refused (401, 403, 451): the job stops and is reported."""


def parse_listing(text: str) -> list[dict]:
    """Zip objects of one S3 listing page.

    Fields are read one by one from each entry: objects uploaded since 2025 carry extra
    checksum elements between ETag and Size.
    """
    out = []
    for block in re.findall(r"<Contents>(.*?)</Contents>", text, re.S):
        f = dict(re.findall(r"<(Key|LastModified|ETag|Size)>(.*?)</\1>", block, re.S))
        if f["Key"].endswith(".zip"):
            out.append({"key": f["Key"], "modified": f["LastModified"],
                        "etag": f["ETag"].replace("&quot;", "").strip('"'),
                        "size": int(f["Size"])})
    return out


def bn_keys(http: Http, prefix: str) -> list[dict]:
    """Zip objects under ``prefix`` with size, ETag and date (S3 listing, paginated)."""
    marker, out = "", []
    while True:
        r = http.get(BN_LIST, params={"prefix": prefix, "marker": marker})
        r.encoding = "utf-8"
        out += parse_listing(r.text)
        if "<IsTruncated>true" not in r.text:
            return out
        marker = re.findall(r"<Key>([^<]+)</Key>", r.text)[-1]


def bn_prefixes(http: Http, prefix: str) -> list[str]:
    marker, out = "", []
    while True:
        r = http.get(BN_LIST, params={"delimiter": "/", "prefix": prefix, "marker": marker})
        r.encoding = "utf-8"
        out += [p[len(prefix):-1]
                for p in re.findall(r"<CommonPrefixes><Prefix>([^<]+)</Prefix>", r.text)]
        if "<IsTruncated>true" not in r.text:
            return out
        marker = re.search(r"<NextMarker>([^<]+)", r.text).group(1)


class Binance:
    def __init__(self) -> None:
        self.http = Http()
        self.root = dataset_dir(DS) / "raw" / "binance"
        self.n = self.checked = 0
        self._verified: set[str] | None = None

    def verified(self) -> set[str]:
        """URLs whose published SHA-256 has been compared and matched (from the provenance log)."""
        if self._verified is None:
            log = dataset_dir(DS) / "provenance.jsonl"
            rows = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
            self._verified = {r["url"] for r in map(json.loads, rows)
                              if r.get("sha256_published_ok")}
        return self._verified

    def verify_on_disk(self, out: Path, url: str) -> None:
        try:
            want = self.http.get(url + ".CHECKSUM").text.split()[0]
        except requests.HTTPError as exc:
            code = exc.response.status_code
            if code in (401, 403, 451):
                raise Refused(f"{code} {url}") from exc
            self.fail(url, f"HTTP {code} for CHECKSUM")
            return
        except requests.RequestException as exc:
            self.fail(url, f"{type(exc).__name__}: {exc}")
            return
        got = sha256_file(out)
        if got != want:
            out.replace(out.with_name(out.name + ".bad"))  # the next pass downloads it again
            self.fail(url, "published SHA-256 mismatch for the file on disk")
            return
        log_provenance(url, out, out.stat().st_size, got, sha256_published_ok=True,
                       checked_on_disk=True)
        self.verified().add(url)
        self.checked += 1

    def manifest(self, name: str, prefix: str, refresh: bool = False) -> list[dict]:
        p = self.root / "manifest" / f"{name}.json"
        if p.exists() and not refresh:
            return json.loads(p.read_text())
        keys = bn_keys(self.http, prefix)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(keys))
        return keys

    def file(self, obj: dict, published: bool = False) -> None:
        """Download one zip; check MD5 against the ETag, and on request the .CHECKSUM file."""
        out = self.root / obj["key"].removeprefix("data/")
        url = f"{BN_FILES}/{obj['key']}"
        if out.exists() and out.stat().st_size == obj["size"]:
            if published and url not in self.verified():
                self.verify_on_disk(out, url)
            return
        try:
            body = self.http.get(url).content
            md5 = hashlib.md5(body).hexdigest()  # noqa: S324 - integrity, not security
            if "-" not in obj["etag"] and md5 != obj["etag"]:
                raise ValueError(f"ETag mismatch {md5} != {obj['etag']}")
            self.n += 1
            sha_ok = None
            if published or self.n % 100 == 0:
                want = self.http.get(url + ".CHECKSUM").text.split()[0]
                if hashlib.sha256(body).hexdigest() != want:
                    raise ValueError("published SHA-256 mismatch")
                sha_ok = True
                self.checked += 1
        except requests.HTTPError as exc:
            code = exc.response.status_code
            if code in (401, 403, 451):
                raise Refused(f"{code} {url}") from exc
            self.fail(url, f"HTTP {code}")
            return
        except (requests.RequestException, ValueError) as exc:
            self.fail(url, f"{type(exc).__name__}: {exc}")
            return
        write_raw(out, body, url, md5_matches_etag=True, sha256_published_ok=sha_ok)

    def fail(self, url: str, why: str) -> None:
        print("FAILED", url, why, flush=True)
        with open(dataset_dir(DS) / "binance_failures.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"url": url, "why": why, "at": now_utc()}) + "\n")

    def progress(self, phase: str, i: int, n: int) -> None:
        print(f"{now_utc()} {phase} {i}/{n} files={self.n} sha256_checked={self.checked}",
              flush=True)


# Hourly files and funding are fetched only for a list of pairs, chosen by this fixed rule: a coin
# (no leveraged token, stablecoin or fiat) that was among the TOP_N largest by USDT quote volume in
# at least one calendar month of its monthly daily files, delisted pairs included, plus the priority
# coins. Volume is the only input.
TOP_N = 30
# further stable tokens on Binance: dollar (PAX, SUSD, USDSB, RWUSD, U) and won (BKRW)
NOT_COINS = {"PAX", "SUSD", "USDSB", "RWUSD", "U", "BKRW"}
# From June 2026 Binance lists tokens on US shares and funds as <ticker>B (NVDAB, TSLAB, ...).
# My own rule from the names, not checked against a Binance product list.
TOKENIZED_SINCE = "2026-06"


def top_by_volume(volume: pd.DataFrame, n: int = TOP_N) -> list[str]:
    """Columns ``symbol month quote_volume`` -> symbols ever in a month's top ``n``, by total."""
    rank = volume.groupby("month")["quote_volume"].rank(ascending=False, method="min")
    chosen = set(volume.loc[rank <= n, "symbol"])
    total = volume.groupby("symbol")["quote_volume"].sum()
    return sorted(chosen, key=lambda s: -total[s])


def is_coin(base: str, first_month: str = "") -> bool:
    """Not a leveraged token, stablecoin, fiat currency or tokenized security."""
    return binance_kind(base, first_month) == "coin"


def select_pairs(spot: list[str], main: list[str]) -> list[str]:
    """Apply the rule to the downloaded monthly daily files and write it to the manifest."""
    raw = dataset_dir(DS) / "raw" / "binance"
    rows = []
    for sym in spot:
        files = sorted((raw / "spot" / "monthly" / "klines" / sym / "1d").glob("*.zip"))
        if not files or not is_coin(sym.removesuffix("USDT"), files[0].name[-11:-4]):
            continue
        for f in files:
            d = parse_binance_klines(f.read_bytes())
            rows.append((sym, f.name[-11:-4], float(d["quote_volume"].sum())))
    volume = pd.DataFrame(rows, columns=["symbol", "month", "quote_volume"])
    chosen = top_by_volume(volume)
    chosen += [s for s in main if s not in chosen]
    (raw / "manifest" / "selected.json").write_text(json.dumps(
        {"rule": f"coins ever in the top {TOP_N} by monthly USDT quote volume, plus priority",
         "written": now_utc(), "coins_ranked": int(volume["symbol"].nunique()),
         "symbols": chosen}))
    print(now_utc(), "selected", len(chosen), "pairs for hourly bars and funding", flush=True)
    return chosen


def perps_of(sym: str, listed: set[str]) -> list[str]:
    """USD-M perpetuals of a spot pair, including the 1000x contracts of small-priced coins."""
    return [p for p in (sym, "1000" + sym, "1000000" + sym) if p in listed]


def binance(phases: list[str] | None = None) -> None:
    """Phases: ends (first and last daily month per symbol), main (priority coins, everything),
    daily (all coin pairs), select, early (clean the daily table), funding and hourly (selected
    pairs only), daily_rest (daily files of leveraged tokens, stablecoins and fiat)."""
    b = Binance()
    sym_file = b.root / "manifest" / "symbols.json"
    if not sym_file.exists():
        syms = {"spot": bn_prefixes(b.http, "data/spot/monthly/klines/"),
                "funding": bn_prefixes(b.http, "data/futures/um/monthly/fundingRate/")}
        sym_file.parent.mkdir(parents=True, exist_ok=True)
        sym_file.write_text(json.dumps(syms, ensure_ascii=False), encoding="utf-8")
    syms = json.loads(sym_file.read_text(encoding="utf-8"))
    spot = [s for s in syms["spot"] if s.endswith("USDT") and s.isascii()]
    main = [f"{c}USDT" for c in BN_PRIORITY + ["LUNA", "LUNC", "A"]]
    main = [s for s in main if s in spot]
    spot = main + [s for s in spot if s not in main]
    fund = sorted(syms["funding"], key=lambda s: (s not in main, not s.isascii(), s))

    def klines(sym: str, itv: str) -> list[dict]:
        return b.manifest(f"spot_{itv}_{sym}", f"data/spot/monthly/klines/{sym}/{itv}/")

    def funding(sym: str) -> list[dict]:
        return b.manifest(f"funding_{sym}", f"data/futures/um/monthly/fundingRate/{sym}/")

    def coin_pairs() -> list[str]:
        first = {s: klines(s, "1d")[:1] for s in spot}
        return [s for s in spot if is_coin(s.removesuffix("USDT"),
                                           first[s][0]["key"][-11:-4] if first[s] else "")]

    def selected() -> list[str]:
        p = b.root / "manifest" / "selected.json"
        return json.loads(p.read_text())["symbols"] if p.exists() else select_pairs(spot, main)

    every = ["ends", "main", "daily", "select", "early", "funding", "hourly", "daily_rest"]
    for phase in phases or every:
        if phase == "ends":
            for i, s in enumerate(spot):
                keys = klines(s, "1d")
                for obj in keys[:1] + keys[-1:]:
                    b.file(obj)
                if i % 50 == 0:
                    b.progress(phase, i, len(spot))
        elif phase == "main":
            days = set(pd.date_range("2026-12-01", "2026-12-21").strftime("%Y-%m-%d"))

            def bars(sym: str, itv: str, days: set = days) -> None:
                keys = klines(sym, itv)
                for obj in keys:
                    b.file(obj, published=True)
                if not any(f"-{itv}-2026-11.zip" in k["key"] for k in keys):
                    return  # delisted before December
                name = f"spotday_{itv}_{sym}"
                prefix = f"data/spot/daily/klines/{sym}/{itv}/{sym}-{itv}-2026-12"
                listed = b.manifest(name, prefix)
                if not any(o["key"][-14:-4] == max(days) for o in listed):
                    listed = b.manifest(name, prefix, refresh=True)  # listed before publication
                for obj in listed:
                    if obj["key"][-14:-4] in days:
                        b.file(obj, published=True)

            def rates(sym: str) -> None:
                if sym in fund:
                    for obj in funding(sym):
                        b.file(obj, published=True)

            # BTC and ETH first (days, then hours), then the other coins' days, then the rest
            jobs = [(bars, s, itv) for itv in ("1d", "1h") for s in main[:2]]
            jobs += [(bars, s, "1d") for s in main[2:]] + [(rates, s) for s in main[:2]]
            jobs += [(bars, s, "1h") for s in main[2:]] + [(rates, s) for s in main[2:]]
            for i, (fn, *args) in enumerate(jobs):
                fn(*args)
                b.progress(f"{phase} {fn.__name__} {' '.join(args)}", i + 1, len(jobs))
        elif phase in ("daily", "daily_rest"):
            coins = coin_pairs()
            todo = coins if phase == "daily" else [s for s in spot if s not in coins]
            for i, s in enumerate(todo):
                for obj in klines(s, "1d"):
                    b.file(obj)
                if i % 10 == 0:
                    b.progress(phase, i, len(todo))
        elif phase == "select":
            select_pairs(spot, main)
        elif phase == "early":
            try:
                build_binance()
                build_listing()
            except Exception as exc:  # the download goes on; "finish" reports the error again
                print(now_utc(), "early build failed:", type(exc).__name__, exc, flush=True)
        elif phase == "funding":
            perps = [p for s in selected() for p in perps_of(s, set(fund))]
            for i, s in enumerate(perps):
                for obj in funding(s):
                    b.file(obj)
                if i % 20 == 0:
                    b.progress(phase, i, len(perps))
        elif phase == "hourly":
            pairs = selected()
            for i, s in enumerate(pairs):
                for obj in klines(s, "1h"):
                    b.file(obj)
                if i % 10 == 0:
                    b.progress(phase, i, len(pairs))
        print(now_utc(), "PHASE DONE", phase, flush=True)


def binance_unattended() -> None:
    """:func:`binance` for a long detached run, then the clean tables and the checks.

    Waits out network outages and makes up to three passes over failed files. A refusal (401,
    403, 451) ends the job. Files already on disk are skipped, so every restart resumes. The
    Bitstamp and Kraken clean tables are read, never rewritten.
    """
    log = dataset_dir(DS) / "binance_failures.jsonl"
    passes = 0
    while passes < 3:
        before = log.stat().st_size if log.exists() else 0
        try:
            binance()
        except requests.RequestException as exc:
            print(now_utc(), "network:", type(exc).__name__, "waiting 10 min", flush=True)
            time.sleep(600)
            continue
        passes += 1
        if (log.stat().st_size if log.exists() else 0) == before:
            break
        print(now_utc(), "pass", passes, "had failures", flush=True)
        time.sleep(600)
    print(now_utc(), "DOWNLOAD DONE, building", flush=True)
    finish()
    print(now_utc(), "ALL DONE", flush=True)


def finish() -> None:
    """Build the Binance tables and the listing, then write clean/checks_binance.json.

    A step that fails is recorded in that file under ``errors``; the other steps still run.
    Bitstamp and Kraken tables and clean/checks.json are not written.
    """
    errors = {}
    for step in (build_binance, build_funding, build_listing):
        try:
            step()
        except Exception as exc:
            errors[step.__name__] = f"{type(exc).__name__}: {exc}"
            print(now_utc(), step.__name__, "failed:", errors[step.__name__], flush=True)
    checks_binance(errors)


_BN_COLS = ["open_time", "open", "high", "low", "close", "volume", "close_time",
            "quote_volume", "trades", "taker_base", "taker_quote", "ignore"]


def epoch_to_utc(t: pd.Series) -> pd.DatetimeIndex:
    """Binance stamps: milliseconds, or microseconds (spot files from 2025)."""
    v = t.to_numpy("int64")
    us = np.where(v >= 100_000_000_000_000, v, v * 1000)
    return pd.to_datetime(us, unit="us", utc=True)


def parse_binance_klines(raw: bytes) -> pd.DataFrame:
    """One monthly or daily kline zip (member CSV, with or without a header line)."""
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        text = z.read(z.namelist()[0])
    head = 0 if text[:9] == b"open_time" else None
    d = pd.read_csv(io.BytesIO(text), header=head, names=_BN_COLS)
    out = d[["open", "high", "low", "close", "volume", "quote_volume", "trades"]].astype("float64")
    out.insert(0, "bar_start", epoch_to_utc(d["open_time"]))
    return out


def parse_funding(raw: bytes) -> pd.DataFrame:
    """One monthly funding zip: ``calc_time`` (UTC), interval in hours, rate (decimal)."""
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        d = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])))
    return pd.DataFrame({
        "time": epoch_to_utc(d["calc_time"]),
        "interval_hours": d["funding_interval_hours"].astype("float64"),
        "rate": d["last_funding_rate"].astype("float64")})


# --------------------------------------------------------------------------- clean table layout
END = pd.Timestamp("2026-12-22", tz="UTC")  # first moment not covered by any clean table
PRICES = ["open", "high", "low", "close"]


def complete(d: pd.DataFrame, step: int, end: pd.Timestamp = END) -> pd.DataFrame:
    """Keep bars that had closed by ``end``; sort; refuse two different bars for one time."""
    d = d[d["bar_start"] + pd.Timedelta(seconds=step) <= end].sort_values("bar_start")
    d = d.drop_duplicates(subset=["bar_start", *PRICES, "volume"])
    if d["bar_start"].duplicated().any():
        first = d.loc[d["bar_start"].duplicated(), "bar_start"].iloc[0]
        raise ValueError(f"conflicting bars at {first}")
    return d.reset_index(drop=True)


def stamp(d: pd.DataFrame, step: int) -> pd.DataFrame:
    """Add ``bar_end`` and ``available`` (the close is known when the bar is over)."""
    d = d.copy()
    d["bar_end"] = d["bar_start"] + pd.Timedelta(seconds=step)
    d["available"] = d["bar_end"]
    return d


def to_daily(d: pd.DataFrame) -> pd.DataFrame:
    """Daily bars stamped with their opening time -> ``date`` = the UTC day the bar covers."""
    start = d["bar_start"].dt.tz_convert("UTC")
    if (start != start.dt.normalize()).any():
        raise ValueError("daily bar that does not open at 00:00 UTC")
    out = stamp(d, DAY)
    out.insert(0, "date", start.dt.tz_localize(None).dt.normalize())
    return out


def day_totals(h: pd.DataFrame) -> pd.DataFrame:
    """Per UTC day from hourly bars: traded hours, dollar volume and the OHLC they imply."""
    t = h[h["volume"] > 0].copy()
    t["date"] = t["bar_start"].dt.tz_convert("UTC").dt.tz_localize(None).dt.normalize()
    if "quote_volume" in t:
        t["dollar_volume"] = t["quote_volume"]
    else:  # approximation: volume times the typical price of the hour
        t["dollar_volume"] = t["volume"] * t[PRICES].mean(axis=1)
    g = t.sort_values("bar_start").groupby("date")
    return pd.DataFrame({
        "hours_traded": g.size(), "dollar_volume": g["dollar_volume"].sum(),
        "h_open": g["open"].first(), "h_high": g["high"].max(), "h_low": g["low"].min(),
        "h_close": g["close"].last(), "h_volume": g["volume"].sum()})


# --------------------------------------------------------------------------------- build Bitstamp
def build_bitstamp() -> None:
    root = dataset_dir(DS) / "raw" / "bitstamp"
    hourly, daily = [], []
    for pair in sorted(p.name for p in root.iterdir() if p.is_dir()):
        frames = {}
        for step in (DAY, HOUR):
            parts = [parse_bitstamp(f.read_text()) for f in sorted((root / pair / str(step))
                                                                   .glob("*.json"))]
            parts = [p for p in parts if len(p)]
            if parts:
                frames[step] = complete(pd.concat(parts, ignore_index=True), step)
        if len(frames) < 2:
            continue
        coin = pair.removesuffix("usd").upper()
        h = stamp(frames[HOUR], HOUR).assign(coin=coin)
        d = to_daily(frames[DAY]).assign(coin=coin)
        d = d.join(day_totals(h)[["hours_traded", "dollar_volume"]], on="date")
        d[["hours_traded", "dollar_volume"]] = d[["hours_traded", "dollar_volume"]].fillna(0)
        hourly.append(h)
        daily.append(d)
    save_clean(pd.concat(daily, ignore_index=True), DS, "bitstamp_daily")
    save_clean(pd.concat(hourly, ignore_index=True), DS, "bitstamp_hourly")
    print("bitstamp clean:", len(daily), "pairs", flush=True)


# ----------------------------------------------------------------------------------- build Kraken
KRAKEN_QUOTES = ("PYUSD", "RLUSD", "TUSD", "BUSD", "AUSD")  # quotes ending in "USD"
KRAKEN_MAJORS = {"XBT", "ETH", "SOL", "XRP", "USDT", "USDC", "LTC", "BCH", "ADA", "DOT", "LINK",
                 "XDG", "AVAX", "PAXG", "ALGO", "MATIC", "ATOM"}
FIAT = {"EUR", "GBP", "AUD", "CAD", "CHF", "JPY"}
STABLES = {"USDT", "USDC", "DAI", "PYUSD", "TUSD", "USDG", "RLUSD", "USDQ", "USDR", "BUSD", "UST",
           "USTC", "USDD", "FDUSD", "USDP", "USDE", "USDS", "EURT", "EURC", "EUROP", "EURQ",
           "EURR", "AEUR", "EURI", "USD1", "XUSD", "BFUSD", "USDSUSD"}
# Kraken's codes for coins known elsewhere under another ticker
KRAKEN_COIN = {"XBT": "BTC", "XDG": "DOGE"}


def kraken_usd_base(pair: str, listed: dict[str, str]) -> str | None:
    """Base asset of a file pair name quoted in US dollars, else None.

    ``listed`` maps today's pair names to their ``wsname`` (BASE/QUOTE) and decides for them.
    For pairs no longer listed only the name is left: a name ending in another dollar-named
    quote (XBTPYUSD) is excluded when what precedes that quote is a major asset.
    """
    if pair in listed:
        return pair[:-3] if listed[pair].endswith("/USD") and pair.endswith("USD") else None
    if not pair.endswith("USD") or len(pair) <= 3:
        return None
    for q in KRAKEN_QUOTES:
        if pair.endswith(q) and pair[: -len(q)] in KRAKEN_MAJORS:
            return None
    return pair[:-3]


def asset_kind(base: str) -> str:
    if base in FIAT:
        return "fiat"
    if base in STABLES:
        return "stablecoin"
    return "coin"


def merge_kraken(parts: list[pd.DataFrame], api: pd.DataFrame | None
                 ) -> tuple[pd.DataFrame, dict]:
    """Archive files of one pair and interval, then the API for bars after their last one.

    Identical bars from two archive files are kept once; bars that differ are counted and the
    later file wins. Where API and archive overlap, the archive is kept and the difference is
    counted. Same exchange throughout: nothing from another source enters.
    """
    stats: dict = {}
    arch = None
    if parts:
        arch = pd.concat(parts, ignore_index=True)
        arch = arch.drop_duplicates(subset=["bar_start", *PRICES, "volume", "trades"])
        arch = arch.sort_values("bar_start", kind="stable")
        dup = arch["bar_start"].duplicated(keep="last")
        stats["conflicting_archive_bars"] = int(dup.sum())
        arch = arch[~dup]
    if api is None or api.empty:
        return arch.reset_index(drop=True), stats
    add = api.drop(columns="vwap").assign(origin="api")
    if arch is None:
        return add.reset_index(drop=True), stats
    both = arch.merge(api, on="bar_start", suffixes=("", "_api"))
    if len(both):
        diff = (both["close_api"] / both["close"] - 1).abs()
        stats |= {"overlap_bars": len(both), "close_differs": int((diff > 1e-9).sum()),
                  "max_close_diff": float(diff.max())}
    add = add[add["bar_start"] > arch["bar_start"].iloc[-1]]
    return pd.concat([arch, add], ignore_index=True), stats


def build_kraken() -> None:
    raw = dataset_dir(DS) / "raw"
    zips = [("archive_full", zipfile.ZipFile(Concat([raw / "kraken_full" / n
                                                    for n in KRAKEN_PARTS])))]
    for n in KRAKEN_QUARTERS:
        zips.append(("archive_quarter",
                     zipfile.ZipFile(raw / n.removesuffix(".zip").lower() / n)))
    assets = json.loads((raw / "kraken_api" / "AssetPairs.json").read_text())["result"]
    listed = {v["altname"]: v.get("wsname", "") for v in assets.values()}
    status = {v["altname"]: v.get("status", "") for v in assets.values()
              if v.get("wsname", "").endswith("/USD")}
    tokenized = {v["altname"] for v in assets.values()
                 if v.get("aclass_base", "currency") != "currency"}
    members: dict[tuple[str, int], list] = {}
    for origin, z in zips:
        for info in z.infolist():
            m = re.fullmatch(r"(?:.*/)?([^/]+)_(1440|60)\.csv", info.filename)
            if m and m.group(1).endswith("USD"):
                members.setdefault((m.group(1), int(m.group(2))), []).append((origin, z, info))
    names = {p for p, _ in members} | set(status)
    pairs = sorted(p for p in names if kraken_usd_base(p, listed))
    daily, checks = [], []
    for i, pair in enumerate(pairs):
        base = kraken_usd_base(pair, listed)
        coin = KRAKEN_COIN.get(base, base)
        kind = "tokenized" if pair in tokenized else asset_kind(coin)
        frames = {}
        for interval in (1440, 60):
            step = interval * 60
            parts = [parse_kraken_csv(z.read(info)).assign(origin=origin)
                     for origin, z, info in members.get((pair, interval), []) if info.file_size]
            api_file = raw / "kraken_api" / str(interval) / f"{pair}.json"
            api = None
            if api_file.exists():
                api = parse_kraken_api(api_file.read_text(), step, api_file.stat().st_mtime)
                api = api[api["bar_start"] + pd.Timedelta(seconds=step) <= END]
            if not parts and (api is None or api.empty):
                continue
            d, stats = merge_kraken(parts, api)
            d = d[d["bar_start"] + pd.Timedelta(seconds=step) <= END]
            if len(d):
                frames[interval] = d.assign(coin=coin, pair=pair, kind=kind)
                checks.append({"pair": pair, "interval": interval, "bars": len(d), **stats})
        if 1440 not in frames:
            continue
        d = to_daily(frames[1440])
        if 60 in frames:
            h = stamp(frames[60], HOUR).reset_index(drop=True)
            d = d.join(day_totals(h)[["hours_traded", "dollar_volume"]], on="date")
            save_clean(h, DS, f"kraken_hourly/{pair}")
        else:
            d = d.assign(hours_traded=np.nan, dollar_volume=np.nan)
        # days without hourly bars (from 2026-10-01 to the API's 720-hour window)
        d["dollar_volume"] = d["dollar_volume"].fillna(d["volume"] * d[PRICES].mean(axis=1))
        daily.append(d)
        if i % 100 == 0:
            print("kraken build", i, len(pairs), flush=True)
    d = pd.concat(daily, ignore_index=True)
    save_clean(d, DS, "kraken_daily")
    report = {"pairs": int(d["pair"].nunique()), "listed_now": status, "checks": checks}
    (dataset_dir(DS) / "clean" / "kraken_build.json").write_text(json.dumps(report))
    print("kraken clean:", report["pairs"], "USD pairs", flush=True)


# ---------------------------------------------------------------------------------- build Binance
def _bn_zips(kind: str, sym: str, itv: str) -> list[Path]:
    root = dataset_dir(DS) / "raw" / "binance" / "spot"
    return sorted((root / "monthly" / kind / sym / itv).glob("*.zip")) + sorted(
        (root / "daily" / kind / sym / itv).glob("*.zip"))


def _bn_frame(files: list[Path], step: int, problems: list) -> pd.DataFrame | None:
    parts = []
    for f in files:
        try:
            parts.append(parse_binance_klines(f.read_bytes()))
        except (ValueError, zipfile.BadZipFile) as exc:
            problems.append({"file": f.name, "why": f"{type(exc).__name__}: {exc}"})
    if not parts:
        return None
    d = pd.concat(parts, ignore_index=True)
    d = d[d["bar_start"] + pd.Timedelta(seconds=step) <= END].sort_values("bar_start")
    dup = d["bar_start"].duplicated(keep="last")
    if dup.any():
        problems.append({"file": files[0].parent.parent.name, "why": "duplicate bars",
                         "n": int(dup.sum()), "step": step})
    return d[~dup].reset_index(drop=True)


def build_binance() -> None:
    """Clean whatever has been downloaded so far (re-run when the download is complete)."""
    raw = dataset_dir(DS) / "raw" / "binance"
    syms = json.loads((raw / "manifest" / "symbols.json").read_text(encoding="utf-8"))
    problems: list = []
    daily, partial, hourly = [], [], 0
    for sym in (s for s in syms["spot"] if s.endswith("USDT") and s.isascii()):
        man = raw / "manifest" / f"spot_1d_{sym}.json"
        files = _bn_zips("klines", sym, "1d")
        if not man.exists() or not files:
            continue
        monthly = [f for f in files if re.search(r"-\d{4}-\d{2}\.zip$", f.name)]
        if len(monthly) < len(json.loads(man.read_text())):
            partial.append(sym)  # only the first and last month so far
            continue
        d = _bn_frame(files, DAY, problems)
        daily.append(to_daily(d).assign(coin=sym.removesuffix("USDT"), symbol=sym))
        hman = raw / "manifest" / f"spot_1h_{sym}.json"
        hfiles = _bn_zips("klines", sym, "1h")
        monthly = [f for f in hfiles if re.search(r"-\d{4}-\d{2}\.zip$", f.name)]
        if hman.exists() and len(monthly) >= len(json.loads(hman.read_text())):
            h = _bn_frame(hfiles, HOUR, problems)
            save_clean(stamp(h, HOUR).assign(coin=sym.removesuffix("USDT"), symbol=sym), DS,
                       f"binance_hourly/{sym}")
            hourly += 1
    if daily:
        save_clean(pd.concat(daily, ignore_index=True), DS, "binance_daily")
    (dataset_dir(DS) / "clean" / "binance_build.json").write_text(json.dumps(
        {"built": now_utc(), "daily_complete": len(daily), "daily_partial": len(partial),
         "hourly_complete": hourly, "problems": problems}))
    print("binance clean: daily complete for", len(daily), "symbols; still partial",
          len(partial), "; problems", len(problems), flush=True)


def build_funding() -> None:
    root = dataset_dir(DS) / "raw" / "binance" / "futures" / "um" / "monthly" / "fundingRate"
    man = dataset_dir(DS) / "raw" / "binance" / "manifest"
    parts, done = [], 0
    for folder in sorted(p for p in root.iterdir() if p.is_dir()):
        files = sorted(folder.glob("*.zip"))
        listed = man / f"funding_{folder.name}.json"
        if not files or len(files) < len(json.loads(listed.read_text())):
            continue
        d = pd.concat([parse_funding(f.read_bytes()) for f in files], ignore_index=True)
        d = d[d["time"] < END].sort_values("time").drop_duplicates("time", keep="last")
        parts.append(d.assign(symbol=folder.name))
        done += 1
    save_clean(pd.concat(parts, ignore_index=True), DS, "funding")
    print("funding clean:", done, "symbols", flush=True)


# ---------------------------------------------------------------------------------- build listing
LEVERAGED = re.compile(r"^(.+?)(UP|DOWN|BULL|BEAR)$|^(BULL|BEAR)$")
NOT_LEVERAGED = {"JUP", "SYRUP"}


def binance_kind(base: str, first_month: str = "") -> str:
    """``first_month`` (YYYY-MM) of the pair's monthly files tells tokenized securities apart."""
    if LEVERAGED.match(base) and base not in NOT_LEVERAGED:
        return "leveraged_token"
    if base.endswith("B") and first_month >= TOKENIZED_SINCE:
        return "tokenized"
    if base in NOT_COINS:
        return "stablecoin"
    return asset_kind(base)


def build_listing() -> None:
    """One row per exchange and USD(T) pair: first and last bar, still trading at the end."""
    root = dataset_dir(DS)
    rows = []
    raw = root / "raw" / "binance"
    syms = json.loads((raw / "manifest" / "symbols.json").read_text(encoding="utf-8"))
    for sym in (s for s in syms["spot"] if s.endswith("USDT")):
        man = raw / "manifest" / f"spot_1d_{sym}.json"
        if not sym.isascii() or not man.exists():
            continue
        keys = json.loads(man.read_text())
        if not keys:
            continue
        ends = [raw / k["key"].removeprefix("data/") for k in (keys[0], keys[-1])]
        if not all(p.exists() for p in ends):
            continue
        first = parse_binance_klines(ends[0].read_bytes())["bar_start"].min()
        last = parse_binance_klines(ends[1].read_bytes())["bar_start"].max()
        base = sym.removesuffix("USDT")
        kind = binance_kind(base, first.strftime("%Y-%m"))
        rows.append(("binance", sym, base, "USDT", kind, first, last,
                     bool(last < pd.Timestamp("2026-11-30", tz="UTC"))))
    kd = read_clean(DS, "kraken_daily")
    for pair, g in kd.groupby("pair", observed=True):
        last = g["bar_start"].max()
        rows.append(("kraken", pair, g["coin"].iloc[0], "USD", g["kind"].iloc[0],
                     g["bar_start"].min(), last, bool(last < END - pd.Timedelta(days=14))))
    bd = read_clean(DS, "bitstamp_daily")
    for coin, g in bd.groupby("coin"):
        last = g["bar_start"].max()
        rows.append(("bitstamp", f"{coin}USD", coin, "USD", "coin", g["bar_start"].min(), last,
                     bool(last < END - pd.Timedelta(days=14))))
    t = pd.DataFrame(rows, columns=["exchange", "symbol", "coin", "quote", "kind", "first_bar",
                                    "last_bar", "delisted"])
    now = json.loads((root / "clean" / "kraken_build.json").read_text())["listed_now"]
    t["status_now"] = [now.get(x, "not listed") if e == "kraken" else ""
                       for e, x in zip(t["exchange"], t["symbol"], strict=True)]
    t["first_bar"] = t["first_bar"].dt.tz_localize(None)
    t["last_bar"] = t["last_bar"].dt.tz_localize(None)
    save_clean(t, DS, "listing")
    print("listing:", t.groupby("exchange").size().to_dict(), flush=True)


# ----------------------------------------------------------------------------------------- checks
CHECK_COINS = ["BTC", "ETH", "LTC", "XRP", "XMR", "BCH", "ETC", "DASH", "ZEC", "EOS"]
ORDER_USD = 5_000
PUBLISHED = {  # label: (value, UTC moment the number refers to, document)
    "BRRNY 2024-12-31 16:00 New York": (93_730.35, "2024-12-31 21:00",
                                       "sec.gov CIK 1763415, bitb-20241231.htm"),
    "IBIT principal-market price 2024-12-31 23:59 New York": (
        93_365.36, "2025-01-01 05:00", "sec.gov CIK 1980994, bit20241231_10k.htm"),
}


def _runs(days: pd.DatetimeIndex, freq: str) -> list[tuple[str, str, int]]:
    """Consecutive missing stamps as (first, last, length), longest first."""
    if not len(days):
        return []
    s = pd.Series(days)
    group = (s.diff() != pd.Timedelta(1, freq)).cumsum()
    out = [(str(g.iloc[0]), str(g.iloc[-1]), len(g)) for _, g in s.groupby(group)]
    return sorted(out, key=lambda r: -r[2])


def _daily_vs_hourly(d: pd.DataFrame, h: pd.DataFrame) -> dict:
    """Share of days whose daily close equals the last traded hour of day date + shift."""
    t = day_totals(h.reset_index() if "bar_start" not in h else h)
    out = {}
    for shift in (-1, 0, 1):
        x = t["h_close"].copy()
        x.index = x.index - pd.Timedelta(days=shift)
        both = pd.concat([d.set_index("date")["close"], x], axis=1, join="inner").dropna()
        out[f"close_match_shift_{shift}"] = float(
            (np.abs(both["close"] / both["h_close"] - 1) < 1e-4).mean())
    both = d.set_index("date").join(t[["h_open", "h_high", "h_low", "h_close", "h_volume"]],
                                   how="inner")
    out["days_compared"] = len(both)
    for a, b_ in (("open", "h_open"), ("high", "h_high"), ("low", "h_low"), ("close", "h_close"),
                  ("volume", "h_volume")):
        rel = np.abs(both[a] / both[b_] - 1)
        out[f"{a}_differs_1pct"] = int((rel > 0.01).sum())
    return out


def _wicks(h: pd.DataFrame) -> pd.DataFrame:
    """Hours whose low or high lies far from the closes of both neighbouring traded hours."""
    h = h[h["volume"] > 0].sort_values("bar_start").reset_index(drop=True)
    lo = np.minimum(h["close"].shift(1), h["close"].shift(-1))
    hi = np.maximum(h["close"].shift(1), h["close"].shift(-1))
    bad = (h["low"] < 0.8 * np.minimum(lo, h["close"])) | (
        h["high"] > 1.25 * np.maximum(hi, h["close"]))
    return h[bad]


def _series_check(source: str, coin: str) -> tuple[dict, dict] | None:
    """Quality numbers and dollar volume of one coin on one exchange; None if it is not there."""
    import loaders_crypto as lc

    try:
        d = lc.load_crypto_daily(coin, source, keep_empty=True).reset_index()
        h = lc.load_crypto_hourly(coin, source, keep_empty=True).reset_index()
    except (KeyError, FileNotFoundError):
        return None
    h["bar_start"] = pd.to_datetime(h["bar_start"], utc=True)
    traded = d[d["volume"] > 0]
    idx = pd.DatetimeIndex(traded["date"])
    cal = pd.date_range(idx[0], idx[-1], freq="D")
    ht = h[h["volume"] > 0]
    hcal = pd.date_range(ht["bar_start"].min(), ht["bar_start"].max(), freq="h")
    missing_h = hcal.difference(pd.DatetimeIndex(ht["bar_start"]))
    close = traded.set_index("date")["close"]
    step = close.pct_change(fill_method=None)
    bad_ohlc = ((traded["high"] < traded[["open", "close"]].max(axis=1) - 1e-12)
                | (traded["low"] > traded[["open", "close"]].min(axis=1) + 1e-12))
    same = close.diff() == 0
    stale = same.groupby((~same).cumsum()).sum()
    w = _wicks(h)
    series = {
        "source": source, "coin": coin, "first": str(idx[0].date()),
        "last": str(idx[-1].date()), "days": len(traded),
        "days_without_trade": len(cal) - len(traded),
        "day_gaps": _runs(cal.difference(idx), "D")[:5],
        "duplicates": int(idx.duplicated().sum()),
        "nonpositive": int((traded[PRICES] <= 0).any(axis=1).sum()),
        "ohlc_inconsistent": int(bad_ohlc.sum()),
        "jumps_over_25pct": {str(k.date()): round(float(v), 3)
                             for k, v in step[step.abs() > 0.25].items()},
        "longest_unchanged_close_days": int(stale.max()),
        "hours": len(ht), "hours_without_trade": len(missing_h),
        "hour_gaps": _runs(missing_h, "h")[:6],
        "wick_hours": len(w),
        "wicks": [[str(r.bar_start), r.low, r.high, r.close]
                  for r in w.head(8).itertuples()],
        "daily_vs_hourly": _daily_vs_hourly(d[d["volume"] > 0], ht)}
    dv = traded.set_index("date")["dollar_volume"]
    month = dv.resample("MS").median()
    ok = month >= 100 * ORDER_USD
    last_bad = month.index[~ok][-1] if (~ok).any() else None
    since = ok.index[ok.index > last_bad] if last_bad is not None else ok.index
    liquidity = {
        "source": source, "coin": coin,
        "median_daily_dollar_volume_by_year": {
            int(y): round(float(v)) for y, v in dv.groupby(dv.index.year).median().items()},
        "first_month_order_below_1pct_of_median_day": (
            str(ok.index[ok][0].date())[:7] if ok.any() else None),
        "below_it_never_again_from": str(since[0].date())[:7] if len(since) else None}
    return series, liquidity


def _agreement(coin: str, pairs: tuple[tuple[str, str], ...]) -> list[dict]:
    """Relative difference of daily closes on common days, per pair of exchanges."""
    import loaders_crypto as lc

    closes = {}
    for source in lc.SOURCES:
        try:
            closes[source] = lc.load_crypto_daily(coin, source)["close"]
        except (KeyError, FileNotFoundError):
            pass
    out = []
    for a, b_ in pairs:
        if a not in closes or b_ not in closes:
            continue
        both = pd.concat([closes[a], closes[b_]], axis=1, join="inner").dropna()
        rel = np.abs(both.iloc[:, 0] / both.iloc[:, 1] - 1)
        if not len(rel):
            continue
        by_year = rel.groupby(rel.index.year).median()
        out.append({
            "coin": coin, "pair": f"{a}/{b_}", "days": len(rel),
            "median": float(rel.median()), "p99": float(rel.quantile(0.99)),
            "max": float(rel.max()), "max_date": str(rel.idxmax().date()),
            "days_over_2pct": int((rel > 0.02).sum()),
            "median_by_year": {int(y): round(float(v), 5) for y, v in by_year.items()}})
    return out


def _published(sources: tuple[str, ...]) -> list[dict]:
    import loaders_crypto as lc

    out = []
    for label, (value, moment, doc) in PUBLISHED.items():
        t = pd.Timestamp(moment, tz="UTC")
        for source in sources:
            try:
                h = lc.load_crypto_hourly("BTC", source)
                got = float(h["close"].loc[:t].iloc[-1])
                wrong = {f"{k}h": float(h["close"].loc[:t + pd.Timedelta(hours=k)].iloc[-1])
                         / value - 1 for k in (-24, -5, 5, 24)}
            except (KeyError, FileNotFoundError):
                continue
            out.append({"number": label, "published": value, "document": doc,
                        "source": source, "ours": got, "diff": got / value - 1,
                        "diff_if_shifted": wrong})
    return out


EXCHANGE_PAIRS = (("bitstamp", "kraken"), ("bitstamp", "binance"), ("kraken", "binance"))


def checks() -> None:
    """All three exchanges, priority coins: clean/checks.json."""
    import loaders_crypto as lc

    out: dict = {"series": [], "agreement": [], "published": [], "liquidity": []}
    for source in lc.SOURCES:
        for coin in CHECK_COINS:
            res = _series_check(source, coin)
            if res:
                out["series"].append(res[0])
                out["liquidity"].append(res[1])
    for coin in CHECK_COINS:
        out["agreement"] += _agreement(coin, EXCHANGE_PAIRS)
    out["published"] = _published(lc.SOURCES)
    (dataset_dir(DS) / "clean" / "checks.json").write_text(json.dumps(out, indent=1))
    print("checks written", flush=True)


def _bn_download_state() -> dict:
    """Files listed by the bucket against files on disk, per kind, and failed downloads."""
    root = dataset_dir(DS)
    raw = root / "raw" / "binance"
    out = {}
    for kind in ("spot_1d", "spot_1h", "funding"):
        listed = missing = symbols = 0
        for man in (raw / "manifest").glob(f"{kind}_*.json"):
            keys = json.loads(man.read_text())
            symbols += 1
            listed += len(keys)
            missing += sum(not (raw / k["key"].removeprefix("data/")).exists() for k in keys)
        out[kind] = {"symbols_listed": symbols, "files_listed": listed, "files_missing": missing}
    log = root / "binance_failures.jsonl"
    out["failed_requests"] = len(log.read_text().splitlines()) if log.exists() else 0
    prov = root / "provenance.jsonl"
    rows = {}
    for line in prov.read_text(encoding="utf-8").splitlines() if prov.exists() else []:
        r = json.loads(line)
        if "data.binance.vision" in r["url"]:
            rows[r["url"]] = rows.get(r["url"], False) or bool(r.get("sha256_published_ok"))
    out["files_fetched"] = len(rows)
    out["files_with_published_sha256_compared"] = sum(rows.values())
    return out


def _bn_all_pairs() -> dict:
    """Every pair of the daily table: duplicates, bad prices, gaps, days without a trade."""
    d = read_clean(DS, "binance_daily")
    bad_ohlc = ((d["high"] < d[["open", "close"]].max(axis=1) * (1 - 1e-12))
                | (d["low"] > d[["open", "close"]].min(axis=1) * (1 + 1e-12)))
    gaps = {}
    for sym, g in d.groupby("symbol", observed=True):
        days = pd.DatetimeIndex(g["date"])
        miss = len(pd.date_range(days.min(), days.max(), freq="D").difference(days))
        if miss:
            gaps[sym] = miss
    return {"pairs": int(d["symbol"].nunique()), "rows": len(d),
            "first": str(d["date"].min().date()), "last": str(d["date"].max().date()),
            "duplicate_rows": int(d.duplicated(["symbol", "date"]).sum()),
            "nonpositive_price_rows": int((d[PRICES] <= 0).any(axis=1).sum()),
            "ohlc_inconsistent_rows": int(bad_ohlc.sum()),
            "zero_volume_rows": int((d["volume"] <= 0).sum()),
            "pairs_with_missing_days": len(gaps),
            "most_missing_days": dict(sorted(gaps.items(), key=lambda kv: -kv[1])[:15])}


def _bn_funding() -> dict:
    f = read_clean(DS, "funding")
    return {"symbols": int(f["symbol"].nunique()), "rows": len(f),
            "first": str(f["time"].min()), "last": str(f["time"].max()),
            "duplicate_rows": int(f.duplicated(["symbol", "time"]).sum()),
            "interval_hours_rows": {str(k): int(v) for k, v in
                                    f["interval_hours"].value_counts().items()},
            "rate_min": float(f["rate"].min()), "rate_max": float(f["rate"].max()),
            "rate_missing": int(f["rate"].isna().sum())}


def _bn_selected() -> dict:
    """The pairs chosen by the volume rule that still have no hourly table."""
    root = dataset_dir(DS)
    sel = json.loads((root / "raw" / "binance" / "manifest" / "selected.json").read_text())
    hourly = root / "clean" / "binance_hourly"
    return {"rule": sel["rule"], "selected": len(sel["symbols"]),
            "without_hourly_table": [x for x in sel["symbols"]
                                     if not (hourly / f"{x}.parquet").exists()]}


def checks_binance(errors: dict | None = None) -> None:
    """Checks of the Binance tables: clean/checks_binance.json, written even if one fails.

    A check that could not run is listed under ``errors``; its key is then absent.
    """
    root = dataset_dir(DS)
    out: dict = {"run_at": now_utc(), "errors": dict(errors or {})}

    def series() -> list:
        return [r[0] for c in CHECK_COINS if (r := _series_check("binance", c))]

    def agreement() -> list:
        pairs = tuple(p for p in EXCHANGE_PAIRS if "binance" in p)
        return [row for c in CHECK_COINS for row in _agreement(c, pairs)]

    for name, fn in (
            ("download", _bn_download_state),
            ("build", lambda: json.loads((root / "clean" / "binance_build.json").read_text())),
            ("all_pairs_daily", _bn_all_pairs), ("series", series), ("agreement", agreement),
            ("published", lambda: _published(("binance",))), ("funding", _bn_funding),
            ("selected_pairs", _bn_selected)):
        try:
            out[name] = fn()
        except Exception as exc:  # a check that cannot run is itself a result
            out["errors"][name] = f"{type(exc).__name__}: {exc}"
    (root / "clean").mkdir(parents=True, exist_ok=True)
    (root / "clean" / "checks_binance.json").write_text(json.dumps(out, indent=1))
    print("checks_binance written, errors:", out["errors"], flush=True)


def count_kraken_bars() -> None:
    """Reproduce the archive's own manifest: number of pairs and of bars over all intervals."""
    z = zipfile.ZipFile(Concat([dataset_dir(DS) / "raw" / "kraken_full" / n
                                for n in KRAKEN_PARTS]))
    manifest = json.loads(z.read("MANIFEST.json"))
    pairs, rows, files = set(), 0, 0
    for info in z.infolist():
        m = re.fullmatch(r"(.+)_(\d+)\.csv", info.filename)
        if not m:
            continue
        pairs.add(m.group(1))
        files += 1
        last = b"\n"
        with z.open(info) as fh:
            while chunk := fh.read(1 << 22):
                rows += chunk.count(b"\n")
                last = chunk[-1:]
        rows += last != b"\n"
    res = {"published": {k: manifest[k] for k in ("pairs", "files", "rows", "coverage")},
           "counted": {"pairs": len(pairs), "files": files, "rows": rows}}
    (dataset_dir(DS) / "clean" / "kraken_manifest_check.json").write_text(json.dumps(res))
    print(res, flush=True)


# ------------------------------------------------------------------------------------- dispatcher
STEPS: dict[str, object] = {"bitstamp": bitstamp, "kraken-archive": kraken_archive,
                            "kraken-api": kraken_api, "binance": binance_unattended,
                            "build-bitstamp": build_bitstamp, "build-kraken": build_kraken,
                            "build-binance": build_binance, "build-funding": build_funding,
                            "build-listing": build_listing, "checks": checks,
                            "finish": finish, "check-binance": checks_binance,
                            "count-kraken": count_kraken_bars}


if __name__ == "__main__":
    for step_name in sys.argv[1:] or ["help"]:
        if step_name not in STEPS:
            print(__doc__)
            sys.exit(1)
        STEPS[step_name]()
