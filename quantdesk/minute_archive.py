"""Plan and pull of the raw 1-minute archive from Alpaca's market data (free plan).

CLI: ``scripts/data/alpaca_minutes.py``; settings and fund list: ``config/minute_archive.yaml``;
reader: ``quantdesk/minute_store.py`` with ``source="alpaca"``; findings: ``docs/DATA.md``.

Files under ``$QUANTDESK_STORE/ext/alpaca_minutes/`` (never in git):

- ``bars/<LABEL>/<YYYY>.parquet``: raw bars (``ts open high low close volume trades vwap``)
- ``state/<LABEL>.json``: finished months with their row counts; what makes a run resumable

One series = one label = one company (or fund). A label that the company did not always trade
under is a list of parts ``(symbol, first day, first day no longer)``. Each part is asked for with
``asof`` set to its last day, so the API resolves the symbol to the company that used it then.
"""

from __future__ import annotations

import json
import logging
import threading
import time
from collections import defaultdict
from collections.abc import Callable
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd
import yaml

from . import alpaca_daily, minute_store, refdata, store, universes, us_panel
from .providers import normalise_ticker
from .providers.alpaca import NY

log = logging.getLogger("quantdesk.minutes")

CONFIG = Path(__file__).resolve().parent.parent / "config" / "minute_archive.yaml"
FAR = pd.Timestamp("2200-01-01")
SLACK = pd.Timedelta(days=10)          # membership files end a few days after the last session


@dataclass
class Series:
    label: str
    group: str                                   # "etf", "stock" or "smid"
    klass: str = ""                              # asset class / sub class of a fund
    parts: list[tuple[str, pd.Timestamp, pd.Timestamp]] = field(default_factory=list)
    asof: str | None = None                      # None: by the part's own end (``asof_for``)

    @property
    def start(self) -> pd.Timestamp:
        return min(a for _, a, _ in self.parts)

    @property
    def end(self) -> pd.Timestamp:
        return max(b for _, _, b in self.parts)

    def signature(self) -> list:
        return [[s, str(a.date()), "" if b >= FAR else str(b.date())] for s, a, b in self.parts]


def load_config(path: str | Path | None = None) -> dict:
    return yaml.safe_load(Path(path or CONFIG).read_text())


def base(store_root=None) -> Path:
    return minute_store.base_dir(store_root, "alpaca")


# ------------------------------------------------------------------------------------ plan
def tape_parts(label: str, start: pd.Timestamp, changes: pd.DataFrame, own: bool,
               override: list | None = None) -> list[tuple]:
    """Symbols that ``label``'s company traded under: ``[(symbol, first, stop), ...]``.

    ``changes`` is ``config/ticker_changes.yaml`` (old, new, start, end). The time before the first
    change stays with the label only if the label was ``own`` then, i.e. the membership files use
    it themselves (FISV before it was FI); otherwise the symbol was somebody else's (WTW).
    ``override`` = ``[[symbol, first or null, stop or null], ...]`` from the config wins."""
    if override:
        return [(s, max(pd.Timestamp(a), start) if a else start, pd.Timestamp(b) if b else FAR)
                for s, a, b in override if not b or pd.Timestamp(b) > start]
    ch = changes[(changes["new"] == label) & (changes["end"] > start)].sort_values("start")
    out, cur = [], start
    for old, a, b in ch[["old", "start", "end"]].itertuples(index=False):
        a = max(a, cur)
        if a > cur and (out or own):
            out.append((label, cur, a))
        out.append((old, a, b))
        cur = b
    return [*out, (label, cur, FAR)]


def clip(parts: list[tuple], first, stop) -> list[tuple]:
    out = [(s, max(a, first), min(b, stop)) for s, a, b in parts]
    return [p for p in out if p[1] < p[2]]


def run_around(days: pd.DatetimeIndex, a: pd.Timestamp, b: pd.Timestamp,
               gap: pd.Timedelta = SLACK) -> tuple[pd.Timestamp, pd.Timestamp] | None:
    """First and last day of the unbroken stretch of trading days that reaches into [a, b)."""
    if not len(days):
        return None
    d = pd.Series(days.sort_values())
    run = (d.diff() > gap).cumsum()
    inside = run[(d >= a) & (d < b)]
    if not len(inside):
        return None
    d = d[run == inside.iloc[-1]]
    return d.iloc[0], d.iloc[-1]


