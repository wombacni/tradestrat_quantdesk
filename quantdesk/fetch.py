"""One-off (and re-runnable) download of the local data store. CLI: ``scripts/fetch_data.py``.

Commands: ``all`` (default) = meta + universe + daily + intraday (us, eu) + quality;
``universe``, ``daily``, ``intraday``, ``meta``, ``quality``, ``status``, ``pack``, ``unpack``,
``import-csv``, ``wide`` (fast copy of the daily files). Every command is safe to interrupt and
re-run: each ticker / month is written atomically as it arrives and up-to-date data is skipped
unless ``--refresh``.

Network access lives in the providers and in ``refdata.http_get``; both can be replaced (tests
pass fakes through ``provider_factory`` and ``get``).
"""

from __future__ import annotations

import argparse
import json
import logging
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import yaml

from . import bundle, quality, refdata, store, wide, write_gate
from .providers import (
    DAILY,
    INTRADAY_EU,
    INTRADAY_US,
    MissingCredentials,
    get_provider,
    normalise_ticker,
)
from .universe import build_universe, from_user_file

log = logging.getLogger("quantdesk.fetch")

FAILURE_COLS = ["time", "dataset", "ticker", "provider", "reason"]


# ------------------------------------------------------------------------------ helpers
class Progress:
    """Counts, rate and ETA, logged at most every ``every`` seconds."""

    def __init__(self, total: int, label: str, every: float = 15.0):
        self.total, self.label, self.every = total, label, every
        self.done = self.ok = 0
        self.t0 = self.last = time.monotonic()

    def step(self, ok: bool = True, n: int = 1):
        self.done += n
        self.ok += n if ok else 0
        now = time.monotonic()
        if now - self.last >= self.every or self.done >= self.total:
            self.last = now
            rate = self.done / max(now - self.t0, 1e-9)
            eta = (self.total - self.done) / rate if rate > 0 else float("nan")
            log.info("%s: %d/%d (%d ok) %.1f/s, ETA %s", self.label, self.done, self.total,
                     self.ok, rate, _fmt_secs(eta))


def _fmt_secs(s: float) -> str:
    if s != s or s == float("inf"):
        return "?"
    s = int(s)
    return f"{s // 3600}h{(s % 3600) // 60:02d}m" if s >= 3600 else f"{s // 60}m{s % 60:02d}s"


def load_config(path: str | Path = "config/data.yaml") -> dict:
    return yaml.safe_load(Path(path).read_text())


def record_failures(rows: list[dict], ok: dict[str, set[str]], store_root=None) -> None:
    """Merge this run's failures into ``meta/failures.csv``; successes clear old entries."""
    path = store.meta_dir(store_root) / "failures.csv"
    old = pd.read_csv(path, dtype=str, keep_default_na=False) if path.exists() else \
        pd.DataFrame(columns=FAILURE_COLS)
    for ds, tickers in ok.items():
        old = old[~((old["dataset"] == ds) & old["ticker"].isin(tickers))]
    new = pd.DataFrame(rows, columns=FAILURE_COLS)
    out = pd.concat([old, new], ignore_index=True)
    out = out.drop_duplicates(["dataset", "ticker"], keep="last").sort_values(["dataset", "ticker"])
    store.atomic_write_csv(out, path, index=False)


def _fail(dataset: str, ticker: str, provider: str, reason: str) -> dict:
    return {"time": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "dataset": dataset,
            "ticker": ticker, "provider": provider, "reason": str(reason)[:300]}


def _starts_path(store_root=None) -> Path:
    return store.meta_dir(store_root) / "requested_starts.json"


def load_starts(store_root=None) -> dict[str, str]:
    """Earliest start date ever requested per series (``daily/AAPL``, ``intraday/QQQ``), so a
    smoke test with a late ``--start`` is back-filled by the next full run."""
    p = _starts_path(store_root)
    return json.loads(p.read_text()) if p.exists() else {}


def save_starts(starts: dict[str, str], store_root=None) -> None:
    store.atomic_write_text(_starts_path(store_root), json.dumps(starts, indent=0,
                                                                 sort_keys=True))


