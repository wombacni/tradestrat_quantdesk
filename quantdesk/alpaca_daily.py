"""Daily bars of many US stocks from Alpaca's free market data: plan, pull, prepare, read.

CLI: ``scripts/data/alpaca_daily.py``; settings: ``config/alpaca_daily.yaml``; the list of names:
``scripts/data/us_smid_universe.py``.

Files under ``$QUANTDESK_STORE/ext/alpaca_daily/`` (never in git):

- ``bars/{raw,adj}/<LABEL>.parquet``: ``ts open high low close volume trades vwap``, unadjusted
  and adjusted for splits, dividends and spin-offs (``adjustment=all``, as of the day of the pull)
- ``state/<LABEL>.json``: what was asked and what came; written last, so a run is resumable
- ``actions/<quarter>.parquet`` and ``corporate_actions.parquet``: the whole market's actions
- ``segments.parquet``, ``coverage.parquet``, ``manifest.csv``, ``QUALITY.md``: by ``prepare``

One label = one company (``SYM``, or ``SYM@<year>`` for an earlier user of the symbol). A label is
asked with ``asof`` = the last day its symbol meant that company, so the API resolves renames.
Because a symbol can still return another company's bars, ``prepare`` keeps only the unbroken
stretch of bars that meets the membership (``segments.parquet``); ``read_bars`` applies it.
"""

from __future__ import annotations

import json
import logging
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from . import store
from .providers import MissingCredentials
from .providers.alpaca import NY, RAW_COLS

log = logging.getLogger("quantdesk.daily")

CONFIG = Path(__file__).resolve().parent.parent / "config" / "alpaca_daily.yaml"
ADJUSTMENTS = {"raw": "raw", "adj": "all"}       # folder: the API's adjustment
BAD_REQUEST = (400, 404, 422)                    # one of the symbols is refused
DENIED = (401, 403)
GAP = 20                                         # sessions without a bar end a stretch
FAR = pd.Timestamp("2200-01-01")


@dataclass(frozen=True)
class Name:
    label: str
    symbol: str
    asof: str | None = None                      # None: the symbol means the company today
    group: str = "index"


def load_config(path: str | Path | None = None) -> dict:
    return yaml.safe_load(Path(path or CONFIG).read_text())


def base(store_root=None) -> Path:
    return store.root(store_root) / "ext" / "alpaca_daily"


def plan(cfg: dict, group: str = "index", store_root=None,
         only: list[str] | None = None) -> list[Name]:
    path = store.root(store_root) / cfg["universe"] / "symbols.csv"
    if not path.exists():
        raise SystemExit(f"{path} is missing: run scripts/data/us_smid_universe.py first")
    x = pd.read_csv(path, dtype=str, keep_default_na=False)
    names = [Name(r["label"], r["symbol"], r["asof"] or None, r["group"])
             for r in x.to_dict("records")]
    have = {n.label for n in names}
    names += [Name(s, s) for s in cfg.get("extra", []) if s not in have]
    return [n for n in names if (group == "all" or n.group == group)
            and (only is None or n.label in only)]


def file_name(label: str) -> str:
    return store.ticker_to_file(label)


def bars_path(label: str, kind: str, store_root=None) -> Path:
    return base(store_root) / "bars" / kind / f"{file_name(label)}.parquet"


def state_path(label: str, store_root=None) -> Path:
    return base(store_root) / "state" / f"{file_name(label)}.json"


def read_state(n: Name, store_root=None) -> dict | None:
    """The label's state, if it was pulled with the same symbol and ``asof``."""
    p = state_path(n.label, store_root)
    if not p.exists():
        return None
    st = json.loads(p.read_text())
    return st if (st["symbol"], st["asof"]) == (n.symbol, n.asof) else None


def write_parquet(path: Path, df: pd.DataFrame) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{threading.get_ident()}.tmp")
    df.to_parquet(tmp, index=False, compression="zstd")
    tmp.replace(path)


# ------------------------------------------------------------------------------------ pull
def batches(names: list[Name], size: int) -> list[list[Name]]:
    """Names with one ``asof``, at most ``size``, no symbol twice."""
    out: list[list[Name]] = []
    open_: dict = {}
    for n in sorted(names, key=lambda n: (n.asof or "", n.symbol, n.label)):
        b = open_.get(n.asof)
        if b is None or len(b) >= size or n.symbol in {m.symbol for m in b}:
            b = open_[n.asof] = []
            out.append(b)
        b.append(n)
    return out


