"""Raw 1-minute archive from Alpaca's free market data: pull, then prepare and check.

    python scripts/data/alpaca_minutes.py pull --group etf --max-hours 6   # Ctrl-C is fine
    python scripts/data/alpaca_minutes.py pull --group stock --max-hours 12
    python scripts/data/alpaca_minutes.py pull --group smid --max-hours 12
    python scripts/data/alpaca_minutes.py actions           # splits, spin-offs, dividends, renames
    python scripts/data/alpaca_minutes.py prepare           # no keys, no network
    python scripts/data/alpaca_minutes.py status

``pull`` and ``actions`` need ALPACA_API_KEY / ALPACA_SECRET_KEY in the environment. Groups:
``etf``, ``stock``, ``all`` (these two), ``smid`` (S&P 400 and 600 series without bars in the two;
needs ``ext/us_panel`` and ``ext/alpaca_daily``, whose corporate actions it uses, so no ``actions``
run), ``sample``; or ``--tickers A,B``. A pull skips what is complete. Do not
run two pulls at the same time: they would share one rate limit. ``prepare`` covers everything
pulled so far, whatever the group, and writes ``sessions.parquet``, ``events.parquet``,
``coverage.parquet``, ``manifest.csv``, ``checks/`` and ``QUALITY.md`` beside the bars; the loader
needs the first two, so run it after every pull. Logic of the pull: ``quantdesk/minute_archive.py``;
settings: ``config/minute_archive.yaml``.
"""

from __future__ import annotations

import argparse
import logging
import signal
import sys
import threading
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parent)]

import databento_prepare as dp  # noqa: E402

from quantdesk import alpaca_daily as ad  # noqa: E402
from quantdesk import minute_archive as ma  # noqa: E402
from quantdesk import minute_store as ms  # noqa: E402
from quantdesk import store as store_mod  # noqa: E402
from quantdesk.providers.alpaca import AlpacaProvider, RateLimiter, alpaca_symbol  # noqa: E402

log = logging.getLogger("quantdesk.minutes")
EVENT_COLS = ["ticker", "date", "kind", "factor", "source"]
NEAR = pd.Timedelta(days=5)


# ---------------------------------------------------------------------------------- events
def vendor_splits(actions: pd.DataFrame, series: ma.Series) -> pd.DataFrame:
    """Alpaca's splits and stock dividends of a series: ``date factor kind``, factor = shares after
    per share before. Alpaca files some spin-offs as a forward split with an odd ratio (HON
    2018-10-01: 1011 for 1000); only a simple share ratio counts as a split."""
    rows = []
    if len(actions):
        a = actions[actions["type"].isin(["forward_splits", "reverse_splits", "stock_dividends"])]
        for sym, lo, hi in series.parts:
            name = alpaca_symbol(sym)
            x = a[(a["symbol"] == name) & a["ex_date"].notna()]
            for r in x.to_dict("records"):
                d = pd.Timestamp(r["ex_date"])
                if not lo <= d < hi:
                    continue
                if r["type"] == "stock_dividends":
                    f, simple = 1 + r["rate"], True
                else:
                    f = r["new_rate"] / r["old_rate"]
                    simple = min(abs(f / q - 1) for q in dp.RATIOS) < dp.TOL
                rows.append((d, float(f), "split" if simple else "distribution"))
    return pd.DataFrame(rows, columns=["date", "factor", "kind"]).drop_duplicates("date")


def merge_steps(steps: pd.DataFrame, vendor: pd.DataFrame, ratio: pd.Series) -> pd.DataFrame:
    """Events of the daily store (``find_steps``) and of the vendor as one list, not yet checked:
    ``date factor kind source expected``. ``ratio`` = the store's day-by-day step of raw against
    adjusted close. Where the vendor has a split on a day on which the store's step is something
    else, split and distribution fell on one night: both are listed, and the price is expected to
    show the store's step."""
    rows = [(r.date, r.factor, r.kind, "daily store, ratio step", np.nan)
            for r in steps.itertuples(index=False)]
    for v in vendor.itertuples(index=False):
        same = [r for r in rows if abs(r[0] - v.date) <= NEAR and abs(r[1] / v.factor - 1) < 0.01]
        if same:
            continue
        step = float(ratio.get(v.date, np.nan))
        if v.kind == "split" and np.isfinite(step) and abs(step - 1) > 0.01:
            rows = [r for r in rows if r[0] != v.date]
            rows += [(v.date, v.factor, "split", "Alpaca; same night as a distribution", step),
                     (v.date, step / v.factor, "distribution", "daily store step / split", step)]
        elif v.kind == "split" or abs(v.factor - 1) > dp.DISTRIBUTION:
            rows.append((v.date, v.factor, v.kind, "Alpaca corporate actions", np.nan))
    out = pd.DataFrame(rows, columns=["date", "factor", "kind", "source", "expected"])
    return out.astype({"expected": float}).sort_values("date", kind="stable", ignore_index=True)


