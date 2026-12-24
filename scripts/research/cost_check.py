#!/usr/bin/env python3
"""Quoted half-spreads (Alpaca NBBO quotes) against the desk's per-side cost assumptions.

Exploratory measurement, no strategy result. Settings and the drawn lists:
config/research/cost_check.yaml. Raw samples and the summary go to
$QUANTDESK_STORE/nl_results/cost_check/, never into git. Needs ALPACA_API_KEY /
ALPACA_SECRET_KEY in the environment (market-data host only).

    python scripts/research/cost_check.py draw       # days and stock lists into the yaml (no calls)
    python scripts/research/cost_check.py --pilot    # 5 symbols, 3 days, 1 event
    python scripts/research/cost_check.py            # full run; stop and start again to resume
    python scripts/research/cost_check.py report     # summary JSON and tables (no calls)

While a bar download runs (`rate.pattern` in the yaml) the calls are held at `rate.slow` a minute.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from quantdesk import store as qstore  # noqa: E402
from quantdesk.providers.alpaca import AlpacaProvider, RateLimiter  # noqa: E402

CONFIG_PATH = ROOT / "config/research/cost_check.yaml"
DRAWN_MARK = "# --- drawn (written by `cost_check.py draw`) ---\n"
BUCKETS = ("large", "middle", "small_quintile")
BLOCKS = {"2018-2020": (2018, 2020), "2021-2023": (2021, 2023), "2024-2026": (2024, 2026)}


def load_config() -> dict:
    return yaml.safe_load(CONFIG_PATH.read_text())


def out_dir() -> Path:
    if not os.environ.get("QUANTDESK_STORE"):
        raise SystemExit("set QUANTDESK_STORE to the data store of the main checkout")
    d = Path(os.environ["QUANTDESK_STORE"]) / "nl_results" / "cost_check"
    d.mkdir(parents=True, exist_ok=True)
    return d


def store_dir() -> Path:
    return Path(os.environ["QUANTDESK_STORE"])


# ------------------------------------------------------------------------------- measurement
def half_spread_bp(bid: float, ask: float) -> float:
    return (ask - bid) / (ask + bid) * 1e4            # (ask - bid) / (2 mid), mid = (ask + bid) / 2


def last_valid_quote(rows: list[dict], max_spread: float) -> dict | None:
    """The newest quote with bid > 0, ask > bid and a spread under ``max_spread`` of the mid."""
    for q in sorted(rows, key=lambda r: pd.Timestamp(r["t"]), reverse=True):
        bid, ask = q.get("bp") or 0.0, q.get("ap") or 0.0
        if bid > 0 and ask > bid and (ask - bid) / ((ask + bid) / 2) < max_spread:
            return q
    return None


def pull_running(pattern: str) -> bool:
    """True while a process matches ``pattern``; also True if pgrep cannot tell."""
    try:
        return subprocess.run(["pgrep", "-f", pattern], capture_output=True).returncode != 1
    except OSError:
        return True


class Governor(RateLimiter):
    """One token at a time, ``slow`` a minute while ``busy()`` is true, else ``fast``; ``busy`` is
    asked again every ``check_seconds``."""

    def __init__(self, slow: float, fast: float, check_seconds: float, busy,
                 clock=time.monotonic, sleep=time.sleep):
        super().__init__(slow, burst=1, clock=clock, sleep=sleep)
        self.slow, self.fast, self.every, self.busy = slow, fast, check_seconds, busy
        self.checked: float | None = None
        self.guard = threading.Lock()

    def refresh(self) -> None:
        with self.guard:
            now = self.clock()
            if self.checked is None or now - self.checked >= self.every:
                self.checked = now
                rate = (self.slow if self.busy() else self.fast) / 60.0
                with self.lock:
                    self.rate = rate

    def take(self) -> None:
        self.refresh()
        super().take()


def measure(provider, symbol: str, day: str, hhmm: str, cfg: dict) -> dict:
    """The NBBO in force at ``hhmm`` New York time on ``day``."""
    t = pd.Timestamp(f"{day} {hhmm}")
    for seconds in (cfg["window_seconds"], cfg["fallback_seconds"]):
        rows = provider.quotes(symbol, t - pd.Timedelta(seconds=seconds), t, asof=day,
                               limit=cfg["quote_limit"])
        q = last_valid_quote(rows, cfg["max_spread"])
        if q:
            return {"symbol": symbol, "day": day, "time": hhmm, "bid": q["bp"], "ask": q["ap"],
                    "quote_t": q["t"], "window": seconds,
                    "half_bp": half_spread_bp(q["bp"], q["ap"])}
    return {"symbol": symbol, "day": day, "time": hhmm, "half_bp": None}


# ------------------------------------------------------------------------------- draw
def full_sessions() -> list[str]:
    d = pd.read_parquet(store_dir() / "ext/alpaca_minutes/sessions.parquet")
    return [str(x.date()) for x in pd.to_datetime(d.loc[~d["early_close"], "date"])]


def draw_days(sessions: list[str], cfg: dict, rng) -> list[str]:
    days = []
    for y in range(cfg["first_year"], cfg["last_year"] + 1):
        pool = [d for d in sessions if d.startswith(str(y)) and d <= cfg["data_end"]]
        days += sorted(rng.choice(pool, cfg["days_per_year"], replace=False).tolist())
    return days


def draw_stratified(size: pd.Series, cfg: dict, rng) -> dict[str, list[str]]:
    """``size`` = member -> median daily dollar volume. The ``large_rank`` largest, the smallest
    quintile and everything between."""
    order = size.dropna().sort_index().sort_values(ascending=False, kind="stable").index.tolist()
    q = len(order) // 5
    pools = {"large": order[: cfg["large_rank"]], "middle": order[cfg["large_rank"]: -q],
             "small_quintile": order[-q:]}
    return {b: sorted(rng.choice(pools[b], cfg["stocks_per_year"][b], replace=False).tolist())
            for b in BUCKETS}


def dollar_volume_by_year(cfg: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(year x ticker) median daily dollar volume and median raw close."""
    f = qstore.read_daily(None, start=f"{cfg['first_year'] - 1}-01-01",
                          fields=("close", "close_raw", "volume"), store=store_dir())
    dv = qstore.dollar_volume(f["close"], f["close_raw"], f["volume"])
    year = dv.index.year
    med = dv.groupby(year).median().where(dv.groupby(year).count() >= 126)
    return med, f["close_raw"].groupby(year).median()