def keep_span(first: pd.Timestamp, last: pd.Timestamp, daily: pd.DatetimeIndex,
              other: pd.DatetimeIndex, start: pd.Timestamp,
              newest: pd.Timestamp) -> tuple[pd.Timestamp, pd.Timestamp]:
    """Which days of a label belong to the member company: ``[from, to)``.

    ``first``/``last``: its membership span (``last`` = FAR while a member); ``daily``: days of the
    label's daily file; ``other``: days of the symbol in the set of delisted stocks. The daily file
    counts only if it covers the membership (a later company under the same symbol does not).
    Without any reference the membership span itself is kept, so a reused symbol cannot leak in."""
    if last >= FAR:
        a = max(first, start)
        for days in (daily, other):
            r = run_around(days, a, FAR)
            if r and r[0] <= a + SLACK:
                return (start if r[0] <= start + SLACK else r[0]), FAR
        return a, FAR
    a = max(first, start)
    for days in (daily, other):
        r = run_around(days, a, last)
        if r and r[0] <= a + SLACK and r[1] >= last - SLACK:
            return (start if r[0] <= start + SLACK else r[0],
                    FAR if r[1] >= newest - SLACK else r[1] + pd.Timedelta(days=1))
    return a, last


def plan_funds(cfg: dict, store_root=None) -> list[Series]:
    start = pd.Timestamp(cfg["start"])
    p = store.root(store_root) / "ext" / "etf_daily" / "clean" / "meta.parquet"
    born = pd.read_parquet(p).set_index("ticker")["first"] if p.exists() else pd.Series()
    out = []
    for klass, names in cfg["etfs"].items():
        for t in names:
            a = max(start, pd.Timestamp(born[t]).normalize()) if t in born.index else start
            out.append(Series(t, "etf", klass, [(t, a, FAR)]))
    return out


def member_spans(start: pd.Timestamp, store_root=None) -> tuple[pd.DataFrame, dict]:
    """Members since ``start`` (S&P 500 and Nasdaq-100): one span per label, and for each label the
    first day on which a membership file itself uses it."""
    iv = pd.concat([universes.intervals(n, store_root) for n in ("sp500", "ndx100")])
    iv["end"] = pd.to_datetime(iv["end"]).fillna(FAR)
    iv = iv[iv["end"] > start]
    raw = [store.read_membership(store_root, raw=True)]
    p = store.meta_dir(store_root) / "ndx100_membership.csv"
    if p.exists():
        raw.append(pd.read_csv(p, parse_dates=["start"], keep_default_na=False))
    raw = pd.concat(raw)
    own = pd.to_datetime(raw["start"]).groupby(raw["ticker"]).min().to_dict()
    return iv.groupby("ticker").agg(start=("start", "min"), end=("end", "max")), own


def plan_stocks(cfg: dict, store_root=None) -> list[Series]:
    start = pd.Timestamp(cfg["start"])
    spans, own = member_spans(start, store_root)
    changes, _ = refdata.load_ticker_changes()
    tape, cuts = cfg.get("tape") or {}, cfg.get("cuts") or {}
    p = store.root(store_root) / "ext" / "us_stocks_delisted" / "clean" / "prices.parquet"
    other: dict[str, pd.DatetimeIndex] = {}
    if p.exists():
        x = pd.read_parquet(p, columns=["date", "symbol"],
                            filters=[("symbol", "in", sorted(spans.index))])
        other = {k: pd.DatetimeIndex(v) for k, v in x.groupby("symbol", observed=True)["date"]}
    none = pd.DatetimeIndex([])
    newest = min(store.trading_days(store=store_root)[-1],
                 max([d.max() for d in other.values()], default=FAR))
    out = []
    for lab, r in spans.iterrows():
        has = store.daily_path(lab, store_root).exists()
        daily = store.read_daily_one(lab, store_root, corrected=False).index if has else none
        a, b = keep_span(r["start"], r["end"], daily, other.get(lab, none), start, newest)
        first_own = own.get(lab)
        parts = tape_parts(lab, start, changes, first_own is not None and first_own <= start,
                           tape.get(lab))
        c = cuts.get(lab) or [None, None]
        if lab in tape or len(parts) > 1:
            a = start                                  # the parts themselves name the company
        a = max(a, pd.Timestamp(c[0])) if c[0] else a
        b = min(b, pd.Timestamp(c[1])) if c[1] else b
        parts = clip(parts, a, b)
        if parts:
            out.append(Series(lab, "stock", "", parts))
    return out