def pull_batch(prov, batch: list[Name], start: str, end: str, store_root=None) -> int:
    """Both adjustments of one batch, then each label's files and state. A refused request is
    split in two until the symbol that causes it is alone and noted."""
    try:
        got = {kind: prov.raw_daily_bars([n.symbol for n in batch], start, end, adj,
                                         batch[0].asof)
               for kind, adj in ADJUSTMENTS.items()}
    except Exception as exc:
        if getattr(exc, "status_code", None) not in BAD_REQUEST:
            raise
        if len(batch) > 1:
            half = len(batch) // 2
            return (pull_batch(prov, batch[:half], start, end, store_root)
                    + pull_batch(prov, batch[half:], start, end, store_root))
        got = {k: {} for k in ADJUSTMENTS}
        log.warning("%s: refused (HTTP %s)", batch[0].label, exc.status_code)
    total = 0
    for n in batch:
        st = {"label": n.label, "symbol": n.symbol, "asof": n.asof, "group": n.group,
              "from": start, "through": end}
        for kind in ADJUSTMENTS:
            df = got[kind].get(n.symbol)
            rows = 0 if df is None else len(df)
            st[f"rows_{kind}"] = rows
            if rows:
                write_parquet(bars_path(n.label, kind, store_root), df)
            else:
                bars_path(n.label, kind, store_root).unlink(missing_ok=True)
            if kind == "raw":
                st["first"] = str(df["ts"].iloc[0].date()) if rows else None
                st["last"] = str(df["ts"].iloc[-1].date()) if rows else None
                total += rows
        state_path(n.label, store_root).parent.mkdir(parents=True, exist_ok=True)
        store.atomic_write_text(state_path(n.label, store_root), json.dumps(st))
    return total


def pull(prov, names: list[Name], cfg: dict, store_root=None, max_hours: float | None = None,
         stop: threading.Event | None = None, now: Callable[[], pd.Timestamp] | None = None,
         workers: int | None = None) -> dict:
    """Pull every name that has no state yet, up to yesterday (New York). Ctrl-C (``stop``) and
    ``max_hours`` end the run after the batches in flight."""
    now = now or (lambda: pd.Timestamp.now(tz=NY))
    end = str((now() - pd.Timedelta(days=1)).date())
    prov.check_ready()
    todo = batches([n for n in names if read_state(n, store_root) is None], cfg["batch"])
    stop = stop or threading.Event()
    began = time.monotonic()
    lock = threading.Lock()
    done = {"batches": 0, "rows": 0, "failed": 0, "labels": 0, "row_failures": 0,
            "why": "finished"}
    log.info("%d batches to pull (%d names)", len(todo), sum(map(len, todo)))

    def one(batch):
        if stop.is_set():
            return
        if max_hours and time.monotonic() - began > max_hours * 3600:
            done["why"] = "time limit"
            stop.set()
            return
        try:
            rows = pull_batch(prov, batch, cfg["start"], end, store_root)
        except MissingCredentials:
            raise
        except Exception as exc:
            status = getattr(exc, "status_code", None)
            with lock:
                done["failed"] += 1
                done["row_failures"] += 1
                log.warning("batch of %s failed: %s, HTTP %s", batch[0].label,
                            type(exc).__name__, status)
                if status in DENIED or done["row_failures"] >= 10:
                    done["why"] = "refused" if status in DENIED else "too many failures"
                    stop.set()
            return
        with lock:
            done["row_failures"] = 0
            done["batches"] += 1
            done["labels"] += len(batch)
            done["rows"] += rows
            if done["batches"] % 10 == 0:
                log.info("%d of %d batches, %.1f million rows, %d requests, %.0f min",
                         done["batches"], len(todo), done["rows"] / 1e6, prov.requests,
                         (time.monotonic() - began) / 60)

    with ThreadPoolExecutor(workers or cfg["workers"]) as ex:
        list(ex.map(one, todo))
    if stop.is_set() and done["why"] == "finished":
        done["why"] = "interrupted"
    log.info("pull %s: %s", done["why"], {k: v for k, v in done.items() if k != "why"})
    return done


def quarters(start: str, today: pd.Timestamp) -> list[pd.Period]:
    return list(pd.period_range(start, today, freq="Q"))