def draw(cfg: dict) -> dict:
    rng = np.random.default_rng(cfg["seed"])
    days = draw_days(full_sessions(), cfg, rng)
    med, price = dollar_volume_by_year(cfg)
    sp = qstore.read_membership(store_dir())
    ndx = pd.read_csv(store_dir() / "meta/ndx100_membership.csv", parse_dates=["start", "end"])
    uni = pd.read_csv(store_dir() / "meta/universe.csv")
    common = set(uni.loc[uni["type"] == "stock", "ticker"])
    stocks, small = {}, {}
    for y in range(cfg["first_year"], cfg["last_year"] + 1):
        first = pd.Timestamp(next(d for d in days if d.startswith(str(y))))
        in_ndx = set(ndx.loc[(ndx["start"] <= first)
                             & (ndx["end"].isna() | (ndx["end"] > first)), "ticker"])
        members = sorted(set(qstore.members_on(first, sp)) | in_ndx)
        size = med.loc[y - 1].reindex(members)
        stocks[y] = draw_stratified(size, cfg, rng)
        stocks[y]["ndx"] = sorted(set(sum((stocks[y][b] for b in BUCKETS), [])) & in_ndx)
        lo, hi = cfg["small_dollar_volume"]
        m, p = med.loc[y - 1], price.loc[y - 1]
        pool = sorted(t for t in m.index[(m >= lo) & (m <= hi) & (p >= cfg["small_min_price"])]
                      if t in common and t not in members)
        small[y] = sorted(rng.choice(pool, cfg["small_per_year"], replace=False).tolist())
    return {"days": days, "stocks": stocks, "small": small}