def plan_smid(cfg: dict, store_root=None) -> list[Series]:
    """Mid and small caps: every series of the checked daily panel (``us_panel``) that was on one of
    the lists of ``smid.universe`` since ``smid.members_from`` and that is not a series of the fund
    or stock group. A series is pulled from its first to its last traded day in the panel (never
    before ``start``), under the symbol and the ``asof`` with which ``alpaca_daily`` got its daily
    bars; the API follows renames. One that still trades at the end of the panel stays open."""
    start, want = pd.Timestamp(cfg["start"]), cfg["smid"]
    p = us_panel.folder(store_root) / "price.parquet"
    if not p.exists():
        raise FileNotFoundError(f"group smid needs the checked daily panel: {p} is missing")
    price = pd.read_parquet(p)
    if "date" in price:
        price = price.set_index("date")
    calendar = pd.DatetimeIndex(price.index)
    universe = store.root(store_root) / alpaca_daily.load_config()["universe"]
    members = pd.read_parquet(universe / "membership.parquet",
                              columns=["index", "date", "label", "known_from"])
    names = us_panel.load_config()["indexes"]
    members = members[members["index"].isin([names[n] for n in want["universe"]])]
    spans = pd.concat(us_panel.member_days(members, calendar).values(), ignore_index=True)
    first = calendar.searchsorted(pd.Timestamp(want["members_from"]))
    spans = spans[(spans["stop"] > first) & spans["label"].isin(price.columns)]
    have = {s.label for s in plan(cfg, "all", store_root)}
    out = []
    for lab, g in spans.groupby("label"):
        if lab in have:
            continue
        days = price[lab].notna().to_numpy()
        if not any(days[max(a, first):b].any()
                   for a, b in zip(g["start"], g["stop"], strict=True)):
            continue
        traded = calendar[days]
        live = traded[-1] >= calendar[-min(6, len(calendar))]
        a, b = max(traded[0], start), FAR if live else traded[-1] + pd.Timedelta(days=1)
        if a >= b:
            continue
        state = alpaca_daily.state_path(lab, store_root)
        d = json.loads(state.read_text()) if state.exists() else {}
        symbol = d.get("symbol") or lab.split("@")[0]
        out.append(Series(lab, "smid", "", [(symbol, a, b)], d.get("asof") or None))
    return out


def plan(cfg: dict, group: str, store_root=None, only: list[str] | None = None) -> list[Series]:
    """``group``: ``etf``, ``stock``, ``all`` (these two), ``smid`` or ``sample`` (the short list of
    the config)."""
    if group not in ("etf", "stock", "all", "sample", "smid"):
        raise ValueError(f"unknown group {group!r}")
    if group == "smid":
        out = plan_smid(cfg, store_root)
    else:
        out = plan_funds(cfg, store_root) if group != "stock" else []
        if group != "etf":
            have = {s.label for s in out}
            out += [s for s in plan_stocks(cfg, store_root) if s.label not in have]
    if only:
        want = {normalise_ticker(t) for t in only}
    elif group == "sample":
        want = set(cfg["sample"])
    else:
        return out
    return [s for s in out if s.label in want]


# ------------------------------------------------------------------------------------ state
def label_dir(label: str, store_root=None) -> Path:
    return base(store_root) / "bars" / store.ticker_to_file(label)


def state_path(label: str, store_root=None) -> Path:
    return base(store_root) / "state" / f"{store.ticker_to_file(label)}.json"


def read_state(s: Series, store_root=None) -> dict:
    """Finished months of a series. A series whose parts have changed since starts again: its bars
    could belong to another symbol."""
    p = state_path(s.label, store_root)
    st = json.loads(p.read_text()) if p.exists() else {}
    if st and st.get("parts") != s.signature():
        log.info("%s: definition changed, pulled again", s.label)
        for f in label_dir(s.label, store_root).glob("*.parquet"):
            f.unlink()
        p.unlink()
        st = {}
    return st or {"parts": s.signature(), "group": s.group, "months": {}}