# ------------------------------------------------------------------------------- reference
class Reference:
    """Unadjusted daily closes to check against: the daily store, else the desk's fund data
    (``ext/etf_daily``), the set of delisted stocks or, for the smid group, ``ext/alpaca_daily``.
    ``close`` (where it is known) is adjusted: at least for splits."""

    def __init__(self, series: list[ma.Series], store):
        self.store = store
        p = store_mod.root(store) / "ext" / "us_stocks_delisted" / "clean" / "prices.parquet"
        syms = sorted({x[0] for s in series if s.group == "stock" for x in s.parts})
        self.free = pd.DataFrame(columns=["date", "symbol", "close", "volume"])
        if p.exists() and syms:          # an empty filter list is refused by pyarrow
            self.free = pd.read_parquet(p, columns=list(self.free.columns), filters=[
                ("symbol", "in", syms), ("date", ">=", pd.Timestamp("2016-01-01"))])
        p = store_mod.root(store) / "ext" / "etf_daily" / "clean" / "daily.parquet"
        self.funds = pd.DataFrame(columns=["close", "volume", "split", "ticker"])
        funds = sorted(s.label for s in series if s.group == "etf")
        if p.exists() and funds:
            f = pd.read_parquet(p, columns=list(self.funds.columns), filters=[
                ("ticker", "in", funds)])
            self.funds = f[f.index >= "2015-12-01"]

    def fund(self, label: str) -> pd.DataFrame:
        """The fund set's close and volume are split-adjusted (Yahoo): undo it for the close."""
        d = self.funds[self.funds["ticker"] == label].sort_index()
        sp = d["split"].where(d["split"] > 0, 1.0).fillna(1.0)
        later = sp[::-1].cumprod()[::-1].shift(-1, fill_value=1.0)
        return d[["close", "volume"]].assign(close_raw=d["close"] * later)

    def smid(self, label: str) -> pd.DataFrame:
        """``ext/alpaca_daily``: the vendor's own daily bars, so the closes are not a second source.
        ``close`` is adjusted for splits, dividends and spin-offs."""
        if not ad.bars_path(label, "raw", self.store).exists():
            return pd.DataFrame(columns=["close_raw", "volume"])
        raw = ad.read_bars(label, False, self.store)
        out = raw[["close_best", "volume"]].rename(columns={"close_best": "close_raw"})
        if ad.bars_path(label, "adj", self.store).exists():
            out["close"] = ad.read_bars(label, True, self.store)["close_best"]
        out.index = pd.DatetimeIndex(out.index).normalize()
        return out[~out.index.duplicated()]

    def get(self, s: ma.Series, days: pd.DatetimeIndex) -> tuple[str, pd.DataFrame]:
        if store_mod.daily_path(s.label, self.store).exists():
            d = store_mod.read_daily_one(s.label, store=self.store, corrected=False)
            if d["close_raw"].reindex(days).notna().mean() > 0.5:
                return "daily store", d.loc["2015-12-01":, ["close", "close_raw", "volume"]]
        if s.group == "etf":
            x = self.fund(s.label)
            return ("fund set" if len(x) else "none"), x
        if s.group == "smid":
            x = self.smid(s.label)
            return ("alpaca daily" if len(x) else "none"), x
        x = pd.concat([self.free[(self.free["symbol"] == sym) & (self.free["date"] >= a)
                                 & (self.free["date"] < b)] for sym, a, b in s.parts])
        x = x.set_index("date").sort_index().rename(columns={"close": "close_raw"})
        x = x[~x.index.duplicated()]
        return ("delisted set" if len(x) else "none"), x[["close_raw", "volume"]]