def write_drawn(drawn: dict) -> None:
    text = CONFIG_PATH.read_text().split(DRAWN_MARK)[0].rstrip("\n") + "\n" + DRAWN_MARK
    body = yaml.safe_dump({"drawn": drawn}, width=100, default_flow_style=None, sort_keys=False)
    CONFIG_PATH.write_text(text + body)


def event_sample(cfg: dict) -> list[dict]:
    """``events`` events of the earnings book (ticker and day only, no return is read), quoted on
    the session after the reaction day. Drawn once, then read from the store."""
    path = out_dir() / "events_sample.json"
    if path.exists():
        return json.loads(path.read_text())
    base = store_dir() / "nl_results/earn_reaction"
    ev = pd.concat([pd.read_parquet(base / f"{p}_events_rule.parquet",
                                    columns=["available", "ticker"]) for p in ("dev", "locked")])
    sessions = full_sessions()
    idx = np.searchsorted(sessions, ev["available"].dt.strftime("%Y-%m-%d"), side="right")
    ev = ev[idx < len(sessions)].assign(day=[sessions[i] for i in idx if i < len(sessions)])
    ev = ev[(ev["day"] >= f"{cfg['first_year']}-01-01") & (ev["day"] <= cfg["data_end"])]
    ev = ev[["ticker", "day"]].drop_duplicates().sort_values(["day", "ticker"])
    rng = np.random.default_rng(cfg["seed"] + 1)
    pick = np.sort(rng.choice(len(ev), min(cfg["events"], len(ev)), replace=False))
    out = ev.iloc[pick].to_dict("records")
    path.write_text(json.dumps(out))
    return out


# ------------------------------------------------------------------------------- plan and run
def build_plan(cfg: dict, events: list[dict], pilot: bool = False) -> list[dict]:
    """One row per reading: group, bucket, year, ndx, symbol, day, time."""
    d = cfg["drawn"]
    rows: list[dict] = []

    def add(group, symbol, day, times, bucket="", ndx=False):
        rows.extend({"group": group, "bucket": bucket, "ndx": ndx, "symbol": symbol, "day": day,
                     "year": int(day[:4]), "time": t} for t in times)

    days = d["days"]
    if pilot:
        step = len(days) // cfg["pilot"]["days"]
        days = days[::step][: cfg["pilot"]["days"]]
    for day in days:
        y = int(day[:4])
        stocks = [(s, b) for b in BUCKETS for s in d["stocks"][y][b]]
        small = d["small"][y]
        funds = cfg["funds"]
        if pilot:                       # 2 funds, the largest and smallest stock draw, 1 small
            funds, stocks, small = ["SPY", "IWM"], [stocks[0], stocks[-1]], small[:1]
        for s in funds:
            add("funds", s, day, cfg["times"])
        for s, b in stocks:
            add("stocks", s, day, cfg["times"], b, s in d["stocks"][y]["ndx"])
        for s in small:
            add("small", s, day, cfg["times"])
    for e in events[: cfg["pilot"]["events"]] if pilot else events:
        add("event_morning", e["ticker"], e["day"], cfg["event_times"])
    return rows


def key(r: dict) -> tuple:
    return r["symbol"], r["day"], r["time"]


def read_samples(path: Path) -> dict[tuple, dict]:
    out = {}
    if path.exists():
        for line in path.read_text().splitlines():
            try:
                r = json.loads(line)
            except json.JSONDecodeError:        # a line cut off by a stop
                continue
            out[key(r)] = r
    return out