def pull_actions(prov, cfg: dict, store_root=None,
                 now: Callable[[], pd.Timestamp] | None = None) -> pd.DataFrame:
    """The whole market's corporate actions, one file a quarter (a quarter that ended more than
    a week ago is not asked again), then joined into ``corporate_actions.parquet``."""
    today = (now or (lambda: pd.Timestamp.now(tz=NY)))().tz_localize(None).normalize()
    prov.check_ready()
    out = base(store_root)
    for q in quarters(cfg["start"], today):
        path = out / "actions" / f"{q}.parquet"
        settled = q.end_time.normalize() + pd.Timedelta(days=7) < today
        if path.exists() and settled:
            continue
        rows = prov.corporate_actions(None, str(q.start_time.date()),
                                      str(min(q.end_time.normalize(), today).date()))
        df = pd.DataFrame(rows) if rows else pd.DataFrame(columns=["type"])
        for c in df.columns:
            if c.endswith("rate") or c == "cash":
                df[c] = pd.to_numeric(df[c], errors="coerce")
            elif df[c].dtype == object:
                df[c] = df[c].map(lambda v: v if v is None or v != v else str(v))
        write_parquet(path, df)
        log.info("actions %s: %d rows", q, len(df))
    files = sorted((out / "actions").glob("*.parquet"))
    parts = [x for x in map(pd.read_parquet, files) if len(x)]
    df = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["type"])
    write_parquet(out / "corporate_actions.parquet", df)
    return df


def manifest(names: list[Name], feed: str, store_root=None) -> pd.DataFrame:
    """One row per name that was asked for so far, from the state files alone."""
    rows = [{**st, "source": f"alpaca:{feed}"} for n in names
            if (st := read_state(n, store_root)) is not None]
    df = pd.DataFrame(rows)
    if len(df):
        store.atomic_write_csv(df, base(store_root) / "manifest.csv", index=False)
    return df


# --------------------------------------------------------------------------------- prepare
def stretches(days: pd.DatetimeIndex, calendar: pd.DatetimeIndex) -> list[tuple]:
    """``(first, last)`` of the runs of ``days`` with no hole of more than ``GAP`` sessions."""
    pos = calendar.searchsorted(days)
    cut = np.flatnonzero(np.diff(pos) > GAP) + 1
    edges = [0, *cut, len(days)]
    return [(days[a], days[b - 1]) for a, b in zip(edges[:-1], edges[1:], strict=True)]


def windows(members: pd.DataFrame) -> dict[str, dict]:
    """Per label: first and last snapshot day, and the open interval in which the symbol was not
    another member company's (``after``, ``before``)."""
    g = members.groupby("label")
    x = pd.DataFrame({"ticker": g["ticker"].first(), "first": g["date"].min(),
                      "last": g["date"].max()})
    out = {}
    for _, same in x.groupby("ticker"):
        same = same.sort_values("last")
        for i, (label, r) in enumerate(same.iterrows()):
            out[label] = {"first": r["first"], "last": r["last"],
                          "after": same["last"].iat[i - 1] if i else pd.Timestamp("1900-01-01"),
                          "before": same["first"].iat[i + 1] if i + 1 < len(same) else FAR}
    return out


def keep_span(days: pd.DatetimeIndex, w: dict, calendar: pd.DatetimeIndex) -> tuple | None:
    """The bars of the company: the stretches that meet its membership (snapshots ``first`` to
    ``last``), cut where the symbol belongs to another member company. None: no bar of it."""
    lo, hi = w["first"] - pd.Timedelta(days=45), w["last"]
    hit = [(a, b) for a, b in stretches(days, calendar) if a <= hi and b >= lo]
    if not hit:
        return None
    x = days[(days >= hit[0][0]) & (days <= hit[-1][1]) & (days > w["after"])
             & (days < w["before"])]
    return (x[0], x[-1]) if len(x) else None


def member_sessions(members: pd.DataFrame, calendar: pd.DatetimeIndex) -> pd.DataFrame:
    """``label date``: the sessions after a snapshot that lists the label, up to the next one."""
    snaps = sorted(members["date"].unique())
    held = members.groupby("date")["label"].unique()
    rows = []
    for a, b in zip(snaps, snaps[1:] + [calendar[-1]], strict=True):
        d = calendar[(calendar > a) & (calendar <= b)]
        rows.append(pd.DataFrame({"label": np.repeat(held[a], len(d)),
                                  "date": np.tile(d, len(held[a]))}))
    return pd.concat(rows, ignore_index=True)


def read_one(label: str, kind: str, store_root=None) -> pd.DataFrame:
    p = bars_path(label, kind, store_root)
    if not p.exists():
        return pd.DataFrame(columns=RAW_COLS).set_index("ts")
    return pd.read_parquet(p).set_index("ts")


