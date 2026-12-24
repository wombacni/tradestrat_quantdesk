"""Daily bars of the US universe from Alpaca's free market data: pull, then prepare and check.

    python scripts/data/alpaca_daily.py pull --group index --max-hours 3   # Ctrl-C is fine
    python scripts/data/alpaca_daily.py actions        # corporate actions of the whole market
    python scripts/data/alpaca_daily.py prepare        # no keys, no network
    python scripts/data/alpaca_daily.py closes         # daily close against the minute bars
    python scripts/data/alpaca_daily.py status

``pull`` and ``actions`` need ALPACA_API_KEY / ALPACA_SECRET_KEY in the environment; only the
market-data host is called. A pull skips the names that are done. Do not run it at the same time
as ``alpaca_minutes.py``: they would share one rate limit. ``--tickers A,B`` limits a pull to a
few labels (a first test). Run ``scripts/data/us_smid_universe.py`` first: it writes the list.
Logic: ``quantdesk/alpaca_daily.py``; settings: ``config/alpaca_daily.yaml``.
"""

from __future__ import annotations

import argparse
import logging
import signal
import sys
import threading
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2])]

from quantdesk import alpaca_daily as ad  # noqa: E402
from quantdesk.providers.alpaca import AlpacaProvider, RateLimiter  # noqa: E402

log = logging.getLogger("quantdesk.daily")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("command", choices=["pull", "actions", "prepare", "closes", "status"])
    ap.add_argument("--group", default="index", choices=["index", "rest", "all"])
    ap.add_argument("--tickers", help="comma-separated labels")
    ap.add_argument("--max-hours", type=float, help="stop cleanly after this time")
    ap.add_argument("--workers", type=int, help="default: config")
    ap.add_argument("--store", help="store root (default $QUANTDESK_STORE or data/store)")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S",
                        stream=sys.stdout)
    cfg = ad.load_config()
    whole = a.command in ("prepare", "closes")    # their tables are for the reader: never a part
    only = a.tickers.split(",") if a.tickers and not whole else None
    names = ad.plan(cfg, "all" if whole else a.group, a.store, only)
    if a.command == "prepare":
        print(ad.prepare(cfg, names, a.store))
        return 0
    if a.command == "closes":
        ad.closes(cfg, names, a.store)
        return 0
    if a.command == "status":
        done = ad.manifest(names, cfg["feed"], a.store)
        rows = int(done["rows_raw"].sum()) if len(done) else 0
        empty = int((done["rows_raw"] == 0).sum()) if len(done) else 0
        left = ad.batches([n for n in names if ad.read_state(n, a.store) is None], cfg["batch"])
        print(f"{len(done)} of {len(names)} names pulled ({empty} with nothing served), "
              f"{rows / 1e6:.1f} million daily bars, "
              f"{len(left)} batches left")
        return 0
    prov = AlpacaProvider(feed=cfg["feed"], limiter=RateLimiter(cfg["calls_per_minute"]))
    if a.command == "actions":
        df = ad.pull_actions(prov, cfg, a.store)
        log.info("corporate actions: %d rows, %d requests", len(df), prov.requests)
        return 0
    stop = threading.Event()

    def ask(*_):
        log.info("stopping after the batches in flight")
        stop.set()

    signal.signal(signal.SIGINT, ask)
    signal.signal(signal.SIGTERM, ask)
    r = ad.pull(prov, names, cfg, a.store, a.max_hours, stop=stop, workers=a.workers)
    ad.manifest(names, cfg["feed"], a.store)
    log.info("%d requests, %d answers 429", prov.requests, prov.limited)
    return 0 if r["why"] in ("finished", "time limit", "interrupted") and not r["failed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