def run(provider, plan: list[dict], cfg: dict, path: Path, workers: int) -> int:
    """Fetch every reading of ``plan`` not yet in ``path``; returns the number of failures (they
    are not written, so the next start asks again)."""
    done = read_samples(path)
    todo = list(dict.fromkeys(key(r) for r in plan if key(r) not in done))
    print(f"{len(todo)} readings to fetch, {len(done)} in {path}", flush=True)
    failed, started = 0, time.monotonic()
    with path.open("a") as f, ThreadPoolExecutor(workers) as pool:
        if f.tell() and not path.read_text().endswith("\n"):
            f.write("\n")
        jobs = [pool.submit(measure, provider, *k, cfg) for k in todo]
        for i, job in enumerate(as_completed(jobs), 1):
            try:
                f.write(json.dumps(job.result()) + "\n")
                f.flush()
            except Exception as exc:
                failed += 1
                print(f"failed: {type(exc).__name__} HTTP {getattr(exc, 'status_code', None)}",
                      flush=True)
                if failed >= 50:
                    for j in jobs:
                        j.cancel()
                    raise SystemExit("50 failures: stopped") from None
            if i % 500 == 0:
                print(f"{i}/{len(todo)} after {(time.monotonic() - started) / 60:.1f} min, "
                      f"{provider.requests} requests, {provider.limited} rate-limited",
                      flush=True)
    print(f"done in {(time.monotonic() - started) / 60:.1f} min, {provider.requests} requests, "
          f"{provider.limited} rate-limited, {failed} failed")
    return failed


# ------------------------------------------------------------------------------- report
def stats(x: pd.Series) -> dict:
    v = x.dropna()
    out = {"planned": int(len(x)), "n": int(len(v))}
    for name, q in (("median", 0.5), ("p75", 0.75), ("p90", 0.9)):
        out[name] = round(float(v.quantile(q)), 2) if len(v) else None
    return out


def verdict(assumed: float, median: float | None) -> str:
    if median is None:
        return "no data"
    if median > assumed:
        return "too low"
    return "about right" if median >= 0.3 * assumed else "too high"


FUNDS4 = ["SPY", "QQQ", "IWM", "DIA"]
CLOSE = ["15:40", "15:50"]
# (label, assumed bp a side, group, times or None = all, symbols or None, only Nasdaq-100)
ASSUMPTIONS = [
    ("daily/monthly stock rules, 5 bp, at the close", 5, "stocks", CLOSE, None, False),
    ("paper reversal book SPY/QQQ/DIA, 2 bp, at the close", 2, "funds", CLOSE,
     ["SPY", "QQQ", "DIA"], False),
    ("paper reversal book IWM, 4 bp, at the close", 4, "funds", CLOSE, ["IWM"], False),
    ("ETF rotation books, 5 bp, at the close (funds but the big four)", 5, "funds", CLOSE,
     "others", False),
    ("intraday rules, big index funds, 1 bp", 1, "funds", None, FUNDS4, False),
    ("intraday rules, Nasdaq-100 stocks, 2 bp", 2, "stocks", None, None, True),
    ("intraday rules, S&P 500 / Nasdaq-100 draw, 2 bp", 2, "stocks", None, None, False),
    ("small stocks at the close, 15 bp", 15, "small", CLOSE, None, False),
    ("earnings book, mornings after, 15 bp at 15:40 (parent)", 15, "event_morning", ["15:40"],
     None, False),
    ("earn_react_intraday 09:35, 30 bp", 30, "event_morning", ["09:35"], None, False),
    ("earn_react_intraday 10:00, 20 bp", 20, "event_morning", ["10:00"], None, False),
    ("earn_react_intraday 12:00, 15 bp", 15, "event_morning", ["12:00"], None, False),
]