def missing_months(s: Series, st: dict, today: pd.Timestamp) -> dict[int, list[pd.Period]]:
    """Months still to pull, by year. The running month counts as done for the day on which it
    was pulled and is pulled again on a later day."""
    out: dict[int, list] = defaultdict(list)
    last = min(s.end - pd.Timedelta(days=1), today)
    for m in pd.period_range(s.start, last, freq="M"):
        got = st["months"].get(str(m))
        if got is None or (not got["complete"] and got["pulled"] < str(today.date())):
            out[m.year].append(m)
    return dict(out)


# ------------------------------------------------------------------------------------ pull
def asof_for(a: pd.Timestamp, b: pd.Timestamp, today: pd.Timestamp) -> str:
    """The last day of the part; for an open part yesterday (the mapping lags a day)."""
    day = min(b, today) - pd.Timedelta(days=1)
    return str(max(day, a).date())


def fetch_window(prov, s: Series, a: pd.Timestamp, b: pd.Timestamp,
                 today: pd.Timestamp) -> pd.DataFrame:
    frames = [prov.raw_minute_bars(sym, max(a, x), min(b, y), s.asof or asof_for(x, y, today))
              for sym, x, y in s.parts if max(a, x) < min(b, y)]
    return pd.concat(frames, ignore_index=True).drop_duplicates("ts", keep="last")


def write_bars(path: Path, df: pd.DataFrame) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{threading.get_ident()}.tmp")
    df.to_parquet(tmp, index=False, compression="zstd")
    tmp.replace(path)


def pull_year(prov, s: Series, year: int, months: list[pd.Period], st: dict,
              lock: threading.Lock, today: pd.Timestamp, store_root=None) -> int:
    """Pull the missing months of one series and year in one go (full pages), replace them in the
    year's file, then note them as done. Interrupted anywhere, they are simply still missing."""
    a, b = months[0].start_time, (months[-1] + 1).start_time
    df = fetch_window(prov, s, a, b, today)
    path = label_dir(s.label, store_root) / f"{year}.parquet"
    if path.exists():
        old = pd.read_parquet(path)
        df = pd.concat([old[(old["ts"] < a) | (old["ts"] >= b)], df], ignore_index=True)
    df = df.sort_values("ts", kind="stable").reset_index(drop=True)
    if len(df):
        write_bars(path, df)
    new = df[(df["ts"] >= a) & (df["ts"] < b)]["ts"]
    by = new.groupby(new.dt.to_period("M"))
    n, lo, hi = by.size(), by.min(), by.max()
    with lock:
        for m in pd.period_range(months[0], months[-1], freq="M"):
            st["months"][str(m)] = {
                "rows": int(n.get(m, 0)), "first": str(lo[m]) if m in n.index else None,
                "last": str(hi[m]) if m in n.index else None, "pulled": str(today.date()),
                # a finished month is settled once two days have passed
                "complete": bool(min((m + 1).start_time, s.end) + pd.Timedelta(days=2) <= today)}
        store.atomic_write_text(state_path(s.label, store_root), json.dumps(st))
    return len(new)