# --------------------------------------------------------------------------------- prepare
def calendar(store) -> pd.DataFrame:
    """Sessions since 2016: the daily store's, and for the days after its end those on which SPY
    has a regular bar before 13:00."""
    days = store_mod.trading_days("2016-01-01", store=store)
    files = sorted(ma.label_dir("SPY", store).glob("[0-9]*.parquet"))
    if files:
        ts = pd.read_parquet(files[-1], columns=["ts"])["ts"]
        t = ts.dt.strftime("%H:%M")
        more = pd.DatetimeIndex(ts[(t >= "09:30") & (t < "13:00")].dt.normalize().unique())
        days = days.union(more[more > days[-1]])
    return dp.make_sessions(days)


def overlap(bars: pd.DataFrame, label: str, store) -> dict:
    """Regular raw minutes against the Databento bars of one exchange: gap of the closes in basis
    points; and the one exchange's share of the day's volume, median."""
    try:
        d = ms.read_bars(label, adjusted=False, store=store)
    except (KeyError, FileNotFoundError):
        return {}
    d = d[["close", "volume"]].rename(columns={"close": "close_d", "volume": "volume_d"})
    j = bars.loc[bars["session"] == 1].set_index("ts")[["close"]].join(d, how="inner")
    if not len(j):
        return {}
    g = dp.bp(j["close_d"], j["close"])
    v = ms.read_bars(label, session="all", adjusted=False, store=store)["volume"]
    v = v.groupby(v.index.normalize()).sum()
    share = (v / bars.groupby(bars["ts"].dt.normalize())["volume"].sum()).dropna()
    return {"db_minutes": len(j), "db_gap_median": g.median(), "db_gap_p99": g.quantile(0.99),
            "db_over50": int((g > 50).sum()), "db_volume_share": share.median()}


def check_one(s: ma.Series, cal: pd.DataFrame, actions: pd.DataFrame, ref: Reference,
              new_company: str | None, store) -> dict | None:
    files = sorted(ma.label_dir(s.label, store).glob("[0-9]*.parquet"))
    if not files:
        return None
    bars = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    stored = len(bars)
    bars = dp.add_session(bars, cal)
    if not (bars["session"] == 1).any():
        return None
    day = dp.daily_from_bars(bars)
    src, rf = ref.get(s, day.index)
    none = pd.Series(dtype=float)
    ratio, steps = none, dp.find_steps(none, none)
    if "close" in rf:
        r = (rf["close_raw"] / rf["close"]).dropna()
        ratio, steps = (r.shift(1) / r).dropna(), dp.find_steps(rf["close"], rf["close_raw"])
    ev = merge_steps(steps, vendor_splits(actions, s), ratio)
    # outside the bars there is nothing to adjust or to check
    ev = ev[(ev["date"] > day.index[0]) & (ev["date"] <= day.index[-1])].reset_index(drop=True)
    ev = dp.check_steps(day, ev)
    ok = ev[ev["status"] == "ok"]
    events = ok[["date", "kind", "factor", "source"]]
    if new_company:
        n = pd.Timestamp(new_company)
        events = pd.concat([events, pd.DataFrame(
            [[n, "new_company", np.nan, "config/minute_archive.yaml"]], columns=events.columns)])
    events.insert(0, "ticker", s.label)

    day = day.reset_index()
    day.insert(0, "ticker", s.label)
    day["split_factor"] = dp.split_factor(day["date"], ok[ok["kind"] == "split"])
    day["ref"], day["ref_volume"] = day["date"].map(rf["close_raw"]), day["date"].map(rf["volume"])
    day["ref_source"] = src

    d = day.set_index("date")
    every = pd.DatetimeIndex(cal["date"])
    span = every[(every >= d.index[0]) & (every <= d.index[-1])]
    minutes = cal.set_index("date")["minutes"]
    gap = dp.bp(d["last"], d["ref"])
    vol = (d["volume"] * d["split_factor"] / d["ref_volume"]).where(d["ref_volume"] > 0)
    row = {"ticker": s.label, "group": s.group, "class": s.klass, "first": d.index[0],
           "last": d.index[-1], "sessions": len(d), "expected": len(span),
           "missing_sessions": len(span.difference(d.index)),
           "minute_share": d["n"].sum() / minutes[d.index].sum(), "reference": src,
           "bar_gap_median": gap.median(), "bar_gap_p95": gap.quantile(0.95),
           "bar_gap_over50": int((gap > 50).sum()), "volume_ratio_median": vol.median(),
           "volume_ratio_p05": vol.quantile(0.05), "volume_ratio_p95": vol.quantile(0.95),
           "rows": stored, "rows_regular": int((bars["session"] == 1).sum()),
           "bytes": sum(f.stat().st_size for f in files),
           **overlap(bars, s.label, store)}
    ev.insert(0, "ticker", s.label)
    return {"day": day, "events": events, "steps": ev, "row": row}


