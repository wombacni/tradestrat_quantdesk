"""Per-asset source selection with provenance and deviation rows (docs/DATA_LAYER.md section 3).

Prices are never averaged (that would mix timestamps): one candidate is selected.
"""

from __future__ import annotations

import statistics

import pandas as pd

from . import validate
from .schema import Quote, Resolved

DEV_COLUMNS = ["ts", "id", "a", "b", "kind", "dev_bp", "tol_bp", "ok", "flag"]


def resolve(asset_id: str, cands: list[Quote], priority: list[str], tol_bp: float, now=None, *,
            td_display: bool = True, outliers: set[str] | None = None, kind: str = "level",
            window_min: float = 10.0) -> tuple[Resolved | None, list[dict]]:
    """Selection rule 1-6. ``cands`` carry flags ('stale', 'invalid') set by the caller.

    Returns (Resolved, deviation rows). ``outliers`` are sources whose own z-score breached."""
    outliers = outliers or set()
    now = pd.Timestamp(now) if now is not None else pd.Timestamp.now(tz="UTC")
    rows: list[dict] = []
    valid = [c for c in cands if "invalid" not in c.flags]
    if not valid:
        return None, rows
    fresh = [c for c in valid if "stale" not in c.flags]
    pool = fresh or valid                                    # 1. drop stale unless nothing else

    def rank(c: Quote) -> int:
        return priority.index(c.source) if c.source in priority else len(priority)

    def shown_ok(c: Quote) -> bool:
        return td_display or c.source != "twelvedata"

    preferred_all = sorted([c for c in valid if shown_ok(c)] or valid, key=rank)[0]
    candidates = sorted([c for c in pool if shown_ok(c)] or pool, key=rank)
    primary = candidates[0]                                  # 2. first available in priority
    fallback = primary.source != preferred_all.source

    others = [c for c in pool if c is not primary and validate.comparable(primary, c, window_min)]
    if not others:                                           # 3. single source
        flag = "fallback" if fallback else "single_source"
        res = Resolved(asset_id, primary, flag, [], None, 1)
        if primary.source in outliers:
            res.extra_flags.append("unconfirmed")
        return res, rows

    devs = []
    for o in others:
        d = validate.dev_bp(primary.price, o.price, kind)
        ok = d <= tol_bp
        devs.append((o, d, ok))
        rows.append({"ts": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "id": asset_id, "a": primary.source,
                     "b": o.source, "kind": kind, "dev_bp": round(d, 3), "tol_bp": tol_bp,
                     "ok": ok, "flag": "ok" if ok else "breach"})
    vs = [o.source for o, _, _ in devs]
    worst = max(d for _, d, _ in devs)
    n = len(others) + 1

    if all(ok for _, _, ok in devs):                         # 4. all within tolerance
        res = Resolved(asset_id, primary, "fallback" if fallback else "ok", vs, worst, n)
        return res, rows

    group = [primary, *others]                               # 5. a breach
    if n >= 3:
        med = statistics.median(c.price for c in group)
        elig = [c for c in group if shown_ok(c)] or group
        best = min(elig, key=lambda c: (abs(c.price - med), rank(c)))
        res = Resolved(asset_id, best, "resolved", [c.source for c in group if c is not best],
                       worst, n)
        off = [c.source for c in group if abs(c.price / med - 1) * 1e4 > tol_bp]
        res.extra_flags.append("out_of_line:" + (",".join(off) or "none"))
        for r in rows:
            r["flag"] = "resolved"
        return res, rows
    other = others[0]
    if primary.source in outliers and other.source not in outliers and shown_ok(other):
        res = Resolved(asset_id, other, "fallback", [primary.source], worst, n)
    else:
        res = Resolved(asset_id, primary, "disputed", vs, worst, n)
    for r in rows:
        r["flag"] = res.flag
    if res.quote.source in outliers and not any(ok for _, _, ok in devs):
        res.extra_flags.append("unconfirmed")                # 6.
    return res, rows


def rollup(deviation_rows: pd.DataFrame, date: str) -> pd.DataFrame:
    """One row per (date, id, pair): n, median_bp, max_bp, breaches, flags."""
    if deviation_rows.empty:
        return pd.DataFrame(columns=["date", "id", "pair", "n", "median_bp", "max_bp",
                                     "breaches", "flags"])
    df = deviation_rows.copy()
    df["pair"] = df["a"] + "~" + df["b"]
    g = df.groupby(["id", "pair"])
    out = g.agg(n=("dev_bp", "size"), median_bp=("dev_bp", "median"), max_bp=("dev_bp", "max"),
                breaches=("ok", lambda s: int((~s.astype(bool)).sum())),
                flags=("flag", lambda s: ",".join(sorted(set(s) - {"ok"})))).reset_index()
    out.insert(0, "date", date)
    return out
