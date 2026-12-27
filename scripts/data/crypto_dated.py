"""Download the expired BTC and ETH quarterly futures from the Binance public archive.

    python scripts/data/crypto_dated.py

Reuses scripts/data/crypto_archive.py (checksums, resume, layout) and writes to its own root,
<store>/ext/crypto_archive/dated_futures, with its own ledger. Only contracts that expired by
LAST_DAY, and no file of a later month (the locked years). Data sheet:
docs/research/next-level/data/crypto_archive.md.
"""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "crypto_archive", Path(__file__).with_name("crypto_archive.py")
)
ca = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ca)

LAST_DAY = "2024-12-31"
MARKETS = {"um": "USDT", "cm": "USD"}  # archive folder -> quote of its BTC and ETH contracts
INTERVALS = ("1d", "1h")
TIER = "D"
RPS, WORKERS = 4, 2


def expiry(symbol: str, market: str) -> str | None:
    """ISO expiry day of a BTC or ETH dated contract of this market, else None."""
    m = re.fullmatch(rf"(?:BTC|ETH){MARKETS[market]}_(\d\d)(\d\d)(\d\d)", symbol)
    return f"20{m[1]}-{m[2]}-{m[3]}" if m else None


def wanted(files: list) -> list:
    """Files of months up to LAST_DAY; a daily file only if no monthly file holds its month."""
    named = [(k, s) for k, s in ca.dated(files) if ca.file_date(k)[:7] <= LAST_DAY[:7]]
    months = {ca.file_date(k) for k, _ in named if len(ca.file_date(k)) == 7}
    return [
        (k, s) for k, s in named if len(ca.file_date(k)) == 7 or ca.file_date(k)[:7] not in months
    ]


def plan(lister) -> list[dict]:
    rows = []
    for market in MARKETS:
        tree = f"data/futures/{market}"
        found: dict[str, None] = {}
        for period in ("monthly", "daily"):
            found.update(dict.fromkeys(lister.symbols(f"{tree}/{period}/klines/")))
        for symbol in sorted(found):
            end = expiry(symbol, market)
            if end is None or end > LAST_DAY:
                continue
            for interval in INTERVALS:
                files = []
                for period in ("monthly", "daily"):
                    files += lister.list(f"{tree}/{period}/klines/{symbol}/{interval}/")["files"]
                rows += [
                    {
                        "tier": TIER,
                        "market": market,
                        "kind": "klines",
                        "interval": interval,
                        "symbol": symbol,
                        "date": ca.file_date(k),
                        "key": k,
                        "size": s,
                    }
                    for k, s in wanted(files)
                ]
    return rows


def main() -> int:
    cfg = ca.load_config()
    cfg["polite"] = {**cfg["polite"], "requests_per_second": RPS, "workers": WORKERS}
    root = ca.check_root(ca.default_root(cfg) / "dated_futures")
    http = ca.Http(RPS, cfg["polite"]["retries"], cfg["polite"]["timeout_seconds"])
    files = plan(ca.Lister(cfg["list_url"], root, http))
    (root / "plan").mkdir(parents=True, exist_ok=True)
    ca.write_tier(root / "plan", TIER, files)
    counts = ca.pull(root, TIER, cfg, http=http)
    return 1 if counts["failed"] or counts["bad_checksum"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