def needs_backfill(key: str, first: pd.Timestamp | None, start: str, starts: dict[str, str],
                   slack_days: int) -> bool:
    """Stored history begins well after ``start`` and ``start`` was never requested before."""
    if first is None:
        return False
    s = pd.Timestamp(start)
    asked = starts.get(key)
    if asked is not None and pd.Timestamp(asked) <= s:
        return False
    return first > s + pd.Timedelta(days=slack_days)


def resolve_tickers(args_tickers: str | None, universe_file: str | None, store_root=None,
                    limit: int | None = None) -> list[str]:
    if args_tickers:
        tickers = [normalise_ticker(t) for t in args_tickers.replace(" ", ",").split(",") if t]
    elif universe_file:
        tickers = list(from_user_file(universe_file)["ticker"].map(normalise_ticker))
    else:
        uni = store.read_universe(store_root)
        if uni.empty:
            raise RuntimeError("no meta/universe.csv: run `fetch_data.py universe` first "
                               "or pass --tickers / --universe-file")
        tickers = list(uni["ticker"])
    tickers = list(dict.fromkeys(tickers))
    return tickers[:limit] if limit else tickers


# ---------------------------------------------------------------------------- commands
def cmd_meta(cfg: dict, store_root=None, get=refdata.http_get) -> dict:
    out = {}
    try:
        m, url = refdata.fetch_membership(get)
        store.atomic_write_csv(refdata.membership_to_csv(m),
                               store.meta_dir(store_root) / "sp500_membership.csv", index=False)
        store.update_manifest("sp500_membership", {
            "provider": "github:fja05680/sp500", "url": url, "rows": len(m),
            "tickers": int(m["ticker"].nunique()),
            "start": str(pd.Timestamp(m["start"].min()).date()),
            "end": str(pd.Timestamp(m["end"].max()).date()) if m["end"].notna().any() else None,
            "note": "point-in-time S&P 500 membership intervals (end exclusive)"}, store_root)
        out["membership"] = len(m)
        log.info("S&P 500 membership: %d intervals, %d tickers", len(m), m["ticker"].nunique())
    except Exception as exc:
        log.error("membership failed: %s", exc)
        record_failures([_fail("meta", "sp500_membership", "github", exc)], {}, store_root)
    series = cfg.get("meta", {}).get("rates_series", "DTB3")
    try:
        r = refdata.fetch_rates(series, get)
        store.atomic_write_csv(r, store.meta_dir(store_root) / "rates.csv", index=False,
                               date_format="%Y-%m-%d")
        store.update_manifest("rates", {
            "provider": f"fred:{series}", "rows": len(r), "start": str(r["date"].min().date()),
            "end": str(r["date"].max().date())}, store_root)
        out["rates"] = len(r)
        log.info("rates %s: %d rows", series, len(r))
    except Exception as exc:
        log.error("rates failed: %s", exc)
        record_failures([_fail("meta", f"rates_{series}", "fred", exc)], {}, store_root)
    return out


def cmd_ndx(store_root=None, get=refdata.wikipedia_get) -> dict:
    """Point-in-time Nasdaq-100 membership -> ``meta/ndx100_membership.csv`` (end exclusive)."""
    m, info = refdata.fetch_ndx_membership(get)
    store.atomic_write_csv(refdata.membership_to_csv(m),
                           store.meta_dir(store_root) / "ndx100_membership.csv", index=False)
    store.update_manifest("ndx100_membership", {
        "provider": "wikipedia:Historical_components_of_the_Nasdaq-100", "url": info["url"],
        "rows": len(m), "tickers": int(m["ticker"].nunique()), "start": info["first_date"],
        "note": "change log from 2007-02-01 walked back from today's list, "
                f"{len(info['inconsistencies'])} log inconsistencies"}, store_root)
    log.info("Nasdaq-100 membership: %d intervals, %d tickers, first date %s",
             len(m), m["ticker"].nunique(), info["first_date"])
    return info


