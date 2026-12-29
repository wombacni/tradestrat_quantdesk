"""``compare.json``: the tested strategies over 12 months and the year to date (Paper board).

Built from the same committed records as lab.json and written beside it. A record with
``returns.csv`` gets its net growth of 1 over the last ``SESSIONS`` sessions and figures per period.
A record whose daily file is withheld (docs/RESULTS.md, "Withheld daily files") gets no path; only
its year-to-date return, which its tearsheet already publishes, unless the build has the private
overlay (``quantdesk.private_overlay``). SPY and QQQ are the series the build
loads for the tearsheets.
"""

from __future__ import annotations

import math

import pandas as pd

from . import passed, private_overlay

SCHEMA = 1
SESSIONS = 400
ANNUAL = 252
BENCHMARKS = ("SPY", "QQQ")
_STALE = pd.Timedelta(days=5)  # a benchmark that ends this much before a record cannot be compared


def _round(v, n: int = 5):
    return round(float(v), n) if v is not None and math.isfinite(v) else None


def _iso(d) -> str:
    return pd.Timestamp(d).strftime("%Y-%m-%d")


def period_starts(asof: pd.Timestamp) -> dict[str, pd.Timestamp]:
    """The day whose close each period is measured from, at the latest."""
    return {"1y": asof - pd.DateOffset(years=1), "ytd": pd.Timestamp(asof.year - 1, 12, 31)}


def growth(returns: pd.Series, dates: pd.DatetimeIndex) -> list:
    """Growth of 1 on ``dates`` (1 at the first close shown), flat on a day the series skips and
    None before its first and after its last day."""
    r = returns.dropna()
    r = r[r.index >= dates[0]]
    if r.empty:
        return [None] * len(dates)
    g = (1.0 + r.where(r.index > dates[0], 0.0)).cumprod()
    on = g.reindex(dates, method="ffill")
    on[(dates < r.index[0]) | (dates > r.index[-1])] = float("nan")
    return [_round(v) for v in on]


def period_figures(returns: pd.Series, base: pd.Timestamp, spy: pd.Series | None) -> dict | None:
    """Return, volatility and largest loss after the close of ``base`` to the end of the series, and
    SPY's return over the same days. None when the series does not span ``base``."""
    r = returns.dropna()
    if r.empty or r.index[0] > base or r.index[-1] <= base:
        return None
    r = r[r.index > base]
    g = pd.concat([pd.Series([1.0]), (1.0 + r).cumprod()], ignore_index=True)
    out = {
        "from": _iso(base),
        "days": int(len(r)),
        "ret": _round(g.iloc[-1] - 1.0),
        "vol": _round(r.std(ddof=1) * math.sqrt(ANNUAL)) if len(r) > 1 else None,
        "mdd": _round((g / g.cummax() - 1.0).min()),
        "spy": None,
    }
    if spy is not None and len(spy) and spy.index[-1] >= r.index[-1] - _STALE:
        s = spy[(spy.index > base) & (spy.index <= r.index[-1])]
        if len(s):
            out["spy"] = _round((1.0 + s).prod() - 1.0)
    return out


def _tearsheet_ytd(sheet: dict, asof: pd.Timestamp, spy: pd.Series | None) -> tuple:
    """(end date, year-to-date figures or None) of a record that has only finished statistics."""
    full = (sheet.get("windows") or {}).get("full") or [None, None]
    end = pd.Timestamp(full[1]) if full[1] else None
    if end is None or end.year != asof.year:
        return end, None
    years = (sheet.get("tables") or {}).get("calendar_years") or []
    year = next((y for y in years if y.get("year") == asof.year), None)
    if not year or year.get("strategy") is None:
        return end, None
    base = period_starts(asof)["ytd"]
    s = None
    if spy is not None and len(spy) and spy.index[-1] >= end - _STALE:
        s = spy[(spy.index > base) & (spy.index <= end)]
    return end, {
        "from": _iso(base),
        "days": year.get("n_days"),
        "ret": _round(year["strategy"]),
        "vol": None,
        "mdd": None,
        "spy": _round((1.0 + s).prod() - 1.0) if s is not None and len(s) else None,
    }


def build(rows: list[dict], folders: dict, benchmarks: dict | None = None) -> dict:
    """The payload. ``rows``: the strategies of lab.json; ``folders``: {id: folder of the shown
    record}; ``benchmarks``: as for :func:`quantdesk.lab.build_all`."""
    bsrc = benchmarks or {}
    bench = {k: v.dropna() for k, v in (bsrc.get("series") or {}).items() if k in BENCHMARKS}
    records = {sid: private_overlay.read_record(f) for sid, f in folders.items()}
    paths = {}
    for row in rows:
        rec = records.get(row["id"]) or {}
        df = rec.get("returns")
        if row.get("daily_file") is not False and df is not None and "ret" in df and len(df):
            paths[row["id"]] = pd.to_numeric(df["ret"], errors="coerce").dropna()
    asof = max((r.index[-1] for r in paths.values() if len(r)), default=None)
    out = {
        "schema": SCHEMA,
        "asof": _iso(asof) if asof is not None else None,
        "synthetic": bool(bsrc.get("synthetic")),
        "dates": [],
        "benchmarks": {},
        "strategies": [],
    }
    if asof is None:
        return out
    days = pd.DatetimeIndex([])
    for s in (*paths.values(), *bench.values()):
        days = days.union(s.index[s.index <= asof])
    dates = days.sort_values()[-SESSIONS:]
    out["dates"] = [_iso(d) for d in dates]
    out["benchmarks"] = {k: growth(v[v.index <= asof], dates) for k, v in bench.items()}
    # a period is measured from the last day of the shared calendar at or before its start
    starts = {}
    for key, start in period_starts(asof).items():
        before = dates[dates <= start]
        starts[key] = before[-1] if len(before) else dates[0]
    out["passed_note"] = passed.note()
    out["starts"] = {k: _iso(v) for k, v in starts.items()}
    spy = bench.get("SPY")
    for row in rows:
        sid = row["id"]
        audit = row.get("audit") or {}
        item = {
            "id": sid,
            "name": row["name"],
            "family": row.get("family") or "",
            "verdict": row["verdict"],
            "advice": {k: audit.get(k) for k in ("verdict", "by", "reason", "date")}
            if audit.get("verdict")
            else None,
            "tradable": row.get("tradable") is not False,
            "variant_of": row.get("variant_of"),
            "end": None,
            "daily": False,
            "path": None,
            "periods": {"1y": None, "ytd": None},
        }
        r = paths.get(sid)
        if r is not None and len(r):
            item["end"] = _iso(r.index[-1])
            item["daily"] = True
            path = growth(r, dates)
            item["path"] = path if any(v is not None for v in path) else None  # ends before them
            item["periods"] = {k: period_figures(r, base, spy) for k, base in starts.items()}
        else:
            sheet = (records.get(sid) or {}).get("tearsheet")
            if isinstance(sheet, dict):
                end, ytd = _tearsheet_ytd(sheet, asof, spy)
                item["end"] = _iso(end) if end is not None else None
                item["periods"]["ytd"] = ytd
        out["strategies"].append(item)
    return out
