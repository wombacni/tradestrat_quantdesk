"""Plan, download and prepare the Binance public archive (data.binance.vision).

    python scripts/data/crypto_archive.py plan              listings only: counts, sizes, files
    python scripts/data/crypto_archive.py pull --tier A     download (resumable, checksummed)
    python scripts/data/crypto_archive.py prepare --tier A  parquet, identities, QUALITY.md
    python scripts/data/crypto_archive.py status

Settings: config/crypto_archive.yaml.
Terms and limits: docs/research/next-level/data/crypto_archive.md. No key and no account.
Everything is written under <store>/ext/crypto_archive, never under ext/crypto.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import hashlib
import http.client
import io
import json
import os
import random
import re
import shutil
import sys
import threading
import time
import urllib.error
import urllib.parse
import xml.etree.ElementTree as ET
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import yaml

REPO = Path(__file__).resolve().parents[2]
CONFIG = REPO / "config" / "crypto_archive.yaml"
TREE = {"spot": "data/spot", "um": "data/futures/um"}
STEP = {"1m": "1min", "5m": "5min", "1h": "1h", "1d": "1D"}
KLINE_COLS = [
    "open_time",
    "open",
    "high",
    "low",
    "close",
    "volume",
    "close_time",
    "quote_volume",
    "trades",
    "taker_buy_base",
    "taker_buy_quote",
    "ignore",
]
AGG_COLS = ["agg_id", "price", "qty", "first_id", "last_id", "time", "buyer_maker", "best_match"]
DATE_RE = re.compile(r"-(\d{4}-\d{2}(?:-\d{2})?)\.zip$")


class Stop(RuntimeError):
    """The server told us to stop, or the disk is nearly full."""


def load_config(path: Path = CONFIG) -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def default_root(cfg: dict) -> Path:
    if os.environ.get("QUANTDESK_STORE"):
        store = Path(os.environ["QUANTDESK_STORE"])
    else:
        store = REPO / "data" / "store"
        if not store.exists():  # a git worktree: the store lives in the main checkout
            for parent in REPO.parents:
                if (parent / "data" / "store").is_dir():
                    store = parent / "data" / "store"
                    break
    return store / cfg["root"]


def check_root(root: Path) -> Path:
    parts = Path(root).resolve().parts
    if any(a == "ext" and b == "crypto" for a, b in zip(parts, parts[1:], strict=False)):
        raise Stop("ext/crypto belongs to the earlier build and is never written")
    return Path(root)


# ---------------------------------------------------------------- network


class Http:
    """GET with a shared rate limit and retries."""

    def __init__(self, rps: float, retries: int = 4, timeout: int = 120):
        self.gap, self.retries, self.timeout = 1.0 / rps, retries, timeout
        self.lock, self.next = threading.Lock(), 0.0
        self.stopped = threading.Event()
        self.local = threading.local()

    def _open(self, url: str) -> bytes:
        """One GET on a connection kept open per thread (the listings are thousands of calls)."""
        u = urllib.parse.urlsplit(url)
        pool = self.local.__dict__.setdefault("pool", {})
        conn = pool.get(u.netloc)
        if conn is None:
            conn = pool[u.netloc] = http.client.HTTPSConnection(u.netloc, timeout=self.timeout)
        try:
            conn.request("GET", u.path + (f"?{u.query}" if u.query else ""))
            r = conn.getresponse()
            body = r.read()
        except (OSError, http.client.HTTPException):
            conn.close()
            pool.pop(u.netloc, None)
            raise
        if r.status != 200:
            raise urllib.error.HTTPError(url, r.status, r.reason, r.headers, None)
        return body

    def get(self, url: str) -> bytes:
        last = None
        for attempt in range(self.retries + 1):
            if self.stopped.is_set():
                raise Stop("stopped")
            with self.lock:
                wait = self.next - time.monotonic()
                self.next = max(self.next, time.monotonic()) + self.gap
            if wait > 0:
                time.sleep(wait)
            try:
                return self._open(url)
            except urllib.error.HTTPError as e:
                if e.code in (403, 418, 429, 451):
                    self.stopped.set()
                    raise Stop(f"HTTP {e.code} for {url}: stop, do not work around it") from e
                if e.code == 404:
                    raise
                last = e
            except (OSError, http.client.HTTPException) as e:
                last = e
            time.sleep(2**attempt)
        raise RuntimeError(f"failed after {self.retries + 1} tries: {url}: {last}")


def parse_listing(xml: bytes) -> tuple[list[str], list[tuple[str, int]], str | None]:
    """(sub-folders, [(key, size)], next marker or None) of one S3 listing page."""
    top = ET.fromstring(xml)
    ns = top.tag.split("}")[0] + "}" if top.tag.startswith("{") else ""
    folders = [p.findtext(f"{ns}Prefix") for p in top.findall(f"{ns}CommonPrefixes")]
    keys = [
        (c.findtext(f"{ns}Key"), int(c.findtext(f"{ns}Size"))) for c in top.findall(f"{ns}Contents")
    ]
    marker = None
    if top.findtext(f"{ns}IsTruncated") == "true":
        marker = top.findtext(f"{ns}NextMarker") or (keys[-1][0] if keys else folders[-1])
    return folders, keys, marker


class Lister:
    """Bucket listings, cached in <root>/listing so a second plan costs no requests."""

    def __init__(self, list_url: str, root: Path, http: Http, refresh: bool = False):
        self.url, self.dir, self.http, self.refresh = (
            list_url,
            Path(root) / "listing",
            http,
            refresh,
        )
        self.dir.mkdir(parents=True, exist_ok=True)

    def list(self, prefix: str, start: str = "") -> dict:
        cache = self.dir / (hashlib.sha1(f"{prefix}|{start}".encode()).hexdigest() + ".json.gz")
        if cache.exists() and not self.refresh:
            return json.loads(gzip.decompress(cache.read_bytes()))
        folders, keys, marker = [], [], start
        while True:
            q = urllib.parse.urlencode({"delimiter": "/", "prefix": prefix, "marker": marker})
            f, k, marker = parse_listing(self.http.get(f"{self.url}?{q}"))
            folders += f
            keys += k
            if marker is None:
                break
        out = {"folders": folders, "files": [(k, s) for k, s in keys if k.endswith(".zip")]}
        cache.write_bytes(gzip.compress(json.dumps(out).encode()))
        return out

    def symbols(self, prefix: str) -> list[str]:
        return [f.rstrip("/").rsplit("/", 1)[1] for f in self.list(prefix)["folders"]]


# ---------------------------------------------------------------- universe


def split_symbol(symbol: str, quote: str) -> tuple[str, int] | None:
    """(base, settled count) of a symbol with this quote; None for other quotes and dated ones."""
    settled = 0
    while symbol.endswith("SETTLED"):
        symbol, settled = symbol[: -len("SETTLED")], settled + 1
    if "_" in symbol or not symbol.endswith(quote) or symbol == quote:
        return None
    return symbol[: -len(quote)], settled


def base_and_multiplier(base: str, u: dict) -> tuple[str, int]:
    for prefix, mult in sorted(u["multiplier_prefixes"].items(), key=lambda kv: -len(kv[0])):
        if base.startswith(prefix) and len(base) > len(prefix):
            return base[len(prefix) :], mult
    return base, 1


def excluded(base: str, market: str, u: dict, all_bases: set[str]) -> str | None:
    if base in u["stable_and_fiat"]:
        return "stable_or_fiat"
    if base in u["wrapped_and_commodity"]:
        return "wrapped_or_commodity"
    if market == "um" and base in u["not_crypto_um"]:
        return "not_crypto"
    if market == "spot":
        if base in u["leveraged_exact"]:
            return "leveraged_token"
        for end in u["leveraged_endings"]:
            if base.endswith(end) and base[: -len(end)] in all_bases:
                return "leveraged_token"
    return None


def identity(symbol: str, market: str, when: dt.date, cfg: dict) -> tuple[str, float]:
    """(asset, units per unit of the asset) of a symbol on a day."""
    u = cfg["universe"]
    parsed = split_symbol(symbol, u["quote"])
    base, mult = base_and_multiplier(parsed[0] if parsed else symbol, u)
    for r in cfg.get("renames", []):
        if r["symbol"] != symbol or r.get("market", market) != market:
            continue
        if "from" in r and when < _date(r["from"]):
            continue
        if "until" in r and when >= _date(r["until"]):
            continue
        return r["asset"], float(r.get("units_per_new", mult))
    return base, float(mult)


def _date(x) -> dt.date:
    return x if isinstance(x, dt.date) else dt.date.fromisoformat(str(x))


def file_date(key: str) -> str:
    m = DATE_RE.search(key)
    return m.group(1) if m else ""


def dated(files: list) -> list:
    """Only files named by a month or a day; the bucket also holds a few stray copies."""
    return [(k, s) for k, s in files if file_date(k)]


def next_month(month: str) -> str:
    y, m = int(month[:4]), int(month[5:7])
    return f"{y + m // 12}-{m % 12 + 1:02d}"


# ---------------------------------------------------------------- plan


class Planner:
    def __init__(self, cfg: dict, lister: Lister, say=print):
        self.cfg, self.ls, self.say = cfg, lister, say
        self.pool = ThreadPoolExecutor(cfg["polite"]["list_workers"])

    def universe(self) -> pd.DataFrame:
        """One row per market and symbol with the configured quote, excluded ones marked."""
        u, rows = self.cfg["universe"], []
        for market in u["markets"]:
            found: dict[str, None] = {}
            for period in ("monthly", "daily"):
                found.update(dict.fromkeys(self.ls.symbols(f"{TREE[market]}/{period}/klines/")))
            for s in found:
                p = split_symbol(s, u["quote"])
                if p:
                    rows.append({"market": market, "symbol": s, "base": p[0]})
        frame = pd.DataFrame(rows)
        bases = set(frame["base"])
        frame["excluded"] = [
            excluded(base_and_multiplier(b, u)[0], m, u, bases)
            for b, m in zip(frame["base"], frame["market"], strict=True)
        ]
        return frame

    def series(
        self, market: str, kind: str, symbol: str, interval: str | None = None, monthly: bool = True
    ) -> list[tuple[str, int]]:
        """Monthly files plus the daily files of the months after the last monthly one."""
        tail = f"{symbol}/{interval}/" if interval else f"{symbol}/"
        name = interval or kind
        files: list = []
        if monthly:
            files = self.ls.list(f"{TREE[market]}/monthly/{kind}/{tail}")["files"]
        if kind == "fundingRate":
            return dated(files)
        prefix = f"{TREE[market]}/daily/{kind}/{tail}"
        start = ""
        if monthly:
            last = max((file_date(k) for k, _ in files), default="")
            if last and last < self.newest_month:
                return dated(files)  # ended before the newest month: no daily files can follow
            start = f"{prefix}{symbol}-{name}-{next_month(self.newest_month)}"
        return dated(files + self.ls.list(prefix, start)["files"])

    def first_month(self, market: str, symbol: str) -> str:
        files = self.series(market, "klines", symbol, "1d")
        return min((file_date(k)[:7] for k, _ in files), default="")

    def drop_shares(self, uni: pd.DataFrame) -> pd.DataFrame:
        """Binance also lists shares: perpetuals under the ticker, spot tokens with a trailing B."""
        u = self.cfg["universe"]
        kept = uni["excluded"].isna()
        base = uni["base"].map(lambda b: base_and_multiplier(b, u)[0])
        coins = set(base[kept & (uni["market"] == "spot")]) | set(u["um_coins_without_spot"])
        token = u["share_tokens_spot"]
        for i in uni.index[kept]:
            market, symbol = uni.at[i, "market"], uni.at[i, "symbol"]
            if market == "um" and base[i] not in coins:
                if self.first_month(market, symbol) >= u["um_shares_listed_from"]:
                    uni.at[i, "excluded"] = "new_perpetual_not_a_known_coin"
            elif market == "spot" and base[i].endswith(token["ending"]):
                if self.first_month(market, symbol) >= token["listed_from"]:
                    uni.at[i, "excluded"] = "tokenised_share"
        return uni

    def collect(self, jobs: list[tuple], tier: str) -> list[dict]:
        def one(job):
            market, kind, symbol, interval, monthly = job
            return [
                {
                    "tier": tier,
                    "market": market,
                    "kind": kind,
                    "interval": interval or "",
                    "symbol": symbol,
                    "date": file_date(k),
                    "key": k,
                    "size": s,
                }
                for k, s in self.series(market, kind, symbol, interval, monthly)
            ]

        out: list = []
        for n, rows in enumerate(self.pool.map(one, jobs)):
            out += rows
            if n and n % 500 == 0:
                self.say(f"  {tier}: {n}/{len(jobs)} series listed")
        return out

    def members(self, uni: pd.DataFrame, agg: pd.DataFrame) -> pd.DataFrame:
        """Tier C: each year the most active and a random draw of the rest, on earlier data."""
        c, rows = self.cfg["tiers"]["C"], []
        for year in c["years"]:
            before = {f"{year - 1}-{m:02d}" for m in (10, 11, 12)}
            q = agg[agg["date"].isin(before)].groupby("symbol")["size"].agg(["sum", "count"])
            q = q[q["count"] == 3].sort_values("sum", ascending=False)
            top = list(q.index[: c["large"]])
            rest = sorted(q.index[c["large"] :])
            rng = random.Random(f"{c['seed']}-{year}")
            draw = rng.sample(rest, min(c["small"], len(rest)))
            rows += [{"year": year, "symbol": s, "group": "large"} for s in top]
            rows += [{"year": year, "symbol": s, "group": "small"} for s in sorted(draw)]
        return pd.DataFrame(rows)

    def run(self) -> dict:
        cfg = self.cfg
        months = self.ls.list(f"{TREE['spot']}/monthly/klines/BTCUSDT/1d/")["files"]
        self.newest_month = max(file_date(k) for k, _ in months)
        uni = self.drop_shares(self.universe())
        inc = uni[uni["excluded"].isna()]
        pairs = list(zip(inc["market"], inc["symbol"], strict=True))
        self.say(
            f"universe: {len(inc)} symbols kept of {len(uni)}; newest month {self.newest_month}"
        )

        a, ta = [], cfg["tiers"]["A"]
        a += self.collect(
            [(m, "klines", s, iv, True) for m, s in pairs for iv in ta["klines"]], "A"
        )
        um = [s for m, s in pairs if m == "um"]
        if ta["funding"]:
            a += self.collect([("um", "fundingRate", s, None, True) for s in um], "A")
        if ta["metrics"]:
            a += self.collect([("um", "metrics", s, None, False) for s in um], "A")
        a = [f for f in a if f["kind"] != "metrics" or f["size"] > cfg["empty_file_bytes"]]

        tb = cfg["tiers"]["B"]
        b = {
            iv: self.collect([(m, "klines", s, iv, True) for m, s in pairs], "B")
            for iv in tb["klines"] + tb.get("report_also", [])
        }

        tc = cfg["tiers"]["C"]
        spot = [s for m, s in pairs if m == "spot"]
        agg = pd.DataFrame(self.collect([("spot", "aggTrades", s, None, True) for s in spot], "C"))
        members = self.members(uni, agg)
        wanted = {(r.symbol, r.year) for r in members.itertuples()}
        c = agg[
            [(s, int(d[:4])) in wanted for s, d in zip(agg["symbol"], agg["date"], strict=True)]
        ]
        c = c.to_dict("records")

        by_base = {}
        for s in um:
            base = base_and_multiplier(
                split_symbol(s, cfg["universe"]["quote"])[0], cfg["universe"]
            )[0]
            by_base.setdefault(base, []).append(s)
        perp: dict[tuple[str, int], str] = {}
        for r in members.itertuples():
            base = base_and_multiplier(
                split_symbol(r.symbol, cfg["universe"]["quote"])[0], cfg["universe"]
            )[0]
            for s in by_base.get(base, []):
                perp[(s, r.year)] = r.symbol
        names = sorted({s for s, _ in perp})
        extra = []
        if tc["book_depth"]:
            files = self.collect([("um", "bookDepth", s, None, False) for s in names], "C")
            extra += [f for f in files if (f["symbol"], int(f["date"][:4])) in perp]
        fut = self.collect([("um", "aggTrades", s, None, True) for s in names], "C")
        fut = [f for f in fut if (f["symbol"], int(f["date"][:4])) in perp]
        c += extra + (fut if tc["futures_aggtrades"] else [])

        return {
            "universe": uni,
            "members": members,
            "A": a,
            "B": b[tb["klines"][0]],
            "C": c,
            "also": {
                **{f"B_{iv}": b[iv] for iv in tb.get("report_also", [])},
                "C_futures_aggTrades": fut,
            },
        }


def life_table(uni: pd.DataFrame, files: list[dict]) -> pd.DataFrame:
    """first and last file date per kept symbol, from the daily-bar files."""
    f = pd.DataFrame([x for x in files if x["kind"] == "klines" and x["interval"] == "1d"])
    span = f.groupby(["market", "symbol"])["date"].agg(first="min", last="max").reset_index()
    out = uni.merge(span, on=["market", "symbol"], how="left")
    newest = f["date"].max()
    recent = next_month(newest[:7])[:4] if len(newest) == 7 else newest
    if len(newest) == 10:
        recent = str(_date(newest) - dt.timedelta(days=14))
    out["delisted"] = out["last"].fillna("").map(lambda d: d != "" and d < recent[: len(d)])
    return out


def summarise(files: list[dict], cfg: dict) -> pd.DataFrame:
    if not files:
        return pd.DataFrame()
    f = pd.DataFrame(files)
    f["what"] = f["market"] + " " + f["kind"] + " " + f["interval"]
    g = f.groupby("what").agg(
        files=("size", "size"),
        symbols=("symbol", "nunique"),
        bytes=("size", "sum"),
        first=("date", "min"),
        last=("date", "max"),
        kind=("kind", "first"),
    )
    g["zip_gb"] = g["bytes"] / 1e9
    g["parquet_gb"] = g["zip_gb"] * g["kind"].map(cfg["parquet_per_zip"])
    return g.drop(columns=["bytes", "kind"])


def hours(files: int, gb: float, cfg: dict) -> float:
    p = cfg["polite"]
    return max(2 * files / p["requests_per_second"], gb * 1000 / p["assumed_mb_per_second"]) / 3600


def write_plan(plan: dict, root: Path, cfg: dict, say=print) -> None:
    out = Path(root) / "plan"
    out.mkdir(parents=True, exist_ok=True)
    life = life_table(plan["universe"], plan["A"])
    life.to_csv(out / "universe.csv", index=False)
    plan["members"].to_csv(out / "tierC_members.csv", index=False)
    lines = [f"plan made {dt.datetime.now(dt.UTC):%Y-%m-%d %H:%M} UTC"]
    for name in ["A", "B", "C", *plan["also"]]:
        files = plan[name] if name in plan else plan["also"][name]
        if name in ("A", "B", "C"):
            with gzip.open(out / f"files_{name}.csv.gz", "wt", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(
                    fh, ["tier", "market", "kind", "interval", "symbol", "date", "key", "size"]
                )
                w.writeheader()
                w.writerows(files)
        s = summarise(files, cfg)
        if s.empty:
            continue
        n, gb = int(s["files"].sum()), float(s["zip_gb"].sum())
        label = f"tier {name}" if name in ("A", "B", "C") else f"option {name} (not in a tier)"
        lines += [
            "",
            f"{label}: {n:,} files, {gb:,.1f} GB zip, {s['parquet_gb'].sum():,.1f} GB parquet "
            f"(estimate), about {hours(n, gb, cfg):.1f} h",
            s.round(2).to_string(),
        ]
    kept = life[life["excluded"].isna()]
    lines += [
        "",
        "excluded symbols:",
        life["excluded"].value_counts().to_string(),
        "",
        "kept symbols by market and year of first file (delisted = no file in the last 14 days):",
        pd.crosstab(
            [kept["market"], kept["first"].str[:4]], kept["delisted"], margins=False
        ).to_string(),
        "",
        "totals:",
        kept.groupby(["market", "delisted"]).size().to_string(),
    ]
    m = plan["members"]
    dead = set(life[(life["market"] == "spot") & life["delisted"]]["symbol"])
    lines += [
        "",
        f"tier C: {m['symbol'].nunique()} different coins over {m['year'].nunique()} years, "
        f"{len(set(m['symbol']) & dead)} of them delisted today",
    ]
    text = "\n".join(lines)
    (out / "plan.txt").write_text(text + "\n", encoding="utf-8")
    say(text)


def read_files(root: Path, tier: str, kinds: list[str] | None = None) -> list[dict]:
    path = Path(root) / "plan" / f"files_{tier}.csv.gz"
    if not path.exists():
        raise Stop(f"{path} is missing: run `plan` first")
    with gzip.open(path, "rt", encoding="utf-8", newline="") as fh:
        rows = [{**r, "size": int(r["size"])} for r in csv.DictReader(fh)]
    return [r for r in rows if not kinds or r["kind"] in kinds]


# ---------------------------------------------------------------- pull


class Ledger:
    """One line per verified file: what makes a pull resumable."""

    def __init__(self, root: Path):
        self.path = Path(root) / "ledger.jsonl"
        self.lock = threading.Lock()
        self.seen: dict[str, dict] = {}
        if self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue  # a line cut off by a kill
                self.seen[r["key"]] = r

    def add(self, rec: dict) -> None:
        with self.lock:
            self.seen[rec["key"]] = rec
            with open(self.path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec) + "\n")


def reduced_path(root: Path, key: str) -> Path:
    return Path(root) / "reduced" / (key[: -len(".zip")] + ".parquet")


def have(root: Path, item: dict, ledger: Ledger) -> bool:
    rec = ledger.seen.get(item["key"])
    if not rec or rec["bytes"] != item["size"]:
        return False
    if rec.get("reduced"):
        return reduced_path(root, item["key"]).exists()
    raw = Path(root) / "raw" / item["key"]
    return raw.exists() and raw.stat().st_size == item["size"]


BIG = threading.Semaphore(2)  # files over 100 MB held and reduced at once


def fetch_one(root: Path, base_url: str, item: dict, http: Http, ledger: Ledger, cfg: dict) -> str:
    if have(root, item, ledger):
        return "kept"
    if item["size"] > 100e6:
        with BIG:
            return download(root, base_url, item, http, ledger, cfg)
    return download(root, base_url, item, http, ledger, cfg)


def download(root: Path, base_url: str, item: dict, http: Http, ledger: Ledger, cfg: dict) -> str:
    key = item["key"]
    url = f"{base_url}/{urllib.parse.quote(key)}"
    want = http.get(url + ".CHECKSUM").decode().split()[0].lower()
    dest = Path(root) / "raw" / key
    body = dest.read_bytes() if dest.exists() else None
    if body is None or hashlib.sha256(body).hexdigest() != want:
        body = http.get(url)
    got = hashlib.sha256(body).hexdigest()
    if got != want:
        return "bad_checksum"
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(".part")
    part.write_bytes(body)
    part.replace(dest)
    rec = {
        "key": key,
        "bytes": len(body),
        "sha256": got,
        "url": url,
        "retrieved_utc": f"{dt.datetime.now(dt.UTC):%Y-%m-%dT%H:%M:%SZ}",
    }
    tc = cfg["tiers"]["C"]
    if item["kind"] in ("aggTrades", "bookDepth") and not tc["keep_raw"]:
        out = reduced_path(root, key)
        out.parent.mkdir(parents=True, exist_ok=True)
        reduce_file(item["kind"], body, tc).to_parquet(out, index=False, compression="zstd")
        dest.unlink()
        rec["reduced"] = True
    ledger.add(rec)
    return "new"


def pull(
    root: Path,
    tier: str,
    cfg: dict,
    http: Http | None = None,
    limit: int | None = None,
    kinds: list[str] | None = None,
    say=print,
) -> dict:
    root = check_root(root)
    p = cfg["polite"]
    http = http or Http(p["requests_per_second"], p["retries"], p["timeout_seconds"])
    root.mkdir(parents=True, exist_ok=True)
    ledger = Ledger(root)
    todo = [f for f in read_files(root, tier, kinds) if not have(root, f, ledger)][:limit]
    say(f"tier {tier}: {len(todo):,} files to fetch, {sum(f['size'] for f in todo) / 1e9:.1f} GB")
    counts = {"new": 0, "kept": 0, "bad_checksum": 0, "failed": 0}
    failures = []

    def one(item):
        if shutil.disk_usage(root).free < p["min_free_gb"] * 1e9:
            http.stopped.set()
            raise Stop(f"less than {p['min_free_gb']} GB free")
        try:
            return item, fetch_one(root, cfg["base_url"], item, http, ledger, cfg), ""
        except Stop:
            raise
        except Exception as e:  # one bad file must not end a run of 100,000
            return item, "failed", repr(e)

    start = time.monotonic()
    with ThreadPoolExecutor(p["workers"]) as pool:
        for n, (item, state, why) in enumerate(pool.map(one, todo), 1):
            counts[state] += 1
            if state in ("failed", "bad_checksum"):
                failures.append({"key": item["key"], "state": state, "why": why})
            if n % 1000 == 0:
                say(f"  {n:,}/{len(todo):,} in {(time.monotonic() - start) / 3600:.2f} h {counts}")
    (root / f"failures_{tier}.json").write_text(json.dumps(failures, indent=1), encoding="utf-8")
    say(f"tier {tier} done: {counts}")
    return counts


# ---------------------------------------------------------------- reading the files


def read_zip_csv(body: bytes, names: list[str] | None = None) -> pd.DataFrame:
    """The one CSV in a zip. Futures files have a header line, spot files none."""
    with zipfile.ZipFile(io.BytesIO(body)) as z:
        data = z.read(z.namelist()[0])
    header = not data[:1].isdigit()
    if names is None:
        return pd.read_csv(io.BytesIO(data))
    return pd.read_csv(io.BytesIO(data), header=None, names=names, skiprows=1 if header else 0)


def to_utc(stamp: pd.Series) -> pd.Series:
    """Milliseconds, or microseconds (spot files from 2025), as naive UTC time."""
    v = stamp.astype("int64")
    ms = v.where(v < 10**14, v // 1000)
    return pd.to_datetime(ms, unit="ms")


def read_klines(body: bytes, interval: str) -> pd.DataFrame:
    """Bars dated by the time they END: the daily bar of 1 January carries 2 January 00:00 UTC."""
    f = read_zip_csv(body, KLINE_COLS)
    f.insert(0, "bar_end", to_utc(f["open_time"]) + pd.Timedelta(STEP[interval]))
    return f.drop(columns=["open_time", "close_time", "ignore"])


def zip_chunks(body: bytes, names: list[str], rows: int = 1_000_000):
    """The one CSV in a zip in pieces, with or without a header line."""
    with zipfile.ZipFile(io.BytesIO(body)) as z:
        with z.open(z.namelist()[0]) as fh:
            skip = 0 if fh.read(1).isdigit() else 1
        with z.open(z.namelist()[0]) as fh:
            yield from pd.read_csv(fh, header=None, names=names, skiprows=skip, chunksize=rows)


def signed_minutes(f: pd.DataFrame, tc: dict) -> pd.DataFrame:
    maker = f["buyer_maker"].astype(str).str.lower() == "true"  # buyer rested: the seller took
    quote = f["price"] * f["qty"]
    d = {
        "bar_end": to_utc(f["time"]).dt.floor("1min") + pd.Timedelta("1min"),
        "buy_quote": quote.where(~maker, 0.0),
        "sell_quote": quote.where(maker, 0.0),
        "buy_orders": (~maker).astype("int64"),
        "sell_orders": maker.astype("int64"),
    }
    for cut in tc["large_trade_usdt"]:
        d[f"buy_quote_ge_{cut}"] = quote.where(~maker & (quote >= cut), 0.0)
        d[f"sell_quote_ge_{cut}"] = quote.where(maker & (quote >= cut), 0.0)
    return pd.DataFrame(d).groupby("bar_end", as_index=False).sum()


def reduce_file(kind: str, body: bytes, tc: dict) -> pd.DataFrame:
    if kind == "aggTrades":
        parts = [signed_minutes(c, tc) for c in zip_chunks(body, AGG_COLS)]
        return pd.concat(parts).groupby("bar_end", as_index=False).sum()
    f = read_zip_csv(body)  # bookDepth: timestamp, percentage, depth, notional
    stamp = pd.to_datetime(f["timestamp"])
    f["bar_end"] = stamp.dt.floor("1min") + pd.Timedelta("1min")
    f = f[stamp == stamp.groupby(f["bar_end"]).transform("max")]  # the last snapshot of the minute
    return f[["bar_end", "percentage", "depth", "notional"]].reset_index(drop=True)


# ---------------------------------------------------------------- prepare


def segments(f: pd.DataFrame, gap_days: int) -> pd.Series:
    return (f["bar_end"].diff() > pd.Timedelta(days=gap_days)).cumsum()


def build_series(
    bodies: list[bytes], market: str, symbol: str, interval: str, cfg: dict
) -> pd.DataFrame:
    f = pd.concat([read_klines(b, interval) for b in bodies], ignore_index=True)
    f = f.drop_duplicates("bar_end").sort_values("bar_end").reset_index(drop=True)
    traded = f.index[f["trades"] > 0]
    f = f.iloc[: traded.max() + 1] if len(traded) else f.iloc[0:0]  # no frozen tail after the end
    if f.empty:
        return f
    seg = segments(f, cfg["gap_days"])
    ids = {}
    for when in (f["bar_end"] - pd.Timedelta(STEP[interval])).dt.date.unique():
        ids[when] = identity(symbol, market, when, cfg)
    day = (f["bar_end"] - pd.Timedelta(STEP[interval])).dt.date
    names = day.map(lambda d: ids[d][0])
    # a second segment under the same name is a reused ticker until the config says otherwise
    named = any(r["symbol"] == symbol for r in cfg.get("renames", []))
    if not named:
        names = names.where(seg == 0, names + "#" + (seg + 1).astype(str))
    f["symbol"], f["asset"], f["segment"] = symbol, names, seg
    f["units_per_asset"] = day.map(lambda d: ids[d][1])
    return f


def describe(f: pd.DataFrame, interval: str, market: str, symbol: str) -> list[dict]:
    rows = []
    for (asset, seg), g in f.groupby(["asset", "segment"], sort=False):
        expected = (
            int((g["bar_end"].iloc[-1] - g["bar_end"].iloc[0]) / pd.Timedelta(STEP[interval])) + 1
        )
        move = g["close"] / g["close"].shift()
        bad = (g["high"] < g[["open", "close", "low"]].max(axis=1)) | (
            g["low"] > g[["open", "close"]].min(axis=1)
        )
        rows.append(
            {
                "market": market,
                "symbol": symbol,
                "interval": interval,
                "asset": asset,
                "segment": int(seg),
                "first_bar_end": g["bar_end"].iloc[0],
                "last_bar_end": g["bar_end"].iloc[-1],
                "bars": len(g),
                "missing_bars": expected - len(g),
                "no_trade_bars": int((g["trades"] == 0).sum()),
                "bad_ohlc": int(bad.sum()),
                "jumps_5x": int(((move > 5) | (move < 0.2)).sum()),
                "quote_volume": g["quote_volume"].sum(),
            }
        )
    return rows


def prepare(root: Path, tier: str, cfg: dict, say=print, kinds=None) -> pd.DataFrame:
    root = check_root(root)
    ledger = Ledger(root)
    files = read_files(root, tier, kinds)
    missing = [f for f in files if not have(root, f, ledger)]
    out = root / "prepared"
    groups: dict[tuple, list] = {}
    for f in sorted(files, key=lambda r: r["date"]):
        if have(root, f, ledger):
            groups.setdefault((f["market"], f["kind"], f["interval"], f["symbol"]), []).append(f)
    manifest: list[dict] = []
    for n, ((market, kind, interval, symbol), items) in enumerate(sorted(groups.items()), 1):
        if ledger.seen[items[0]["key"]].get("reduced"):
            table = pd.concat(
                [pd.read_parquet(reduced_path(root, i["key"])) for i in items], ignore_index=True
            )
        else:
            bodies = [(root / "raw" / i["key"]).read_bytes() for i in items]
            if kind == "klines":
                table = build_series(bodies, market, symbol, interval, cfg)
                if table.empty:
                    continue
                manifest += describe(table, interval, market, symbol)
            elif kind in ("aggTrades", "bookDepth"):
                table = pd.concat(
                    [reduce_file(kind, b, cfg["tiers"]["C"]) for b in bodies], ignore_index=True
                )
            else:  # fundingRate, metrics
                table = pd.concat([read_zip_csv(b) for b in bodies], ignore_index=True)
                if "calc_time" in table:
                    table["available"] = to_utc(table["calc_time"])
                elif "create_time" in table:
                    table["available"] = pd.to_datetime(table["create_time"])
                table["symbol"] = symbol
        dest = out / market / f"{kind}_{interval}".rstrip("_") / f"{symbol}.parquet"
        dest.parent.mkdir(parents=True, exist_ok=True)
        table.to_parquet(dest, index=False, compression="zstd")
        if n % 500 == 0:
            say(f"  {n}/{len(groups)} series")
    m = pd.DataFrame(manifest)
    if len(m):
        m.to_parquet(out / f"manifest_{tier}.parquet", index=False)
    write_quality(out / f"QUALITY_{tier}.md", tier, len(files), len(missing), m, cfg)
    say(f"prepared {len(groups)} series; {len(missing)} planned files missing")
    return m


def write_quality(
    path: Path, tier: str, planned: int, missing: int, m: pd.DataFrame, cfg: dict
) -> None:
    lines = [
        f"# Quality of tier {tier} (written by scripts/data/crypto_archive.py)",
        "",
        f"Files planned {planned:,}, not on disk or not verified {missing:,}.",
        "",
    ]
    if len(m):
        newest = m.groupby(["market", "interval"])["last_bar_end"].transform("max")
        g = m.assign(ended=m["last_bar_end"] < newest - pd.Timedelta(days=14)).groupby(
            ["market", "interval"]
        )
        t = g.agg(
            series=("symbol", "size"),
            symbols=("symbol", "nunique"),
            ended=("ended", "sum"),
            bars=("bars", "sum"),
            missing=("missing_bars", "sum"),
            no_trade=("no_trade_bars", "sum"),
            bad_ohlc=("bad_ohlc", "sum"),
            jumps_5x=("jumps_5x", "sum"),
        ).reset_index()
        lines += [
            "```",
            t.to_string(index=False),
            "```",
            "",
            "Series with moves beyond five times in one bar "
            "(redenomination, relaunch or a real crash; look before use):",
            "```",
            m[m["jumps_5x"] > 0][["market", "symbol", "interval", "jumps_5x"]]
            .head(80)
            .to_string(index=False),
            "```",
            "",
        ]
    open_links = [r["symbol"] for r in cfg["renames"] if not r.get("verified")]
    lines += [f"Renames not yet checked against an announcement: {', '.join(open_links)}."]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def status(root: Path, say=print) -> None:
    ledger = Ledger(root)
    for tier in "ABC":
        try:
            files = read_files(root, tier)
        except Stop as e:
            say(f"tier {tier}: no plan ({e})")
            continue
        done = [f for f in files if have(root, f, ledger)]
        say(
            f"tier {tier}: {len(done):,}/{len(files):,} files, "
            f"{sum(f['size'] for f in done) / 1e9:.1f}/{sum(f['size'] for f in files) / 1e9:.1f} GB"
        )
    free = shutil.disk_usage(root if Path(root).exists() else REPO).free
    say(f"root {root}, free {free / 1e9:.0f} GB")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=["plan", "pull", "prepare", "status"])
    ap.add_argument("--tier", choices=["A", "B", "C"])
    ap.add_argument("--root", type=Path, help="default: <store>/ext/crypto_archive")
    ap.add_argument("--refresh", action="store_true", help="plan: read the listings again")
    ap.add_argument("--limit", type=int, help="pull: at most this many files")
    ap.add_argument("--kinds", help="pull, prepare: only these, e.g. klines,fundingRate")
    args = ap.parse_args(argv)
    kinds = args.kinds.split(",") if args.kinds else None
    cfg = load_config()
    root = check_root(args.root or default_root(cfg))
    if args.command in ("pull", "prepare") and not args.tier:
        ap.error("--tier is needed")

    def say(x):
        print(x, flush=True)

    try:
        if args.command == "plan":
            p = cfg["polite"]
            http = Http(p["list_requests_per_second"], p["retries"], p["timeout_seconds"])
            lister = Lister(cfg["list_url"], root, http, args.refresh)
            write_plan(Planner(cfg, lister, say).run(), root, cfg, say)
        elif args.command == "pull":
            c = pull(root, args.tier, cfg, limit=args.limit, say=say, kinds=kinds)
            return 1 if c["failed"] or c["bad_checksum"] else 0
        elif args.command == "prepare":
            prepare(root, args.tier, cfg, say, kinds)
        else:
            status(root, say)
    except Stop as e:
        print(f"STOPPED: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
