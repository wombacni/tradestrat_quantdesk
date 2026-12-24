"""Filings as day x stock tables: a row holds what was public at that close (first session after the
New York day of acceptance). Pure functions on tables, so that they can be tested on made-up
filings; :mod:`data` feeds them the real ones."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .panel import CONFIG


def known_row(accepted: pd.Series, days: pd.DatetimeIndex) -> np.ndarray:
    """Row of the first session after the acceptance day (len(days) if there is none).
    ``accepted``: tz-aware."""
    day = accepted.dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
    return days.searchsorted(pd.DatetimeIndex(day), side="right")


def spread(by_company: dict[float, np.ndarray], company: np.ndarray) -> np.ndarray:
    """``by_company``: company number -> one value a day; ``company``: day x stock."""
    out = np.full(company.shape, np.nan)
    for j in range(company.shape[1]):
        col = company[:, j]
        for c in np.unique(col[np.isfinite(col)]):
            if c in by_company:
                own = col == c
                out[own, j] = by_company[c][own]
    return out


def sales_tables(filed: pd.DataFrame, days: pd.DatetimeIndex) -> dict[str, dict]:
    """``filed``: cik, period_end, accepted, revenue (quarters). Growth on the year of the latest
    quarter known, and the change against the growth of the quarter before."""
    c = CONFIG["sales"]
    lo, hi = c["year_ago"]
    growth, change = {}, {}
    stamps = days.to_numpy().astype("datetime64[D]").astype(int)
    filed = filed.assign(row=known_row(filed["accepted"], days),
                         end=pd.to_datetime(filed["period_end"]).to_numpy()
                         .astype("datetime64[D]").astype(int))
    filed = filed[filed["revenue"] > 0].sort_values(["cik", "accepted"], kind="stable")
    for cik, own in filed.groupby("cik"):
        g, d = np.full(len(days), np.nan), np.full(len(days), np.nan)
        seen: dict[int, float] = {}
        rows, ends, values = (own[k].to_numpy() for k in ("row", "end", "revenue"))
        steps = np.unique(rows[rows < len(days)])

        def yearly(q, seen=seen):
            past = [e for e in seen if lo <= q - e <= hi]
            if not past:
                return np.nan
            return seen[q] / seen[min(past, key=lambda e: abs(q - e - 365))] - 1

        for k, row in enumerate(steps):
            for e, v in zip(ends[rows == row], values[rows == row], strict=True):
                seen[int(e)] = float(v)
            stop = steps[k + 1] if k + 1 < len(steps) else len(days)
            order = sorted(seen, reverse=True)
            part = slice(row, stop)
            fresh = stamps[part] - order[0] <= c["oldest"]
            now = yearly(order[0])
            before = [q for q in order[1:] if 60 <= order[0] - q <= 200][:1]
            g[part] = np.where(fresh, now, np.nan)
            if before:
                d[part] = np.where(fresh, now - yearly(before[0]), np.nan)
        growth[float(cik)], change[float(cik)] = g, d
    return {"sales_growth": growth, "sales_change": change}


def insider_table(trades: pd.DataFrame, days: pd.DatetimeIndex, companies) -> dict:
    """Number of open-market buys by officers or directors filed in the last 182 days. A later
    revision of a trade replaces the earlier one from its own filing on. ``trades``: cik, id,
    revision, accepted, code, insider (bool), price, value."""
    c = CONFIG["insider"]
    low, high = c["value"]
    t = trades.assign(row=known_row(trades["accepted"], days)).sort_values(["id", "revision"])
    same = t["id"].to_numpy()[1:] == t["id"].to_numpy()[:-1]
    replaced = np.r_[np.where(same, t["row"].to_numpy()[1:], len(days)), len(days)]
    ends = days.searchsorted(days[np.minimum(t["row"], len(days) - 1)]
                             + pd.Timedelta(days=c["days"]), side="left")
    stop = np.minimum(replaced, np.where(t["row"] < len(days), ends, len(days)))
    good = ((t["code"] == "P") & t["insider"] & (t["price"] > 0)
            & t["value"].between(low, high)).to_numpy() & (stop > t["row"].to_numpy())
    first = days.searchsorted(pd.Timestamp(c["first"]))
    out = {}
    use = pd.DataFrame({"cik": t["cik"].to_numpy()[good], "a": t["row"].to_numpy()[good],
                        "b": stop[good]})
    groups = dict(tuple(use.groupby("cik")))
    for cik in companies:
        count = np.zeros(len(days) + 1)
        if cik in groups:
            np.add.at(count, groups[cik]["a"].to_numpy(), 1)
            np.add.at(count, groups[cik]["b"].to_numpy(), -1)
        value = np.cumsum(count)[:len(days)]
        value[:first] = np.nan
        out[float(cik)] = value
    return out


def breadth_table(held: pd.DataFrame, days: pd.DatetimeIndex) -> dict[float, np.ndarray]:
    """Change in the number of 13F managers between the latest report period that ended at least 46
    days ago and the one before, both as last known. ``held``: cik, cusip, period, accepted,
    managers. Several share classes: the one with most managers."""
    c = CONFIG["breadth"]
    held = held[held["period"] >= pd.Timestamp(c["first_period"])]
    held = held.assign(row=known_row(held["accepted"], days)).sort_values("accepted")
    stamps = days
    out = {}
    for cik, own in held.groupby("cik"):
        value = np.full(len(days), np.nan)
        periods = sorted(own["period"].unique())

        def count(period, rows, own=own):
            best = np.full(len(rows), np.nan)
            for _, one in own[own["period"] == period].groupby("cusip"):
                at = np.searchsorted(one["row"].to_numpy(), rows, side="right") - 1
                got = np.where(at >= 0, one["managers"].to_numpy(dtype=float)[np.maximum(at, 0)],
                               np.nan)
                best = np.fmax(best, got)
            return best

        for k in range(1, len(periods)):
            now, before = pd.Timestamp(periods[k]), pd.Timestamp(periods[k - 1])
            if (now - before).days > 100:
                continue
            a = stamps.searchsorted(now + pd.Timedelta(days=c["wait"]))
            b = stamps.searchsorted(now + pd.offsets.QuarterEnd(1) + pd.Timedelta(days=c["wait"]))
            rows = np.arange(a, min(b, len(days)))
            if len(rows):
                value[rows] = count(periods[k], rows) - count(periods[k - 1], rows)
        out[float(cik)] = value
    return out


def minute_values(bars: pd.DataFrame, sessions: pd.DataFrame) -> pd.DataFrame:
    """One row per session from regular one-minute bars (raw prices): first and last trade, last
    price before 15:30, sum of squared 5-minute log returns, volume, its first and last half hour,
    volume-weighted price of 09:30 to 09:59, and whether the day closed early."""
    ts = bars.index
    day = ts.normalize()
    minute = np.asarray((ts - day).total_seconds() // 60, dtype=int)
    code, dates = pd.factorize(day)
    n = len(dates)
    close, volume = bars["close"].to_numpy(dtype=float), bars["volume"].to_numpy(dtype=float)
    start = np.r_[0, np.flatnonzero(np.diff(code)) + 1]
    stop = np.r_[start[1:], len(code)] - 1
    first, last = bars["open"].to_numpy(dtype=float)[start], close[stop]
    out = pd.DataFrame({"first": first, "last": last}, index=pd.DatetimeIndex(dates, name="date"))

    def summed(mask, x):
        return np.bincount(code[mask], weights=x[mask], minlength=n)

    early, late, before = minute < 600, minute >= 930, minute < 930
    out["volume"] = np.bincount(code, weights=volume, minlength=n)
    out["early_volume"], out["late_volume"] = summed(early, volume), summed(late, volume)
    typical = bars[["high", "low", "close"]].mean(axis=1).to_numpy()
    with np.errstate(invalid="ignore", divide="ignore"):
        out["vwap"] = summed(early, typical * volume) / out["early_volume"]
    at = np.full(n, np.nan)
    rows = np.flatnonzero(before)
    at[code[rows]] = close[rows]                      # the last one written is the latest bar
    out["at1530"] = at
    slot = code.astype(np.int64) * 1000 + minute // 5
    ends = np.r_[np.flatnonzero(np.diff(slot)), len(slot) - 1]
    price, owner = np.log(close[ends]), code[ends]
    previous = np.r_[np.nan, price[:-1]]
    new = np.r_[True, np.diff(owner) > 0]
    previous[new] = np.log(first)[owner[new]]
    out["rv5"] = np.bincount(owner, weights=(price - previous) ** 2, minlength=n)
    flag = sessions["early_close"].reindex(out.index).fillna(False).to_numpy(dtype=float)
    out["half_day"] = flag
    return out