def read_bars(label: str, adjusted: bool = True, store_root=None) -> pd.DataFrame:
    """The label's daily bars inside its company's span (``segments.parquet``, by ``prepare``)."""
    seg = pd.read_parquet(base(store_root) / "segments.parquet").set_index("label")
    df = read_one(label, "adj" if adjusted else "raw", store_root)
    if label not in seg.index:
        return df.iloc[:0]
    return df.loc[seg.at[label, "keep_from"]:seg.at[label, "keep_to"]]


def bp(a: pd.Series, b: pd.Series) -> pd.Series:
    return ((a / b - 1).abs() * 1e4).dropna()


def check_one(n: Name, w: dict | None, calendar: pd.DatetimeIndex, store_root=None) -> tuple:
    """``(row of coverage, kept days, joined rows against the daily store)``."""
    raw = read_one(n.label, "raw", store_root)
    adj = read_one(n.label, "adj", store_root)
    row = {"label": n.label, "symbol": n.symbol, "served": len(raw)}
    days = pd.DatetimeIndex(raw.index)
    span = None
    if len(days):
        span = keep_span(days, w, calendar) if w else (days[0], days[-1])
    if span is None:
        return row, days[:0], None
    raw, adj = raw.loc[span[0]:span[1]], adj.loc[span[0]:span[1]]
    days = pd.DatetimeIndex(raw.index)
    inside = calendar[(calendar >= span[0]) & (calendar <= span[1])]
    move = adj["close"].pct_change()
    row |= {"keep_from": span[0], "keep_to": span[1], "sessions": len(days),
            "missing_sessions": len(inside.difference(days)), "cut": row["served"] - len(days),
            "moves_over_80pct": int((move.abs() > 0.8).sum())}
    join = None
    if "@" not in n.label and store.daily_path(n.label, store_root).exists():
        d = store.read_daily_one(n.label, store=store_root, corrected=False)
        join = pd.DataFrame({"close": raw["close"], "ref": d["close_raw"].reindex(days),
                             "ret": move, "ref_ret": d["close"].reindex(days).pct_change(
                                 fill_method=None)}).dropna(subset=["ref"])
        if len(join):
            g, r = bp(join["close"], join["ref"]), (join["ret"] - join["ref_ret"]).abs().dropna()
            row |= {"store_days": len(join), "close_gap_median": g.median(),
                    "close_gap_p95": g.quantile(0.95), "close_over50": int((g > 50).sum()),
                    "return_gap_p95": r.quantile(0.95) * 1e4, "return_over1pct":
                    int((r > 0.01).sum())}
            join = join.assign(label=n.label).reset_index(names="date")
    return row, days, join


def md(x: pd.DataFrame, digits: int = 2) -> str:
    x = x.copy()
    for c in x.select_dtypes("number"):
        x[c] = x[c].round(digits)
    for c in x.select_dtypes("datetime"):
        x[c] = x[c].dt.date
    head = "| " + " | ".join(map(str, x.columns)) + " |"
    body = ["| " + " | ".join("" if pd.isna(v) else str(v) for v in r) + " |"
            for r in x.astype(object).itertuples(index=False)]
    return "\n".join([head, "|" + "---|" * len(x.columns), *body])


def cover_by_year(member: pd.DataFrame, have: dict[str, pd.DatetimeIndex],
                  alive: set) -> pd.DataFrame:
    """Member-days with a bar, by year, for names still listed at the last snapshot and gone."""
    got = pd.MultiIndex.from_arrays([
        np.concatenate([np.repeat(k, len(v)) for k, v in have.items()] or [np.array([], str)]),
        pd.DatetimeIndex(np.concatenate([v.values for v in have.values()]
                                        or [np.array([], "datetime64[ns]")]))])
    m = member.assign(
        bar=pd.MultiIndex.from_arrays([member["label"], member["date"]]).isin(got),
        year=member["date"].dt.year, kind=np.where(member["label"].isin(alive), "listed", "gone"))
    rows = []
    for (year, kind), g in m.groupby(["year", "kind"]):
        by = g.groupby("label")["bar"].any()
        rows.append((year, kind, len(by), int(by.sum()), len(g), f"{g['bar'].mean():.1%}"))
    return pd.DataFrame(rows, columns=["year", "names", "members", "with any bar", "member-days",
                                       "member-days with a bar"])