def cmd_universe(cfg: dict, store_root=None, user_file: str | None = None,
                 get=refdata.http_get) -> pd.DataFrame:
    uni = build_universe(cfg, store_root, user_file, get)
    store.update_manifest("universe", {
        "provider": "+".join(cfg.get("universe", {}).get("sources", [])), "rows": len(uni),
        "tickers": len(uni), "by_type": uni["type"].value_counts().to_dict()}, store_root)
    log.info("universe: %d tickers (%s)", len(uni),
             ", ".join(f"{k} {v}" for k, v in uni["type"].value_counts().items()))
    return uni


def cmd_daily(cfg: dict, tickers: list[str], store_root=None, provider=None,
              provider_name: str | None = None, start: str | None = None,
              refresh: bool = False, today: pd.Timestamp | None = None,
              accept_new_company: bool = False) -> dict:
    """``today``: the present moment (New York time if it has no zone), for tests. Bars of a
    session that has not ended are not stored; the last ``overlap_days`` are asked again with
    every new day, so a close the provider corrects late is corrected here too."""
    dcfg = cfg.get("daily", {})
    name = provider_name or dcfg.get("provider", "yahoo")
    prov = provider or get_provider(name, batch_size=dcfg.get("batch_size", 100),
                                    pause=dcfg.get("pause_seconds", 2.0))
    if DAILY not in prov.supports:
        raise ValueError(f"provider {prov.name} has no daily data")
    try:
        _check_ready(prov)
    except MissingCredentials as exc:
        log.warning("daily via %s SKIPPED: %s", prov.name, exc)
        return {"ok": [], "failed": [], "skipped": len(tickers), "missing_credentials": True}
    start = start or dcfg.get("start", "2000-01-01")
    now = pd.Timestamp.now(tz="UTC") if today is None else today
    overlap = pd.Timedelta(days=dcfg.get("overlap_days", 14))

    groups: dict[str, list[str]] = {}
    skipped = unfinished = 0
    starts = load_starts(store_root)
    for t in tickers:
        fresh_cutoff = pd.offsets.BDay().rollback(write_gate.last_final_day(t, now))
        last = None if refresh else store.last_daily_date(t, store_root)
        if last is not None and needs_backfill(f"daily/{t}", _first_daily(t, store_root), start,
                                               starts, 30):
            last = None                     # earlier start than ever requested: full history
        if last is not None and last >= fresh_cutoff:
            skipped += 1
            continue
        if last is None:
            s = start
        else:   # incremental: re-fetch an overlap, grouped by week to keep batches large
            s = (last - overlap).to_period("W").start_time.strftime("%Y-%m-%d")
        groups.setdefault(s, []).append(t)
    todo = sum(len(v) for v in groups.values())
    log.info("daily via %s: %d tickers, %d up to date (skipped), %d to fetch", prov.name,
             len(tickers), skipped, todo)

    prog = Progress(todo, "daily")
    ok: set[str] = set()
    last_date = None
    for s, group in sorted(groups.items()):
        for t, df in prov.daily(group, s):
            try:
                n = len(df)
                df = write_gate.drop_unfinished(t, df, now)
                unfinished += n - len(df)
                if n and df.empty:          # nothing but the running session: not a failure
                    ok.add(t)
                    prog.step()
                    continue
                merged = store.write_daily(t, df, store_root, accept_new_company)
            except Exception as exc:
                prov.errors[t] = f"write failed: {exc}"
                continue
            ok.add(t)
            key = f"daily/{t}"
            if s <= start and (key not in starts or pd.Timestamp(starts[key]) > pd.Timestamp(s)):
                starts[key] = s
            last_date = max(last_date, merged.index.max()) if last_date is not None \
                else merged.index.max()
            prog.step()
            if len(ok) % 100 == 0:
                save_starts(starts, store_root)
    save_starts(starts, store_root)
    failed = [t for g in groups.values() for t in g if t not in ok]
    fails = [_fail("daily", t, prov.name, prov.errors.get(t, "no data")) for t in failed]
    record_failures(fails, {"daily": ok}, store_root)
    store.update_manifest("daily", {
        "provider": prov.name, "start": start,
        "end": str(last_date.date()) if last_date is not None else
        store.read_manifest(store_root).get("datasets", {}).get("daily", {}).get("end"),
        "tickers": len(store.list_daily(store_root)), "last_run_ok": len(ok),
        "last_run_failed": len(failed), "last_run_skipped": skipped,
        "last_run_unfinished_bars": unfinished,
        "note": prov.notes.get(DAILY, "")}, store_root)
    log.info("daily done: %d written, %d failed, %d skipped, %d bars of running sessions left out",
             len(ok), len(failed), skipped, unfinished)
    return {"ok": sorted(ok), "failed": failed, "skipped": skipped}