def member_cover(day: pd.DataFrame, cal: pd.DataFrame, store) -> pd.DataFrame:
    """Per label: sessions inside the membership spans (either index) and how many have bars."""
    iv = pd.concat([ma.universes.intervals(n, store) for n in ("sp500", "ndx100")])
    iv["end"] = pd.to_datetime(iv["end"]).fillna(ma.FAR)
    every, have = pd.DatetimeIndex(cal["date"]), {t: set(g) for t, g in
                                                  day.groupby("ticker")["date"]}
    rows = []
    for t, g in iv[iv["end"] > every[0]].groupby("ticker"):
        want = {d for a, b in zip(g["start"], g["end"], strict=True)
                for d in every[(every >= a) & (every < b)]}
        rows.append((t, len(want), len(want & have.get(t, set()))))
    return pd.DataFrame(rows, columns=["ticker", "member_sessions", "member_covered"]).set_index(
        "ticker")


def quality(out: Path, cov: pd.DataFrame, day: pd.DataFrame, steps: pd.DataFrame,
            asked: list[ma.Series]) -> str:
    """QUALITY.md; returns the summary table."""
    def line(x: pd.DataFrame, name: str) -> list:
        w = day[day["ticker"].isin(x.index)]
        g = dp.bp(w["last"], w["ref"])
        v = (w["volume"] * w["split_factor"] / w["ref_volume"]).where(w["ref_volume"] > 0)
        db = x[x["db_minutes"].notna()] if "db_minutes" in x else x.iloc[:0]
        return [name, len(x), f"{x['sessions'].sum() / x['expected'].sum():.2%}",
                f"{(x['minute_share'] * x['sessions']).sum() / x['sessions'].sum():.1%}",
                f"{g.median():.2f} / {g.quantile(0.95):.2f}", f"{(g > 50).mean():.2%}",
                f"{v.median():.3f}", f"{v.quantile(0.05):.3f} to {v.quantile(0.95):.3f}",
                len(db), f"{db['db_gap_median'].median():.2f}" if len(db) else "",
                f"{db['db_volume_share'].median():.1%}" if len(db) else "",
                f"{x['rows'].sum() / 1e6:.1f}", f"{x['bytes'].sum() / 1e9:.2f}"]

    cols = ["group", "series", "sessions present", "regular minutes with a bar",
            "last bar against the close, median / p95 bp", "days off by more than 50 bp",
            "volume against the daily volume, median", "volume, 5th to 95th percentile",
            "also in Databento", "price gap to it, median bp", "its share of the volume",
            "million bars", "GB"]
    groups = [g for g in ("etf", "stock", "smid") if (cov["group"] == g).any()]
    top = dp.md_table(pd.DataFrame([line(cov[cov["group"] == g], g) for g in groups],
                                   columns=cols))
    nothing = sorted(s.label for s in asked if s.label not in cov.index)
    part = cov[(cov["missing_sessions"] > 0) | (cov["member_covered"] < cov["member_sessions"])]
    mm, nj = dp.mismatches(day), dp.night_jumps(day)
    mm.to_csv(out / "checks" / "mismatches.csv", index=False)
    bad = steps[steps["status"] != "ok"]
    txt = ["# Alpaca minute bars: quality report", "",
           "Written by `scripts/data/alpaca_minutes.py prepare`. Raw prices; gaps in basis points; "
           "reference = the unadjusted close of the daily store, of the set of delisted stocks "
           "or of ext/alpaca_daily (column reference).", "", top, "",
           "## Asked for, nothing served", "",
           ", ".join(nothing) or "none", "", "## Missing sessions or membership days", "",
           dp.md_table(part.reset_index()[["ticker", "first", "last", "sessions",
                                           "missing_sessions", "member_sessions",
                                           "member_covered"]]), "",
           "## Splits and distributions that the raw prices do not confirm (not applied)", "",
           dp.md_table(bad, 4), "", "## Splits applied", "",
           dp.md_table(steps[(steps["status"] == "ok") & (steps["kind"] == "split")].drop(
               columns=["kind", "expected", "status"]), 4), "",
           "## Last regular bar more than 2% from the reference close (runs of sessions)", "",
           dp.md_table(mm, 4), "", "## Night moves above 25% after split adjustment", "",
           dp.md_table(nj, 3), "", "## Per series", "",
           dp.md_table(cov.reset_index().drop(columns=["bytes"]), 3), ""]
    (out / "QUALITY.md").write_text("\n".join(txt))
    return top