def summarise(plan: list[dict], samples: dict, cfg: dict) -> dict:
    df = pd.DataFrame(plan)
    df["half_bp"] = [(samples.get(key(r)) or {}).get("half_bp") for r in plan]
    df["read"] = [key(r) in samples for r in plan]
    df = df[df["read"]].astype({"half_bp": "float64"})
    out: dict = {"readings": int(len(df)), "planned": len(plan), "by_group": {},
                 "by_group_time": {}, "by_group_block": {}, "stocks_by_bucket": {},
                 "stocks_nasdaq100": stats(df.loc[(df["group"] == "stocks") & df["ndx"],
                                                  "half_bp"]),
                 "assumptions": []}
    for g, part in df.groupby("group"):
        out["by_group"][g] = stats(part["half_bp"])
        out["by_group_time"][g] = {t: stats(p["half_bp"]) for t, p in part.groupby("time")}
        out["by_group_block"][g] = {
            b: stats(part.loc[part["year"].between(*span), "half_bp"])
            for b, span in BLOCKS.items()}
    st = df[df["group"] == "stocks"]
    out["stocks_by_bucket"] = {b: stats(p["half_bp"]) for b, p in st.groupby("bucket")}
    for label, assumed, group, times, symbols, only_ndx in ASSUMPTIONS:
        p = df[df["group"] == group]
        if times:
            p = p[p["time"].isin(times)]
        if symbols == "others":
            p = p[~p["symbol"].isin(FUNDS4)]
        elif symbols:
            p = p[p["symbol"].isin(symbols)]
        if only_ndx:
            p = p[p["ndx"]]
        s = stats(p["half_bp"])
        out["assumptions"].append({"assumption": label, "assumed_bp": assumed, **s,
                                   "verdict": verdict(assumed, s["median"])})
    return out


def tables(summary: dict) -> str:
    def line(name, s):
        return (f"| {name} | {s['n']}/{s['planned']} | {s['median']} | {s['p75']} "
                f"| {s['p90']} |")

    head = ["| | read/planned | median | 75th | 90th |", "|---|---|---|---|---|"]
    out = [f"{summary['readings']} of {summary['planned']} readings. Half-spread in bp.", ""]
    out += ["### By group", "", *head, *[line(g, s) for g, s in summary["by_group"].items()],
            line("stocks, Nasdaq-100 only", summary["stocks_nasdaq100"]), ""]
    for title, field in (("By time of day", "by_group_time"), ("By years", "by_group_block")):
        out += [f"### {title}", "", *head,
                *[line(f"{g}, {k}", s) for g, d in summary[field].items() for k, s in d.items()],
                ""]
    out += ["### Stocks by size", "", *head,
            *[line(g, s) for g, s in summary["stocks_by_bucket"].items()], ""]
    out += ["### Assumption against measurement", "",
            "| assumption | assumed | median | 75th | n | verdict |", "|---|---|---|---|---|---|"]
    out += [f"| {a['assumption']} | {a['assumed_bp']} | {a['median']} | {a['p75']} | {a['n']} "
            f"| {a['verdict']} |" for a in summary["assumptions"]]
    return "\n".join(out)


def report(cfg: dict, plan: list[dict], name: str) -> None:
    summary = summarise(plan, read_samples(out_dir() / f"{name}.jsonl"), cfg)
    path = out_dir() / f"{name}_summary.json"
    path.write_text(json.dumps(summary, indent=1))
    print(tables(summary))
    print(f"\nsummary: {path}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", nargs="?", default="run", choices=["run", "draw", "report"])
    ap.add_argument("--pilot", action="store_true")
    args = ap.parse_args(argv)
    cfg = load_config()
    if args.command == "draw":
        write_drawn(draw(cfg))
        print(f"written: {CONFIG_PATH}")
        return 0
    if "drawn" not in cfg:
        raise SystemExit("run `cost_check.py draw` first")
    name = "pilot" if args.pilot else "full"
    plan = build_plan(cfg, event_sample(cfg), args.pilot)
    if args.command == "report":
        report(cfg, plan, name)
        return 0
    r = cfg["rate"]
    governor = Governor(r["slow"], r["fast"], r["check_seconds"],
                        lambda: pull_running(r["pattern"]))
    provider = AlpacaProvider(limiter=governor)
    provider.check_ready()
    failed = run(provider, plan, cfg, out_dir() / f"{name}.jsonl", r["workers"])
    report(cfg, plan, name)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