def _check_ready(prov) -> None:
    """Providers that need credentials expose ``check_ready()`` (raises MissingCredentials)."""
    check = getattr(prov, "check_ready", None)
    if callable(check):
        check()


def _first_daily(ticker: str, store_root=None) -> pd.Timestamp | None:
    path = store.daily_path(ticker, store_root)
    if not path.exists():
        return None
    idx = pd.read_parquet(path, columns=["close"]).index
    return pd.Timestamp(idx.min()) if len(idx) else None


def top_liquid(n: int, store_root=None, window: int = 252) -> list[str]:
    """The ``n`` stocks with the highest median dollar volume over the last ``window`` days."""
    uni = store.read_universe(store_root)
    stocks = set(uni.loc[uni["type"] == "stock", "ticker"]) if len(uni) else None
    tickers = [t for t in store.list_daily(store_root) if stocks is None or t in stocks]
    d = store.read_daily(tickers, fields=("close", "close_raw", "volume"), store=store_root)
    dv = pd.DataFrame({t: store.dollar_volume(d["close"][t].dropna(), d["close_raw"][t].dropna(),
                                              d["volume"][t]) for t in d["close"]}).iloc[-window:]
    return list(dv.median().dropna().sort_values(ascending=False).index[:n])


def cmd_intraday(cfg: dict, regions: list[str], store_root=None,
                 provider_factory: Callable | None = None, symbols: list[str] | None = None,
                 provider_name: str | None = None, start: str | None = None,
                 refresh: bool = False, limit: int | None = None) -> dict:
    factory = provider_factory or get_provider
    icfg = cfg.get("intraday", {})
    result: dict[str, int] = {}
    fails, ok = [], set()
    for region in regions:
        rcfg = icfg.get(region, {})
        market = "EU" if region == "eu" else "US"
        name = provider_name or rcfg.get("provider", "alpaca")
        kw = {"feed": rcfg["feed"]} if "feed" in rcfg else {}
        try:
            prov = factory(name, **kw)
        except Exception as exc:
            log.error("intraday %s: cannot create provider %s: %s", region, name, exc)
            continue
        need = INTRADAY_EU if market == "EU" else INTRADAY_US
        if need not in prov.supports:
            log.error("provider %s does not support %s", prov.name, need)
            continue
        syms = symbols or (top_liquid(rcfg.get("top_n", 200), store_root) if region == "stocks"
                           else rcfg.get("symbols", []))
        try:
            _check_ready(prov)
        except MissingCredentials as exc:
            # skip, do not mark done: a later run with credentials fetches the full range
            log.warning("intraday %s SKIPPED (%s): %s. The other steps continue; re-run "
                        "`fetch_data.py intraday --region %s` once the keys are set.",
                        region, ", ".join(syms[:limit] if limit else syms), exc, region)
            fails += [_fail("intraday", s, prov.name, f"skipped: {exc}")
                      for s in (syms[:limit] if limit else syms)]
            continue
        if region == "stocks":
            log.warning("stocks intraday: %d symbols of 1-minute bars; expect many hours and "
                        "several GB (estimate 3-6 GB for 200 symbols)", len(syms))
        if limit:
            syms = syms[:limit]
        starts = load_starts(store_root)
        for sym in syms:
            s0 = start or rcfg.get("start", "2016-01-01")
            last = None if refresh else store.last_intraday_ts(sym, store_root)
            s = last.normalize().strftime("%Y-%m-%d") if last is not None else s0
            ranges = [(s, None)]
            if last is not None:
                first = store.read_intraday_1min(sym, end=None, store=store_root).index.min()
                if needs_backfill(f"intraday/{sym}", first, s0, starts, 7):
                    ranges.insert(0, (s0, first.normalize().strftime("%Y-%m-%d")))
            log.info("intraday %s (%s) via %s: %s", sym, market, prov.name,
                     ", ".join(f"{a} .. {b or 'now'}" for a, b in ranges))
            n = 0
            try:
                for a, b in ranges:
                    t0 = time.monotonic()
                    ra = pd.Timestamp(a, tz="UTC")
                    rb = pd.Timestamp(b, tz="UTC") if b else pd.Timestamp.now(tz="UTC")
                    for chunk in prov.intraday(sym, a, b, market):
                        n += store.write_intraday(sym, chunk, market, store_root)
                        last_ts = chunk.index.max()
                        last_ts = last_ts.tz_convert("UTC") if last_ts.tz else \
                            last_ts.tz_localize("UTC")
                        el = time.monotonic() - t0
                        frac = min(max((last_ts - ra) / max(rb - ra, pd.Timedelta(days=1)),
                                       1e-3), 1.0)
                        log.info("  %s up to %s: %d bars so far, ETA %s", sym, last_ts.date(),
                                 n, _fmt_secs(el / frac - el))
            except Exception as exc:
                log.error("intraday %s failed: %s", sym, exc)
                fails.append(_fail("intraday", sym, prov.name, exc))
            else:
                ok.add(sym)
                key = f"intraday/{sym}"
                if key not in starts or pd.Timestamp(starts[key]) > pd.Timestamp(s0):
                    starts[key] = s0
                save_starts(starts, store_root)
            df = store.read_intraday_1min(sym, store=store_root)
            if len(df):
                store.update_manifest(f"intraday/{sym}", {
                    "provider": prov.name, "market": market, "interval": "1min",
                    "start": str(df.index.min()), "end": str(df.index.max()), "rows": len(df),
                    "sessions": int(df.index.normalize().nunique()),
                    "note": prov.notes.get(INTRADAY_EU if market == "EU" else INTRADAY_US, "")},
                    store_root)
            result[sym] = n
    record_failures(fails, {"intraday": ok}, store_root)
    return result