def prepare(series: list[ma.Series], cfg: dict, store=None) -> str:
    out = ma.base(store)
    (out / "checks").mkdir(parents=True, exist_ok=True)
    asked = [s for s in series if ma.state_path(s.label, store).exists()]
    p = out / "corporate_actions.parquet"
    if not p.exists():
        log.warning("no corporate_actions.parquet: splits come from the daily store only")
    actions = pd.read_parquet(p) if p.exists() else pd.DataFrame()
    # the smid group's actions are in the daily pull's file: the whole market, old symbols too
    p = ad.base(store) / "corporate_actions.parquet"
    market = pd.read_parquet(p) if p.exists() and any(s.group == "smid" for s in asked) else actions
    cal, ref, parts = calendar(store), Reference(asked, store), []
    for i, s in enumerate(asked, 1):
        r = check_one(s, cal, market if s.group == "smid" else actions, ref,
                      (cfg.get("new_company") or {}).get(s.label), store)
        if r is not None:
            parts.append(r)
        if i % 50 == 0:
            log.info("prepared %d of %d", i, len(asked))
    if not parts:
        raise SystemExit("nothing pulled yet")
    day = pd.concat([x["day"] for x in parts], ignore_index=True)
    steps = pd.concat([x["steps"] for x in parts], ignore_index=True)
    events = pd.concat([x["events"] for x in parts], ignore_index=True)[EVENT_COLS]
    cov = pd.DataFrame([x["row"] for x in parts]).set_index("ticker")
    cov = cov.join(member_cover(day, cal, store))
    ma.write_bars(out / "sessions.parquet", cal)
    ma.write_bars(out / "events.parquet", events)
    cov.to_parquet(out / "coverage.parquet")
    day.to_parquet(out / "checks" / "daily.parquet", index=False)
    steps.to_csv(out / "checks" / "steps.csv", index=False)
    ma.manifest(asked, cfg["feed"], store)
    return quality(out, cov, day, steps, asked)


# ------------------------------------------------------------------------------------- main
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("command", choices=["pull", "actions", "prepare", "status"])
    ap.add_argument("--group", default="all", choices=["etf", "stock", "all", "sample", "smid"])
    ap.add_argument("--tickers", help="comma-separated labels of the group")
    ap.add_argument("--max-hours", type=float, help="stop cleanly after this time")
    ap.add_argument("--workers", type=int, help="default: config")
    ap.add_argument("--store", help="store root (default $QUANTDESK_STORE or data/store)")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S",
                        stream=sys.stdout)
    cfg = ma.load_config()
    whole = a.command == "prepare"             # its tables are for the loader: never a part
    only = a.tickers.split(",") if a.tickers and not whole else None
    series = ma.plan(cfg, "all" if whole else a.group, a.store, only)
    if whole:
        try:
            series += ma.plan(cfg, "smid", a.store)
        except FileNotFoundError as exc:
            log.warning("smid left out: %s", exc)
    if a.command == "prepare":
        print(prepare(series, cfg, a.store))
        return 0
    if a.command == "status":
        m = ma.manifest(series, cfg["feed"], a.store)
        today = pd.Timestamp.now(tz=ma.NY).tz_localize(None).normalize()
        left = sum(len(v) for s in series for v in
                   ma.missing_months(s, ma.read_state(s, a.store), today).values())
        rows, months = (int(m["rows"].sum()), int(m["months"].sum())) if len(m) else (0, 0)
        print(f"{len(m)} of {len(series)} series begun, {months} months with bars, "
              f"{rows / 1e6:.1f} million bars, {left} months to pull")
        return 0
    prov = AlpacaProvider(feed=cfg["feed"], limiter=RateLimiter(cfg["calls_per_minute"]))
    if a.command == "actions":
        ma.pull_actions(prov, series, a.store, cfg["start"])
        return 0
    stop = threading.Event()

    def ask(*_):
        log.info("stopping after the years in flight")
        stop.set()

    signal.signal(signal.SIGINT, ask)
    signal.signal(signal.SIGTERM, ask)
    r = ma.pull(prov, series, a.store, a.workers or cfg["workers"], a.max_hours, stop=stop)
    ma.manifest(series, cfg["feed"], a.store)
    return 0 if r["why"] in ("finished", "time limit", "interrupted") and not r["failed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
