"""Look-ahead probe: change every bar from a minute t on (that day and all later days) and every
closing cross from that day on. What is known at 9:35 and the names selected must not change when
t >= 9:35; no entry or stop exit filled by a bar before t may change; earlier days may not change.
``reacts``: changing the bars before t does change something (else a pass shows nothing)."""

from __future__ import annotations

import numpy as np
import pandas as pd
from tests_intraday_band.probe import KINDS

from . import rule

CELL = (3, 1.0)             # names, floor: few names, so that the ranking is really used


def _changed(bars: pd.DataFrame, mask: np.ndarray, kind: str, rng) -> pd.DataFrame:
    if kind == "drop":
        return bars[~mask]
    out = bars.copy()
    cols = ["open", "high", "low", "close", "volume"]
    values = out[cols].to_numpy(dtype=float, copy=True)
    rows = np.flatnonzero(mask)
    if kind == "shuffle":
        values[rows] = values[rows[rng.permutation(len(rows))]]
    else:
        factor = rng.uniform(1.5, 4.0, len(rows))
        values[rows] *= (factor if kind == "up" else 1.0 / factor)[:, None]
    out[cols] = values
    return out


def tables(raw: dict, sessions, run=rule.name_days) -> pd.DataFrame:
    parts = []
    for name, (bars, crosses) in raw.items():
        x = run(bars, sessions, crosses)
        x["ticker"], x["member"] = name, True
        parts.append(x)
    return pd.concat(parts, ignore_index=True).sort_values(["date", "ticker"],
                                                           ignore_index=True)


def _known(table: pd.DataFrame, day, t: int) -> list[pd.DataFrame]:
    """Everything that is fixed before minute t of ``day``."""
    keys = ["date", "ticker"]
    past = table[table["date"] < day].reset_index(drop=True)
    today = table[table["date"] == day].reset_index(drop=True)
    seen = [past, today[keys + rule.KNOWN]]
    picked = rule.select(today, *CELL)
    seen.append(picked[keys].reset_index(drop=True))
    for mode in rule.MODES:
        for what in ("entry", "exit"):
            time = today[f"{mode}_{what}_time"]
            done = time < t if what == "entry" else (time < t) & today[f"{mode}_stopped"]
            seen.append(today.loc[done, keys + [f"{mode}_{what}_time", f"{mode}_{what}"]]
                        .reset_index(drop=True))
    return seen


def _same(a: list, b: list) -> bool:
    return all(x.equals(y) for x, y in zip(a, b, strict=True))


def probe(raw: dict, sessions: pd.DataFrame, start, days: int = 10, seed: int = 0,
          run=rule.name_days) -> dict:
    """``raw``: ticker -> (bars, closing crosses). ``run``: simulator under test."""
    rng = np.random.default_rng(seed)
    base = tables(raw, sessions, run)
    ready = base[base["ready"] & (base["date"] >= pd.Timestamp(start))]
    pool = sorted(set(ready["date"]))
    if not pool:
        raise ValueError("no ready session to probe")
    early = [d for d in pool if sessions.loc[d, "close"].hour < 16]
    chosen = set()
    for some, n in ((early, 2), (pool, days)):
        take = min(n, len(some), days - len(chosen))
        chosen |= {some[i] for i in rng.choice(len(some), max(take, 0), replace=False)}
    differences, reacts = [], False
    for day in sorted(chosen):
        window = sessions.index[max(0, sessions.index.get_loc(day) - 16):][:18]
        cut = {k: (b[(b.index >= window[0]) & (b.index < window[-1] + pd.Timedelta(days=1))], x)
               for k, (b, x) in raw.items()}
        first = tables(cut, sessions, run)
        filled = first.loc[first["date"] == day, "next_entry_time"].dropna().astype(int)
        times = {rule.OPEN + rule.RULE["range_minutes"], int(rng.integers(580, 770))}
        if len(filled):
            times |= {int(filled.iloc[rng.integers(len(filled))]) + d for d in (0, 1)}
        for t in sorted(times):
            for kind in KINDS:
                new, old = {}, {}
                for k, (b, x) in cut.items():
                    date = b.index.normalize()
                    minute = np.asarray(b.index.hour * 60 + b.index.minute)
                    later = np.asarray(date > day) | (np.asarray(date == day) & (minute >= t))
                    y = x.copy()
                    y[y.index >= day] *= rng.uniform(1.5, 4.0)
                    new[k] = (_changed(b, later, kind, rng), y)
                    old[k] = (_changed(b, np.asarray(date == day) & (minute < t), "up", rng), x)
                fixed = _known(first, day, t)
                other = tables(new, sessions, run)
                if kind == "drop":      # a day may lose bars, never its 9:35 row
                    other = other[other["date"].isin(first["date"])]
                if not _same(fixed, _known(other, day, t)):
                    differences.append({"date": str(day.date()), "minute": t, "kind": kind})
                if not reacts:
                    reacts = not _same(fixed, _known(tables(old, sessions, run), day, t))
    return {"ok": not differences and reacts, "passed": not differences, "reacts": reacts,
            "names": sorted(raw), "sessions": [str(d.date()) for d in sorted(chosen)],
            "early_closes_probed": len(set(early) & chosen), "differences": differences[:10]}