def cmd_status(store_root=None) -> str:
    cov = store.coverage(store_root)
    man = store.read_manifest(store_root)
    lines = [f"store: {store.root(store_root).resolve()}"]
    usage = store.disk_usage(store_root)
    lines.append("size on disk: " + ", ".join(f"{k} {v / 1e6:,.1f} MB" for k, v in usage.items()))
    d = cov[cov["kind"] == "daily"]
    if len(d):
        lines.append(f"daily: {len(d)} tickers, {d['first'].min().date()} .. "
                     f"{d['last'].max().date()}, {d['rows'].sum():,} rows, median "
                     f"{int(d['rows'].median())} rows/ticker, {int((d['gaps'] > 0).sum())} "
                     "tickers with gaps > 7 days")
        stale = d[d["last"] < d["last"].max() - pd.Timedelta(days=7)]
        lines.append(f"  ending > 7 days before the newest date: {len(stale)}")
    else:
        lines.append("daily: empty")
    for _, r in cov[cov["kind"] == "intraday"].iterrows():
        lines.append(f"intraday {r['symbol']}: {r['rows']:,} 1-min bars, {r['first']} .. "
                     f"{r['last']}, max gap {r['max_gap_days']} days, {r['bytes'] / 1e6:,.1f} MB")
    for k, v in man.get("datasets", {}).items():
        lines.append(f"  [{k}] provider={v.get('provider')} fetched={v.get('fetched_at')}"
                     + (f" note={v['note']}" if v.get("note") else ""))
    meta = store.meta_dir(store_root)
    for name in ("failures.csv", "quality.csv"):
        p = meta / name
        if p.exists():
            df = pd.read_csv(p)
            by = df.groupby(df.columns[1]).size().to_dict() if len(df) else {}
            lines.append(f"{name}: {len(df)} rows {by}")
    q = write_gate.quarantine(store_root)
    if len(q):
        lines.append(f"quarantine: {q['rows'].sum():,} rows of {q['ticker'].nunique()} tickers "
                     f"{q.groupby('reason')['rows'].sum().to_dict()}")
    return "\n".join(lines)