def prepare(cfg: dict, names: list[Name], store_root=None) -> str:
    """Segments, coverage, manifest and ``QUALITY.md`` for everything pulled so far. No network."""
    out = base(store_root)
    asked = [n for n in names if read_state(n, store_root) is not None]
    if not asked:
        raise SystemExit("nothing pulled yet")
    members = pd.read_parquet(store.root(store_root) / cfg["universe"] / "membership.parquet",
                              columns=["label", "ticker", "date"])
    calendar = store.trading_days(cfg["start"], store=store_root)
    wins = windows(members)
    member = member_sessions(members, calendar)
    member = member[member["label"].isin({n.label for n in asked})]
    rows, have, joins = [], {}, []
    for i, n in enumerate(asked, 1):
        row, days, join = check_one(n, wins.get(n.label), calendar, store_root)
        rows.append(row)
        have[n.label] = days
        if join is not None and len(join):
            joins.append(join)
        if i % 500 == 0:
            log.info("prepared %d of %d", i, len(asked))
    cov = pd.DataFrame(rows).reindex(columns=[
        "label", "symbol", "served", "keep_from", "keep_to", "sessions", "missing_sessions", "cut",
        "moves_over_80pct", "store_days", "close_gap_median", "close_gap_p95", "close_over50",
        "return_gap_p95", "return_over1pct"])
    write_parquet(out / "coverage.parquet", cov)
    write_parquet(out / "segments.parquet",
                  cov.dropna(subset=["keep_from"])[["label", "keep_from", "keep_to"]])
    manifest(asked, cfg["feed"], store_root)

    alive = set(members.loc[members["date"] == members["date"].max(), "label"])
    nothing = cov[cov["served"] == 0]["label"].tolist()
    outside = cov[(cov["served"] > 0) & cov["keep_from"].isna()]["label"].tolist()
    text = ["# Alpaca daily bars: quality report", "",
            "Written by `scripts/data/alpaca_daily.py prepare`. Calendar: the daily store's SPY "
            f"sessions, {calendar[0].date()} to {calendar[-1].date()}. Names asked: {len(asked):,} "
            f"of {len(names):,}; with bars of their company: {cov['keep_from'].notna().sum():,}.",
            "", "## Members with a price, by year (a list counts for the quarter after it)", "",
            md(cover_by_year(member, have, alive)), "",
            "## Sessions present between a company's first and last bar", "",
            f"{cov['sessions'].sum() / (cov['sessions'].sum() + cov['missing_sessions'].sum()):.3%}"
            " present.", ""]
    if joins:
        j = pd.concat(joins, ignore_index=True)
        g, r = bp(j["close"], j["ref"]), (j["ret"] - j["ref_ret"]).abs().dropna()
        sample = j.sample(min(50, len(j)), random_state=0).sort_values(["label", "date"])
        sample = sample.assign(gap_bp=bp(sample["close"], sample["ref"]),
                               date=sample["date"].dt.date)
        worst = cov[(cov["close_over50"] > 0.02 * cov["store_days"])]
        text += ["## Against the daily store", "",
                 f"{j['label'].nunique():,} names, {len(j):,} days. Raw close against `close_raw`: "
                 f"median {g.median():.2f} bp, 95th percentile {g.quantile(0.95):.2f} bp, over "
                 f"50 bp {(g > 50).mean():.2%}. Adjusted daily return against the store's: 95th "
                 f"percentile {r.quantile(0.95) * 1e4:.2f} bp, over 1% "
                 f"{(r > 0.01).mean():.2%}.", "",
                 "Fifty stock-days at random:", "",
                 md(sample[["label", "date", "close", "ref", "gap_bp"]]), "",
                 "Names off by more than 50 bp on over 2% of their days (look before use):", "",
                 md(worst[["label", "store_days", "close_over50", "close_gap_median"]]), ""]
    cut = cov[(cov["cut"] > 0)]
    text += [f"## Asked, nothing served ({len(nothing)})", "", ", ".join(nothing) or "none", "",
             f"## Served, but no bar meets the membership ({len(outside)}): another company's "
             "bars, not used", "", ", ".join(outside) or "none", "",
             f"## Bars cut away as another company's or across a hole ({len(cut)} names)", "",
             md(cut[["label", "served", "sessions", "keep_from", "keep_to"]].head(300)), "",
             "## Adjusted daily moves above 80% inside a company's span", "",
             md(cov[cov["moves_over_80pct"] > 0][["label", "moves_over_80pct"]]), "",
             "Delisting returns are not in the data: a test has to assume them.", ""]
    (out / "QUALITY.md").write_text("\n".join(text))
    return "\n".join(text[:12])