def pull(prov, series: list[Series], store_root=None, workers: int = 5,
         max_hours: float | None = None, now: Callable[[], pd.Timestamp] | None = None,
         stop: threading.Event | None = None, every: float = 60.0) -> dict:
    """Pull everything that is missing. ``stop`` (Ctrl-C) or ``max_hours`` end the run after the
    years in flight; ten failed years in a row, or refused keys, end it as well."""
    prov.check_ready()
    t0, stop = time.monotonic(), stop or threading.Event()
    today = (now() if now else pd.Timestamp.now(tz=NY).tz_localize(None)).normalize()
    tasks, lock = [], threading.Lock()
    for s in series:
        st = read_state(s, store_root)
        tasks += [(s, st, y, ms) for y, ms in missing_months(s, st, today).items()]
    total, months = len(tasks), sum(len(t[3]) for t in tasks)
    log.info("%d series, %d years (%d months) to pull", len(series), total, months)
    failed: list[dict] = []
    done = rows = done_months = streak = 0
    told, why, queue, live = time.monotonic(), "finished", iter(tasks), {}
    with ThreadPoolExecutor(workers) as ex:
        while True:
            if why == "finished":
                if stop.is_set():
                    why = "interrupted"
                elif max_hours is not None and time.monotonic() - t0 > max_hours * 3600:
                    why = "time limit"
                elif streak >= 10:
                    why = "too many failures"
            while why == "finished" and len(live) < workers:
                t = next(queue, None)
                if t is None:
                    break
                live[ex.submit(pull_year, prov, t[0], t[2], t[3], t[1], lock, today,
                               store_root)] = t
            if not live:
                break
            for f in wait(live, timeout=5, return_when=FIRST_COMPLETED).done:
                s, _, year, ms = live.pop(f)
                exc = f.exception()
                if exc is None:
                    rows, done_months, streak = rows + f.result(), done_months + len(ms), 0
                else:
                    status = getattr(exc, "status_code", None)
                    streak += 1
                    failed.append({"label": s.label, "year": year,
                                   "reason": f"{type(exc).__name__} HTTP {status}"})
                    log.warning("%s %d failed: %s", s.label, year, failed[-1]["reason"])
                    if status in (401, 403):
                        why = "access refused"
                done += 1
            if time.monotonic() - told > every:
                told = time.monotonic()
                el = told - t0
                log.info("%d of %d years, %.1f million bars, %.2f million a minute, %d requests a "
                         "minute, left about %.1f h", done, total, rows / 1e6, rows / el * 60 / 1e6,
                         prov.requests / el * 60, el / max(done, 1) * (total - done) / 3600)
    el = time.monotonic() - t0
    res = {"why": why, "years": done - len(failed), "years_left": total - done + len(failed),
           "months": done_months, "bars": rows, "seconds": round(el, 1), "requests": prov.requests,
           "limited": prov.limited, "failed": failed}
    log.info("%s: %d of %d years, %d bars in %.1f min, %d requests (%d refused by the rate "
             "limit), %d years failed", why, res["years"], total, rows, el / 60, prov.requests,
             prov.limited, len(failed))
    return res


def pull_actions(prov, series: list[Series], store_root=None, start: str = "2016-01-01",
                 batch: int = 50, now: pd.Timestamp | None = None) -> pd.DataFrame:
    """Corporate actions of every symbol of the series -> ``corporate_actions.parquet``; rows of
    symbols asked for before are kept."""
    now = now or pd.Timestamp.now(tz=NY)
    # a label such as ``SYM@2018`` is ours, not a symbol: the API would refuse the whole request
    syms = sorted({x for s in series for x in [s.label, *(p[0] for p in s.parts)] if "@" not in x})
    rows: list[dict] = []
    for i in range(0, len(syms), batch):
        rows += prov.corporate_actions(syms[i:i + batch], start, str(now.date()))
    df = pd.DataFrame(rows)
    path = base(store_root) / "corporate_actions.parquet"
    if path.exists():
        df = pd.concat([pd.read_parquet(path), df], ignore_index=True)
    if len(df):
        for c in [c for c in df if c.endswith("rate")]:
            df[c] = pd.to_numeric(df[c], errors="coerce")
        df = df.drop_duplicates([c for c in df if c != "id"], keep="last").reset_index(drop=True)
        write_bars(path, df)
    log.info("corporate actions: %d symbols asked, %d rows stored", len(syms), len(df))
    return df


def manifest(series: list[Series], feed: str, store_root=None) -> pd.DataFrame:
    """One row per series that was asked for so far, from the state files alone."""
    rows = []
    for s in series:
        p = state_path(s.label, store_root)
        if not p.exists():
            continue
        st = json.loads(p.read_text())
        got = {k: v for k, v in sorted(st["months"].items()) if v["rows"]}
        inner = [k for k in st["months"] if got and min(got) < k < max(got) and k not in got]
        rows.append({
            "label": s.label, "group": s.group, "class": s.klass,
            "symbols": " ".join(dict.fromkeys(x[0] for x in st["parts"])),
            "first": min((v["first"] for v in got.values()), default=None),
            "last": max((v["last"] for v in got.values()), default=None),
            "rows": sum(v["rows"] for v in got.values()), "months": len(got),
            "months_empty": len(st["months"]) - len(got), "months_missing_inside": len(inner),
            "source": f"alpaca:{feed}", "adjustment": "raw"})
    df = pd.DataFrame(rows)
    if len(df):
        store.atomic_write_csv(df, base(store_root) / "manifest.csv", index=False)
    return df