def cmd_import_csv(path: str, kind: str, store_root=None, **kw) -> dict:
    from .providers.csvdir import CsvDirProvider

    market = kw.pop("market", "US")
    symbol = kw.pop("symbol", None)
    tickers = kw.pop("tickers", None)
    prov = CsvDirProvider(path, **kw)
    ok = []
    if kind == "daily":
        for t, df in prov.daily(tickers, kw.get("start")):
            store.write_daily(t, df, store_root)
            ok.append(t)
        store.update_manifest("daily", {"provider": "csvdir", "tickers":
                                        len(store.list_daily(store_root)),
                                        "note": prov.notes.get(DAILY, "")}, store_root)
    else:
        for sym in ([symbol] if symbol else prov.tickers()):
            n = sum(store.write_intraday(sym, c, market, store_root)
                    for c in prov.intraday(sym, None, None, market))
            df = store.read_intraday_1min(sym, store=store_root)
            if len(df):
                store.update_manifest(f"intraday/{sym}", {
                    "provider": "csvdir", "market": market, "interval": "1min",
                    "start": str(df.index.min()), "end": str(df.index.max()), "rows": len(df),
                    "note": f"imported from {path}"}, store_root)
            if n:
                ok.append(sym)
    log.info("imported %d %s series from %s", len(ok), kind, path)
    return {"ok": ok, "errors": prov.errors}


# ---------------------------------------------------------------------------------- main
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="fetch_data.py", description="Download / maintain the local QuantDesk data store.")
    ap.add_argument("command", nargs="?", default="all",
                    choices=["all", "universe", "daily", "intraday", "meta", "quality", "status",
                             "pack", "unpack", "import-csv", "ndx", "wide"])
    ap.add_argument("--config", default="config/data.yaml")
    ap.add_argument("--store", default=None, help="store root (default $QUANTDESK_STORE or "
                                                  "data/store)")
    ap.add_argument("--provider", default=None, help="override the configured provider")
    ap.add_argument("--start", default=None, help="first date (YYYY-MM-DD)")
    ap.add_argument("--tickers", default=None, help="comma-separated tickers / symbols")
    ap.add_argument("--universe-file", default=None, help="CSV with a ticker column")
    ap.add_argument("--refresh", action="store_true", help="re-download even if up to date")
    ap.add_argument("--accept-new-company", action="store_true",
                    help="daily, with --tickers and --refresh: the symbol belongs to another "
                         "company now; replace the file (the old one is kept in meta/replaced)")
    ap.add_argument("--limit", type=int, default=None, help="only the first N tickers (smoke test)")
    ap.add_argument("--region", default=None,
                    help="intraday: us, eu, stocks or a comma list (default us,eu "
                         "+ stocks if enabled)")
    ap.add_argument("--bundle-dir", default=None, help="pack/unpack directory (data/bundle)")
    ap.add_argument("--no-verify", action="store_true", help="unpack: skip checksums")
    # import-csv
    ap.add_argument("--path", default=None, help="import-csv: folder or file")
    ap.add_argument("--kind", default="daily", choices=["daily", "intraday"])
    ap.add_argument("--mapping", default=None, help='import-csv: "SrcCol=canonical,..."')
    ap.add_argument("--ticker-column", default=None)
    ap.add_argument("--tz", default=None, help="import-csv: zone of naive timestamps")
    ap.add_argument("--unadjusted", action="store_true",
                    help="import-csv: file prices are NOT adjusted (use adj_close if present)")
    ap.add_argument("--strip-suffix", default=None, help='import-csv: e.g. ".US" for Stooq')
    ap.add_argument("--symbol", default=None, help="import-csv intraday: store under this symbol")
    ap.add_argument("--market", default="US", choices=["US", "EU"])
    ap.add_argument("--bar-label", default="start", choices=["start", "end"])
    ap.add_argument("--date-format", default=None)
    ap.add_argument("-v", "--verbose", action="store_true")
    return ap


def main(argv: list[str] | None = None, provider_factory: Callable | None = None,
         get: Callable | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.accept_new_company and not (args.tickers and args.refresh):
        raise SystemExit("--accept-new-company needs --tickers and --refresh")
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")
    cfg = load_config(args.config)
    root = args.store
    factory = provider_factory or get_provider
    get = get or refdata.http_get
    cmd = args.command
    bdir = args.bundle_dir or cfg.get("bundle", {}).get("dir", "data/bundle")

    def daily_provider():
        dcfg = cfg.get("daily", {})
        name = args.provider or dcfg.get("provider", "yahoo")
        kw = {"batch_size": dcfg.get("batch_size", 100), "pause": dcfg.get("pause_seconds", 2)}
        return factory(name, **kw)

    def regions():
        if args.region:
            return [r.strip() for r in args.region.split(",")]
        r = ["us", "eu"]
        if cfg.get("intraday", {}).get("stocks", {}).get("enabled"):
            r.append("stocks")
        return r

    if cmd in ("meta", "all"):
        cmd_meta(cfg, root, get)
    if cmd == "ndx":
        cmd_ndx(root, *([get] if get is not refdata.http_get else []))
    if cmd in ("universe", "all"):
        cmd_universe(cfg, root, args.universe_file, get)   # a user file is merged in
    if cmd in ("daily", "all"):
        # `daily --universe-file f` downloads only f; under `all` f was merged into the universe
        tickers = resolve_tickers(args.tickers, args.universe_file if cmd == "daily" else None,
                                  root, args.limit)
        cmd_daily(cfg, tickers, root, provider=daily_provider(), start=args.start,
                  refresh=args.refresh, accept_new_company=args.accept_new_company)
    if cmd in ("daily", "all", "wide"):
        log.info("fast copy of the daily files: %d tickers", wide.build(root))
    if cmd in ("intraday", "all"):
        syms = [normalise_ticker(t) if not t.startswith("^") else t
                for t in args.tickers.split(",")] if (args.tickers and cmd == "intraday") \
            else None
        cmd_intraday(cfg, regions(), root, factory, syms,
                     args.provider if cmd == "intraday" else None,
                     args.start, args.refresh, args.limit)
    if cmd in ("quality", "all"):
        quality.run_quality(root, cfg.get("quality"))
    if cmd in ("status", "all"):
        print(cmd_status(root))
    if cmd == "pack":
        bc = cfg.get("bundle", {})
        files = bundle.pack(root, bdir, int(float(bc.get("part_size_gb", 1.9)) * bundle.GB))
        total = sum(f.stat().st_size for f in files)
        print(f"\nbundle: {len(files)} files, {total / 1e9:,.2f} GB in {bdir}")
        for f in files:
            print(f"  {f.name:40s} {f.stat().st_size / 1e6:12,.1f} MB")
        print("\nUpload as a GitHub release (needs the gh CLI, `gh auth login` once):\n  "
              + bundle.release_command(bdir, bc.get("repo", "wombacni/tradestrat_quantdesk"),
                                       bc.get("tag", "data-v1")))
        print("Or drag and drop the files on the repository's Releases page "
              "(Releases -> Draft a new release; each file must be < 2 GB).")
    if cmd == "unpack":
        res = bundle.unpack(bdir, root, verify=not args.no_verify)
        print(f"unpacked {res['daily']} daily tickers, intraday {res['intraday']} into "
              f"{store.root(root)}")
    if cmd == "import-csv":
        if not args.path:
            raise SystemExit("import-csv needs --path")
        from .providers.csvdir import parse_mapping

        tick = [t for t in args.tickers.split(",")] if args.tickers else None
        cmd_import_csv(args.path, args.kind, root, mapping=parse_mapping(args.mapping),
                       ticker_column=args.ticker_column, tz=args.tz,
                       adjusted=not args.unadjusted, strip_suffix=args.strip_suffix,
                       symbol=args.symbol, market=args.market, bar_label=args.bar_label,
                       date_format=args.date_format, tickers=tick, start=args.start)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
